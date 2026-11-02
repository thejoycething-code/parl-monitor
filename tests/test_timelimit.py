"""tools/timelimit.pl: the time limit kills the job's whole process group.

29 October 2026: the old `perl -e 'alarm shift; exec @ARGV'` killed only the
job's bash; a child it had started kept the pipe into mini_run's tee open and
the runner lock stayed held for nine hours.
"""
import os
import subprocess
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIMELIMIT = os.path.join(ROOT, "tools", "timelimit.pl")


def run(secs, script):
    started = time.time()
    proc = subprocess.run(["perl", TIMELIMIT, str(secs), "bash", "-c", script],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
    return proc.returncode, proc.stdout.decode(), time.time() - started


class TimeLimit(unittest.TestCase):
    def test_a_child_holding_the_pipe_is_killed_too(self):
        # The pipe closes only when every holder is gone, so this returning
        # well inside 60s is the proof.
        rc, out, took = run(1, "sleep 50 & echo started; wait")
        self.assertEqual(rc, 142)
        self.assertIn("started", out)
        self.assertLess(took, 15)

    def test_exit_codes_pass_through(self):
        self.assertEqual(run(10, "exit 3")[0], 3)
        self.assertEqual(run(10, "exit 0")[0], 0)
        self.assertEqual(run(10, "kill -9 $$")[0], 137)

    def test_a_normal_exit_leaves_background_work_alone(self):
        # monday-publish queues deploy-tracker behind itself on purpose.
        marker = os.path.join(ROOT, "data", ".timelimit-test-{0}".format(os.getpid()))
        try:
            rc, _out, _took = run(10, "(sleep 2; touch '{0}') >/dev/null 2>&1 & exit 0".format(marker))
            self.assertEqual(rc, 0)
            time.sleep(3)
            self.assertTrue(os.path.exists(marker))
        finally:
            if os.path.exists(marker):
                os.remove(marker)


if __name__ == "__main__":
    unittest.main()
