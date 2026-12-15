#!/usr/bin/env python3
"""Put Peru's listed vote positions right from the sheet, or back as they were
(src/pe_votes_corrections.py).

    python3 tools/pe_votes_correct.py --dry-run
    python3 tools/pe_votes_correct.py
    python3 tools/pe_votes_correct.py --restore
"""

import argparse
import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, pe_store, pe_votes_corrections as fixes  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--restore", action="store_true")
    args = ap.parse_args(argv)
    if not os.path.exists(args.db):
        print("no store at {0}".format(args.db))
        return 1
    conn = db.init_db(db.connect(args.db))
    pe_store.ensure_schema(conn)
    if args.restore:
        print("Peru vote corrections: {0} put back, and {1} sheet(s)".format(fixes.restore(conn), fixes.restore_sheets(conn)))
    else:
        made, votes, left = fixes.apply(conn, datetime.date.today().isoformat(), dry_run=args.dry_run)
        print("Peru vote corrections: {0} change(s) in {1} vote(s){2}".format(
            made, votes, " (dry run)" if args.dry_run else ""))
        stored, more = fixes.store_sheets(conn, datetime.date.today().isoformat(), dry_run=args.dry_run)
        print("Peru vote sheets read by eye: {0} stored whole".format(stored))
        for key, why in left + more:
            print("  left {0}: {1}".format(key, why))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
