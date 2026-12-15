#!/usr/bin/env python3
"""Move duplicate vote rows to their side tables, or put them back
(src/votes_set_aside.py: what counts as a duplicate, and what Chris approved).

    python3 tools/votes_set_aside.py --cc be,pe --dry-run
    python3 tools/votes_set_aside.py --cc be,pe
    python3 tools/votes_set_aside.py --cc be --restore

Exit 4: a country had more rows than approved, and none of its rows moved.
"""

import argparse
import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ch_store, cl_store, co_store, db, pe_store, prov_store, votes_set_aside  # noqa: E402

STORES = {"be": ch_store, "pe": pe_store, "perow": pe_store, "pediv": pe_store, "cl": cl_store, "ca": prov_store,
          "co": co_store}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--cc", required=True, help="be, pe, perow, pediv, cl, ca, co, comma-separated")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--restore", action="store_true")
    args = ap.parse_args(argv)
    ccs = args.cc.split(",")
    for cc in ccs:
        if cc not in votes_set_aside.SPEC:
            ap.error("no duplicates known for {0!r}".format(cc))
    if not os.path.exists(args.db):
        print("no store at {0}".format(args.db))
        return 1
    conn = db.init_db(db.connect(args.db))
    rc = 0
    for cc in ccs:
        STORES[cc].ensure_schema(conn)
        if args.restore:
            print("votes set aside {0}: {1} row(s) put back, {2} left (their key is taken)".format(
                cc, *votes_set_aside.restore(conn, cc)))
            continue
        st = votes_set_aside.move(conn, cc, datetime.date.today().isoformat(), dry_run=args.dry_run)
        print("votes set aside {0}: {table} {before} row(s) before, {after} after; {found} duplicate(s) "
              "found, {moved} moved; {aside} in {table}_set_aside (approved: {cap})".format(cc, **st))
        if st["over"]:
            print("  more than approved: none of these moved")
            rc = 4
    conn.close()
    return rc


if __name__ == "__main__":
    sys.exit(main())
