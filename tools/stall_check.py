"""Stalled Mini runs: a start line with no end, or a lock held too long.

    python3 tools/stall_check.py                     # print what is stalled
    python3 tools/stall_check.py --dm --state ~/runner/stall-watch.json
    python3 tools/stall_check.py --logs DIR --lock DIR --now 2026-10-18T21:00:00Z

WHY (20 October 2026). tools/mini_run.sh writes "<ts> mini_run <job> (ref
main)" when a run starts and either "<ts> mini_run <job> done" or
"  FAILED at <stage>: <why>" when it ends, and only the FAILED path DMs
(tools/alert_failure.py). A run that never reaches either line says nothing
at all: a wrapper killed by a power cut or a reboot, a `git fetch` or store
pull hanging on the Mini's Wi-Fi (18 October: ~160 KB/s for an hour, airportd
at 154% CPU), or a job whose collector outlives the perl alarm (the alarm
kills the job's bash; a python child still holding the `tee` pipe keeps the
pipeline, and so the wrapper, waiting). Stages before and after the job are
not under JOB_TIMEOUT at all. While such a run holds the runner lock every
later job queues behind it and gives up after LOCK_WAIT, and while its
MINI_RUN_<JOB> marker is under three hours old the GitHub backup skips the
slot (tools/mini_check.py). Silence is the worst failure for an unattended
pipeline (tools/alert_failure.py's docstring), so this names it.

WHAT IT CATCHES. Two things, merged per job:

  * a job whose LATEST run in the Mini's logs has a start line and no done or
    FAILED line past its deadline: start + JOB_TIMEOUT + margin, plus
    LOCK_WAIT when the run logged that it queued for the lock (a queued run
    may legitimately wait that long, and gives up with a FAILED line when it
    does). The holder of the lock is timed from when it took the lock;
  * whichever job holds ~/runner/locks/state (its pid and job files) past
    JOB_TIMEOUT + margin from when it took it (the pid file's mtime), whether
    or not its log shows the run (a hand-run or one-off may log elsewhere).

JOB_TIMEOUT is read from each job's plist in ops/launchd (EnvironmentVariables,
the job named by the argument after mini_run.sh), 3600 when it sets none, as
mini_run.sh defaults. A job with no plist is a hand-run backfill or one-off
whose JOB_TIMEOUT was given on its command line: since 17 December 2026
mini_run.sh writes it in the start line ("(ref main, timeout 21600s)"), and
that logged value wins over the plist's. Only a run whose start line has no
limit (logged before then) still gets four hours (HAND_RUN_TIMEOUT); the
lock does not record it either. uk-courts-backfill (JOB_TIMEOUT 21600, a
five-hour reader clock) was DMed as hung at 4h30 twice on 14-15 December
while it was reading as designed; both runs published.
The margin (default 30 minutes, STALL_MARGIN or --margin) covers the
unbounded stages around the job: the clone update, the 1.8 GB store pull and
the push loop. Each finding says whether the process is
still alive (hung) or gone (died without a word), which is the first thing to
know before touching the Mini.

WHERE IT RUNS. Two places:

  * tools/stall_watch.sh, every 30 minutes on the Mini from its own plist
    (ops/launchd/net.citizengo.parlmonitor.stall-watch.plist), NOT through
    mini_run.sh: a check that queued for the lock could never see the job
    holding it. It reads logs and the lock and writes only its state file
    outside the runner clone (an untracked file in the clone is what stopped
    every Mini job on 17-18 October). With --state it DMs a stalled run once,
    then again every six hours while it stays stalled;
  * the daily health summary (tools/health_summary.py) lists every stalled
    run in its own section, so a stall is in the morning DM even if the
    watcher is not installed.

DMs go to Chris alone, through the failure alerter's own sender
(tools/alert_failure.send). Reads only; never fails its caller.
"""

from __future__ import annotations

import argparse
import datetime
import glob
import json
import os
import plistlib
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import health_summary as hs  # noqa: E402  (the log grammar lives there)

