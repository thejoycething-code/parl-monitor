"""tools/mini_run.sh, step 1 (the lock), run for real: several waiters in a
temp dir with short sleeps, under /bin/bash (3.2 on macOS). No network, no
store, no git: the block is cut out of the wrapper and run with a stub `fail`.

10 October 2026: at-weekly arrived at 02:00 UTC and waited 7,200 s while
hr-weekly, latam-courts-backfill, be-weekly and us-division-watch took the
lock ahead of it; the failure named whoever held the lock at the end. Now the
lock is first in, first out, and the failure names the queue.
"""

import os
import shutil
import subprocess
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASH = "/bin/bash" if os.path.exists("/bin/bash") else shutil.which("bash")


# How long the first job holds the lock in the ordering tests. Every waiter
# must have queued before it lets go, or the order measured is the order they
# arrived in, not the queue's. At 1 s a busy Mini queued the last waiter after
# the holder had gone (27 November 2026: the 06:45 deploy's test gate failed
# on test_backfills_queued_first_still_wait_behind_a_scheduled_job, which
# passes on an idle machine).
HOLDER = 4.0

def lock_block():
    with open(os.path.join(ROOT, "tools", "mini_run.sh"), encoding="utf-8") as h:
        src = h.read()
    start = src.index("# 1. The lock")
    end = src.index("# 1b. Say so on GitHub")
    return src[start:end]


# The harness: the wrapper's lock block, then a "job" that notes it got the
# lock, holds it for HOLD seconds and lets it go, as cleanup() does.
HARNESS = """set -u
JOB="$1"
RUNNER="$T"
LOCK="$RUNNER/locks/state"
[ -n "${LANE_LOCK:-}" ] && LOCK="$RUNNER/locks/state$LOCK_SUFFIX"
LOCK_WAIT="${LOCK_WAIT:-30}"
TICKET=
fail() { echo "  FAILED at $STAGE: $*"; [ -n "$TICKET" ] && rm -f "$TICKET"; exit 1; }
%s
echo "$JOB" >> "$RUNNER/order"
sleep "${HOLD:-0.3}"
[ "$(cat "$LOCK/pid" 2>/dev/null)" = "$$" ] && rm -rf "$LOCK"
echo "DONE $JOB"
if [ -n "${COLLECT_LANE:-}" ]; then echo "LANE $COLLECT_LANE"; fi
"""


class LockQueueTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.bin = os.path.join(self.tmp, "bin")
        os.makedirs(self.bin)
        # Named mini_run.sh: a ticket counts as live only while its PID runs mini_run.
        self.script = os.path.join(self.bin, "mini_run.sh")
        with open(self.script, "w", encoding="utf-8") as h:
            h.write(HARNESS % lock_block())
        self.queue = os.path.join(self.tmp, "locks", "queue")
        self.lock = os.path.join(self.tmp, "locks", "state")
        self.procs = []

    def tearDown(self):
        for p in self.procs:
            if p.poll() is None:
                p.kill()
            p.wait()
            p.stdout.close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def start(self, job, hold=0.3, wait=30, argv=None, poll=0.1, extra=None):
        env = {**os.environ, "T": self.tmp, "HOLD": str(hold), "LOCK_WAIT": str(wait),
               "LOCK_POLL": str(poll), **(extra or {})}
        p = subprocess.Popen(argv or [BASH, self.script, job], env=env, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True)
        self.procs.append(p)
        return p

    def until(self, cond, what, timeout=10):
        end = time.time() + timeout
        while time.time() < end:
            if cond():
                return
            time.sleep(0.02)
        self.fail("timed out waiting for " + what)

    def tickets(self):
        return sorted(os.listdir(self.queue)) if os.path.isdir(self.queue) else []

    def holder(self):
        try:
            with open(os.path.join(self.lock, "job")) as h:
                return h.read().strip()
        except OSError:
            return ""

    def order(self):
        try:
            with open(os.path.join(self.tmp, "order")) as h:
                return h.read().split()
        except OSError:
            return []

    def finish(self, p):
        out, _ = p.communicate(timeout=60)
        return p.returncode, out

    def test_arrival_order_is_honoured(self):
        first = self.start("hr-weekly", hold=HOLDER)
        self.until(lambda: self.holder() == "hr-weekly", "the first job to take the lock")
        jobs = ["at-weekly", "latam-courts-backfill", "be-weekly", "us-division-watch"]
        procs = []
        for n, job in enumerate(jobs, 1):
            # The first waiter looks slowly and the later ones quickly, as on
            # 10 October: a bare mkdir poll lets the quick ones in first.
            procs.append(self.start(job, hold=0.2, poll=1.5 if n == 1 else 0.05))
            self.until(lambda n=n: len(self.tickets()) == n, job + "'s ticket")
        for p in [first] + procs:
            rc, out = self.finish(p)
            self.assertEqual(rc, 0, out)
        # A backfill waits behind every scheduled job, whatever its arrival
        # (14 November 2026); the scheduled ones keep arrival order.
        self.assertEqual(self.order(), ["hr-weekly", "at-weekly", "be-weekly",
                                        "us-division-watch", "latam-courts-backfill"])
        self.assertEqual(self.tickets(), [])  # every holder removed its ticket
        self.assertFalse(os.path.exists(self.lock))

    def test_backfills_queued_first_still_wait_behind_a_scheduled_job(self):
        # 14 November 2026: the 06:15 overnight-watch queued behind three
        # history-backfill tickets that had arrived before it.
        first = self.start("co-gaceta-backfill", hold=HOLDER)
        self.until(lambda: self.holder() == "co-gaceta-backfill", "the holder")
        procs = []
        for n, job in enumerate(["history-backfill", "prov-backfill", "overnight-watch"], 1):
            procs.append(self.start(job, hold=0.2))
            self.until(lambda n=n: len(self.tickets()) == n, job + "'s ticket")
        for p in [first] + procs:
            rc, out = self.finish(p)
            self.assertEqual(rc, 0, out)
        self.assertEqual(self.order(), ["co-gaceta-backfill", "overnight-watch",
                                        "history-backfill", "prov-backfill"])

    def test_a_save_phase_goes_ahead_of_whole_jobs(self):
        # 14 November 2026: ni-weekly's first save queued behind ten jobs,
        # each holding the lock for far longer than the save's minutes.
        first = self.start("co-gaceta-backfill", hold=HOLDER)
        self.until(lambda: self.holder() == "co-gaceta-backfill", "the holder")
        procs = []
        waiters = [("history-backfill", {}), ("br-weekly", {}),
                   ("ni-weekly", {"COLLECT_PHASE": "save"}),
                   ("vote-verdicts-judge", {"JUDGE_PHASE": "save"})]
        for n, (job, extra) in enumerate(waiters, 1):
            procs.append(self.start(job, hold=0.2, extra=extra))
            self.until(lambda n=n: len(self.tickets()) == n, job + "'s ticket")
        for p in [first] + procs:
            rc, out = self.finish(p)
            self.assertEqual(rc, 0, out)
        self.assertEqual(self.order(), ["co-gaceta-backfill", "ni-weekly",
                                        "vote-verdicts-judge", "br-weekly",
                                        "history-backfill"])

    def test_a_scheduled_job_that_has_waited_long_takes_its_turn_among_the_saves(self):
        # 11 December 2026: edition-publish waited behind save after save.
        first = self.start("hr-weekly", hold=HOLDER)
        self.until(lambda: self.holder() == "hr-weekly", "the holder")
        procs = []
        waiters = [("history-backfill", {}), ("edition-publish", {}),
                   ("ni-weekly", {"COLLECT_PHASE": "save"})]
        for n, (job, extra) in enumerate(waiters, 1):
            procs.append(self.start(job, hold=0.2, extra={**extra, "QUEUE_AGED": "0"}))
            self.until(lambda n=n: len(self.tickets()) == n, job + "'s ticket")
            time.sleep(1.1)     # the age is counted in whole seconds
        for p in [first] + procs:
            rc, out = self.finish(p)
            self.assertEqual(rc, 0, out)
        self.assertEqual(self.order(), ["hr-weekly", "edition-publish", "ni-weekly", "history-backfill"])

    def test_a_backfill_already_queued_with_the_same_settings_steps_aside(self):
        # 14 November 2026: four extra history-backfill tickets waited at once.
        first = self.start("co-gaceta-backfill", hold=1.5)
        self.until(lambda: self.holder() == "co-gaceta-backfill", "the holder")
        br = self.start("history-backfill", hold=0.1, extra={"HB_COUNTRY": "br"})
        self.until(lambda: len(self.tickets()) == 1, "the first copy's ticket")
        again = self.start("history-backfill", hold=0.1, extra={"HB_COUNTRY": "br",
                                                                "MINI_YIELD_COUNT": "3"})
        rc, out = self.finish(again)
        self.assertEqual(rc, 0, out)
        self.assertIn("already queued or running with the same settings", out)
        other = self.start("history-backfill", hold=0.1, extra={"HB_COUNTRY": "do"})
        self.until(lambda: len(self.tickets()) == 2, "different work queues")
        for p in (first, br, other):
            rc, out = self.finish(p)
            self.assertEqual(rc, 0, out)
        self.assertEqual(self.order(), ["co-gaceta-backfill", "history-backfill",
                                        "history-backfill"])
        self.assertEqual(os.listdir(os.path.join(self.tmp, "locks", "queue-keys")), [])

    def test_a_backfill_already_running_with_the_same_settings_steps_aside(self):
        # 14 November 2026, evening: three history-backfill copies at once,
        # one running in a lane while others queued. A holder's key counts.
        first = self.start("history-backfill", hold=1.5, extra={"HB_COUNTRY": "br"})
        self.until(lambda: self.holder() == "history-backfill", "the holder")
        again = self.start("history-backfill", hold=1.5, extra={"HB_COUNTRY": "br",
                                                                "STEP_ASIDE_RC": "7"})
        rc, out = self.finish(again)
        self.assertEqual(rc, 7, out)
        self.assertIn("already queued or running with the same settings", out)
        rc, out = self.finish(first)
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.order(), ["history-backfill"])

    def test_a_save_never_steps_aside(self):
        first = self.start("history-backfill", hold=1.0, extra={"HB_COUNTRY": "br",
                                                                "COLLECT_PHASE": "save"})
        self.until(lambda: self.holder() == "history-backfill", "the holder")
        again = self.start("history-backfill", hold=0.1, extra={"HB_COUNTRY": "br",
                                                                "COLLECT_PHASE": "save"})
        for p in (first, again):
            rc, out = self.finish(p)
            self.assertEqual(rc, 0, out)
        self.assertEqual(self.order(), ["history-backfill", "history-backfill"])

    def test_a_dead_waiters_ticket_is_skipped(self):
        os.makedirs(self.queue)
        dead = subprocess.Popen(["true"])
        dead.wait()
        # Older than anything real: a waiter that died, and one whose PID now
        # belongs to something that is not mini_run (a reused PID).
        with open(os.path.join(self.queue, "%017d-%d" % (1, dead.pid)), "w") as h:
            h.write("crashed-weekly\n")
        other = subprocess.Popen(["sleep", "30"])
        try:
            with open(os.path.join(self.queue, "%017d-%d" % (2, other.pid)), "w") as h:
                h.write("reused-pid\n")
            rc, out = self.finish(self.start("at-weekly", hold=0.1, wait=5))
        finally:
            other.kill()
            other.wait()
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.order(), ["at-weekly"])
        self.assertIn("dropped the ticket of pid %d (crashed-weekly)" % dead.pid, out)
        self.assertIn("dropped the ticket of pid %d (reused-pid)" % other.pid, out)
        self.assertEqual(self.tickets(), [])

    def test_a_stale_lock_is_taken_over(self):
        dead = subprocess.Popen(["true"])
        dead.wait()
        os.makedirs(self.lock)
        with open(os.path.join(self.lock, "pid"), "w") as h:
            h.write("%d\n" % dead.pid)
        with open(os.path.join(self.lock, "job"), "w") as h:
            h.write("crashed-weekly\n")
        rc, out = self.finish(self.start("be-weekly", hold=0.1, wait=5))
        self.assertEqual(rc, 0, out)
        self.assertIn("stale lock from pid %d (crashed-weekly); taking it" % dead.pid, out)
        self.assertEqual(self.order(), ["be-weekly"])

    def test_the_failure_names_the_queue_and_the_holder(self):
        holder = self.start("hr-weekly", hold=4)
        self.until(lambda: self.holder() == "hr-weekly", "the holder")
        ahead = []
        for n, job in enumerate(["us-weekly", "be-weekly"], 1):
            ahead.append(self.start(job, hold=0.1))
            self.until(lambda n=n: len(self.tickets()) == n, job + "'s ticket")
        late = self.start("at-weekly", wait=1)
        rc, out = self.finish(late)
        self.assertEqual(rc, 1, out)
        self.assertIn("queued for the lock; ahead of us: us-weekly, be-weekly; "
                      "holder: hr-weekly", out)
        # The wait is whole seconds and a loaded machine (the full suite)
        # can take longer than LOCK_WAIT to look once: any count will do.
        self.assertRegex(out, r"FAILED at lock: waited \d+s; ahead of us when we gave up: "
                              r"us-weekly, be-weekly; holder: hr-weekly\n")
        self.assertEqual(len(self.tickets()), 2)  # its own ticket went with it
        for p in [holder] + ahead:
            self.assertEqual(self.finish(p)[0], 0)
        self.assertEqual(self.order(), ["hr-weekly", "us-weekly", "be-weekly"])

    def test_a_lane_wait_names_the_lane_and_since_when(self):
        # 19 November 2026: "holder: history-backfill" did not say it was a
        # backfill lane, nor which of two history runs held it.
        holder = self.start("history-backfill", hold=4)
        self.until(lambda: self.holder() == "history-backfill", "the holder")
        late = self.start("gt-diario-backfill", wait=1, extra={"COLLECT_LANE": "backfill-1"})
        rc, out = self.finish(late)
        self.assertEqual(rc, 1, out)
        self.assertRegex(out, r"holder: history-backfill \(lane backfill-1, since \d\d-\d\d:\d\dZ\)\n")
        self.assertEqual(self.finish(holder)[0], 0)

    def test_a_re_exec_keeps_its_place_and_never_queues(self):
        # Step 2's re-exec: the same PID already holds the lock when the new
        # wrapper starts. A later waiter queues meanwhile; the re-exec must go
        # first, without a ticket of its own.
        reexec = ('mkdir -p "$T/locks"; mkdir "$T/locks/state"; echo $$ > "$T/locks/state/pid"; '
                  'echo us-weekly > "$T/locks/state/job"; '
                  'while [ ! -f "$T/go" ]; do sleep 0.05; done; exec "$0" "$1" us-weekly')
        first = self.start("us-weekly", hold=0.1, argv=[BASH, "-c", reexec, BASH, self.script])
        self.until(lambda: self.holder() == "us-weekly", "the re-exec's lock")
        later = self.start("ie-weekly", hold=0.1)
        self.until(lambda: len(self.tickets()) == 1, "the later job's ticket")
        open(os.path.join(self.tmp, "go"), "w").close()
        rc, out = self.finish(first)
        self.assertEqual(rc, 0, out)
        self.assertNotIn("queued", out)
        self.assertEqual(self.finish(later)[0], 0)
        self.assertEqual(self.order(), ["us-weekly", "ie-weekly"])

    def lane_start(self, job, lane, hold=0.3, wait=30, collect=True):
        """A waiter in a backfill lane, as step 0c sets one up."""
        extra = {"LOCK_SUFFIX": "-" + lane, "LANE_LOCK": "1"}
        if collect:
            extra.update({"COLLECT_LANE": lane, "COLLECT_POOL": "backfill", "COLLECT_LANES": "2"})
        return self.start(job, hold=hold, wait=wait, extra=extra)

    def lane_holder(self, lane):
        try:
            with open(os.path.join(self.tmp, "locks", "state-" + lane, "job")) as h:
                return h.read().strip()
        except OSError:
            return ""

    def test_a_collect_waiter_moves_to_the_lane_that_frees_first(self):
        # 19 November 2026: us-states-ar-backfill queued on backfill-1 behind
        # a four-hour history-backfill and gave up after two hours.
        long1 = self.lane_start("history-backfill", "backfill-1", hold=8, collect=False)
        self.until(lambda: self.lane_holder("backfill-1") == "history-backfill", "lane 1's holder")
        short2 = self.lane_start("sk-export-backfill", "backfill-2", hold=1, collect=False)
        self.until(lambda: self.lane_holder("backfill-2") == "sk-export-backfill", "lane 2's holder")
        waiter = self.lane_start("us-states-ar-backfill", "backfill-1", hold=0.1, wait=20)
        rc, out = self.finish(waiter)
        self.assertEqual(rc, 0, out)
        self.assertIn("lane backfill-1 is busy and lane backfill-2 is free: moving there", out)
        self.assertIn("LANE backfill-2", out)
        self.assertTrue(long1.poll() is None, "the waiter must not have waited out lane 1")
        self.assertEqual(self.finish(short2)[0], 0)
        self.assertEqual(self.finish(long1)[0], 0)

    def test_a_collect_waiter_stays_put_while_every_lane_is_busy(self):
        h1 = self.lane_start("history-backfill", "backfill-1", hold=3, collect=False)
        h2 = self.lane_start("history-backfill-br", "backfill-2", hold=3, collect=False)
        self.until(lambda: self.lane_holder("backfill-1") and self.lane_holder("backfill-2"),
                   "both holders")
        waiter = self.lane_start("gt-diario-backfill", "backfill-2", hold=0.1, wait=1)
        rc, out = self.finish(waiter)
        self.assertEqual(rc, 1, out)
        self.assertNotIn("moving there", out)
        self.assertRegex(out, r"FAILED at lock: waited \d+s; ahead of us when we gave up: none; "
                              r"holder: history-backfill-br \(lane backfill-2, since \d\d-\d\d:\d\dZ\)\n")
        for p in (h1, h2):
            self.assertEqual(self.finish(p)[0], 0)

    def test_backfill_lanes_wait_longer_and_failures_say_why(self):
        with open(os.path.join(ROOT, "tools", "mini_run.sh"), encoding="utf-8") as h:
            src = h.read()
        self.assertIn('[ "$pool" = backfill ] && LOCK_WAIT="${MINI_BACKFILL_LANE_WAIT:-21600}"', src)
        # The DM quotes the reason even before the job's log exists (a lock failure).
        self.assertIn('FAILED_DETAIL="$([ -n "$*" ] && echo "$*"; tail -n 15', src)
        # A collect that failed with nothing staged sends no second DM from its save.
        self.assertIn("the collect phase failed and nothing is staged: no save phase", src)

    def test_the_wrapper_keeps_its_contract(self):
        with open(os.path.join(ROOT, "tools", "mini_run.sh"), encoding="utf-8") as h:
            src = h.read()
        self.assertIn('LOCK_WAIT="${LOCK_WAIT:-7200}"', src)
        self.assertIn("export JOB_TIMEOUT", src)
        self.assertIn('MINI_RUN_FRESH=1 exec bash "$CLONE/tools/mini_run.sh" "$JOB"', src)
        self.assertNotIn("EPOCHREALTIME", src)  # bash 5 only; macOS ships 3.2
        out = subprocess.run([BASH, "-n", os.path.join(ROOT, "tools", "mini_run.sh")],
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)


if __name__ == "__main__":
    unittest.main()
