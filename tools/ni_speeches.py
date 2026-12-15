#!/usr/bin/env python3
"""Northern Ireland Assembly plenary speeches on our ground, from the
Official Report's open data (the history backfill, 23 October 2026: Chris,
"backfill everyone back to 2010"; the store agreed with the coordinator that
day: a dedicated ni_speeches table, as uk_bills_history).

    python3 tools/ni_speeches.py --since 2012-09-01 --until 2026-10-20 --budget-seconds 3600
    python3 tools/ni_speeches.py --since-days 60 --budget-seconds 600   # the NI weekly step

THE WEEKLY STEP (13 November 2026, thread "Find gaps no thread covers
yet"). Until then this ran only as a history-backfill plan, which stalled on
27 October before reaching it, so the store held NO Assembly speech at all
while Holyrood (sp_events) and the Senedd (sd_events) carried theirs. The NI
weekly now reads the last 60 days' sittings not yet read; the backfill still
owns everything older.

SOURCE. data.niassembly.gov.uk's hansard.asmx (keyless, the NI weekly's
host): GetAllHansardReports_JSON lists every report with its plenary date
(asked live: 666 reports, 10 September 2012 to 20 October 2026, so the
Official Report's open data begins in September 2012), and
GetHansardComponentsByPlenaryDate_JSON gives a sitting's components in
order (src/ingest/ni_hansard.sitting, which reads the raw archive first).

A SPEECH is a 'Speaker (MlaName)' component (its RelatedItemId is the
member's PersonId; the chair's 'Speaker (Speaker)' / '(DeputySpeaker)' rows
are never stored) with the Spoken Text components under it, headed by the
nearest Header above. Classified passage by passage (src/filter.
match_passages, the Westminster ledger's and Holyrood's rule): stored only
with an area. A sitting read is a row of ni_speech_reads, so a rerun reads
only the days not yet read, newest first, and says when the budget stops it.

Writes ni_speeches and ni_speech_reads only. Exit 0, 3 (stored with gaps),
1 (nothing read).
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.ingest import ni_hansard, niassembly  # noqa: E402

FEED = "ni-speeches"
REPORTS = niassembly.BASE + "/hansard.asmx/GetAllHansardReports_JSON"
MEMBER_SPEAKER = "Speaker (MlaName)"
# 15 December 2026: before about July 2014 the open data types every speaker
# plain "Speaker" (typeId 2), the chair included ("Mr Speaker:", RelatedItemId
# 45), so 141 sittings of September 2012 to July 2014 read as 0 speeches.
# Ministers answering ("Speaker (MinisterAndName)") are members too and were
# left out in every year. The chair, "Some Members" and the like stay out.
MEMBER_KINDS = {MEMBER_SPEAKER, "Speaker (MinisterAndName)"}
PLAIN_SPEAKER = "Speaker"
CHAIR = re.compile(r"^(?:Mr|Madam|Mrs|Ms)\s+(?:Principal\s+)?(?:Deputy\s+)?Speaker\b"
                   r"|^Some\s+Members|^Members\b|^Several\s+Members", re.I)
# Sittings read before this reader version are read again when they gave no
# speech (the old format) or with --redo-before (ministers).
READER_VERSION = "2026-12-15"
HEADER_TYPE = "0"
SPOKEN = "Spoken Text"


def report_dates(payload):
    """The plenary dates of every Official Report, ISO, newest first."""
    rows = niassembly.rows(payload, "AllHansardReportsList", "HansardReport") if payload else []
    if not rows:
        # Tolerate another wrapper: any list of dicts carrying PlenaryDate.
        def find(x):
            if isinstance(x, list) and x and isinstance(x[0], dict) and "PlenaryDate" in x[0]:
                return x
            if isinstance(x, dict):
                for v in x.values():
                    got = find(v)
                    if got:
                        return got
            return None
        rows = find(payload) or []
    return sorted({(r.get("PlenaryDate") or "")[:10] for r in rows if r.get("PlenaryDate")},
                  reverse=True)


def speeches_of(sitting):
    """[(key, person_id, speaker, heading, text)] of members' speeches, in order."""
    comps = sitting.components
    heading, out, by_id = None, [], {}
    for c in comps:
        if c.type_id == HEADER_TYPE and c.text:
            heading = c.text
        elif c.kind in MEMBER_KINDS or (c.kind == PLAIN_SPEAKER and c.type_id == "2"
                                         and not CHAIR.match(c.text or "")):
            rec = {"key": "nis{0}".format(c.component_id), "person": c.related_id or None,
                   "speaker": c.text.rstrip(":").strip(), "heading": heading, "text": []}
            by_id[c.component_id] = rec
            out.append(rec)
        elif c.kind == SPOKEN and c.parent_id in by_id:
            by_id[c.parent_id]["text"].append(c.text)
    return [(r["key"], r["person"], r["speaker"], r["heading"], "\n".join(t for t in r["text"] if t))
            for r in out if r["text"]]


