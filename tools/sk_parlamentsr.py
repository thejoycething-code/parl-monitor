#!/usr/bin/env python3
"""Slovakia: the Národná rada's plenary speeches of the current term from
Parlament SR (parlamentsr.sk), a civic monitoring site (15 November 2026:
Chris, "send the email but try and collect data from it now also").

    python3 tools/sk_parlamentsr.py [--since YYYY-MM-DD] [--budget-seconds N]
    python3 tools/sk_parlamentsr.py --dry-run          # count, store nothing

WHY. The NR SR's own debate record (tools/sk_chamber.py) is under
www.nrsr.sk/web/, which the Kancelária NR SR has not let programs read since
21 October 2026 (src/robots_guard.OWNER_SCOPES: /opendata/ only; our request
to open it was sent on 13 November). Our own reads end on 16 October 2026.
Parlament SR, run by Civis Actum (kontakt@parlamentsr.sk), publishes the
MPs' speeches of the 9th term with the speaker's NR SR member id. Its site
states no licence; a request to reuse the speeches was sent on 15 November
2026 and Chris asked for collection to start meanwhile. Nothing is asked of
nrsr.sk here, in any form.

THE SOURCE (16 November 2026). Kristián Zgibor, Parlament SR's founder,
answered our request with a key for his app's speeches function and a limit
of 200 records a week (docs/robots-runtime.md, "Written permissions"; Chris
had us confirm the limit and the credit the same day):

    https://parlamentny-monitor-d6d7f53f.base44.app/functions/speechesApi
        ?limit=N[&cursor=<next_cursor>]          header x-api-key: <key>

The key is SK_PARLAMENTSR_KEY (~/runner/env on the Mini), sent only as a
header, never in a URL, a log or the raw archive. The reply is {count,
has_more, next_cursor, limit, items}. Probed from the Mini on 16 November
2026: the list is NEWEST FIRST and ignores q, sort and since, so the only
way back is the cursor, and every record read spends the allowance. A
speech: nrsr_speech_id (tv.nrsr.sk's archive id, the key tools/sk_chamber.py
used), nrsr_mp_id (the PoslanecID), mp_name, speech_date, session_number,
speech_type, speech_text, video_url. Its text is an automatic transcript of
the session video and lags the sitting by a day or more (the two newest
speeches had none on 16 November): a row with no text yet is counted as
pending and read on a later run. Print numbers (cpt) are empty.

THE LIMIT, IN CODE. Every record the API returns counts against a rolling
seven-day ledger (sk_record_reads, doc_id 'parlamentsr/api/<day>', the
records in `segments`), even in a dry run. A run asks at most WEEKLY_CAP
(190: 200 less room for a hand probe) minus what the last seven days used,
in pages of at most PAGE, and stops there with a gap. It reads back from the
newest speech to `since`: by default the newest day it has read text for
before (doc_id FRONTIER) less TEXT_LAG_DAYS, never more than LOOKBACK_DAYS
back. A sitting week with more speeches than the allowance leaves the rest
as a gap: that is the price of the permission.

Before the reply (15 November 2026) the reader used the site's own public
JSON list, which filtered by date; the term's history read went through it.
That list is no longer read.

WHAT IS STORED: speeches on our ground only (taxonomy-sk over the speech
text), in sk_speeches beside the debate record's own rows, speech_id
'parlamentsr/<nrsr_speech_id>', the debate label ending in the credit
"[Parlament SR / Civis Actum, automatický prepis]", the url the speech's
video. A speech our own debate-record reader already stored
('<meeting>/<nrsr_speech_id>') is not stored again. The chair's procedural
lines are left out, as tools/sk_chamber.py leaves out "Vstup
predsedajúceho". person_id is the nrsr_mp_id when it is a stored member;
the club is the member's latest (sk_members.club).

Exit 0 when everything in the window was read, 3 when it stored what it
could and recorded gaps (the collector convention), 1 when nothing was read.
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

from src import chamber_store as cs  # noqa: E402
from src.http import FetchError  # noqa: E402

CC = "sk"
FEED = "sk-parlamentsr"
HOST = "parlamentny-monitor-d6d7f53f.base44.app"
API = "https://{0}/functions/speechesApi".format(HOST)
KEY_ENV = "SK_PARLAMENTSR_KEY"
WEEKLY_CAP = 190          # the owner's limit is 200 records a week; 10 kept for hand probes
PAGE = 50
PACE_S = 2.0
LOOKBACK_DAYS = 21
TEXT_LAG_DAYS = 3
TERM = 9
LEDGER = "parlamentsr/api/"
FRONTIER = "parlamentsr/text-frontier"
CREDIT = "Parlament SR / Civis Actum, automatický prepis"
CHAIR_TYPES = ("vstup predsedajúceho", "vstup predsedajuceho")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}")


def api_url(limit, cursor=None):
    params = {"limit": limit}
    if cursor:
        params["cursor"] = cursor
    return API + "?" + urlencode(params)


def key_from_env(environ=None):
    return ((environ if environ is not None else os.environ).get(KEY_ENV) or "").strip() or None


def used_this_week(conn, today):
    """Records the API returned in the seven days to `today` (the ledger)."""
    first = (datetime.date.fromisoformat(today) - datetime.timedelta(days=6)).isoformat()
    try:
        row = conn.execute("SELECT COALESCE(SUM(segments), 0) FROM sk_record_reads "
                           "WHERE doc_id >= ? AND doc_id <= ?",
                           (LEDGER + first, LEDGER + today)).fetchone()
    except Exception:                               # noqa: BLE001 - no table yet
        return 0
    return int(row[0] or 0)


def spend(conn, today, records):
    """Add `records` to today's ledger row and commit at once."""
    doc = LEDGER + today
    row = conn.execute("SELECT segments FROM sk_record_reads WHERE doc_id = ?", (doc,)).fetchone()
    cs.mark_read(conn, CC, doc, FEED, today, None, int(row[0] or 0) + records if row else records,
                 0, 0, today, status="ledger")
    conn.commit()


