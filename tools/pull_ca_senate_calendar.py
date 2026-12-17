#!/usr/bin/env python3
"""The Senate of Canada's sitting calendar for this year and next ->
ca_senate_calendar (17 December 2026; the Canada edition's Sitting calendar,
src/country_sittings_page.py). Parsing is src/ca_senate_calendar.py.

    python3 tools/pull_ca_senate_calendar.py               # the weekly step (jobs/ca-weekly.sh)
    python3 tools/pull_ca_senate_calendar.py --db PATH     # another store (default data/parl-monitor.db)

Up to three requests a run (sencanada.ca/en/calendar/ and the year PDFs it
links), with the project's User-Agent, at least PACE_S seconds apart, every
response archived. Next year's PDF appears once the Senate adopts it; until
then its absence is a log line, not a gap. An image-only PDF (2026's is a
scan) cannot be read: a [gap] for this year, a log line for next.

Exit 3 = stored what it could, with gaps; 0 = all read. No AI, nothing posted.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ca_senate_calendar as cal, ca_store, db  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

PACE_S = 2.0


def make_client():
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    client.set_host_throttle("sencanada.ca", PACE_S)
    return client


def run(conn, client, stamp, log=print):
    """Returns the gap details recorded (an empty list when all was read)."""
    this_year = int(stamp[:4])
    gaps = []
    try:
        links = cal.pdf_links(client.get_text(cal.LISTING, cal.FEED, "calendar-page"))
    except FetchError as exc:
        gaps.append("the calendar page ({0}) unreadable: {1}; stored days stand".format(cal.LISTING, str(exc)[:160]))
        links = {}
    for year in (this_year, this_year + 1):
        url = links.get(year)
        if not url:
            if year == this_year and not gaps:
                gaps.append("no {0} calendar PDF linked from {1}; its stored days stand".format(year, cal.LISTING))
            elif year != this_year:
                log("ca-senate-calendar: {0}: no PDF linked yet (not adopted)".format(year))
            continue
        try:
            body = client.get_bytes(url, cal.FEED, "calendar-{0}".format(year))
        except FetchError as exc:
            gaps.append("the {0} calendar ({1}) unreadable: {2}; its stored days stand".format(year, url, str(exc)[:160]))
            continue
        with tempfile.NamedTemporaryFile(suffix=".pdf") as fh:
            fh.write(body)
            fh.flush()
            try:
                days = cal.parse_pdf(fh.name, year)
            except (cal.Unreadable, OSError, ValueError) as exc:
                if year == this_year:
                    gaps.append("the {0} calendar ({1}): {2}; its stored days stand".format(year, url, exc))
                else:
                    log("ca-senate-calendar: {0}: {1}".format(year, exc))
                continue
        n = cal.store(conn, year, days, stamp)
        fixed = sorted(d for d, k in days.items() if k == "fixed")
        log("ca-senate-calendar: {0}: {1} shaded day(s), {2} fixed, {3} to {4}".format(
            year, n, len(fixed), fixed[0], fixed[-1]))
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
    fixed, possible, _read = cal.load(conn)
    print("  store: {0} fixed and {1} possible Senate sitting day(s){2}".format(
        len(fixed), len(possible), ", {0} to {1}".format(fixed[0], fixed[-1]) if fixed else ""))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
