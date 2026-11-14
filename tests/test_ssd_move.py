"""Moving ~/runner to the external SSD (14 November 2026): the pause that
holds every job's lock, and the watch that DMs when the SSD is missing."""

import os
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import ssd_watch  # noqa: E402


class PauseTests(unittest.TestCase):
    def setUp(self):
        self.runner = tempfile.mkdtemp()
        self.addCleanup(self.resume)
        self.env = dict(os.environ, RUNNER_HOME=self.runner)

    def pause(self, *args):
        return subprocess.run(["bash", os.path.join(ROOT, "tools", "mini_pause.sh")] + list(args),
                              env=self.env, capture_output=True, text=True, timeout=60)

    def resume(self):
        self.pause("resume")

    def test_pause_holds_every_lock_and_resume_lets_go(self):
        r = self.pause("pause", "5")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("paused: every lock is held", r.stdout)
        locks = os.path.join(self.runner, "locks")
        held = sorted(n for n in os.listdir(locks) if n.startswith("state"))
        self.assertIn("state", held)
        self.assertIn("state-judge", held)
        self.assertIn("state-collect-2", held)
        self.assertIn("state-backfill-2", held)
        pid = open(os.path.join(locks, "pause.pid")).read().strip()
        os.kill(int(pid), 0)                                  # a live holder
        self.assertEqual(open(os.path.join(locks, "state", "pid")).read().strip(), pid)
        self.assertIn("held by the pause", self.pause("status").stdout)
        r = self.pause("resume")
        self.assertIn("resumed", r.stdout)
        self.assertFalse([n for n in os.listdir(locks) if n.startswith("state")])

    def test_a_running_job_is_waited_for_never_taken(self):
        locks = os.path.join(self.runner, "locks", "state")
        os.makedirs(locks)
        job = subprocess.Popen(["sleep", "30"])
        self.addCleanup(job.kill)
        with open(os.path.join(locks, "pid"), "w") as h:
            h.write("%d\n" % job.pid)
        with open(os.path.join(locks, "job"), "w") as h:
            h.write("fr-weekly\n")
        start = time.time()
        r = self.pause("pause", "1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("waiting for state (fr-weekly", r.stdout)
        self.assertEqual(open(os.path.join(locks, "pid")).read().strip(), str(job.pid))
        self.assertLess(time.time() - start, 30)


class WatchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.runner = os.path.join(self.tmp, "runner")
        self.state = os.path.join(self.tmp, "state")
        os.makedirs(self.state)
        with open(os.path.join(self.state, "ssd-watch.env"), "w") as h:
            h.write("SLACK_BOT_TOKEN=xoxb-t\nSLACK_DM_USER_ID=U1\n")
        self.sent = []

    def post(self, body):
        self.sent.append(body)
        return {"ok": True}

    def check(self, now):
        return ssd_watch.check(self.runner, self.state, now=now, post=self.post, log=lambda *a: None)

    def test_missing_dms_once_then_every_six_hours_and_says_when_back(self):
        t = 1794700000
        self.assertEqual(self.check(t), 1)
        self.assertEqual(self.check(t + 600), 1)
        self.assertEqual(len(self.sent), 1)
        self.assertIn("not reachable", self.sent[0]["text"])
        self.assertEqual(self.sent[0]["channel"], "U1")
        os.utime(os.path.join(self.state, "ssd-missing"), (t, t))
        self.check(t + 7 * 3600)
        self.assertEqual(len(self.sent), 2)
        os.makedirs(os.path.join(self.runner, "parl-monitor", "tools"))
        open(os.path.join(self.runner, "parl-monitor", "tools", "mini_run.sh"), "w").close()
        self.assertEqual(self.check(t + 8 * 3600), 0)
        self.assertIn("back", self.sent[-1]["text"])
        self.assertEqual(self.check(t + 9 * 3600), 0)
        self.assertEqual(len(self.sent), 3)

    def test_the_plist_runs_the_internal_copy(self):
        plist = open(os.path.join(ROOT, "ops", "launchd",
                                  "net.citizengo.parlmonitor.ssd-watch.plist")).read()
        self.assertIn("Library/Application Support/parl-monitor/ssd_watch.py", plist)
        self.assertNotIn("/runner/", plist)


class MoveScriptTests(unittest.TestCase):
    def test_parses_and_refuses_to_run_from_inside_the_runner(self):
        path = os.path.join(ROOT, "tools", "move_runner_to_ssd.sh")
        self.assertEqual(subprocess.run(["bash", "-n", path]).returncode, 0)
        src = open(path).read()
        self.assertIn("mini_pause.sh pause first", src)
        self.assertIn('mv "$HOME_RUNNER" "$OLD"', src)
        self.assertNotIn("rm -rf", src)                     # nothing is deleted


if __name__ == "__main__":
    unittest.main()
