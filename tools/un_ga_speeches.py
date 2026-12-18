#!/usr/bin/env python3
"""What each state said on our ground in the UN General Assembly's plenary,
2010 on, from its verbatim records (18 December 2026).

    python3 tools/un_ga_speeches.py --sessions 65-80
    python3 tools/un_ga_speeches.py --sessions 77 --max-n 10 --dry-run
    python3 tools/un_ga_speeches.py --body third --sessions 65-80
    python3 tools/un_ga_speeches.py --body council --sessions 62-101   # S/PV.6200 to S/PV.10199

THE THIRD COMMITTEE (--body third). Where the Assembly's social texts are
argued line by line (the family, sexual and reproductive health, gender):
its summary records, A/C.3/<session>/SR.<n>, numbered paragraphs in the
third person, split by un_pv.summary_speeches. Stored in the same table
with body 'Third Committee'; the words are the record's summary, not a
verbatim text.

WHY. The store held no UN speech at all: un_resolutions and un_state_votes
(tools/un_dl_votes.py) say how each state voted, not what it said. The
plenary's explanations of vote on the Third Committee's texts are where
states state their positions on sexual and reproductive health, the family
and gender, among others.

THE SOURCE. docs.un.org/en/A/<session>/PV.<n>?direct=true, one PDF a
meeting, read in order until five numbers in a row are missing (docs.un.org
answers a missing record with an HTML error page). Split by speaker with
src/ingest/un_pv.py; the meeting date from the record's head.

WHAT IS STORED. un_speeches: one row a state's speech whose words match a
tier-1 term of the taxonomy (src.filter) outside migration alone, keyed '<symbol>#<order in the record>', with the
speaker, state, agenda item number, the words (trimmed to 2,000 characters)
and areas. The President's and Secretariat's words are not stored. States,
not members: nothing here feeds a member's score. Re-running is safe
(upserts). ONE WRITER AT A TIME.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import courts, db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.ingest import un_docs, un_pv  # noqa: E402

FEED = "un-ga-speeches"
# body: (symbol pattern, body name, splitter)
BODIES = {
    "plenary": ("A/{0}/PV.{1}", "General Assembly", "speeches"),
    "third": ("A/C.3/{0}/SR.{1}", "Third Committee", "summary_speeches"),
    # The Security Council's verbatim records are numbered straight through
    # (S/PV.6253 in January 2010, about 10,000 by 2025), so a "session" here
    # is a block of a hundred meetings: 63 is S/PV.6300 to S/PV.6399. Its open
    # debates on women, peace and security and on sexual violence in conflict
    # are where states argue over abortion and "gender" in that chamber.
    "council": ("S/PV.{1}", "Security Council", "speeches"),
}
SINCE = "2010-01-01"
WORDS = 2000
MISSES = 5


def sessions_arg(text):
    out = []
    for part in text.split(","):
        a, _, b = part.partition("-")
        out += list(range(int(a), int(b or a) + 1))
    return out


def store_record(conn, symbol, text, today, tax, wl, body="plenary"):
    date = un_pv.meeting_date(text)
    stored = 0
    if body == "council" and date and date < SINCE:
        return 0
    _, body_name, split = BODIES[body]
    for n, speaker, state, agenda, words in getattr(un_pv, split)(text):
        if not state or not words:
            continue
        res = filt.filter_item(tax, wl, words)
        areas = res.issue_areas or []
        # A tier-1 term, and an area other than migration (courts.on_ground):
        # a general-debate speech names the SDGs and refugees in passing,
        # which tier-2 terms catch in nearly every one (trial, 18 December
        # 2026: 329 of 373 speeches of 60 records were tier-2 only).
        if res.tier != 1 or not courts.on_ground(areas):
            continue
        conn.execute(
            "INSERT INTO un_speeches (speech_id, symbol, body, date, speaker, state, agenda_item, "
            "words, areas, matched_terms, tier, url, first_seen, last_seen) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(speech_id) DO UPDATE SET "
            "date=excluded.date, speaker=excluded.speaker, state=excluded.state, "
            "agenda_item=excluded.agenda_item, words=excluded.words, areas=excluded.areas, "
            "matched_terms=excluded.matched_terms, tier=excluded.tier, last_seen=excluded.last_seen",
            ("{0}#{1}".format(symbol, n), symbol, body_name, date, speaker, state, agenda,
             words[:WORDS], json.dumps(areas), json.dumps(res.matched_terms or []), res.tier,
             un_docs.doc_url(symbol), today, today))
        stored += 1
    return stored


def run(conn, client, sessions, today, max_n=200, dry_run=False, log=print, text_of=None,
        body="plenary"):
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    text_of = text_of or (lambda symbol: un_docs.document_text(client, symbol))
    read = stored = 0
    gaps = []
    for session in sessions:
        misses = s_read = s_stored = 0
        numbers = range(session * 100, session * 100 + 100) if body == "council" else range(1, max_n + 1)
        for n in numbers:
            symbol = BODIES[body][0].format(session, n)
            try:
                text = text_of(symbol)
            except (FetchError, ValueError) as exc:
                gaps.append("{0}: {1}".format(symbol, str(getattr(exc, "cause", exc))[:80]))
                text = None
            if not text:
                misses += 1
                if misses >= (20 if body == "council" else MISSES):   # closed council meetings leave holes
                    break
                continue
            misses = 0
            s_read += 1
            s_stored += store_record(conn, symbol, text, today, tax, wl, body)
            if not dry_run:
                conn.commit()
        log("  session {0}: {1} record(s) read, {2} speech(es) on our ground".format(
            session, s_read, s_stored))
        read += s_read
        stored += s_stored
    if dry_run:
        conn.rollback()
    else:
        for g in gaps:
            db.record_gap(conn, FEED, g, today)
        conn.commit()
    return read, stored, gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--sessions", default="65-80")
    ap.add_argument("--max-n", type=int, default=200)
    ap.add_argument("--body", choices=sorted(BODIES), default="plenary")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=2.0, max_retries=2)
    today = datetime.date.today().isoformat()
    read, stored, gaps = run(conn, client, sessions_arg(args.sessions), today, args.max_n,
                             dry_run=args.dry_run, body=args.body)
    print("un-ga-speeches ({4}): {0} record(s) read, {1} state speech(es) on our ground {2}; {3} "
          "gap(s).".format(read, stored, "found (dry run)" if args.dry_run else "stored", len(gaps),
                                                     args.body))
    for g in gaps[:20]:
        print("  [gap] " + g)
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
