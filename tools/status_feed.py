"""The jobs status feed: one JSON file another system can read (docs/status-feed.md).

    python3 tools/status_feed.py                      # write data/status.json
    python3 tools/status_feed.py --out PATH --logs DIR --print

Chris, 22 November 2026 ("Build 7 and make it part of my COS"). The 07:30
health DM is written for a person reading Slack; his chief-of-staff setup
lives on his work account and needs the same facts as data. This writes
them as data/status.json, which the health job commits every morning, so
the COS reads one file from the repo and never the Mini's logs:

  * every scheduled Mini job (ops/launchd/*.plist), with its last run, its
    outcome, its last good run, the slot it should last have run in, and a
    status: ok, failed, missed, running or never_run;
  * jobs that ran without a slot of their own (hand-run, queued by another);
  * the overdue sources tools/coverage.py reports;
  * an "attention" list, worst first, so a reader needs nothing else.

Reads the logs and the store; writes only the one file. Never raises: a part
it cannot read is reported in "errors", because an empty feed would read as
"all well".
"""

from __future__ import annotations

import datetime
import glob
import json
import os
import plistlib
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]

SCHEMA = 1
OUT = os.path.join(ROOT, "data", "status.json")
PLISTS = os.path.join(ROOT, "ops", "launchd")
PREFIX = "net.citizengo.parlmonitor."
GRACE = datetime.timedelta(minutes=90)   # a slot's run may queue behind the lock
LONDON = None
SELF = "health"   # this feed is written by the health job, so it never sees its own end


def _london():
    global LONDON
    if LONDON is None:
        from zoneinfo import ZoneInfo
        LONDON = ZoneInfo("Europe/London")
    return LONDON


def schedules(plist_dir=PLISTS):
    """{job: [slot dicts]} from the launchd plists (Weekday 0/7 = Sunday)."""
    out = {}
    for path in sorted(glob.glob(os.path.join(plist_dir, PREFIX + "*.plist"))):
        with open(path, "rb") as handle:
            try:
                p = plistlib.load(handle)
            except Exception:                        # noqa: BLE001
                continue
        args = [str(a) for a in (p.get("ProgramArguments") or [])]
        # Only jobs run through the Mini wrapper log a mini_run line; a
        # helper with its own script (the stall watch, a relay) is not a job.
        if len(args) < 2 or not args[-2].endswith("mini_run.sh"):
            continue
        job = args[-1]
        slots = p.get("StartCalendarInterval") or []
        out[job] = [slots] if isinstance(slots, dict) else list(slots)
    return out


def last_slot(slots, now):
    """The latest London time at or before `now` that any slot names, or None."""
    tz = _london()
    local = now.astimezone(tz)
    best = None
    for back in range(0, 32):
        day = (local - datetime.timedelta(days=back)).date()
        for s in slots:
            wd = s.get("Weekday")
            if wd is not None and (wd % 7) != (day.isoweekday() % 7):
                continue
            if s.get("Day") is not None and s["Day"] != day.day:
                continue
            if s.get("Month") is not None and s["Month"] != day.month:
                continue
            at = datetime.datetime.combine(day, datetime.time(s.get("Hour", 0), s.get("Minute", 0)), tz)
            if at <= local and (best is None or at > best):
                best = at
        if best is not None:
            return best.astimezone(datetime.timezone.utc)
    return None


def next_slot(slots, now):
    """The earliest London time after `now` that any slot names, or None
    (H1, the job grid: 22 November 2026)."""
    tz = _london()
    local = now.astimezone(tz)
    best = None
    for ahead in range(0, 32):
        day = (local + datetime.timedelta(days=ahead)).date()
        for s in slots:
            wd = s.get("Weekday")
            if wd is not None and (wd % 7) != (day.isoweekday() % 7):
                continue
            if s.get("Day") is not None and s["Day"] != day.day:
                continue
            if s.get("Month") is not None and s["Month"] != day.month:
                continue
            at = datetime.datetime.combine(day, datetime.time(s.get("Hour", 0), s.get("Minute", 0)), tz)
            if at > local and (best is None or at < best):
                best = at
        if best is not None:
            return best.astimezone(datetime.timezone.utc)
    return None