RUNNER = os.environ.get("RUNNER_HOME") or os.path.join(os.path.expanduser("~"), "runner")
LOGS = os.path.join(RUNNER, "logs")
LOCK = os.path.join(RUNNER, "locks", "state")
PLISTS = os.path.join(ROOT, "ops", "launchd")
DEFAULT_TIMEOUT = 3600          # mini_run.sh's JOB_TIMEOUT default
# A job with no plist is a hand run (a backfill or a one-off), started with its
# own JOB_TIMEOUT on the command line, which nothing on disk records: up to
# four hours so far (jobs/ca-backfill.sh's 14400; sk-positions-backfill ran
# 2h42 on 19 October, pb-backfill 1h36 on 13 October). At 3600 every one of
# them would have been called stalled.
HAND_RUN_TIMEOUT = 14400
DEFAULT_LOCK_WAIT = 7200        # mini_run.sh's LOCK_WAIT default
DEFAULT_MARGIN = 1800
REPEAT_HOURS = 6                # a stall still there is said again this often
KEEP_DAYS = 14                  # state entries older than this are dropped
QUEUED = "  queued for the lock"
UTC = datetime.timezone.utc


def job_timeouts(plist_dir=PLISTS):
    """{job: JOB_TIMEOUT seconds} for every plist that runs mini_run.sh."""
    out = {}
    for path in sorted(glob.glob(os.path.join(plist_dir, "*.plist"))):
        try:
            with open(path, "rb") as handle:
                doc = plistlib.load(handle)
        except Exception:                                    # noqa: BLE001
            continue
        args = doc.get("ProgramArguments") or []
        for i, arg in enumerate(args[:-1]):
            if str(arg).endswith("mini_run.sh"):
                env = doc.get("EnvironmentVariables") or {}
                try:
                    out[args[i + 1]] = int(env.get("JOB_TIMEOUT") or DEFAULT_TIMEOUT)
                except ValueError:
                    out[args[i + 1]] = DEFAULT_TIMEOUT
                break
    return out


def latest_runs(lines_by_file, until=None):
    """{job: (started, outcome, queued)} for each job's LATEST run.

    The grammar is health_summary's (a wrapper re-run is one run); queued is
    True when the run logged that it waited for the lock. until: ignore runs
    started after it, and a done line stamped after it (a replay of the logs
    as they stood then; a FAILED line has no stamp, so it always counts)."""
    latest = {}
    for lines in lines_by_file:
        cur, rerun = None, False
        for line in lines:
            m = hs.START.match(line)
            if m:
                if cur and rerun and cur[0] == m.group(2):
                    rerun = False
                    continue
                started = hs._ts(m.group(1))
                if until is not None and started > until:
                    cur = None
                    continue
                cur, rerun = [m.group(2), started, "running", False], False
                _keep(latest, cur)
                continue
            if cur is None:
                continue
            if "re-running the new one" in line:
                rerun = True
            elif line.startswith(QUEUED):
                cur[3] = True
            elif hs.DONE.match(line):
                if until is None or hs._ts(hs.DONE.match(line).group(1)) <= until:
                    cur[2] = "ok"
                cur = None
            elif hs.FAILED.match(line):
                cur[2], cur = "FAILED", None
    return {job: (r[1], r[2], r[3]) for job, r in latest.items()}


LOGGED_TIMEOUT = re.compile(r", timeout (\d+)s\)")


def logged_timeouts(lines_by_file, until=None):
    """{job: JOB_TIMEOUT} from each job's LATEST start line that states one
    (mini_run.sh since 17 December 2026); until as for latest_runs."""
    latest = {}
    for lines in lines_by_file:
        for line in lines:
            m = hs.START.match(line)
            if not m:
                continue
            started = hs._ts(m.group(1))
            if until is not None and started > until:
                continue
            job = m.group(2)
            if job in latest and latest[job][0] > started:
                continue
            t = LOGGED_TIMEOUT.search(line)
            latest[job] = (started, int(t.group(1)) if t else None)
    return {job: t for job, (_, t) in latest.items() if t}


def _keep(latest, run):
    old = latest.get(run[0])
    if old is None or run[1] >= old[1]:
        latest[run[0]] = run          # the same list: later lines update it


