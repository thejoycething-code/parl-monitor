#!/usr/bin/env python3
"""Backfill a country's records back to 2010, one period at a time, paced,
resumable, BY HAND on the Mac Mini (23 October 2026: Chris, "backfill
everyone back to 2010" ... "I mean votes and everything we record").

    python3 tools/history_backfill.py --country pl --kind votes --since 2010-01-01 --minutes 240
    python3 tools/history_backfill.py --country pl --kind votes --dry-run      # what it would run
    python3 tools/history_backfill.py --status                                 # every plan: left / done
    python3 tools/history_backfill.py --estimate                               # requests, runs, days
    python3 tools/history_backfill.py --inventory                              # what the store holds

On the Mini, through mini_run (jobs/history-backfill.sh: pulls the archive,
runs this, publishes the archive and the store):

    cd ~ && HB_COUNTRY=pl HB_KIND=votes JOB_TIMEOUT=15600 nohup \\
      ~/runner/parl-monitor/tools/mini_run.sh history-backfill \\
      >> ~/runner/logs/history-backfill.log 2>&1 &

Each plan (src/history_plans.py) runs a country's EXISTING collector with the
argument that selects a past period, newest first; a finished period is a
'done' row of history_backfill_progress and is skipped by every later run.
Pacing, blocked hosts, request caps and the breaker: src/history_backfill.py.
Exit 0 (periods may be left: the last line says which), 3 (a period ended
with gaps or a refusal; what was stored is kept), 1 (nothing could run).
"""

from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, history_backfill as hb, history_inventory, history_plans  # noqa: E402


def status_lines(conn, plans, since):
    rows = hb.progress(conn)
    out = ["| cc | kind | status | periods | done | left |", "|---|---|---|---|---|---|"]
    for (cc, kind), plan in sorted(plans.items()):
        if plan.status != "ready":
            out.append("| {0} | {1} | {2} | - | - | - |".format(cc, kind, plan.status))
            continue
        left = hb.due(plan, since, rows)
        out.append("| {0} | {1} | ready | {2} | {3} | {4} |".format(
            cc, kind, len(plan.periods), len(plan.periods) - len(left),
            ", ".join(p.label for p in left) or "none"))
    return out


def estimate_lines(plans, minutes):
    out = ["| cc | kind | status | source offers from | est. requests | s/request | hours | "
           "Mini runs ({0} min) | days (1 run a day) |".format(minutes),
           "|---|---|---|---|---|---|---|---|---|"]
    for (cc, kind), plan in sorted(plans.items()):
        if plan.status in ("with-votes",):
            continue
        reqs, hours, runs, days = hb.estimate(plan, minutes)
        out.append("| {0} | {1} | {2} | {3} | {4:,} | {5:.1f} | {6:.1f} | {7} | {8} |".format(
            cc, kind, plan.status, plan.history_from or "-", reqs, plan.interval(), hours,
            runs if plan.status == "ready" else "-", days if plan.status == "ready" else "-"))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--country", help="the edition's code (pl, uk, sp, ...)")
    ap.add_argument("--kind", choices=hb.KINDS)
    ap.add_argument("--since", default=hb.SINCE_DEFAULT)
    ap.add_argument("--minutes", type=float, default=hb.MINUTES_DEFAULT)
    ap.add_argument("--host-cap", type=int, default=hb.HOST_CAP_DEFAULT,
                    help="requests to one host in this run, at most")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--dry-run", action="store_true", help="print the periods it would run")
    ap.add_argument("--force-hours", action="store_true",
                    help="run a plan with quiet hours outside them")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--estimate", action="store_true")
    ap.add_argument("--inventory", action="store_true")
    args = ap.parse_args(argv)
    plans = history_plans.all_plans()

    if args.estimate:
        print("\n".join(estimate_lines(plans, int(args.minutes))))
        return 0
    if args.inventory or args.status:
        conn = db.connect(args.db)
        if args.inventory:
            print("\n".join(history_inventory.report(conn, plans)))
        else:
            hb.ensure_schema(conn)
            print("\n".join(status_lines(conn, plans, args.since)))
        conn.close()
        return 0
    if not args.country or not args.kind:
        ap.error("--country and --kind (or --status, --estimate, --inventory)")
    plan = plans.get((args.country, args.kind))
    if plan is None:
        print("no plan for {0} {1}; --estimate lists them".format(args.country, args.kind))
        return 1
    if plan.status == "with-votes":
        print("{0} members: the roster of each term comes with --kind votes".format(args.country))
        return 0
    conn = db.connect(args.db)
    hb.ensure_schema(conn)
    rc = hb.run(conn, plan, since=args.since, minutes=args.minutes, cap=args.host_cap,
                dry_run=args.dry_run,
                force_hours=args.force_hours or os.environ.get("HB_FORCE_HOURS") == "1")
    conn.close()
    return rc


if __name__ == "__main__":
    sys.exit(main())
