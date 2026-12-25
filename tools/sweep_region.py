#!/usr/bin/env python3
"""Run one region's daily sweep: its country jobs side by side, each as a
daily run (16 December 2026; src/sweep.py, jobs/sweep-*.sh).

    python3 tools/sweep_region.py europe [--parallel 3] [--weekday N] [--only it-weekly,...]

Each member is its own jobs/<job>.sh, started with
  SWEEP_MODE=daily          short windows, weekly-only steps skipped
  BASH_ENV=tools/sweep_env.sh  (the skipping)
  MINI_CHAIN_DEFER=1        its publishes only stamp its heartbeat; the
                            region's job publishes once at its end
  PM_COMMIT_BEFORE_FETCH=1  no member holds the store's write lock over a
                            request, so members share one store copy
and without the region's GITHUB_WORKFLOW (each stamps its own pipeline).
Members run SWEEP_PARALLEL (3) at a time, different parliaments, so
different hosts; the Mini's shared per-host gap still paces any host two
of them share. Each member's output is printed whole when it ends.
Exit 0 when every member ended 0 or 3 (gaps recorded), else 1.
"""

import argparse
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sweep_plan  # noqa: E402

DEFAULT_PARALLEL = 3
MEMBER_TIMEOUT = 3600
_print = threading.Lock()
# Members run in sessions of their own (so a member past its limit is stopped
# with all its children); a stop of the sweep itself (the job's time limit,
# a hand kill) must stop them too, or they go on writing to the store after
# the sweep is gone (16 December 2026, the first trial run).
_running = set()
_running_guard = threading.Lock()


def stop_members(sig=signal.SIGTERM):
    with _running_guard:
        procs = list(_running)
    for proc in procs:
        try:
            os.killpg(proc.pid, sig)
        except OSError:
            pass
    return len(procs)


def _on_signal(signum, _frame):
    stop_members()
    deadline = time.time() + 30
    with _running_guard:
        procs = list(_running)
    for proc in procs:
        try:
            proc.wait(timeout=max(0.1, deadline - time.time()))
        except subprocess.TimeoutExpired:
            stop_members(signal.SIGKILL)
    sys.exit(128 + signum)


def member_env(env=None, timeout=MEMBER_TIMEOUT):
    """A member's environment. JOB_TIMEOUT is the member's own limit (20 December
    2026): tools/collector_budget.sh budgets each collector from JOB_TIMEOUT, and
    a member inherited the whole sweep's (10800 s), so its collectors were given
    their full caps and fr-weekly ran past its 3600 s and was killed before its
    later steps ran."""
    env = dict(os.environ if env is None else env)
    env.pop("GITHUB_WORKFLOW", None)
    env.update(SWEEP_MODE="daily", MINI_CHAIN_DEFER="1", PM_COMMIT_BEFORE_FETCH="1",
               JOB_TIMEOUT=str(int(timeout)),
               BASH_ENV=os.path.join(ROOT, "tools", "sweep_env.sh"))
    return env


def run_member(job, env, timeout=MEMBER_TIMEOUT, out=None, root=ROOT):
    out = out or sys.stdout
    started = time.time()
    with tempfile.TemporaryFile(mode="w+", encoding="utf-8", errors="replace") as log:
        proc = subprocess.Popen(["bash", os.path.join("jobs", job + ".sh")], cwd=root, env=env,
                                stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        with _running_guard:
            _running.add(proc)
        try:
            rc = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
                proc.wait(timeout=60)
            except (OSError, subprocess.TimeoutExpired):
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except OSError:
                    pass
                proc.wait()
            rc = 124
            log.write("  [gap] {0}: stopped at the daily sweep's {1}s limit\n".format(job, timeout))
        finally:
            with _running_guard:
                _running.discard(proc)
        log.flush()
        log.seek(0)
        with _print:
            out.write("== {0}\n".format(job))
            for line in log:
                out.write(line)
            out.write("== {0}: exit {1} in {2:.0f}s\n".format(job, rc, time.time() - started))
            out.flush()
    return rc


def sweep(jobs, parallel=DEFAULT_PARALLEL, env=None, timeout=MEMBER_TIMEOUT, out=None, root=ROOT):
    """{job: exit code}."""
    env = member_env(env, timeout)
    with ThreadPoolExecutor(max_workers=max(1, parallel)) as pool:
        futures = {job: pool.submit(run_member, job, env, timeout, out, root) for job in jobs}
        return {job: f.result() for job, f in futures.items()}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("region", choices=sorted(sweep_plan.REGIONS))
    ap.add_argument("--parallel", type=int,
                    default=int(os.environ.get("SWEEP_PARALLEL") or DEFAULT_PARALLEL))
    ap.add_argument("--weekday", type=int)
    ap.add_argument("--only", help="comma-separated jobs, instead of today's plan")
    ap.add_argument("--timeout", type=int,
                    default=int(os.environ.get("SWEEP_MEMBER_TIMEOUT") or MEMBER_TIMEOUT))
    args = ap.parse_args(argv)
    if args.only:
        jobs = [j for j in args.only.split(",") if j]
    else:
        import datetime
        from zoneinfo import ZoneInfo
        now = datetime.datetime.now(ZoneInfo("Europe/London"))
        wd = args.weekday or now.isoweekday()
        today = now.date().isoformat()
        for j in sweep_plan.REGIONS[args.region]:
            why = sweep_plan.paused(j, today)
            if why:
                print("daily sweep {0}: {1} paused: {2}".format(args.region, j, why), flush=True)
        jobs = sweep_plan.plan(args.region, wd, today=today)
    print("daily sweep {0}: {1} job(s), {2} at a time: {3}".format(
        args.region, len(jobs), args.parallel, " ".join(jobs) or "none"), flush=True)
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(sig, _on_signal)
    codes = sweep(jobs, parallel=args.parallel, timeout=args.timeout)
    bad = [j for j, rc in codes.items() if rc not in (0, 3)]
    gaps = [j for j, rc in codes.items() if rc == 3]
    print("daily sweep {0}: {1} ok, {2} with gaps{3}".format(
        args.region, len(codes) - len(bad) - len(gaps), len(gaps),
        ", failed: " + " ".join(bad) if bad else ""), flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
