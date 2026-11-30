"""tools/timelimit.pl lets a publish in flight finish (13 November 2026:
sp-weekly was stopped mid-publish and its manifest went live without its
sidecar, so every later publish refused)."""

import os
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIMIT = os.path.join(ROOT, "tools", "timelimit.pl")


def job(guard, hold, after=0.0):
    """A job that holds the guard for `hold` seconds, releases it, then runs on."""
    code = ("import os,sys,time\n"
            "g=sys.argv[1]\n"
            "open(g,'w').write(str(os.getpid()))\n"
            "time.sleep(float(sys.argv[2]))\n"
            "os.remove(g)\n"
            "time.sleep(float(sys.argv[3]))\n")
    return [sys.executable, "-c", code, guard, str(hold), str(after)]


class GuardTests(unittest.TestCase):
    def run_limit(self, secs, cmd, guard, grace="20"):
        started = time.time()
        out = subprocess.run(["perl", LIMIT, str(secs)] + cmd, capture_output=True, text=True,
                             env={**os.environ, "PUBLISH_GUARD": guard, "PUBLISH_GRACE": grace})
        return out.returncode, time.time() - started, out.stderr

    def setUp(self):
        self.guard = os.path.join(tempfile.mkdtemp(), "publishing-x")

    def test_a_publish_in_flight_finishes_and_the_job_keeps_its_exit(self):
        rc, took, err = self.run_limit(1, job(self.guard, 3), self.guard)
        self.assertEqual(rc, 0)
        self.assertGreaterEqual(took, 3)
        self.assertIn("a publish is in flight", err)

    def test_after_the_publish_an_overrunning_job_is_stopped(self):
        rc, took, _ = self.run_limit(1, job(self.guard, 2, after=30), self.guard)
        self.assertEqual(rc, 142)
        # By design this takes about 18 s: the 1 s limit, the publish (polled
        # every 2 s), 10 s for the job to finish on its own, then TERM and
        # KILL 5 s apart. Left alone the job would end at about 32 s, so
        # under 28 s still proves it was stopped. The old bound of 20 failed
        # the deploy-tracker gate at 20.07 s on a busy Mini (22 November 2026).
        self.assertLess(took, 28)

    def test_no_guard_stops_at_the_limit(self):
        rc, took, _ = self.run_limit(1, [sys.executable, "-c", "import time; time.sleep(30)"], self.guard)
        self.assertEqual(rc, 142)
        self.assertLess(took, 10)

    def test_a_stale_guard_of_a_dead_process_is_ignored(self):
        with open(self.guard, "w") as h:
            h.write("999999")
        rc, took, err = self.run_limit(1, [sys.executable, "-c", "import time; time.sleep(30)"], self.guard)
        self.assertEqual(rc, 142)
        self.assertLess(took, 10)
        self.assertNotIn("in flight", err)

    def test_the_grace_is_bounded(self):
        rc, took, _ = self.run_limit(1, job(self.guard, 60), self.guard, grace="2")
        self.assertEqual(rc, 142)
        self.assertLess(took, 15)


class PublisherTests(unittest.TestCase):
    def test_both_publishers_hold_the_guard(self):
        for tool in ("db_state.py", "raw_state.py"):
            src = open(os.path.join(ROOT, "tools", tool), encoding="utf-8").read()
            # push() may take arguments (raw_state's --only, PR 786).
            self.assertRegex(src, r"with publish_guard\(\):\n {12}return push\(", tool)
        runner = open(os.path.join(ROOT, "tools", "mini_run.sh"), encoding="utf-8").read()
        self.assertLess(runner.index('export PUBLISH_GUARD='), runner.index("perl tools/timelimit.pl"))


if __name__ == "__main__":
    unittest.main()