def read_logs(logs=LOGS):
    """The last 400 kB of every mini_run log, as lists of lines."""
    out = []
    for path in sorted(glob.glob(os.path.join(logs, "*.log"))):
        if os.path.basename(path).startswith("test-"):
            continue
        try:
            with open(path, encoding="utf-8", errors="replace") as handle:
                handle.seek(max(0, os.path.getsize(path) - 400_000))
                out.append(handle.read().splitlines())
        except OSError:
            continue
    return out


def read_lock(lock=LOCK):
    """(job, pid, held_since) of the runner lock's holder, or None."""
    pid_path = os.path.join(lock, "pid")
    try:
        with open(pid_path, encoding="utf-8") as handle:
            pid = int(handle.read().strip())
        held = datetime.datetime.fromtimestamp(os.path.getmtime(pid_path), UTC)
    except (OSError, ValueError):
        return None
    try:
        with open(os.path.join(lock, "job"), encoding="utf-8") as handle:
            job = handle.read().strip() or "?"
    except OSError:
        job = "?"
    return job, pid, held


def pid_alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def live_jobs():
    """Job names with a mini_run.sh process alive now (ps), or None."""
    try:
        out = subprocess.run(["ps", "-ax", "-o", "command="], capture_output=True,
                             text=True, timeout=20).stdout
    except Exception:                                        # noqa: BLE001
        return None
    jobs = set()
    for line in out.splitlines():
        parts = line.split()
        for i, part in enumerate(parts[:-1]):
            if part.endswith("mini_run.sh"):
                jobs.add(parts[i + 1])
    return jobs


def find(now, runs, lock, timeouts, margin=DEFAULT_MARGIN, lock_wait=DEFAULT_LOCK_WAIT,
         alive=pid_alive, live=None):
    """[stall dicts], oldest first. Each: job, since (start or lock time),
    over (seconds past the deadline), limit (JOB_TIMEOUT), holder (bool),
    state ("alive", "gone" or "unknown"), key (for the DM state)."""
    found = {}
    holder = lock[0] if lock else None
    for job, (started, outcome, queued) in runs.items():
        if outcome != "running":
            continue
        limit = timeouts.get(job, HAND_RUN_TIMEOUT)
        if job == holder:
            since, wait = lock[2], 0
        else:
            since, wait = started, (lock_wait if queued else 0)
        over = (now - since).total_seconds() - (limit + margin + wait)
        if over <= 0:
            continue
        if job == holder:
            state = "alive" if alive(lock[1]) else "gone"
        elif live is None:
            state = "unknown"
        else:
            state = "alive" if job in live else "gone"
        found[job] = {"job": job, "started": started, "since": since, "over": over,
                      "limit": limit, "holder": job == holder, "queued": queued,
                      "state": state, "key": "{0} {1}".format(job, started.isoformat())}
    if lock and lock[0] not in found:
        job, pid, held = lock
        limit = timeouts.get(job, HAND_RUN_TIMEOUT)
        over = (now - held).total_seconds() - (limit + margin)
        if over > 0:
            found[job] = {"job": job, "started": None, "since": held, "over": over,
                          "limit": limit, "holder": True, "queued": False,
                          "state": "alive" if alive(pid) else "gone",
                          "key": "lock {0} {1}".format(job, held.isoformat())}
    return sorted(found.values(), key=lambda s: s["since"])


def _dur(seconds):
    seconds = int(seconds)
    h, m = seconds // 3600, (seconds % 3600) // 60
    return "{0}h{1:02d}".format(h, m) if h else "{0} min".format(m)


def line(stall, now, london=hs.london):
    """One line on one stalled run (the health summary and the DM share it)."""
    s = stall
    what = ("started {0}".format(london(s["started"])) if s["started"]
            else "took the runner lock {0}".format(london(s["since"])))
    held = (" It HOLDS THE RUNNER LOCK (since {0}): every later Mini job queues behind it "
            "and gives up after two hours.".format(london(s["since"])) if s["holder"] else "")
    state = {"alive": "its process is still alive (hung)",
             "gone": "its process is gone (it died without a word)",
             "unknown": "process not checked"}[s["state"]]
    return ("{0}: {1}, no done or FAILED line after {2} (limit {3} + margin{4}); {5}.{6}"
            .format(s["job"], what, _dur((now - s["since"]).total_seconds()),
                    _dur(s["limit"]), " + lock wait" if s["queued"] and not s["holder"] else "",
                    state, held))


