#!/usr/bin/env python3
"""Italy's 2022 results by collegio -> it_seat_results, it_seat_lists,
it_seat_events (29 October 2026: the Italy Constituencies page and its
collegio pages, src/it_constituencies.py).

    python3 tools/pull_it_seat_results.py                  # the weekly step (jobs/it-weekly.sh)
    python3 tools/pull_it_seat_results.py --if-empty       # only when the store has none (jobs/deploy-tracker.sh)
    python3 tools/pull_it_seat_results.py --chambers camera --db PATH

Two zips from the Ministero dell'Interno's open data on dait.interno.gov.it
(about 1.2 MB each; the Eligendo archive's open-data page links them at
elezionistorico.interno.gov.it/daithome/documenti/opendata/, which redirects
to dait.interno.gov.it/documenti/opendata/; we ask the latter directly).
robots.txt asked at run time through src/robots_guard (it disallows only
Drupal's admin paths); the project's HttpClient and User-Agent; at least
PACE_S seconds apart; not archived (the URL is the provenance). Each zip is
read in memory and its comune-level CSVs summed per collegio
(src/it_seat_results.py). The live results site (elezioni.interno.gov.it)
refused us (403) and is not used.

WHEN. A past election is read once (it_seat_events.read_at); later runs
only re-stamp it, so Data health sees the step ran. The next general
election is due by 2027 on new boundaries; its files are added then.

A REFUSAL IS A GAP, NEVER A WORKAROUND: a refused or unreadable zip is a
[gap] line and a gaps row (feed it-seat-results); the stored rows stand and
it is asked again next run. Exit 3 = stored what it could, with gaps; 0 =
all read. No AI, no paid API, nothing posted.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, it_seat_results as isr, it_store, robots_guard  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

PACE_S = 2.5
TIMEOUT_S = 300


def make_client():
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    client.set_host_throttle(isr.HOST, PACE_S)
    return robots_guard.guard(client, isr.FEED)


def read_chamber(client, chamber, year=isr.YEAR):
    """(result rows, list rows) for one chamber, or raises."""
    raw = client.get_bytes(isr.URLS[(chamber, year)], isr.FEED, "{0}-{1}".format(chamber, year),
                           timeout=TIMEOUT_S, archive=False)
    return isr.aggregate(raw, chamber)


def run(conn, client, stamp, chambers=isr.CHAMBERS, force=False, log=print):
    """Returns the gap details recorded (an empty list when all was read)."""
    today = stamp[:10]
    gaps = []
    for chamber in chambers:
        if not force and not isr.due(conn, isr.YEAR, chamber):
            continue
        started = time.time()
        try:
            agg = read_chamber(client, chamber)
        except (FetchError, isr.Unreadable, ValueError, KeyError, OSError) as exc:
            gaps.append("{0} {1}'s results unreadable: {2}; the rows stored stand".format(
                chamber, isr.YEAR, str(exc)[:200]))
            continue
        res, lists = isr.results(isr.YEAR, chamber, agg, stamp)
        won = sum(1 for r in res if r["elected"])
        if won != isr.UNINOMINALI[chamber]:
            gaps.append("{0} {1}: {2} collegi uninominali in the files ({3} expected); stored, check the files".format(
                chamber, isr.YEAR, won, isr.UNINOMINALI[chamber]))
        isr.store(conn, isr.YEAR, chamber, res, lists, stamp)
        conn.commit()
        log("it-seat-results: {0} {1}: {2} collegi uninominali, {3} candidate row(s), {4} list row(s), "
            "{5} list seats, {6:.0f} s".format(chamber, isr.YEAR, won, len(res), len(lists),
                                               sum(r["seats"] or 0 for r in lists if r["level"] == "P"),
                                               time.time() - started))
    if gaps:
        db.record_gaps(conn, isr.FEED, gaps, edition=today)
        for g in gaps:
            log("  [gap] {0}: {1}".format(isr.FEED, g))
    else:
        isr.checked(conn, stamp)
    conn.commit()
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--chambers", default=",".join(isr.CHAMBERS), help="comma-separated: camera,senato")
    ap.add_argument("--force", action="store_true", help="re-read even when already read")
    ap.add_argument("--if-empty", action="store_true", help="do nothing when the store already has results")
    args = ap.parse_args(argv)
    conn = it_store.ensure_schema(db.init_db(db.connect(args.db)))
    if args.if_empty and conn.execute("SELECT 1 FROM it_seat_results LIMIT 1").fetchone():
        print("it-seat-results: the store has results; nothing to do (--if-empty)")
        return 0
    stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    chambers = tuple(c.strip() for c in args.chambers.split(",") if c.strip() in isr.CHAMBERS)
    gaps = run(conn, make_client(), stamp, chambers=chambers, force=args.force)
    n = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
    print("  store: {0} chamber(s) read, {1} candidate row(s), {2} list row(s)".format(
        n("SELECT COUNT(*) FROM it_seat_events WHERE read_at IS NOT NULL"), n("SELECT COUNT(*) FROM it_seat_results"),
        n("SELECT COUNT(*) FROM it_seat_lists")))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
