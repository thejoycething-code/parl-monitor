#!/usr/bin/env python3
"""Brazil's results by state -> br_seat_results, br_seat_parties,
br_seat_events (29 October 2026: the Brazil Constituencies page and its state
pages, src/br_constituencies.py).

    python3 tools/pull_br_seat_results.py                  # the weekly step (jobs/br-weekly.sh)
    python3 tools/pull_br_seat_results.py --if-empty       # only when the store has none (jobs/deploy-tracker.sh)
    python3 tools/pull_br_seat_results.py --years 2026 --db PATH

Three zips a year from the TSE's CDN (cdn.tse.jus.br; robots.txt is a 404,
asked at run time through src/robots_guard), through the project's
HttpClient and User-Agent, at least PACE_S seconds apart, not archived (the
URL is the provenance; data/raw would grow by half a gigabyte a read):
consulta_cand (3-5 MB), votacao_partido_munzona (23-28 MB) and
votacao_candidato_munzona (395-582 MB). Each is read into memory and its
all-states CSV streamed (src/br_tse.rows); only the per-state sums are
stored (src/br_seat_results.py).

WHEN. 2022 and 2018 are read once. 2026 is read EVERY RUN until
br_seat_results.SETTLE (5 January 2027), because the TSE rewrites its files
as candidacies are judged up to the diplomas: about 480 MB downloaded and
half a minute of reading a run until then (measured on the Mac Mini, 29
October 2026: the 455 MB candidate zip in 62 s, summed in 26 s, 460 MB of
memory at most), then nothing but the stamp.

A REFUSAL IS A GAP, NEVER A WORKAROUND: a refused or unreadable file is a
[gap] line and a gaps row (feed br-seat-results); the year's stored rows
stand and it is asked again next run. resultados.tse.jus.br (down since the
24-25 October outage) is not used. Exit 3 = stored what it could, with gaps;
0 = all read. No AI, no paid API, nothing posted. TSE open data, credited on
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

from src import br_seat_results as bs, br_store, br_tse, db, robots_guard  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

PACE_S = 2.5
TIMEOUT_S = 900          # the 2022 candidate zip is 582 MB


def make_client():
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    client.set_host_throttle(br_tse.HOST, PACE_S)
    return robots_guard.guard(client, bs.FEED)


def read_year(client, year):
    """(result rows, party rows, generated) for one year, or raises."""
    get = lambda kind: client.get_bytes(br_tse.url(kind, year), bs.FEED, "{0}-{1}".format(kind, year),  # noqa: E731
                                        timeout=TIMEOUT_S, archive=False)
    outcome = bs.outcomes(br_tse.rows(get("consulta_cand"), "consulta_cand", year))
    if not outcome:
        raise br_tse.Unreadable("consulta_cand_{0}: no candidacy for our offices".format(year))
    generated = max((c["generated"] for c in outcome.values()), default="")
    pvotes = bs.party_votes(br_tse.rows(get("votacao_partido_munzona"), "votacao_partido_munzona", year))
    raw = get("votacao_candidato_munzona")
    votes = bs.candidate_votes(br_tse.rows(raw, "votacao_candidato_munzona", year))
    del raw
    res = bs.results(year, outcome, votes)
    return res, bs.parties(year, pvotes, res), generated


def run(conn, client, stamp, years=bs.YEARS, force=False, log=print):
    """Returns the gap details recorded (an empty list when all was read)."""
    today = stamp[:10]
    gaps = []
    for year in years:
        if not force and not bs.due(conn, year, today):
            continue
        started = time.time()
        try:
            res, par, generated = read_year(client, year)
        except (FetchError, br_tse.Unreadable, ValueError, OSError) as exc:
            gaps.append("{0}'s results unreadable: {1}; the rows stored stand".format(year, str(exc)[:200]))
            continue
        deputies = sum(1 for r in res if r["office"] == "federal_deputy")
        if deputies < 500:
            gaps.append("{0}: only {1} federal deputies elected in the files (513 expected); stored, check the TSE's "
                        "files".format(year, deputies))
        bs.store(conn, year, res, par, generated, stamp)
        conn.commit()
        log("br-seat-results: {0} (files of {1}): {2} result row(s), {3} federal deputies elected, {4} party row(s), "
            "{5:.0f} s".format(year, generated or "?", len(res), deputies, len(par), time.time() - started))
    if gaps:
        db.record_gaps(conn, bs.FEED, gaps, edition=today)
        for g in gaps:
            log("  [gap] {0}: {1}".format(bs.FEED, g))
    else:
        bs.checked(conn, stamp)
    conn.commit()
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--years", default=",".join(str(y) for y in bs.YEARS), help="comma-separated, e.g. 2026,2022")
    ap.add_argument("--force", action="store_true", help="re-read the years even when they are not due")
    ap.add_argument("--if-empty", action="store_true", help="do nothing when the store already has results")
    args = ap.parse_args(argv)
    conn = br_store.ensure_schema(db.init_db(db.connect(args.db)))
    if args.if_empty and conn.execute("SELECT 1 FROM br_seat_results LIMIT 1").fetchone():
        print("br-seat-results: the store has results; nothing to do (--if-empty)")
        return 0
    stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    years = tuple(int(y) for y in args.years.split(",") if y.strip())
    gaps = run(conn, make_client(), stamp, years=years, force=args.force)
    n = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
    print("  store: {0} year(s) read, {1} result row(s), {2} party row(s)".format(
        n("SELECT COUNT(*) FROM br_seat_events WHERE read_at IS NOT NULL"), n("SELECT COUNT(*) FROM br_seat_results"),
        n("SELECT COUNT(*) FROM br_seat_parties")))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