def message(stalls, now, london=hs.london):
    out = [":rotating_light: *Mini: {0} stalled run{1}*".format(
        len(stalls), "" if len(stalls) == 1 else "s")]
    out += ["• " + line(s, now, london) for s in stalls]
    out.append("Nothing was alerted when it stopped: mini_run.sh only DMs a FAILED line. "
               "While its MINI_RUN_ marker is under three hours old the GitHub backup skips "
               "the slot. Look at ~/runner/logs/<job>.log and .last on the Mini before "
               "re-running; a dead holder's lock is taken over by the next job.")
    return "\n".join(out)


def load_state(path):
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def due(stalls, state, now, repeat_hours=REPEAT_HOURS):
    """The stalls to DM now (never said, or last said repeat_hours ago), and
    the state to save (said ones stamped, old entries dropped)."""
    keep = {k: v for k, v in state.items()
            if now - hs._ts(v) < datetime.timedelta(days=KEEP_DAYS)}
    out = []
    for s in stalls:
        last = keep.get(s["key"])
        if last is None or now - hs._ts(last) >= datetime.timedelta(hours=repeat_hours):
            out.append(s)
            keep[s["key"]] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    return out, keep


def check(now=None, logs=LOGS, lock=LOCK, plists=PLISTS, margin=None, lock_wait=None,
          replay=False):
    """The stalls on this machine now (the health summary's entry point).
    replay: `now` is in the past, so the logs are read as they stood then and
    no process is looked at (the lock is not read either)."""
    replay = replay or now is not None and now < datetime.datetime.now(UTC) - datetime.timedelta(minutes=5)
    now = now or datetime.datetime.now(UTC)
    margin = int(margin if margin is not None else os.environ.get("STALL_MARGIN") or DEFAULT_MARGIN)
    lock_wait = int(lock_wait if lock_wait is not None
                    else os.environ.get("LOCK_WAIT") or DEFAULT_LOCK_WAIT)
    lines = read_logs(logs)
    until = now if replay else None
    timeouts = dict(job_timeouts(plists), **logged_timeouts(lines, until=until))
    if replay:
        return find(now, latest_runs(lines, until=now), None, timeouts,
                    margin=margin, lock_wait=lock_wait)
    return find(now, latest_runs(lines), read_lock(lock), timeouts,
                margin=margin, lock_wait=lock_wait, live=live_jobs())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--logs", default=LOGS)
    ap.add_argument("--lock", default=LOCK)
    ap.add_argument("--plists", default=PLISTS)
    ap.add_argument("--margin", type=int, default=None)
    ap.add_argument("--now", default=None, help="UTC, 2026-10-18T21:00:00Z (tests, replays)")
    ap.add_argument("--dm", action="store_true", help="DM Chris the stalls not yet said")
    ap.add_argument("--state", default=None, help="JSON of stalls already DMed (with --dm)")
    args = ap.parse_args(argv)
    now = hs._ts(args.now) if args.now else datetime.datetime.now(UTC)
    try:
        stalls = check(now, args.logs, args.lock, args.plists, args.margin)
    except Exception as exc:                                 # noqa: BLE001
        print("stall check failed: {0}".format(exc))
        return 0
    if not stalls:
        print("{0} no stalled Mini runs".format(now.strftime("%Y-%m-%dT%H:%M:%SZ")))
        return 0
    for s in stalls:
        print(line(s, now))
    if not args.dm:
        return 0
    state = load_state(args.state) if args.state else {}
    say, state = due(stalls, state, now)
    if not say:
        print("all already DMed within {0}h".format(REPEAT_HOURS))
        return 0
    import alert_failure
    alert_failure.send(message(say, now))
    if args.state:
        try:
            with open(args.state, "w", encoding="utf-8") as handle:
                json.dump(state, handle, indent=1, sort_keys=True)
        except OSError as exc:
            print("could not save {0}: {1}".format(args.state, exc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