def store(conn, key, day, person, speaker, heading, areas, terms, excerpt, today):
    conn.execute(
        "INSERT INTO ni_speeches (speech_key, dated, person_id, speaker, heading, areas, "
        "matched_terms, excerpt, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(speech_key) DO UPDATE SET areas=excluded.areas, "
        "matched_terms=excluded.matched_terms, excerpt=excluded.excerpt, "
        "heading=excluded.heading, last_seen=excluded.last_seen",
        (key, day, person, speaker, heading, json.dumps(sorted(areas)), json.dumps(terms),
         excerpt, today, today))


def read_day(conn, client, raw_dir, day, tax, wl, today):
    """(speeches, ours) for one sitting, or raises FetchError."""
    sitting, err = ni_hansard.sitting(client, raw_dir, day)
    if sitting is None:
        raise FetchError("hansard {0}".format(day), FEED, day, 1, err or "no sitting")
    ours = n = 0
    for key, person, speaker, heading, text in speeches_of(sitting):
        n += 1
        matches = filt.match_passages(tax, wl, text, title=heading or "")
        if not matches:
            continue
        areas, terms, excerpt = filt.aggregate_passages(matches)
        if not areas:
            continue
        ours += 1
        store(conn, key, day, person, speaker, heading, areas, terms, excerpt, today)
    conn.execute("INSERT OR REPLACE INTO ni_speech_reads (dated, speeches, ours, read_on) "
                 "VALUES (?,?,?,?)", (day, n, ours, today))
    conn.commit()
    return n, ours


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--since", default="2012-09-01")
    ap.add_argument("--until", default=None)
    ap.add_argument("--since-days", type=int, default=None,
                    help="read only sittings of the last N days (overrides --since)")
    ap.add_argument("--budget-seconds", type=float, default=3600)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--redo-before", default=None,
                    help="read again every sitting last read before this date (a reader fix)")
    args = ap.parse_args(argv)
    if args.since_days is not None:
        args.since = (datetime.date.today() - datetime.timedelta(days=args.since_days)).isoformat()
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=args.raw_dir)
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    today = datetime.date.today().isoformat()
    try:
        days = report_dates(client.get_json(REPORTS, FEED, "reports"))
    except (FetchError, ValueError) as exc:
        print("  [gap] {0}: the report list: {1}".format(FEED, str(exc)[:160]))
        return 1
    done = {r[0] for r in conn.execute(
        "SELECT dated FROM ni_speech_reads WHERE NOT (speeches = 0 AND read_on < ?) "
        "AND read_on >= ?", (READER_VERSION, args.redo_before or ""))}
    todo = [d for d in days if args.since <= d <= (args.until or "9999") and d not in done]
    print("ni-speeches: {0} sitting(s) from {1} to {2}, {3} to read".format(
        sum(1 for d in days if args.since <= d <= (args.until or "9999")), args.since,
        args.until or "now", len(todo)))
    started, read, ours, gaps = time.monotonic(), 0, 0, 0
    for day in todo:
        if time.monotonic() - started > args.budget_seconds:
            print("  time budget ({0:.0f}s) reached after {1} sitting(s); the rest drains on "
                  "later runs -- disclosed, not silent".format(args.budget_seconds, read))
            break
        try:
            n, o = read_day(conn, client, args.raw_dir, day, tax, wl, today)
        except FetchError as exc:
            print("  [gap] {0}: sitting {1}: {2}".format(FEED, day, str(exc)[:160]))
            gaps += 1
            continue
        read += 1
        ours += o
    print("ni-speeches: {0} sitting(s) read, {1} speech(es) on our ground; {2} gap(s)".format(
        read, ours, gaps))
    conn.close()
    if gaps:
        return 3 if read else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
