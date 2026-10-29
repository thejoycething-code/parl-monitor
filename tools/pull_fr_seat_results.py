#!/usr/bin/env python3
"""France's results by circonscription -> fr_seat_results, fr_seat_totals,
fr_seat_events (29 October 2026: the France Constituencies page and its seat
pages, src/fr_constituencies.py).

    python3 tools/pull_fr_seat_results.py                  # the weekly step (jobs/fr-weekly.sh)
    python3 tools/pull_fr_seat_results.py --if-empty       # only when the store has none (jobs/deploy-tracker.sh)
    python3 tools/pull_fr_seat_results.py --years 2024 --db PATH [--force]

Both rounds of the 2017, 2022 and 2024 general elections, through
data.gouv.fr's tabular API (tabular-api.data.gouv.fr; its robots.txt is a
404, no rules; asked at run time through src/robots_guard): data.gouv.fr's
robots.txt disallows /resources and /datasets/r/ on www. and static., so the
files themselves are never downloaded. 2024 is the Ministry's circonscription
file, page by page (3 pages a round); 2022 and 2017 are data.gouv.fr's
aggregated polling-station table summed by the API per seat and per
candidate (src/fr_seat_results.py says how), some 100 requests in all,
through the project's HttpClient and User-Agent, at least PACE_S seconds
apart, not archived (the URL is the provenance): about five minutes, once.

WHEN. Final results: each year is read once, then only re-stamped (the
step's heartbeat for Data health). A new general election (the next is due
by 2029, sooner on a dissolution) needs its resources added to
src/fr_seat_results; the pages say which elections they hold.

A REFUSAL IS A GAP, NEVER A WORKAROUND: a refused or unreadable file is a
[gap] line and a gaps row (feed fr-seat-results); the year's stored rows
stand and it is asked again next run. Exit 3 = stored what it could, with
gaps; 0 = all read. No AI, no paid API, nothing posted. Licence Ouverte /
Open Licence, credited on the pages.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, fr_seat_results as fs, fr_store, robots_guard  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

PACE_S = 2.5
TIMEOUT_S = 120
MAX_PAGES = 80           # a round's candidates are 40 pages at most (2017's first round)


def make_client():
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    client.set_host_throttle(fs.HOST, PACE_S)
    return robots_guard.guard(client, fs.FEED)


def pages(client, url, slug):
    """Every row of a query, following the API's next links."""
    import json
    rows, n = [], 0
    while url and n < MAX_PAGES:
        n += 1
        raw = client.get_bytes(url, fs.FEED, "{0}-p{1}".format(slug, n), timeout=TIMEOUT_S, archive=False)
        try:
            payload = json.loads(raw.decode("utf-8"))
        except ValueError as exc:
            raise fs.Unreadable("{0} page {1}: not JSON ({2})".format(slug, n, exc)) from exc
        if "data" not in payload:
            raise fs.Unreadable("{0} page {1}: {2}".format(slug, n, str(payload)[:160]))
        rows += payload["data"]
        url = fs.next_page(payload)
    if url:
        raise fs.Unreadable("{0}: more than {1} pages".format(slug, MAX_PAGES))
    return rows


def read_year(client, year):
    """({round: [seat]}, [problem]) for one year, or raises."""
    rounds, problems = {}, []
    for rnd in (1, 2):
        slug = "legislatives-{0}-t{1}".format(year, rnd)
        if year in fs.OFFICIAL:
            rounds[rnd] = fs.official_seats(pages(client, fs.query(year, rnd, "official"), slug))
        else:
            seats, why = fs.aggregated_seats(pages(client, fs.query(year, rnd, "general"), slug + "-general"),
                                             pages(client, fs.query(year, rnd, "candidates"), slug + "-candidates"), rnd)
            rounds[rnd] = seats
            problems += ["{0}: {1}".format(year, w) for w in why]
    return rounds, problems


def run(conn, client, stamp, years=fs.YEARS, force=False, log=print):
    """Returns the gap details recorded (an empty list when all was read)."""
    today = stamp[:10]
    gaps = []
    for year in years:
        if not force and not fs.due(conn, year):
            continue
        started = time.time()
        try:
            rounds, problems = read_year(client, year)
        except (FetchError, fs.Unreadable, ValueError, KeyError, OSError) as exc:
            gaps.append("{0}'s results unreadable: {1}; the rows stored stand".format(year, str(exc)[:200]))
            continue
        if problems:
            gaps.append("{0}: {1} problem(s) assembling the aggregated results, e.g. {2}".format(
                year, len(problems), "; ".join(problems[:3])))
        seats = {s["circ"] for ss in rounds.values() for s in ss}
        won = len(fs.elected(rounds))
        if len(seats) != fs.SEATS or won != fs.SEATS:
            gaps.append("{0}: {1} circonscriptions and {2} deputies elected in the files ({3} expected); stored, check "
                        "the Ministry's files".format(year, len(seats), won, fs.SEATS))
        fs.store(conn, year, rounds, stamp)
        conn.commit()
        log("fr-seat-results: {0}: {1} circonscriptions, {2} candidacies in round 1, {3} in round 2, {4} elected, "
            "{5:.0f} s".format(year, len(seats), sum(len(s["cands"]) for s in rounds.get(1, [])),
                               sum(len(s["cands"]) for s in rounds.get(2, [])), won, time.time() - started))
    if gaps:
        db.record_gaps(conn, fs.FEED, gaps, edition=today)
        for g in gaps:
            log("  [gap] {0}: {1}".format(fs.FEED, g))
    else:
        fs.checked(conn, stamp)
    conn.commit()
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--years", default=",".join(str(y) for y in fs.YEARS), help="comma-separated, e.g. 2024,2022")
    ap.add_argument("--force", action="store_true", help="re-read the years even when they have been read")
    ap.add_argument("--if-empty", action="store_true", help="do nothing when the store already has results")
    args = ap.parse_args(argv)
    conn = fr_store.ensure_schema(db.init_db(db.connect(args.db)))
    if args.if_empty and conn.execute("SELECT 1 FROM fr_seat_results LIMIT 1").fetchone():
        print("fr-seat-results: the store has results; nothing to do (--if-empty)")
        return 0
    stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    years = tuple(int(y) for y in args.years.split(",") if y.strip())
    gaps = run(conn, make_client(), stamp, years=years, force=args.force)
    n = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
    print("  store: {0} year(s) read, {1} candidate row(s), {2} seat-round row(s)".format(
        n("SELECT COUNT(*) FROM fr_seat_events WHERE read_at IS NOT NULL"), n("SELECT COUNT(*) FROM fr_seat_results"),
        n("SELECT COUNT(*) FROM fr_seat_totals")))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
