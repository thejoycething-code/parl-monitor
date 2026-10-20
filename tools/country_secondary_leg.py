#!/usr/bin/env python3
"""Secondary legislation for the country editions: one country's instruments
on our ground and their stages into sec_leg / sec_leg_steps
(src/secondary_leg.py; one adapter per country in src/secondary_leg_sources/).

    python3 tools/country_secondary_leg.py au
    python3 tools/country_secondary_leg.py ca us --db /tmp/scratch.db
    python3 tools/country_secondary_leg.py au --deadlines     # deadlines ahead, offline
    python3 tools/country_secondary_leg.py --gaps             # countries with no adapter, and why

Run as a step of the country's weekly job (tools/secondary_leg_step.sh), AFTER
the collectors it mirrors (the Gazette, the Federal Register, the Register's
disallowance list) and the gov docs step, BEFORE the edition, so the
countdown's deadline rows are this week's. Exit 0 when every source was read,
3 when something was stored with gaps (gaps rows under '<cc>-secleg-<source>'
and [gap] lines), 1 when a country failed outright.

--budget-seconds caps the sources that fetch (Australia's scrutiny reads;
since 20 October 2026 Italy's atti del Governo, Argentina's Bicameral
dictámenes and Uruguay's IMPO decree walk); the mirrors are offline and take
seconds.

ONE WRITER AT A TIME on data/parl-monitor.db.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, secondary_leg as SL  # noqa: E402
from src.http import HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cc", nargs="*", help="country codes: " + " ".join(SL.countries()))
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--date", help="read as if on this ISO date")
    ap.add_argument("--window-days", type=int, default=SL.WINDOW_DAYS)
    ap.add_argument("--budget-seconds", type=int, default=SL.SOURCE_SECONDS)
    ap.add_argument("--deadlines", action="store_true", help="print the deadlines ahead, offline")
    ap.add_argument("--gaps", action="store_true", help="print the countries with no adapter")
    args = ap.parse_args(argv)
    today = args.date or datetime.date.today().isoformat()

    if args.gaps:
        for cc, why in sorted(SL.GAPS.items()):
            print("{0}: {1}".format(cc, why))
        return 0
    if not args.cc:
        ap.error("name at least one country")
    bad = [cc for cc in args.cc if cc not in SL.countries()]
    if bad:
        ap.error("no adapter for {0} (see --gaps)".format(", ".join(bad)))
    SL.SOURCE_SECONDS = args.budget_seconds
    conn = db.init_db(db.connect(args.db))
    if args.deadlines:
        far = (datetime.date.fromisoformat(today) + datetime.timedelta(days=366)).isoformat()
        for cc in args.cc:
            for r in SL.deadline_rows(conn, cc, today, far):
                print("{0} {1} {2} {3} {4} ({5}) {6}".format(
                    cc, r["deadline_date"], r["what"], r["areas"], r["title"][:90], r["body"] or "",
                    r["url"] or ""))
        conn.close()
        return 0
    client = guard(HttpClient(raw_dir=args.raw_dir, throttle=1.0), "country-secondary-leg")
    rc = 0
    for cc in args.cc:
        try:
            listed, kept, gaps = SL.collect(conn, cc, client, today, window_days=args.window_days)
        except Exception as exc:                            # noqa: BLE001
            print("  [gap] {0}-secleg failed: {1}".format(cc, str(exc)[:200]))
            db.record_gap(conn, "{0}-secleg".format(cc), "failed: {0}".format(str(exc)[:200]), today)
            rc = 1
            continue
        print("{0}-secleg: {1} in the window, {2} on our ground, {3} gap(s)".format(cc, listed, kept, gaps))
        if gaps and rc == 0:
            rc = 3
    conn.close()
    return rc


if __name__ == "__main__":
    sys.exit(main())
