"""tools/timed_step.py: a step has a cap, a name in the log, and never eats the later steps' time."""
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import timed_step as ts  # noqa: E402

TOOL = os.path.join(ROOT, "tools", "timed_step.py")


def run(*args, **env):
    full = {k: v for k, v in os.environ.items() if k not in ("JOB_T0", "JOB_TIMEOUT")}
    full.update(env)
    return subprocess.run([sys.executable, TOOL] + list(args), env=full, capture_output=True, text=True)


class TestEffectiveCap(unittest.TestCase):
    def test_cap_alone_without_a_clock(self):
        self.assertEqual(ts.effective_cap(300, 100, t0=None, limit=None), 300)

    def test_later_steps_time_is_kept(self):
        self.assertEqual(ts.effective_cap(300, 600, now=1000, t0=0, limit=3600), 300)
        self.assertEqual(ts.effective_cap(300, 600, now=3000, t0=0, limit=3600), 0)
        self.assertEqual(ts.effective_cap(900, 600, now=2800, t0=0, limit=3600), 200)


class TestRun(unittest.TestCase):
    def test_reports_time_and_passes_exit_through(self):
        out = run("ok-step", "20", "--", "true")
        self.assertEqual(out.returncode, 0)
        self.assertIn("[step] ok-step:", out.stdout)
        out = run("bad-step", "20", "--", "sh", "-c", "exit 3")
        self.assertEqual(out.returncode, 3)
        self.assertIn("(exit 3)", out.stdout)

    def test_cap_stops_a_slow_step(self):
        out = run("slow", "1", "--", "sleep", "30", TIMED_STEP_MIN_S="0.5")
        self.assertEqual(out.returncode, 124)
        self.assertIn("[gap] slow: stopped at", out.stdout)

    def test_keep_option_still_runs_the_command(self):
        # 29 November 2026: --keep after the positionals was swallowed into the
        # command and every cl-weekly step failed with "No such file: --keep".
        out = run("kept", "20", "--keep", "5", "--", "sh", "-c", "echo hello")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("hello", out.stdout)
        self.assertIn("[step] kept:", out.stdout)

    def test_skips_when_no_time_is_left(self):
        out = run("late", "300", "--keep", "100", "--", "true", JOB_T0="0", JOB_TIMEOUT="3600")
        self.assertEqual(out.returncode, 124)
        self.assertIn("[gap] late: skipped", out.stdout)


if __name__ == "__main__":
    unittest.main()
