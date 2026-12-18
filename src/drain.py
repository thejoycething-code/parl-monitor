"""A wall-clock budget for a capped drain.

The EP drains (written questions, committee documents) cap their detail
fetches by COUNT: 300 a run at 0.65s apart, "3.3 minutes". On 19 September
2026 the EU weekly was cancelled twice at the written-question step: 300
fetches against an API answering slowly or with 429s, each retry backing off
2s, 8s, 20s, is not 3.3 minutes but the rest of the job. A count cap bounds
the API budget; only a clock bounds the job. Both runs died silently at the
same step and the steps after it -- triage, edition, tracker, 5CA -- never
ran.
"""

import os
import time

DEFAULT_S = 600.0     # ten minutes: a drain is one step of a job, not the job


# THE JOB'S OWN LIMIT (18 December 2026). tools/mini_run.sh kills a job at JOB_TIMEOUT and exports the
# moment as JOB_DEADLINE (epoch seconds). A backfill started with a budget longer than its job's limit
# (a three-hour budget under a two-hour JOB_TIMEOUT) was killed mid-read and raised a failure alert,
# though what it read was staged. Every Budget now also counts as spent JOB_RESERVE_S before that
# deadline, so the drain stops at its next check, says the rest is left for the next run, and the job
# ends cleanly with time to stage or publish.
RESERVE_COLLECT_S = 600      # a collect lane only stages its change
RESERVE_PUBLISH_S = 1800     # a job that publishes the store and archive itself


def deadline_reserve():
    if os.environ.get("JOB_RESERVE_S"):
        return float(os.environ["JOB_RESERVE_S"])
    return RESERVE_COLLECT_S if os.environ.get("COLLECT_PHASE") == "collect" else RESERVE_PUBLISH_S


def past_deadline(wall=time.time):
    """True once the job is within its reserve of mini_run's JOB_DEADLINE (never without one)."""
    try:
        deadline = float(os.environ.get("JOB_DEADLINE") or 0)
    except ValueError:
        return False
    return bool(deadline) and wall() >= deadline - deadline_reserve()


class Budget:
    def __init__(self, seconds=DEFAULT_S, clock=None, wall=time.time):
        self.seconds = float(seconds)
        self._clock = clock or time.monotonic
        self._wall = wall
        self._start = self._clock()
        self._told = False

    def spent(self):
        return self._clock() - self._start

    def exhausted(self):
        if past_deadline(self._wall):
            if not self._told:
                self._told = True
                print("  the job's time limit is near: this drain stops here and the rest is left "
                      "for the next run", flush=True)
            return True
        return self.spent() >= self.seconds or yield_now()

    def disclose(self, what, done):
        """The line a drain prints when the clock, not the count, stops it."""
        return ("  time budget ({0:.0f}s) reached after {1} {2}; the rest drains "
                "on later runs -- disclosed, not silent".format(self.seconds, done, what))


# YIELDING THE MINI'S LOCK (12 November 2026, Chris: "Do that fix now"). A
# hand-run backfill with a four-hour clock held the lock from 10:37 to 13:05;
# the deploy and the Sunday pull queued behind it gave up after mini_run's
# two-hour wait. tools/mini_run.sh exports MINI_YIELD_QUEUE (the writers'
# queue folder) to a *-backfill job, and every Budget then counts as spent
# as soon as a job that is NOT a backfill is waiting there: the backfill
# stops at its next budget check as if its clock had run out (the rest stays
# owed), publishes what it read, and mini_run queues it again behind the
# waiting job. It touches MINI_YIELD_FLAG so mini_run knows it yielded.
YIELD_CHECK_S = 30.0
_yield = {"at": None, "who": None}
# AT LEAST TEN MINUTES OF WORK FIRST (14 November 2026). Brazil's backfill
# (history-backfill br:votes br:speeches) was queued at 17:49 on 13 November;
# each time it took the lock a Saturday weekly was already waiting, so it
# yielded at its first budget check, before one Câmara position or one speech
# was read, and after eight re-queues it gave up with nothing done. A
# backfill now yields only after MINI_YIELD_AFTER seconds (default 600) of
# its own process: a scheduled job waits at most that long, well inside
# mini_run's two-hour wait, and every turn of the chain moves forward.
YIELD_AFTER_S = 600.0
_STARTED = time.monotonic()


def _worked(clock):
    """Seconds this backfill has worked: since MINI_JOB_STARTED (epoch, set by
    tools/mini_run.sh when the job takes the lock) where it is set, so a shell
    loop's tools/mini_yield.py, a fresh process at every check, still counts
    the job's time (14 November 2026: the stance pass in ca-stance-backfill
    could otherwise never yield); else since this process started."""
    started = os.environ.get("MINI_JOB_STARTED")
    if started:
        try:
            return time.time() - float(started)
        except ValueError:
            pass
    return clock() - _STARTED


def _yield_after():
    try:
        return float(os.environ.get("MINI_YIELD_AFTER", YIELD_AFTER_S))
    except ValueError:
        return YIELD_AFTER_S


def waiting_job(queue=None):
    """The name of a live job waiting in the writers' queue that is not a
    backfill, or None. A ticket is <microseconds>-<pid>, holding the job."""
    queue = queue or os.environ.get("MINI_YIELD_QUEUE")
    if not queue:
        return None
    try:
        names = sorted(os.listdir(queue))
    except OSError:
        return None
    for name in names:
        pid = name.rpartition("-")[2]
        if not pid.isdigit() or int(pid) == os.getpid():
            continue
        try:
            os.kill(int(pid), 0)
        except (OSError, ValueError):
            continue
        try:
            with open(os.path.join(queue, name), encoding="utf-8") as handle:
                job = handle.read().strip()
        except OSError:
            continue
        if job and not job.endswith("-backfill"):
            return job
    return None


def yield_now(clock=time.monotonic):
    """True once a non-backfill job waits for the lock (checked every 30 s),
    never in the first MINI_YIELD_AFTER seconds of the process."""
    if not os.environ.get("MINI_YIELD_QUEUE"):
        return False
    if _yield["who"]:
        return True
    now = clock()
    if _worked(clock) < _yield_after():
        return False
    if _yield["at"] is not None and now - _yield["at"] < YIELD_CHECK_S:
        return False
    _yield["at"] = now
    who = waiting_job()
    if who:
        _yield["who"] = who
        print("  yielding the lock: {0} is waiting; this backfill stops at this check, "
              "publishes what it read, and queues again behind it".format(who), flush=True)
        flag = os.environ.get("MINI_YIELD_FLAG")
        if flag:
            try:
                with open(flag, "w", encoding="utf-8") as handle:
                    handle.write(who + "\n")
            except OSError:
                pass
        return True
    return False
