#!/usr/bin/env python3
"""New South Wales divisions and bills for past Hansard years, for the history
backfill (src/history_plans.py, the au votes plan's nsw-<year> periods).

    python3 tools/au_nsw_history.py --year 2019 --budget-seconds 1200

The weekly (tools/au_states.py) reads this year and last; the 13 November
2026 audit found the states held nothing before 2025, so the 2019 abortion
vote was missing. This runs the weekly's own NSW reader (au_states.pull_nsw:
the Hansard API's year listing, each sitting day's table of contents, then
the question and result of the divisions on our ground) for one earlier
year, and nothing else of the states job, so the backfill's single-writer
guard (tests/test_sqlite_lock.py) only has to vouch for that reader.

--reread-before DATE reads again the year's sitting days last read before
DATE: the r2 periods re-read 2010-2015, which the first pass read under a
parser that missed every division of the older table of contents (13
November 2026). Days read on or after DATE are kept, so a budget cut resumes.

Exit 3 when the year was stored with gaps (a budget cut included: the next
run reads only the days not yet stored), as the other collectors.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import au_states as aus  # noqa: E402
from src import db, drain  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--year", type=int, required=True, help="the NSW Hansard year to read")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", help="raw archive directory (default data/raw)")
    ap.add_argument("--budget-seconds", type=float, default=aus.BUDGET_S)
    ap.add_argument("--date", help="ISO date to stamp the run with (tests)")
    ap.add_argument("--reread-before", metavar="DATE",
                    help="read again the days of the year last read before DATE")
    args = ap.parse_args(argv)
    today = args.date or datetime.date.today().isoformat()
    tax = aus.load_taxonomy(None)
    conn = db.init_db(db.connect(args.db))
    if args.reread_before:
        n = conn.execute("DELETE FROM aus_hansard_days WHERE state='nsw' AND date BETWEEN ? AND ? "
                         "AND read_on < ?", ("{0}-01-01".format(args.year),
                                             "{0}-12-31".format(args.year),
                                             args.reread_before)).rowcount
        conn.commit()
        print("au-nsw-history {0}: {1} sitting day(s) to read again".format(args.year, n))
    try:
        r, t, d, o, g = aus.pull_nsw(conn, aus.make_client(args.raw_dir), today, tax,
                                     drain.Budget(args.budget_seconds), [args.year])
    finally:
        conn.commit()
    print("au-nsw-history {0}: {1} sitting day(s) read, {2} bill(s) touched, {3} division(s), "
          "{4} on our ground, {5} gap(s)".format(args.year, r, t, d, o, g))
    conn.close()
    return 3 if g else 0


if __name__ == "__main__":
    sys.exit(main())
