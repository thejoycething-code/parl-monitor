#!/usr/bin/env python3
"""One-page briefings on an MP or peer, and live bills' target lists (src/mp_brief.py).

    python3 tools/mp_brief.py "Danny Kruger"          # every match's briefing
    python3 tools/mp_brief.py --bill 4157             # one live bill's target list
    python3 tools/mp_brief.py --bills                 # the live bills that get one
    python3 tools/mp_brief.py "Kruger" --out brief.md

The same pages the MCP serves (get_member_brief, get_bill_targets), built
from the local store: run `git pull` first for the latest. Read-only on the
store; no fetch, no AI call. Gathering every member's record takes a few
minutes on the full store.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, mp_brief, politicians as pol  # noqa: E402


def uk_chambers(conn, today, site):
    chambers = [ch for ch in pol.gather(conn, today, site) if ch["slug"] in ("mps", "peers")]
    mp_brief.attach(conn, chambers)
    return chambers


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("name", nargs="?", help="all or part of a member's name")
    ap.add_argument("--bill", type=int, help="a live board bill's id")
    ap.add_argument("--bills", action="store_true", help="list the live bills with a target list")
    ap.add_argument("--out", help="write here instead of printing")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--site", default=os.path.join(ROOT, "partner_site"))
    args = ap.parse_args(argv)
    if not (args.name or args.bill or args.bills):
        ap.error("give a name, --bill ID or --bills")
    conn = db.connect(args.db)
    today = datetime.date.today()
    if args.bills:
        for b in mp_brief.live_bills(conn):
            print("{0}  {1} ({2}, {3})".format(b["bill_id"], b["title"], b["house"], b["stage"]))
        return 0
    chambers = uk_chambers(conn, today, args.site)
    if args.bill:
        lists = mp_brief.target_lists(conn, chambers, today)
        if args.bill not in lists:
            print("bill {0} is not a live board bill with issues we score (--bills lists them)".format(args.bill))
            return 1
        text = lists[args.bill][1]
    else:
        want = args.name.lower()
        found = [(ch, p) for ch in chambers for p in ch["people"] if want in (p.get("name") or "").lower()]
        if not found:
            print("no MP or peer matches {0!r}".format(args.name))
            return 1
        text = "\n---\n\n".join(mp_brief.brief(p, ch, today) for ch, p in found[:5])
        if len(found) > 5:
            text += "\n{0} more match; give more of the name.\n".format(len(found) - 5)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
        print("written to {0}".format(args.out))
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