def allowance(conn, today):
    return max(0, WEEKLY_CAP - used_this_week(conn, today))


def parse_items(payload):
    """The page's speeches as dicts, the next cursor (None at the end)."""
    out = []
    for r in (payload or {}).get("items") or []:
        when = str(r.get("speech_date") or "")
        vid = str(r.get("nrsr_speech_id") or "").strip()
        if not DATE.match(when) or not vid.isdigit():
            continue
        mp = r.get("nrsr_mp_id")
        out.append({"vid": vid, "date": when[:10], "when": when,
                    "session": r.get("session_number"),
                    "mp_id": str(mp) if isinstance(mp, int) or str(mp or "").isdigit() else None,
                    "speaker": (r.get("mp_name") or "").strip() or None,
                    "type": (r.get("speech_type") or "").strip(),
                    "text": (r.get("speech_text") or "").strip(),
                    "url": (r.get("video_url") or "").strip() or None})
    more = bool((payload or {}).get("has_more")) and (payload or {}).get("next_cursor")
    return out, (payload["next_cursor"] if more else None)


def is_chair(row):
    t = row["type"].lower()
    return not t or t in CHAIR_TYPES


def members(conn):
    """{PoslanecID: latest club} for the stored members."""
    try:
        return {str(m): c for m, c in conn.execute("SELECT mp_id, club FROM sk_members")}
    except Exception:                               # noqa: BLE001 - no roster yet
        return {}


def ours_already(conn, row):
    """True when tools/sk_chamber.py stored this speech from the record."""
    return conn.execute("SELECT 1 FROM sk_speeches WHERE speech_id = ?",
                        ("{0}/{1}".format(row["session"], row["vid"]),)).fetchone() is not None


def record(row, roster, title_areas):
    mp = row["mp_id"] if row["mp_id"] in roster else None
    label = "{0}. schôdza NR SR ({1}. volebné obdobie)".format(row["session"] or "?", TERM)
    return {"speech_id": "parlamentsr/{0}".format(row["vid"]),
            "doc_id": "parlamentsr/{0}/{1}".format(TERM, row["date"]),
            "date": row["date"], "chamber": None,
            "debate_id": cs.short_id("parlamentsr", TERM, row["session"], row["date"]),
            "debate": "{0} [{1}]".format(label, CREDIT),
            "speaker": row["speaker"], "party": roster.get(mp) if mp else None,
            "role": "member", "person_id": mp, "text": row["text"],
            "url": row["url"], "title_areas": title_areas}