def job_rows(runs, sched, now):
    by_job = {}
    for job, started, outcome, gaps in runs or []:
        by_job.setdefault(job, []).append((started, outcome, gaps))
    rows = []
    for job in sorted((set(sched) | set(by_job)) - {SELF}):
        history = sorted(by_job.get(job, []), key=lambda r: r[0])
        last = history[-1] if history else None
        ok = [r for r in history if r[1] == "ok"]
        slot = last_slot(sched[job], now) if sched.get(job) else None
        status = "never_run"
        if last:
            status = ("ok" if last[1] == "ok" else "running" if last[1] == "running" else "failed")
        if slot and now - slot > GRACE and (not last or last[0] < slot - datetime.timedelta(minutes=5)):
            status = "missed" if status != "failed" else "failed"
        if not sched.get(job) and not last:
            continue
        rows.append({
            "job": job,
            "scheduled": bool(sched.get(job)),
            "status": status,
            "last_run": last[0].isoformat() if last else None,
            "last_outcome": last[1] if last else None,
            "last_gaps": len(last[2]) if last else 0,
            "last_ok": ok[-1][0].isoformat() if ok else None,
            "expected_since": slot.isoformat() if slot else None,
            # Added 22 November 2026 for the staff site's job grid (H1);
            # additive, so schema 1 readers are unaffected.
            "next_slot": (next_slot(sched[job], now).isoformat()
                          if sched.get(job) and next_slot(sched[job], now) else None),
            "runs_7d": sum(1 for r in history if now - r[0] <= datetime.timedelta(days=7)),
            "failed_7d": sum(1 for r in history if now - r[0] <= datetime.timedelta(days=7)
                             and r[1] not in ("ok", "running")),
        })
    return rows


ORDER = {"failed": 0, "missed": 1, "running": 2, "never_run": 3, "ok": 4}


def build(now, logs, db_path, state_path, plist_dir=PLISTS):
    import health_summary as hs
    errors = []
    runs = None
    try:
        runs = hs.read_mini_full(logs)
        if runs is None:
            errors.append("no Mini logs at {0}".format(logs))
    except Exception as exc:                          # noqa: BLE001
        errors.append("logs: {0}".format(str(exc)[:200]))
    jobs = job_rows(runs, schedules(plist_dir), now)
    overdue = []
    try:
        found = hs.overdue_found(db_path, state_path, now.date())
        if found is None:
            errors.append("coverage: the store could not be read")
        for _key, _age, text, new in found or []:
            overdue.append({"source": text, "new": bool(new)})
    except Exception as exc:                          # noqa: BLE001
        errors.append("coverage: {0}".format(str(exc)[:200]))
    attention = []
    for j in sorted(jobs, key=lambda j: (ORDER.get(j["status"], 9), j["job"])):
        if j["status"] == "failed":
            attention.append("{0} failed: {1}".format(j["job"], j["last_outcome"]))
        elif j["status"] == "missed":
            attention.append("{0} missed its slot at {1}".format(j["job"], j["expected_since"]))
        elif j["status"] == "running" and j["last_run"] and \
                now - datetime.datetime.fromisoformat(j["last_run"]) > datetime.timedelta(hours=6):
            attention.append("{0} has been running since {1}".format(j["job"], j["last_run"]))
    attention += ["overdue source{0}: {1}".format(" (new)" if o["new"] else "", o["source"]) for o in overdue]
    counts = {}
    for j in jobs:
        counts[j["status"]] = counts.get(j["status"], 0) + 1
    return {
        "schema": SCHEMA,
        "system": "parl-monitor",
        "generated_at": now.isoformat(),
        "summary": {"jobs": len(jobs), "by_status": counts, "overdue_sources": len(overdue),
                    "attention": len(attention),
                    "headline": ("All clear" if not attention else
                                 "{0} item(s) need attention".format(len(attention)))},
        "attention": attention,
        "jobs": jobs,
        "overdue_sources": overdue,
        "errors": errors,
    }


def main(argv=None):
    import argparse
    import health_summary as hs
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--logs", default=hs.LOGS)
    ap.add_argument("--print", action="store_true")
    args = ap.parse_args(argv)
    now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
    feed = build(now, args.logs, os.path.join(ROOT, "data", "parl-monitor.db"), hs.STATE)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    tmp = args.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(feed, handle, indent=1)
        handle.write("\n")
    os.replace(tmp, args.out)
    print("status feed: {0}; {1}".format(os.path.relpath(args.out, ROOT), feed["summary"]["headline"]))
    if args.print:
        print(json.dumps(feed, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
