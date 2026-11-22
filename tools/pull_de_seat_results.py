#!/usr/bin/env python3
"""Germany's results by Wahlkreis -> de_seat_areas, de_seat_results,
de_seat_list, de_seat_events (29 October 2026: the Germany Constituencies
page and its Wahlkreis pages, src/de_constituencies.py).

    python3 tools/pull_de_seat_results.py                  # the weekly step (jobs/de-weekly.sh)
    python3 tools/pull_de_seat_results.py --if-empty       # only when the store has none (jobs/deploy-tracker.sh)
    python3 tools/pull_de_seat_results.py --force --db PATH

Three files from www.bundeswahlleiterin.de (robots.txt is a 404, asked at
run time through src/robots_guard), through the project's HttpClient and
User-Agent, at least PACE_S seconds apart, not archived (the URL is the
provenance): btw_kerg.zip (2 MB, every election 1949-2021 by Wahlkreis),
the 2025 kerg2.csv (1.8 MB) and gewaehlte_02.xml (0.5 MB, the members
elected in 2025). All three are past elections' final results, so each
election is read ONCE: a weekly run that finds every year read asks nothing
and only re-stamps de_seat_events. Measured on the Mac Mini, 29 October
2026: three requests, under ten seconds with the pauses, a few MB of memory.

The next election (by 2029) comes in new files: add its year to
src/de_seat_results.ELECTIONS and its file to this step.

A REFUSAL IS A GAP, NEVER A WORKAROUND: a refused or unreadable file is a
[gap] line and a gaps row (feed de-seat-results); the stored rows stand and
it is asked again next run. Exit 3 = stored what it could, with gaps; 0 =
all read. No AI, no paid API, nothing posted. Datenlizenz Deutschland -
Namensnennung - 2.0, credited on the pages.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, de_seat_results as ds, robots_guard  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

PACE_S = 2.5
TIMEOUT_S = 180


def make_client():
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    client.set_host_throttle(ds.HOST, PACE_S)
    return robots_guard.guard(client, ds.FEED)


def _get(client, url, slug):
    return client.get_bytes(url, ds.FEED, slug, timeout=TIMEOUT_S, archive=False)


def run(conn, client, stamp, force=False, log=print):
    """Returns the gap details recorded (an empty list when all was read)."""
    gaps = []
    older = [y for y in ds.YEARS if y != ds.LATEST and (force or ds.due(conn, y))]
    if older:
        started = time.time()
        try:
            years = ds.read_zip(_get(client, ds.KERG_ZIP, "btw-kerg-zip"))
        except (FetchError, ds.Unreadable, ValueError, OSError) as exc:
            years = {}
            gaps.append("btw_kerg.zip unreadable: {0}; the rows stored stand".format(str(exc)[:200]))
        for year in older:
            if year not in years:
                continue
            a, r, l = ds.rows_for(year, years[year])
            if len(a) < 240:
                gaps.append("{0}: only {1} Wahlkreise in the file; stored, check the Bundeswahlleiterin's file".format(year, len(a)))
            ds.store(conn, year, a, r, l, ds.ZIP_FILE[year], stamp)
        conn.commit()
        if years:
            log("de-seat-results: {0} election(s) from btw_kerg.zip, {1:.0f} s".format(len([y for y in older if y in years]),
                                                                                   time.time() - started))
    if force or ds.due(conn, ds.LATEST):
        try:
            areas = ds.long(ds.decode(_get(client, ds.KERG2_2025, "btw25-kerg2")))
            members = ds.elected(_get(client, ds.ELECTED_2025, "btw25-gewaehlte"))
        except (FetchError, ds.Unreadable, ValueError, OSError) as exc:
            areas = None
            gaps.append("2025's results unreadable: {0}; the rows stored stand".format(str(exc)[:200]))
        if areas is not None:
            a, r, l = ds.rows_for(ds.LATEST, areas, members)
            seated = sum(1 for x in a if x["covered"] == 1)
            named = sum(1 for x in a if x["elected"])
            if len(a) != 299 or named != seated:
                gaps.append("2025: {0} Wahlkreise, {1} seated, {2} named in the members file (299, 276, 276 expected); "
                            "stored, check the files".format(len(a), seated, named))
            ds.store(conn, ds.LATEST, a, r, l, "btw25/csv/kerg2.csv + daten/gewaehlte_02.xml", stamp)
            conn.commit()
            log("de-seat-results: 2025: {0} Wahlkreise, {1} seated, {2} without Zweitstimmendeckung, {3} list members "
                "linked to a Wahlkreis".format(len(a), seated, len(a) - seated, len(l)))
    if gaps:
        db.record_gaps(conn, ds.FEED, gaps, edition=stamp[:10])
        for g in gaps:
            log("  [gap] {0}: {1}".format(ds.FEED, g))
    else:
        ds.checked(conn, stamp)
    conn.commit()
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--force", action="store_true", help="re-read every election even when read before")
    ap.add_argument("--if-empty", action="store_true", help="do nothing when the store already has results")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    if args.if_empty and conn.execute("SELECT 1 FROM de_seat_areas LIMIT 1").fetchone():
        print("de-seat-results: the store has results; nothing to do (--if-empty)")
        return 0
    stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    gaps = run(conn, make_client(), stamp, force=args.force)
    n = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
    print("  store: {0} election(s) read, {1} Wahlkreis row(s), {2} party row(s)".format(
        n("SELECT COUNT(*) FROM de_seat_events WHERE read_at IS NOT NULL"), n("SELECT COUNT(*) FROM de_seat_areas"),
        n("SELECT COUNT(*) FROM de_seat_results")))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