def run_window(run, since, key):
    """Read the newest speeches back to `since`, within the week's allowance.
    Returns (pages, listed, with text, pending, at_end, newest texted day)."""
    roster = members(run.conn)
    title = cs.classify_title(run.taxes, "")
    cursor, pages, listed, read, pending, at_end, frontier = None, 0, 0, 0, 0, False, None
    failed = capped = False
    while True:
        if run.out_of_time("Parlament SR pages", pages):
            break
        left = allowance(run.conn, run.today)
        if left < 1:
            capped = True
            break
        try:
            raw = run.client.get_text(api_url(min(PAGE, left), cursor), FEED,
                                      "speeches-p{0}".format(pages + 1), timeout=90,
                                      headers={"x-api-key": key, "Accept": "application/json"})
            payload = json.loads(raw)
        except (FetchError, ValueError) as exc:
            run.gap("Parlament SR speeches, page {0} unreadable: {1}".format(
                pages + 1, str(exc)[:120].replace(key, "REDACTED")))
            failed = True
            break
        spend(run.conn, run.today, len((payload or {}).get("items") or []))
        rows, cursor = parse_items(payload)
        pages += 1
        older = False
        for row in rows:
            if row["date"] < since:
                older = True
                continue
            if is_chair(row):
                continue
            listed += 1
            if not row["text"]:
                pending += 1
                continue
            read += 1
            frontier = max(frontier or row["date"], row["date"])
            m = cs.classify_speech(run.taxes, row["text"], title)
            if not m or ours_already(run.conn, row):
                continue
            run.speech(record(row, roster, title.areas), m)
        if not run.dry_run:
            run.conn.commit()
        if older or not cursor:
            at_end = True
            break
    if capped:
        run.gap("Parlament SR speeches: the week's allowance ({0} records) is spent before "
                "{1} was reached; the rest next week".format(WEEKLY_CAP, since))
    elif not at_end and not run.stopped and not failed:
        run.gap("Parlament SR speeches back to {0}: stopped after {1} pages".format(since, pages))
    if frontier and not run.dry_run:
        old = last_frontier(run.conn)
        if not old or frontier > old:
            cs.mark_read(run.conn, CC, FRONTIER, FEED, frontier, None, 0, 0, 0, run.today,
                         status="read")
        run.conn.commit()
    return pages, listed, read, pending, at_end, frontier


def last_frontier(conn):
    try:
        row = conn.execute("SELECT date FROM sk_record_reads WHERE doc_id = ?",
                           (FRONTIER,)).fetchone()
    except Exception:                               # noqa: BLE001 - no table yet
        return None
    return row[0] if row else None


def default_since(conn, today):
    """The newest day read with text, less the text lag; never over LOOKBACK_DAYS back."""
    floor = (datetime.date.fromisoformat(today) - datetime.timedelta(days=LOOKBACK_DAYS)).isoformat()
    front = last_frontier(conn)
    if not front:
        return floor
    back = (datetime.date.fromisoformat(front[:10]) - datetime.timedelta(days=TEXT_LAG_DAYS)).isoformat()
    return max(floor, back)


def main(argv=None):
    from src import db, drain
    from src.http import HttpClient
    from src.robots_guard import guard
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--since", help="first day to read (default: the newest day read with text, less {0} days; "
                    "at most {1} days back). The weekly allowance still applies".format(
                        TEXT_LAG_DAYS, LOOKBACK_DAYS))
    ap.add_argument("--budget-seconds", type=float, default=600.0)
    ap.add_argument("--dry-run", action="store_true", help="fetch and count; store nothing")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    cs.ensure_schema(conn, (CC,))
    since = args.since or default_since(conn, today)
    client = guard(HttpClient(raw_dir=args.raw_dir), FEED)
    client.set_host_throttle(HOST, PACE_S)
    run = cs.Run(CC, conn, client, today, since, drain.Budget(args.budget_seconds),
                 cs.load_taxonomies(CC), dry_run=args.dry_run)
    key = key_from_env()
    if not key:
        run.gap("Parlament SR speeches: no {0} in the environment; nothing asked".format(KEY_ENV))
        conn.commit()
        conn.close()
        print("sk-parlamentsr: no {0}; skipped (1 gap).".format(KEY_ENV))
        return 3
    pages, listed, read, pending, at_end, _ = run_window(run, since, key)
    if not args.dry_run:
        conn.commit()
    print("sk-parlamentsr: {0} page(s), {1} speech(es) since {2}, {3} with text, {4} waiting "
          "for text, {5} on our ground{6}; {7} of {8} records used this week; {9} gap(s).".format(
              pages, listed, since, read, pending, run.speeches,
              " (dry run, nothing stored)" if args.dry_run else "",
              used_this_week(conn, today), WEEKLY_CAP, run.gaps))
    conn.close()
    if run.gaps:
        return 3 if pages else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
