#!/usr/bin/env python3
"""The House of Commons' sitting calendar for this year and next ->
ca_house_calendar (29 October 2026; the Canada edition's Sitting calendar,
src/country_sittings_page.py). Parsing and the recess rule are
src/ca_calendar.py.

    python3 tools/pull_ca_house_calendar.py               # the weekly step (jobs/ca-weekly.sh)
    python3 tools/pull_ca_house_calendar.py --db PATH     # another store (default data/parl-monitor.db)

Two requests a run (www.ourcommons.ca/en/sitting-calendar/<year>), through
src/robots_guard (robots.txt read at run time; /en/sitting-calendar is not
disallowed) with the project's User-Agent, at least PACE_S seconds apart.
Next year's calendar is usually adopted in the autumn; until it is, its page
marks no day, which is a log line, not a gap.

A REFUSAL IS A GAP, NEVER A WORKAROUND. The House's hosts have answered 403
to the Mac Mini on and off since 21 October 2026. A refused or unreadable
year is one [gap] line and a gaps row (feed ca-house-calendar); that year's
stored days stand.

Exit 3 = stored what it could, with gaps; 0 = all read. No AI, nothing posted.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ca_calendar as cal, ca_store, db, robots_guard  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

PACE_S = 2.0


def make_client():
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    client.set_host_throttle("www.ourcommons.ca", PACE_S)
    return robots_guard.guard(client, cal.FEED)


def run(conn, client, stamp, log=print):
    """Returns the gap details recorded (an empty list when all was read)."""
    this_year = int(stamp[:4])
    gaps = []
    for year in (this_year, this_year + 1):
        url = cal.URL.format(year)
        try:
            text = client.get_text(url, cal.FEED, "calendar-{0}".format(year))
        except FetchError as exc:
            gaps.append("the {0} calendar ({1}) unreadable: {2}; its stored days stand".format(year, url, str(exc)[:160]))
            continue
        try:
            days = cal.parse(text, year)
        except cal.Unreadable as exc:
            if year == this_year:
                gaps.append("the {0} calendar ({1}): {2}; its stored days stand".format(year, url, exc))
            else:
                log("ca-house-calendar: {0}: {1} (not adopted yet)".format(year, exc))
            continue
        n = cal.store(conn, year, days, stamp)
        log("ca-house-calendar: {0}: {1} sitting days, {2} to {3}".format(year, n, days[0], days[-1]))
    if gaps:
        db.record_gaps(conn, cal.FEED, gaps, edition=stamp[:10])
        for g in gaps:
            log("  [gap] {0}: {1}".format(cal.FEED, g))
    conn.commit()
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = ca_store.ensure_schema(db.init_db(db.connect(args.db)))
    stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    gaps = run(conn, make_client(), stamp)
    days, _read = cal.load(conn)
    print("  store: {0} House calendar day(s){1}".format(len(days), ", {0} to {1}".format(days[0], days[-1]) if days else ""))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
