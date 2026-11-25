"""The jobs status feed for Chris's COS (tools/status_feed.py, docs/status-feed.md; 22 November 2026)."""

import datetime
import os
import plistlib
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]

import status_feed as sf  # noqa: E402

UTC = datetime.timezone.utc


def T(s):
    return datetime.datetime.fromisoformat(s).replace(tzinfo=UTC)


def plist(d, job, slots, program="/x/tools/mini_run.sh"):
    with open(os.path.join(d, sf.PREFIX + job + ".plist"), "wb") as h:
        plistlib.dump({"Label": sf.PREFIX + job, "ProgramArguments": ["/bin/bash", program, job],
                       "StartCalendarInterval": slots}, h)


class FeedTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        plist(self.d, "alerts", [{"Weekday": 1, "Hour": 7, "Minute": 20}])
        plist(self.d, "sunday-pull", [{"Weekday": 0, "Hour": 2, "Minute": 0}])
        plist(self.d, "monthly", [{"Day": 10, "Hour": 9, "Minute": 0}])
        plist(self.d, "relay", [{"Hour": 1, "Minute": 0}], program="/x/tools/hudoc_relay.sh")
        self.sched = sf.schedules(self.d)

    def test_only_mini_run_jobs_are_scheduled_jobs(self):
        self.assertEqual(sorted(self.sched), ["alerts", "monthly", "sunday-pull"])

    def test_last_slot_in_london_time(self):
        # Monday 23 November 2026 07:20 London = 07:20 UTC (GMT)
        self.assertEqual(sf.last_slot(self.sched["alerts"], T("2026-11-23T09:00:00")), T("2026-11-23T07:20:00"))
        self.assertEqual(sf.last_slot(self.sched["alerts"], T("2026-11-23T07:00:00")), T("2026-11-16T07:20:00"))
        # In summer 02:00 London is 01:00 UTC
        self.assertEqual(sf.last_slot(self.sched["sunday-pull"], T("2026-07-06T00:00:00")), T("2026-07-05T01:00:00"))
        self.assertEqual(sf.last_slot(self.sched["monthly"], T("2026-11-22T12:00:00")), T("2026-11-10T09:00:00"))

    def test_statuses(self):
        now = T("2026-11-23T10:00:00")
        runs = [("alerts", T("2026-11-23T07:20:05"), "ok", ["  [gap] x"]),
                ("sunday-pull", T("2026-11-22T02:00:01"), "FAILED at collect: boom", []),
                ("hand-job", T("2026-11-20T10:00:00"), "ok", [])]
        rows = {r["job"]: r for r in sf.job_rows(runs, self.sched, now)}
        self.assertEqual(rows["alerts"]["status"], "ok")
        self.assertEqual(rows["alerts"]["last_gaps"], 1)
        self.assertEqual(rows["sunday-pull"]["status"], "failed")
        self.assertEqual(rows["monthly"]["status"], "missed")
        self.assertFalse(rows["hand-job"]["scheduled"])

    def test_within_grace_is_not_missed(self):
        rows = {r["job"]: r for r in sf.job_rows([], self.sched, T("2026-11-23T08:00:00"))}
        self.assertNotEqual(rows["alerts"]["status"], "missed")

    def test_the_feed_never_raises_and_says_what_it_could_not_read(self):
        feed = sf.build(T("2026-11-23T10:00:00"), os.path.join(self.d, "no-logs"),
                        os.path.join(self.d, "no.db"), os.path.join(self.d, "no-state.json"), plist_dir=self.d)
        self.assertEqual(feed["schema"], 1)
        self.assertTrue(feed["errors"])
        self.assertIn("missed", feed["summary"]["by_status"])

    def test_the_health_job_writes_the_feed_before_the_dm_and_never_fails_on_it(self):
        text = open(os.path.join(ROOT, "jobs", "health.sh"), encoding="utf-8").read()
        self.assertLess(text.index("tools/status_feed.py"), text.index("tools/health_summary.py --dm"))
        self.assertIn('python3 tools/status_feed.py || echo', text)


if __name__ == "__main__":
    unittest.main()
