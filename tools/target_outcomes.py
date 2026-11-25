#!/usr/bin/env python3
"""Keep each live bill's target list weekly, and mark it against the next division (src/target_outcomes.py).

    python3 tools/target_outcomes.py --snapshot     # run_monday.py, after the board is current
    python3 tools/target_outcomes.py                # print the report

Chris, 22 November 2026 ("build 3"). The snapshot writes target_snapshots,
once a week per bill. The report and the learned weights are read wherever
the target lists are built (src/mp_brief.target_lists); the report is also in
the MCP (get_bill_targets with bill "outcomes"). No fetch, no AI call.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, mp_brief, politicians as pol, target_outcomes  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--snapshot", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--site", default=os.path.join(ROOT, "partner_site"))
    args = ap.parse_args(argv)
    conn = db.connect(args.db)
    if args.snapshot:
        today = datetime.date.today()
        chambers = [ch for ch in pol.gather(conn, today, args.site) if ch["slug"] in ("mps", "peers")]
        mp_brief.attach(conn, chambers)
        target_outcomes.snapshot(conn, chambers, today)
        return 0
    print(target_outcomes.report(conn))
    return 0


if __name__ == "__main__":
    sys.exit(main())
