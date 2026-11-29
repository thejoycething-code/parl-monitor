#!/usr/bin/env python3
"""Run one step of a job under its own clock, and say how long it took.

    python3 tools/timed_step.py NAME CAP_SECONDS [--keep SECONDS] -- command ...

WHY (29 November 2026). cl-weekly ran its unbudgeted steps one after another
until the Mini's hour was gone: on 26 November the run was killed at 3600 s
somewhere between the attendance step and the profiles, and the log had no
timings to say which step ate the time. This wrapper does two things:

  * it prints "  [step] NAME: 412 s (exit 0)" for every step, so the next
    slow run names its own cause;
  * it stops a step at its cap, and never lets it eat the time the LATER
    steps need: the cap is min(CAP, time left in the job - KEEP). A step with
    under 30 s to run is skipped, not started.

The job's clock is JOB_T0 (epoch seconds, the job script sets it at the top)
and JOB_TIMEOUT (what tools/mini_run.sh exports). Without JOB_T0 only the cap
applies. The step's exit status is passed through; a step stopped or skipped
for time exits 124 after a "[gap]" line, which the caller's own `|| echo
"[gap] ..."` already treats as "this step did not finish; last week's rows
stand".
"""
import argparse
import os
import signal
import subprocess
import sys
import time

MIN_RUN_S = float(os.environ.get("TIMED_STEP_MIN_S", "30"))


def effective_cap(cap, keep, now=None, t0=None, limit=None):
    """Seconds this step may run: the cap, or less when the job's clock needs it."""
    t0 = t0 if t0 is not None else os.environ.get("JOB_T0")
    limit = limit if limit is not None else os.environ.get("JOB_TIMEOUT")
    if t0 in (None, "") or limit in (None, ""):
        return cap
    now = time.time() if now is None else now
    left = float(limit) - (now - float(t0)) - keep
    return min(cap, left)


def run(name, cap, keep, cmd):
    eff = effective_cap(cap, keep)
    if eff < MIN_RUN_S and eff < cap:
        print("  [gap] {0}: skipped, only {1:.0f} s of the job's time left after the {2} s kept "
              "for later steps".format(name, max(eff, 0), keep), flush=True)
        return 124
    started = time.monotonic()
    proc = subprocess.Popen(cmd, start_new_session=True)
    try:
        rc = proc.wait(timeout=eff)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGTERM)
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
        print("  [gap] {0}: stopped at {1:.0f} s (cap {2:.0f} s); what it stored stands".format(
            name, time.monotonic() - started, eff), flush=True)
        print("  [step] {0}: {1:.0f} s (stopped at its cap)".format(name, time.monotonic() - started),
              flush=True)
        return 124
    print("  [step] {0}: {1:.0f} s (exit {2})".format(name, time.monotonic() - started, rc), flush=True)
    return rc


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    if "--" not in argv:
        print("usage: timed_step.py NAME CAP [--keep S] -- command ...", file=sys.stderr)
        return 2
    cut = argv.index("--")
    head, cmd = argv[:cut], argv[cut + 1:]
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("name")
    ap.add_argument("cap", type=float)
    ap.add_argument("--keep", type=float, default=0.0,
                    help="seconds of the job's clock to leave for the steps after this one")
    args = ap.parse_args(head)
    if not cmd:
        ap.error("no command")
    return run(args.name, args.cap, args.keep, cmd)


if __name__ == "__main__":
    sys.exit(main())
