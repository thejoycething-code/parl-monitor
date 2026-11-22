"""The EU same-day second pass (jobs/eu-second-pass.sh, 25 October 2026: Chris,
"Add a same-day second pass for the EU"): it re-runs the EU reads only when
today's EU weekly log records a refusal or a failed read. Dry runs, no network."""
import os
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JOB = os.path.join(ROOT, "jobs", "eu-second-pass.sh")


def run(log_text, today=True):
    with tempfile.TemporaryDirectory() as tmp:
        log = os.path.join(tmp, "eu-weekly.last")
        if log_text is not None:
            with open(log, "w", encoding="utf-8") as fh:
                fh.write(log_text)
            if not today:
                os.utime(log, (0, 0))
        env = dict(os.environ, EU_SECOND_PASS_LOG=log, EU_SECOND_PASS_DRY="1")
        out = subprocess.run(["bash", JOB], env=env, capture_output=True, text=True, timeout=30)
        return out.returncode, out.stdout


class DecisionTests(unittest.TestCase):
    def test_a_refused_morning_is_retried(self):
        rc, out = run("  RobotsRefused: robots.txt for data.europarl.europa.eu answered HTTP 429; host skipped this run\n")
        self.assertEqual(rc, 0)
        self.assertIn("was refused or failed a read", out)
        self.assertIn("dry run", out)

    def test_a_failed_declarations_read_is_retried(self):
        rc, out = run("  [gap] member-intel eu: fetch failed after 2 attempt(s) ... (HTTP 500)\n")
        self.assertIn("was refused or failed a read", out)

    def test_a_clean_morning_asks_nothing(self):
        rc, out = run("EU: 527 vote(s) name a text; 527 read\n")
        self.assertEqual(rc, 0)
        self.assertIn("was not refused; nothing to retry", out)

    def test_no_run_today_asks_nothing(self):
        self.assertIn("no EU weekly log from today", run("RobotsRefused\n", today=False)[1])
        self.assertIn("no EU weekly log from today", run(None)[1])

    def test_the_plist_is_saturday_after_the_weekly(self):
        with open(os.path.join(ROOT, "ops", "launchd", "net.citizengo.parlmonitor.eu-second-pass.plist"),
                  encoding="utf-8") as fh:
            plist = fh.read()
        self.assertIn("<string>eu-second-pass</string>", plist)
        self.assertIn("<key>Weekday</key><integer>6</integer><key>Hour</key><integer>17</integer>", plist)


if __name__ == "__main__":
    unittest.main()
