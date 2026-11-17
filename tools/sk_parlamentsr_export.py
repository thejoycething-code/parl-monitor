#!/usr/bin/env python3
"""Slovakia: the Národná rada's plenary speeches from Parlament SR's export
endpoint, the 9th term once and then what changed each week (17 November
2026: Chris, "continue building what's necessary").

    python3 tools/sk_parlamentsr_export.py                      # the weekly sync
    python3 tools/sk_parlamentsr_export.py --from 2023-10-25 [--to D]   # a period, once
    python3 tools/sk_parlamentsr_export.py ... --dry-run         # count, store nothing

WHY. tools/sk_parlamentsr.py reads Parlament SR's speeches function, which
lists newest first, ignores dates and allows 200 records a week: enough for
a quiet week, never for history. On 16 November 2026 we asked its founder,
Kristián Zgibor, for a date filter and a one-off export; the same afternoon
he built a separate read-only export function for the whole archive
(docs/robots-runtime.md, "Written permissions"), and suggested one export
of the 9th term followed by `updated_since` syncs. Our own reads of the
NR SR's debate record end on 16 October 2026 (the Kancelária lets programs
read /opendata/ only and refused an exception on 17 November 2026), so this
is the only source for the term's speeches from February 2026 on.

THE SOURCE. Its documentation (?docs=1, read from the Mini 17 November 2026):

    https://parlamentny-monitor-d6d7f53f.base44.app/functions/speechesExport
        ?limit=1..500 [&cursor=<next_cursor>] [&from_date=D] [&to_date=D]
        [&updated_since=<ISO time>]                header x-api-key: <key>

The reply is {ok, generated_at, query, total_records, returned_records,
has_more, next_cursor, duplicates_removed, records}, records ASCENDING by
speech_date; a page can hold fewer than `limit` (duplicates are dropped), so
the loop follows has_more/next_cursor, never the count. A record:
nrsr_speech_id (string; tv.nrsr.sk's archive id, the idempotent key),
nrsr_mp_id (int, the PoslanecID), mp_name / speaker_name, speech_date,
session_number, session_info, cpt, speech_type, speech_text (null while the
transcript is missing; exported anyway), video_url, source_url,
updated_date. The same key as the speeches function (SK_PARLAMENTSR_KEY in
~/runner/env), sent only as a header, never in a URL, a log or the archive.
No weekly limit is stated for this function; we read at PACE_S a page.

THE WEEKLY SYNC asks updated_since the last completed sync's generated_at
(sk_record_reads, doc_id WATERMARK, in `version`), so a speech whose
transcript arrives late comes back once it has one. With no watermark it
reads from_date LOOKBACK_DAYS back. The watermark moves only when the run
reached the end of the list.

A PERIOD (--from/--to, the one-off 9th-term export) is read in date order
until the budget runs out; the gap line names the day to resume from.

WHAT IS STORED: as tools/sk_parlamentsr.py stores it (its record(), so the
speech_id 'parlamentsr/<nrsr_speech_id>' is shared and a speech read by
either is held once), speeches on our ground only, the chair's lines left
out. Not stored again: a speech the debate record holds
('<meeting>/<nrsr_speech_id>'), or one another source holds for the same
member on the same day with the same opening words (SloPal, the steno
dataset of tools/sk_steno_hf.py: their ids differ, the words do not).

Exit 0 when the window was read to its end, 3 when it stored what it could
and recorded gaps, 1 when nothing was read.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
from urllib.parse import urlencode

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import sk_parlamentsr as api  # noqa: E402
from src import chamber_store as cs  # noqa: E402
from src.http import FetchError  # noqa: E402

CC = "sk"
FEED = "sk-parlamentsr-export"
HOST = api.HOST
EXPORT = "https://{0}/functions/speechesExport".format(HOST)
PAGE = 500
PACE_S = 2.0
LOOKBACK_DAYS = 21
TERM_START = "2023-10-25"           # the 9th term's first sitting
WATERMARK = "parlamentsr/export-watermark"
SAME_WORDS = 40                     # opening words compared with another source's speech
SAME_SHARE = 0.6
WORD = re.compile(r"\w+", re.UNICODE)


def export_url(limit=PAGE, cursor=None, from_date=None, to_date=None, updated_since=None):
    params = {"limit": limit}
    for k, v in (("from_date", from_date), ("to_date", to_date),
                 ("updated_since", updated_since), ("cursor", cursor)):
        if v:
            params[k] = v
    return EXPORT + "?" + urlencode(params)


def parse_records(payload):
    """The page's speeches as the speeches reader's rows, the next cursor."""
    p = payload or {}
    items = []
    for r in p.get("records") or []:
        items.append(dict(r, mp_name=r.get("mp_name") or r.get("speaker_name"),
                          video_url=r.get("video_url") or r.get("source_url")))
    rows, _ = api.parse_items({"items": items})
    more = bool(p.get("has_more")) and p.get("next_cursor")
    return rows, (p["next_cursor"] if more else None)


def opening(text):
    return [w.lower() for w in WORD.findall(text or "")[:SAME_WORDS]]


def same_words(a, b):
    a, b = set(opening(a)), set(opening(b))
    if not a or not b:
        return False
    return len(a & b) / float(min(len(a), len(b))) >= SAME_SHARE


def held_elsewhere(conn, row, person_id):
    """True when another source holds this member's speech that day, same opening words."""
    if not person_id and not row["speaker"]:
        return False
    sql = ("SELECT text FROM sk_speeches WHERE date = ? AND speech_id NOT LIKE 'parlamentsr/%' "
           "AND (person_id = ? OR speaker = ?)")
    for (text,) in conn.execute(sql, (row["date"], person_id or "", row["speaker"] or "")):
        if same_words(text, row["text"]):
            return True
    return False


