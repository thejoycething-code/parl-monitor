#!/usr/bin/env python3
"""Target lists for live bills outside Westminster (src/bill_targets.py): the US Congress.

    python3 tools/bill_targets.py us --bills             # the bills that get a list
    python3 tools/bill_targets.py us --bill 119/hr/21    # one bill's list
    python3 tools/bill_targets.py us --bill 119/hr/21 --out targets.md

The same pages the MCP serves (get_bill_targets with country "us"), built from
the local store: run `git pull` first for the latest. Read-only on the store;
no fetch, no AI call. Gathering the US members' records takes a minute or two.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import bill_targets as bt, db  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("country", choices=("us",))
    ap.add_argument("--bill", help="a bill key, e.g. 119/hr/21")
    ap.add_argument("--bills", action="store_true", help="list the bills that get a list")
    ap.add_argument("--out", help="write here instead of printing")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--site", default=os.path.join(ROOT, "partner_site"))
    args = ap.parse_args(argv)
    if not (args.bill or args.bills):
        ap.error("give --bill KEY or --bills")
    conn = db.connect(args.db)
    today = datetime.date.today()
    if args.bills:
        for b in bt.us_bills(conn, today):
            print("{0}  {1} ({2}; {3}; {4})".format(b["bill_id"], b["title"][:90], " and ".join(b["houses"]),
                                                    b["why"], b["next"] or b["at"]))
        return 0
    from src import country_politicians as cp
    lists = bt.us_lists(conn, cp.gather(conn, "us", today, args.site), today)
    text = lists.get(bt.file_name(args.bill))
    if text is None:
        print("bill {0} gets no list (--bills lists them)".format(args.bill))
        return 1
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
        print("written to {0}".format(args.out))
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
