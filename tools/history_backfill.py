#!/usr/bin/env python3
"""Backfill a country's records back to 2010, one period at a time, paced,
resumable, BY HAND on the Mac Mini (23 October 2026: Chris, "backfill
everyone back to 2010" ... "I mean votes and everything we record").

    python3 tools/history_backfill.py --country pl --kind votes --since 2010-01-01 --minutes 240
    python3 tools/history_backfill.py --country pl --kind votes --dry-run      # what it would run
    python3 tools/history_backfill.py --status                                 # every plan: left / done
    python3 tools/history_backfill.py --estimate                               # requests, runs, days
    python3 tools/history_backfill.py --inventory                              # what the store holds
    python3 tools/history_backfill.py --country be --kind votes --left         # exit 0 if periods are left, 4 if none
    python3 tools/history_backfill.py --plans "nl:votes pl:votes" --workers 4  # side by side
    python3 tools/history_backfill.py --plans "..." --dry-run                  # the waves it would run
    python3 tools/history_backfill.py --plans auto --left                      # what the nightly drain would pick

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
import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import backfill_pool, db, history_backfill as hb, history_inventory, history_plans  # noqa: E402

NOTHING_LEFT = 4         # --left: every period of the plan is done

# THE NIGHTLY DRAIN (13 November 2026: Chris, "close gaps in all countries
# where they remain"). The backfill was started by hand from 23 to 27
# October, then nobody did: on 13 November the votes of 2010 onward were
# still owed in 16 parliaments (es fr it pl pt nl ie us eu hr ch gt sv ec do
# hu), periods 'pending', never asked. HB_PLANS=auto lets a launchd slot
# pick them itself: READY plans with periods left, votes first, then
# speeches, questions and the rest; a plan whose every owed period has
# already run AUTO_MAX_RUNS times without finishing is left out (a host that
# refuses us, a reader that needs a fix) and listed, so the drain never
# loops on it. Runs that yielded the lock are not counted (src/history_backfill
# .record), and a plan whose last run of some owed period merely ran out of
# time or yielded is never left out.
KIND_ORDER = ("votes", "speeches", "questions", "members", "bills", "committees",
              "secondary", "petitions", "registers", "states")
AUTO_LIMIT = 12
AUTO_MAX_RUNS = 3
STARVED_HOURS = 48


def _refused(row):
    """True when a period's last run failed, or its last line says a host
    refused it (the breaker or a closed host)."""
    if row.get("status") == "failed":
        return True
    return bool(hb.REFUSED.search(row.get("note") or ""))


CHALLENGE_DAYS = 3
CHALLENGE_WORDS = ("captcha", "bot-management")


def challenged(conn, today=None, days=CHALLENGE_DAYS):
    """Countries whose site answered a CAPTCHA in the gaps of the last `days`
    days (13 December 2026: parlament.hu showed one to the Hungarian history
    runs and then to the daily reads too). The nightly drain leaves them out,
    so history does not keep asking a site that is challenging us; once their
    own daily reads come through clean for `days` days, they are drained again.
    We never try to get past a challenge."""
    import datetime
    day = datetime.date.fromisoformat(today) if today else datetime.date.today()
    since = (day - datetime.timedelta(days=days)).isoformat()
    try:
        rows = conn.execute("SELECT feed, detail FROM gaps WHERE edition >= ?", (since,)).fetchall()
    except Exception:  # noqa: BLE001 - no gaps table yet: nothing challenged
        return set()
    out = set()
    for feed, detail in rows:
        text = (detail or "").lower()
        if feed and any(w in text for w in CHALLENGE_WORDS):
            out.add(str(feed).split("-", 1)[0])
    return out


def auto_keys(conn, plans, since, limit=AUTO_LIMIT, max_runs=AUTO_MAX_RUNS, now=None,
              skip=(), log=None, today=None):
    """[(cc, kind)] for HB_PLANS=auto, in priority order, at most `limit`."""
    rows = hb.progress(conn)
    held = challenged(conn, today)
    if held and log:
        log("auto: left out, the site answered a CAPTCHA in the last {0} days: {1}".format(
            CHALLENGE_DAYS, " ".join(sorted(held))))
    skip = tuple(skip) + tuple(held)
    order = {k: i for i, k in enumerate(KIND_ORDER)}
    out, stuck = [], []
    for (cc, kind), plan in sorted(plans.items(),
                                   key=lambda kv: (order.get(kv[0][1], len(order)), kv[0])):
        if plan.status != "ready" or cc in skip or not plan.auto:
            continue
        if plan.quiet_hours and not hb.in_quiet_hours(plan, now):
            continue
        left = hb.due(plan, since, rows)
        if not left:
            continue
        owed = [rows.get((cc, kind, p.label)) or {} for p in left]
        # Left out only on evidence: a period whose last run FAILED or was
        # refused. One that ran out of time, yielded the lock, or stopped
        # partial for any other reason is not a refusal or a broken reader
        # (15 November 2026: the first nights' runs yielded at once, again and
        # again, with last lines no pattern names, and br cl do ec it votes
        # were still left out after #680).
        # A plan is left out only when EVERY owed period is stuck (refused
        # max_runs times); otherwise it runs, and HB_SKIP_STUCK leaves its
        # stuck periods out (11 December 2026).
        if all(hb.stuck(r, max_runs) for r in owed):
            stuck.append("{0}:{1}".format(cc, kind))
            continue
        # The plan's latest run of any period: a plan that ran last night is
        # not starved, however many periods it still owes.
        last = max([(r.get("last_run") or "") for (c, k, _p), r in rows.items()
                    if c == cc and k == kind] or [""])
        out.append(((cc, kind), last))
    # A plan that has not run for STARVED_HOURS goes first, longest waiting first
    # (15 December 2026): with votes first and then the alphabet, twelve
    # plans a night left later ones (pe, pl, uy speeches; every questions
    # plan) waiting for days whenever twelve earlier ones owed anything.
    stamp = (now or datetime.datetime.now(datetime.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    cut = (datetime.datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ")
           - datetime.timedelta(hours=STARVED_HOURS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    starved = [(k, last) for k, last in out if last < cut]
    starved.sort(key=lambda kl: kl[1])
    rest = [k for k, last in out if last >= cut]
    if stuck and log:
        log("auto: left out, every owed period already ran {0} times without finishing "
            "(a refusal or a reader to fix): {1}".format(max_runs, " ".join(stuck)))
    if starved and log:
        log("auto: first, owing and not run for {0} hours: {1}".format(
            STARVED_HOURS, " ".join("{0}:{1}".format(*k) for k, _l in starved)))
    ordered = [k for k, _l in starved] + rest
    first = [k for k in ordered if plans[k].auto_first]
    if first and log:
        log("auto: first of all, a plan that reads on night after night: {0}".format(
            " ".join("{0}:{1}".format(*k) for k in first)))
    return (first + [k for k in ordered if k not in first])[:limit]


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
    ap.add_argument("--periods", help="only these periods, comma-separated (HB_PERIODS): "
                    "'2024,2023'; the rest are left to another run")
    ap.add_argument("--dry-run", action="store_true", help="print the periods it would run")
    ap.add_argument("--force-hours", action="store_true",
                    help="run a plan with quiet hours outside them")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--estimate", action="store_true")
    ap.add_argument("--inventory", action="store_true")
    # A scheduled drain (30 October 2026, ops/launchd/...be-history-drain.plist)
    # asks first, so a finished plan costs no pull and no publish.
    ap.add_argument("--left", action="store_true",
                    help="with --country/--kind: print what is left; exit 0 if any, 4 if none")
    # 23 October 2026: Chris, "expedite ... running concurrently on the Mini"
    # (src/backfill_pool.py): several plans in one job, never two on one site.
    ap.add_argument("--plans", help='"cc:kind cc:kind ..." run side by side (HB_PLANS), '
                    'or "auto": what is owed, votes first (the nightly drain)')
    ap.add_argument("--workers", type=int, default=backfill_pool.WORKERS_DEFAULT,
                    help="--plans: how many at once (HB_WORKERS)")
    args = ap.parse_args(argv)
    if args.periods:
        os.environ[hb.PERIODS_ENV] = args.periods
    plans = history_plans.all_plans()

    if args.plans and args.plans.strip().lower() == "auto":
        conn = db.connect(args.db)
        hb.ensure_schema(conn)
        hb.retire_orphans(conn, plans)
        skip = tuple((os.environ.get("HB_AUTO_SKIP") or "").replace(",", " ").split())
        keys = auto_keys(conn, plans, args.since,
                         limit=int(os.environ.get("HB_AUTO_LIMIT") or AUTO_LIMIT),
                         skip=skip, log=print)
        conn.close()
        if not keys:
            print("auto: nothing left to backfill")
            return NOTHING_LEFT
        print("auto: " + " ".join("{0}:{1}".format(*k) for k in keys))
        if args.left:
            return 0
        args.plans = " ".join("{0}:{1}".format(*k) for k in keys)
        os.environ.setdefault(hb.SKIP_STUCK_ENV, str(AUTO_MAX_RUNS))
    if args.plans:
        try:
            keys = backfill_pool.parse_plans(args.plans, plans)
        except backfill_pool.PlanListError as exc:
            print("HB_PLANS: {0}".format(exc))
            return 1
        if args.dry_run:
            items = [(k, backfill_pool.plan_sites(plans[k]), 1) for k in keys]
            for wave, k in backfill_pool.schedule(items, args.workers):
                print("  wave {0}: {1}:{2}  ({3})".format(
                    wave + 1, k[0], k[1], ", ".join(sorted(backfill_pool.plan_sites(plans[k])))))
            return 0
        extra = ["--host-cap", str(args.host_cap)] + (["--force-hours"] if args.force_hours else [])
        return backfill_pool.run_pool(keys, plans, args.db, args.since, args.minutes,
                                      workers=args.workers, extra=extra)

    if args.estimate:
        print("\n".join(estimate_lines(plans, int(args.minutes))))
        return 0
    if args.inventory or args.status:
        conn = db.connect(args.db)
        if args.inventory:
            print("\n".join(history_inventory.report(conn, plans)))
        else:
            hb.ensure_schema(conn)
            hb.retire_orphans(conn, plans)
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
    if args.left:
        left = hb.due(plan, args.since, hb.progress(conn, plan.cc, plan.kind))
        print(hb.left_line(plan, left))
        conn.close()
        return 0 if left else NOTHING_LEFT
    rc = hb.run(conn, plan, since=args.since, minutes=args.minutes, cap=args.host_cap,
                dry_run=args.dry_run,
                force_hours=args.force_hours or os.environ.get("HB_FORCE_HOURS") == "1")
    conn.close()
    return rc


if __name__ == "__main__":
    sys.exit(main())