def watermark(conn):
    try:
        row = conn.execute("SELECT version FROM sk_record_reads WHERE doc_id = ?",
                           (WATERMARK,)).fetchone()
    except Exception:                               # noqa: BLE001 - no table yet
        return None
    return row[0] if row and row[0] else None


def set_watermark(conn, today, generated_at):
    cs.mark_read(conn, CC, WATERMARK, FEED, today, generated_at, 0, 0, 0, today, status="read")
    conn.commit()


def read_export(run, key, from_date=None, to_date=None, updated_since=None):
    """Read one window to its end or the budget. Returns
    (pages, listed, with text, pending, at_end, last day seen, first generated_at)."""
    roster = api.members(run.conn)
    title = cs.classify_title(run.taxes, "")
    cursor, pages, listed, read, pending = None, 0, 0, 0, 0
    at_end, last_day, generated = False, None, None
    while True:
        if run.out_of_time("Parlament SR export pages", pages):
            break
        try:
            raw = run.client.get_text(
                export_url(PAGE, cursor, from_date, to_date, updated_since), FEED,
                "export-{0}-p{1}".format(from_date or updated_since or "all", pages + 1)
                .replace(":", ""), timeout=180,
                headers={"x-api-key": key, "Accept": "application/json"})
            payload = json.loads(raw)
        except (FetchError, ValueError) as exc:
            run.gap("Parlament SR export, page {0} unreadable: {1}".format(
                pages + 1, str(exc)[:120].replace(key, "REDACTED")))
            break
        if payload.get("ok") is False:
            run.gap("Parlament SR export refused page {0}: {1}".format(
                pages + 1, str(payload.get("error"))[:120]))
            break
        generated = generated or payload.get("generated_at")
        rows, cursor = parse_records(payload)
        pages += 1
        for row in rows:
            last_day = max(last_day or row["date"], row["date"])
            if api.is_chair(row):
                continue
            listed += 1
            if not row["text"]:
                pending += 1
                continue
            read += 1
            m = cs.classify_speech(run.taxes, row["text"], title)
            if not m or api.ours_already(run.conn, row):
                continue
            mp = row["mp_id"] if row["mp_id"] in roster else None
            if held_elsewhere(run.conn, row, mp):
                continue
            run.speech(api.record(row, roster, title.areas), m)
        if not run.dry_run:
            run.conn.commit()
        if not cursor:
            at_end = True
            break
    if not at_end and run.stopped:
        run.gap("Parlament SR export {0}: stopped after {1} pages at {2}; resume with "
                "--from {2}".format(from_date or "since " + str(updated_since), pages,
                                    last_day or from_date))
    return pages, listed, read, pending, at_end, last_day, generated


def main(argv=None):
    from src import db, drain
    from src.http import HttpClient
    from src.robots_guard import guard
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--from", dest="from_date",
                    help="read a period from this day (the 9th term: {0}); "
                         "default: the weekly sync".format(TERM_START))
    ap.add_argument("--to", dest="to_date", help="last day of the period (default: today)")
    ap.add_argument("--budget-seconds", type=float, default=600.0)
    ap.add_argument("--dry-run", action="store_true", help="fetch and count; store nothing")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    cs.ensure_schema(conn, (CC,))
    sync = not args.from_date
    mark = watermark(conn) if sync else None
    from_date = args.from_date or (None if mark else (
        datetime.date.fromisoformat(today) - datetime.timedelta(days=LOOKBACK_DAYS)).isoformat())
    client = guard(HttpClient(raw_dir=args.raw_dir), FEED)
    client.set_host_throttle(HOST, PACE_S)
    run = cs.Run(CC, conn, client, today, from_date or today, drain.Budget(args.budget_seconds),
                 cs.load_taxonomies(CC), dry_run=args.dry_run)
    key = api.key_from_env()
    if not key:
        run.gap("Parlament SR export: no {0} in the environment; nothing asked".format(api.KEY_ENV))
        conn.commit()
        conn.close()
        print("sk-parlamentsr-export: no {0}; skipped (1 gap).".format(api.KEY_ENV))
        return 3
    pages, listed, read, pending, at_end, last_day, generated = read_export(
        run, key, from_date, args.to_date if not sync else None, mark)
    if sync and at_end and generated and not args.dry_run:
        set_watermark(conn, today, generated)
    if not args.dry_run:
        conn.commit()
    window = ("updated since {0}".format(mark) if mark else
              "{0}..{1}".format(from_date, args.to_date or "today"))
    print("sk-parlamentsr-export: {0} page(s), {1} speech(es) {2}, {3} with text, {4} waiting "
          "for text, {5} on our ground{6}; last day {7}; {8} gap(s).".format(
              pages, listed, window, read, pending, run.speeches,
              " (dry run, nothing stored)" if args.dry_run else "", last_day, run.gaps))
    conn.close()
    if run.gaps:
        return 3 if pages else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
