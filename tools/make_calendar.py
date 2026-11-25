#!/usr/bin/env python3
"""The campaigns calendar page and feed (src/moments.py): partner_site/calendar.html and calendar.ics.

    python3 tools/make_calendar.py partner_site

Run by jobs/deploy-tracker.sh after the bills pages. Read-only on the store.
"""

from __future__ import annotations

import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, moments  # noqa: E402


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    site = argv[0] if argv else os.path.join(ROOT, "partner_site")
    conn = db.connect(os.path.join(ROOT, "data", "parl-monitor.db"))
    n = moments.write(site, conn, datetime.date.today())
    print("calendar: {0} moment(s) in the next {1} days".format(n, moments.HORIZON_DAYS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
