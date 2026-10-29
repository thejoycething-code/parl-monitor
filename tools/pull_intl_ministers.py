#!/usr/bin/env python3
"""Who holds each government post in a European edition -> gov_posts_intl
(29 October 2026: the Ministers pages of the EU and the European country
editions, src/intl_ministers_page.py).

    python3 tools/pull_intl_ministers.py it                 # one edition (its weekly's step)
    python3 tools/pull_intl_ministers.py eu it es           # several
    python3 tools/pull_intl_ministers.py es --boe-days 40   # fewer BOE issues this run (default 120)
    python3 tools/pull_intl_ministers.py it --db PATH       # another store (default data/parl-monitor.db)
    python3 tools/pull_intl_ministers.py pt --budget-seconds 300

Every request goes through the project's HttpClient and src/robots_guard
(robots.txt asked first, its Crawl-delay honoured), at least PACE_S seconds
apart on each host. The sources, and why each, are in src/intl_ministers.py.

A REFUSAL IS A GAP, NEVER A WORKAROUND. A refused or unreadable list is one
[gap] line and a gaps row (feed <cc>-ministers); the stored rows stand and
nobody is marked gone. A refused detail page (a profile, a BOE issue) leaves
that row's date as last stored; the next run asks again.

Exit 3 = stored what it could, with gaps (the house pattern); 0 = all read.
No AI, no paid API, nothing posted.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, intl_ministers as im, robots_guard  # noqa: E402
from src.http import HttpClient  # noqa: E402

PACE_S = 2.5


def make_client(cc):
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    for host in im.HOSTS:
        client.set_host_throttle(host, PACE_S)
    return robots_guard.guard(client, im.feed(cc))


def run(conn, cc, client, today, stamp, budget=None, boe_limit=120, log=print):
    """Returns the gap details recorded (an empty list when all was read)."""
    rows, complete, gaps, source = im.read(cc, client, conn, today, budget=budget, boe_limit=boe_limit, log=log)
    f = im.feed(cc)
    if rows is not None:
        n, gone = im.store(conn, cc, rows, stamp, source, complete=complete)
        dated = conn.execute("SELECT COUNT(*) FROM gov_posts_intl WHERE cc = ? AND last_seen = ? AND started IS NOT NULL",
                             (cc, stamp)).fetchone()[0]
        log("{0}: {1} post(s) from {2}, {3} dated by the source, {4}".format(
            f, n, source, dated, "{0} no longer listed".format(gone) if gone is not None else
            "nobody marked gone (an incomplete or short read)"))
        if gone is None and complete:
            gaps.append("the read listed {0} post(s), under half those last listed; nobody marked gone".format(n))
    if gaps:
        db.record_gaps(conn, f, gaps, edition=today.isoformat())
        for g in gaps:
            log("  [gap] {0}: {1}".format(f, g))
    conn.commit()
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cc", nargs="+", choices=im.EDITIONS)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--boe-days", type=int, default=120, help="BOE issues to read at most this run (Spain)")
    ap.add_argument("--budget-seconds", type=int, default=0, help="stop asking for detail pages after this long")
    args = ap.parse_args(argv)
    conn = im.ensure_schema(db.init_db(db.connect(args.db)))
    start = time.monotonic()
    budget = (lambda: time.monotonic() - start > args.budget_seconds) if args.budget_seconds else None
    today = datetime.date.today()
    stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    any_gap = False
    for cc in args.cc:
        any_gap |= bool(run(conn, cc, make_client(cc), today, stamp, budget=budget, boe_limit=args.boe_days))
        n = conn.execute("SELECT COUNT(*) FROM gov_posts_intl WHERE cc = ? AND gone_seen IS NULL AND (ended IS NULL "
                         "OR ended > ?)", (cc, today.isoformat())).fetchone()[0]
        print("  store: {0} open post(s) for {1}".format(n, cc))
    conn.close()
    return 3 if any_gap else 0


if __name__ == "__main__":
    sys.exit(main())
