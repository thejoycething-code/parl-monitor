#!/usr/bin/env python3
"""Switzerland's election results by canton -> ch_seat_parties,
ch_seat_results, ch_seat_events (29 October 2026: the Switzerland
Constituencies page and its canton pages, src/ch_constituencies.py).

    python3 tools/pull_ch_seat_results.py                  # the weekly step (jobs/ch-weekly.sh)
    python3 tools/pull_ch_seat_results.py --if-empty       # only when the store has none (jobs/deploy-tracker.sh)
    python3 tools/pull_ch_seat_results.py --force --db PATH

Five files from the BFS's asset store (dam-api.bfs.admin.ch, the files
opendata.swiss lists for the BFS's election datasets; robots.txt is a 404,
asked at run time through src/robots_guard), through the project's
HttpClient and User-Agent, at least PACE_S seconds apart, not archived (the
URL is the provenance): the Nationalrat time series by canton and party
(170 KB), the 2023 candidate file (103 MB, every commune: read in memory,
only its canton rows of the elected kept), the two Ständerat rounds of 2023
and the party names (under 150 KB each). src/ch_seat_results.py has the
shapes.

WHEN. Every file is a past election's: each is read once (about a minute,
nearly all of it the 103 MB file; measured on the Mac Mini, 29 October
2026), then the step only re-stamps ch_seat_events. ogd-static.voteinfo-app.ch
(the BFS's live election app, whose robots.txt answered 403) is not used.

A REFUSAL IS A GAP, NEVER A WORKAROUND: a refused or unreadable file is a
[gap] line and a gaps row (feed ch-seat-results); what is stored stands and
the file is asked again next run. Exit 3 = stored what it could, with gaps;
0 = all read. No AI, no paid API, nothing posted. BFS open data, credited on
the pages.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ch_seat_results as cs, ch_store, db, robots_guard  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

PACE_S = 2.5
TIMEOUT_S = 600


def make_client():
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    client.set_host_throttle(cs.HOST, PACE_S)
    return robots_guard.guard(client, cs.FEED)


def run(conn, client, stamp, force=False, log=print):
    """Returns the gap details recorded (an empty list when all was read)."""
    today = stamp[:10]
    gaps = []
    get = lambda kind: client.get_bytes(cs.url(kind), cs.FEED, kind, timeout=TIMEOUT_S, archive=False)  # noqa: E731
    names = None
    for kind in ("nr-parties", "nr-elected-2023", "sr-2023-1", "sr-2023-2"):
        if not force and not cs.due(conn, kind):
            continue
        started = time.time()
        try:
            if kind == "nr-parties":
                rows = cs.party_rows(get(kind), stamp)
                cs.store_parties(conn, rows)
                generated = str(max(r["year"] for r in rows))
            elif kind == "nr-elected-2023":
                raw = get(kind)
                rows = cs.nr_elected(raw, stamp)
                del raw
                if len(rows) != 200:
                    gaps.append("{0}: {1} Nationalrat members elected in the file (200 expected); stored, check the "
                                "BFS's file".format(kind, len(rows)))
                cs.store_results(conn, "NR", 2023, 1, rows)
                generated = ""
            else:
                if names is None:
                    names = cs.party_names(get("party-names"))
                rows, generated = cs.sr_round(get(kind), names, stamp)
                cs.store_results(conn, "SR", 2023, rows[0]["round"] if rows else int(kind[-1]), rows)
        except (FetchError, cs.Unreadable, ValueError, KeyError, OSError) as exc:
            gaps.append("{0} unreadable: {1}; the rows stored stand".format(kind, str(exc)[:200]))
            continue
        cs.mark(conn, kind, stamp, generated, len(rows))
        conn.commit()
        log("ch-seat-results: {0}: {1} row(s), {2:.0f} s".format(kind, len(rows), time.time() - started))
    if gaps:
        db.record_gaps(conn, cs.FEED, gaps, edition=today)
        for g in gaps:
            log("  [gap] {0}: {1}".format(cs.FEED, g))
    else:
        cs.checked(conn, stamp)
    conn.commit()
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--force", action="store_true", help="re-read the files even when they have been read")
    ap.add_argument("--if-empty", action="store_true", help="do nothing when the store already has results")
    args = ap.parse_args(argv)
    conn = ch_store.ensure_schema(db.init_db(db.connect(args.db)))
    if args.if_empty and conn.execute("SELECT 1 FROM ch_seat_parties LIMIT 1").fetchone():
        print("ch-seat-results: the store has results; nothing to do (--if-empty)")
        return 0
    stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    gaps = run(conn, make_client(), stamp, force=args.force)
    n = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
    print("  store: {0} file(s) read, {1} party row(s), {2} result row(s)".format(
        n("SELECT COUNT(*) FROM ch_seat_events WHERE read_at IS NOT NULL"), n("SELECT COUNT(*) FROM ch_seat_parties"),
        n("SELECT COUNT(*) FROM ch_seat_results")))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
