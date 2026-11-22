#!/usr/bin/env python3
"""Brazil's general elections (2018, 2022, 2026) -> br_elections,
br_election_totals, br_election_results (29 October 2026: the Brazil
Elections page, src/country_elections_page.py).

    python3 tools/pull_br_elections.py                     # the weekly step (jobs/br-weekly.sh)
    python3 tools/pull_br_elections.py --db PATH           # another store (default data/parl-monitor.db)
    python3 tools/pull_br_elections.py --years 2026        # these years only
    python3 tools/pull_br_elections.py --force             # read even a year already read

Three files a year from the TSE's CDN (cdn.tse.jus.br; robots.txt is a 404,
asked through src/robots_guard), through the project's HttpClient and
User-Agent, at least PACE_S seconds apart: consulta_cand (3-5 MB),
votacao_partido_munzona (23-28 MB) and detalhe_votacao_munzona (4 MB). The
455 MB votes-per-candidate file is not read here (the Constituencies page's
collector reads it). Nothing is archived in data/raw: the zips are large, the
URL is the provenance, and only aggregates are stored (src/br_elections.py).

A past year is read once; the current cycle every run until
config/br_elections.yaml's reread_until, then once more (src/br_elections.due).
The first run reads about 95 MB; a weekly run until January about 30 MB;
after that, nothing.

A REFUSAL IS A GAP, NEVER A WORKAROUND. A refused or unreadable file is one
[gap] line and a gaps row (feed br-elections); the year's stored rows stand.
dadosabertos.tse.jus.br (the CKAN portal that lists these files) is not
asked at run time; resultados.tse.jus.br (the live results site) was down on
29 October 2026 and is not used.

Exit 3 = stored what it could, with gaps (the house pattern); 0 = all read.
No AI, no paid API, nothing posted.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import br_elections as be, br_store, br_tse, db, robots_guard  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

PACE_S = 2.5                 # at least 2.5 seconds apart on the TSE's CDN
TIMEOUT_S = 600              # a 28 MB zip over a slow link


def make_client():
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    client.set_host_throttle(br_tse.HOST, PACE_S)
    return robots_guard.guard(client, be.FEED)


def read_year(client, year):
    """{kind: bytes} for the year's three files; raises FetchError."""
    out = {}
    for kind in be.FILES:
        out[kind] = client.get_bytes(br_tse.url(kind, year), be.FEED, "{0}-{1}".format(kind, year),
                                     timeout=TIMEOUT_S, archive=False)
    return out


def run(conn, client, stamp, config, years=None, force=False, budget_seconds=None, log=print):
    """Returns the gap details recorded (an empty list when all was read)."""
    today = datetime.date.fromisoformat(stamp[:10])
    start = time.monotonic()
    gaps = []
    for year in years or config.get("years") or (2026, 2022, 2018):
        year = int(year)
        if not force and not be.due(conn, year, config, today):
            log("br-elections: {0} already read ({1}); not due".format(
                year, "a past year" if year != int(config.get("current") or 0) else "after reread_until"))
            continue
        if budget_seconds is not None and time.monotonic() - start > budget_seconds:
            gaps.append("{0}: out of budget ({1} s); read next run".format(year, budget_seconds))
            continue
        t0 = time.monotonic()
        try:
            raw = read_year(client, year)
        except FetchError as exc:
            gaps.append("{0}: a TSE file could not be read: {1}; the year's rows stand".format(year, str(exc)[:200]))
            continue
        try:
            cands, seats, rounds, generated = be.candidacies(br_tse.rows(raw["consulta_cand"], "consulta_cand", year))
            votes = be.party_votes(br_tse.rows(raw["votacao_partido_munzona"], "votacao_partido_munzona", year))
            tots = be.totals(br_tse.rows(raw["detalhe_votacao_munzona"], "detalhe_votacao_munzona", year))
        except (br_tse.Unreadable, ValueError, KeyError) as exc:
            gaps.append("{0}: a TSE file was unreadable: {1}; the year's rows stand".format(year, str(exc)[:200]))
            continue
        deputies = sum(n for (rnd, off, _uf, _p), n in seats.items() if off == "federal_deputy")
        if deputies < be.MIN_DEPUTIES or not votes or not tots:
            gaps.append("{0}: the files name {1} federal deputies elected, {2} party vote rows and {3} totals; "
                        "a truncated read is not stored, the year's rows stand".format(year, deputies, len(votes), len(tots)))
            continue
        n, deputies = be.store_year(conn, year, cands, seats, rounds, generated, votes, tots, stamp)
        conn.commit()
        log("br-elections: {0}: {1} round(s), {2} result row(s), {3} federal deputies elected, files generated {4}, "
            "{5:.0f} MB in {6:.0f} s".format(year, len(rounds), n, deputies, generated or "?",
                                             sum(len(b) for b in raw.values()) / 1e6, time.monotonic() - t0))
        del raw
    be.touch(conn, stamp)
    if gaps:
        db.record_gaps(conn, be.FEED, gaps, edition=stamp[:10])
        for g in gaps:
            log("  [gap] {0}: {1}".format(be.FEED, g))
    conn.commit()
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--years", type=int, nargs="*", help="only these years (default: config/br_elections.yaml's)")
    ap.add_argument("--force", action="store_true", help="read a year even when it is not due")
    ap.add_argument("--budget-seconds", type=int, default=None, help="start no new year after this")
    args = ap.parse_args(argv)
    try:
        config = be.load_config()
    except (OSError, ValueError) as exc:
        print("br-elections: config/br_elections.yaml unreadable: {0}".format(exc))
        return 1
    conn = br_store.ensure_schema(db.init_db(db.connect(args.db)))
    stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    gaps = run(conn, make_client(), stamp, config, years=args.years, force=args.force,
               budget_seconds=args.budget_seconds)
    n = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
    print("  store: {0} election round(s), {1} result row(s), {2} total row(s)".format(
        n("SELECT COUNT(*) FROM br_elections"), n("SELECT COUNT(*) FROM br_election_results"),
        n("SELECT COUNT(*) FROM br_election_totals")))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
