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

THE SOURCE. The site is a base44 app whose pages load their data from a
public JSON API on the same host (no login, no key; robots.txt allows / but
for the account pages; probed from the MacBook Air on 15 November 2026):

    https://parlamentsr.sk/api/apps/<app>/entities/MPSpeech/v2/list
        ?q=<JSON filter>&sort=speech_date&limit=500&fields=...&cursor=<next>

The reply is {items, next_cursor, has_more}; a cursor is only valid with the
same q, sort and fields. A speech: nrsr_speech_id (tv.nrsr.sk's archive id,
the key tools/sk_chamber.py used), nrsr_mp_id (the PoslanecID), mp_name,
speech_date, session_number, speech_type, speech_text, video_url. Its text is
an automatic transcript of the session video, not the stenographic record,
and lags the sitting by a day or two: a row with no text yet is counted as
pending and read on the next run (the window looks back LOOKBACK_DAYS).
Print numbers (cpt) are empty, so a speech is not tied to a print.

WHAT IS STORED: speeches on our ground only (taxonomy-sk over the speech
text), in sk_speeches beside the debate record's own rows, speech_id
'parlamentsr/<nrsr_speech_id>', the debate label ending in the credit
"[Parlament SR / Civis Actum, automatický prepis]", the url the speech's
video. A speech our own debate-record reader already stored
('<meeting>/<nrsr_speech_id>') is not stored again. The chair's procedural
lines are left out, as tools/sk_chamber.py leaves out "Vstup
predsedajúceho". person_id is the nrsr_mp_id when it is a stored member;
the club is the member's latest (sk_members.club).

HISTORY (15 November 2026, Chris: "more work to cover Slovakia gaps"). Our
9th-term speeches ran to 2024 (SloPal) and then from September 2026 (the
debate record). Until the term has been read once from its first day
(TERM_START), a run without --since reads from where the last history run
stopped (sk_record_reads doc_id HISTORY: date = the last day read whole,
status 'partial'; 'done' when a run reached the list's end), so the weekly
fills the term over one or a few Tuesdays with no machine but the Mini.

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
HOST = "parlamentsr.sk"
APP = "6a982747630cddffd6d7f53f"
LIST = "https://parlamentsr.sk/api/apps/{0}/entities/MPSpeech/v2/list?".format(APP)
FIELDS = ("nrsr_speech_id", "nrsr_mp_id", "mp_name", "speech_date", "session_number",
          "speech_type", "speech_text", "video_url")
PAGE = 500
MAX_PAGES = 40
PACE_S = 2.0
LOOKBACK_DAYS = 21
TERM = 9
TERM_START = "2023-10-25"
HISTORY = "parlamentsr/history"
HISTORY_PAGES = 400
CREDIT = "Parlament SR / Civis Actum, automatický prepis"
CHAIR_TYPES = ("vstup predsedajúceho", "vstup predsedajuceho")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}")


def list_url(since, cursor=None, limit=PAGE):
    params = {"q": json.dumps({"speech_date": {"$gte": since}}, separators=(",", ":")),
              "sort": "speech_date", "limit": limit, "fields": ",".join(FIELDS)}
    if cursor:
        params["cursor"] = cursor
    return LIST + urlencode(params)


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


def run_window(run, since, max_pages=MAX_PAGES, history=False):
    """Read every speech dated since `since`, page by page. Returns
    (pages, listed, with text, pending, at_end). history=True records the
    last day read whole after each page (HISTORY), so a cut run resumes."""
    roster = members(run.conn)
    title = cs.classify_title(run.taxes, "")
    cursor, pages, listed, read, pending, at_end = None, 0, 0, 0, 0, False
    failed = False
    while pages < max_pages:
        if run.out_of_time("Parlament SR pages", pages):
            break
        try:
            payload = run.client.get_json(list_url(since, cursor), FEED,
                                          "speeches-{0}-p{1}".format(since, pages + 1),
                                          timeout=90)
        except (FetchError, ValueError) as exc:
            run.gap("Parlament SR speeches since {0}, page {1} unreadable: {2}".format(
                since, pages + 1, str(exc)[:120]))
            failed = True
            break
        rows, cursor = parse_items(payload)
        pages += 1
        for row in rows:
            if is_chair(row):
                continue
            listed += 1
            if not row["text"]:
                pending += 1
                continue
            read += 1
            m = cs.classify_speech(run.taxes, row["text"], title)
            if not m or ours_already(run.conn, row):
                continue
            run.speech(record(row, roster, title.areas), m)
        if history and not run.dry_run:
            last = rows[-1]["date"] if rows else None
            if cursor and last:
                # The last day may continue on the next page: resume from it.
                cs.mark_read(run.conn, CC, HISTORY, "parlamentsr", last, None, 0, 0, 0,
                             run.today, status="partial")
        if not run.dry_run:
            run.conn.commit()
        if not cursor:
            at_end = True
            break
    if history and at_end and not failed and not run.dry_run:
        cs.mark_read(run.conn, CC, HISTORY, "parlamentsr", run.today, None, 0, 0, 0,
                     run.today, status="done")
        run.conn.commit()
    if not at_end and not run.stopped and not failed:
        run.gap("Parlament SR speeches since {0}: stopped after {1} pages; the rest next "
                "run".format(since, pages))
    return pages, listed, read, pending, at_end


def default_since(today):
    return (datetime.date.fromisoformat(today)
            - datetime.timedelta(days=LOOKBACK_DAYS)).isoformat()


def history_since(conn):
    """Where the term's one-off history read goes on from, or None once done."""
    date, status = None, None
    try:
        row = conn.execute("SELECT date, status FROM sk_record_reads WHERE doc_id = ?",
                           (HISTORY,)).fetchone()
        if row:
            date, status = row
    except Exception:                               # noqa: BLE001 - no table yet
        pass
    if status == "done":
        return None
    return date or TERM_START


def main(argv=None):
    from src import db, drain
    from src.http import HttpClient
    from src.robots_guard import guard
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--since", help="first day to read (default: {0} days back)".format(
        LOOKBACK_DAYS))
    ap.add_argument("--budget-seconds", type=float, default=600.0)
    ap.add_argument("--dry-run", action="store_true", help="fetch and count; store nothing")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    cs.ensure_schema(conn, (CC,))
    history = None if args.since else history_since(conn)
    since = args.since or history or default_since(today)
    client = guard(HttpClient(raw_dir=args.raw_dir), FEED)
    client.set_host_throttle(HOST, PACE_S)
    run = cs.Run(CC, conn, client, today, since, drain.Budget(args.budget_seconds),
                 cs.load_taxonomies(CC), dry_run=args.dry_run)
    pages, listed, read, pending, at_end = run_window(
        run, since, HISTORY_PAGES if history else MAX_PAGES, history=bool(history))
    if not args.dry_run:
        conn.commit()
    print("sk-parlamentsr: {0} page(s), {1} speech(es) since {2}, {3} with text, {4} waiting "
          "for text, {5} on our ground{6}; {7} gap(s).".format(
              pages, listed, since, read, pending, run.speeches,
              " (dry run, nothing stored)" if args.dry_run else "", run.gaps))
    conn.close()
    if run.gaps:
        return 3 if pages else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
