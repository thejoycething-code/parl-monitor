"""H1 job grid and H5 effort versus yield (22 November 2026)."""

import datetime
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]

from src import jobs_page  # noqa: E402
import status_feed  # noqa: E402

UTC = datetime.timezone.utc


class JobsPageTests(unittest.TestCase):
    def test_spans_and_seconds(self):
        lines = ["2026-11-20T01:00:00Z mini_run pl-weekly (ref abc)",
                 "  collecting",
                 "2026-11-20T01:00:05Z mini_run pl-weekly (ref abc)",
                 "2026-11-20T01:30:00Z mini_run pl-weekly done",
                 "2026-11-20T02:00:00Z mini_run de-weekly (ref x)"]
        self.assertEqual(jobs_page.run_spans(lines), [("pl-weekly", datetime.datetime(2026, 11, 20, 1, tzinfo=UTC), 1800.0)])
        logs = tempfile.mkdtemp()
        with open(os.path.join(logs, "pl-weekly.log"), "w") as h:
            h.write("\n".join(lines))
        got = jobs_page.job_seconds(logs, datetime.datetime(2026, 11, 22, tzinfo=UTC))
        self.assertEqual(got, {"pl-weekly": 1800.0})

    def test_edition_lines_count_above_reference(self):
        text = ("# X\n\n## Do this week\n\n1. Brief\n\n> **BIG DATE** · x\n\n| When | Where | What | Issue |\n|---|---|---|---|\n"
                "| Mon | SEJM | a | b |\n\n## Reference\n\n| Bill | x |\n|---|---|\n| 1 | 2 |\n")
        self.assertEqual(jobs_page.edition_lines(text), 3)

    def test_effort_rows_and_page(self):
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "pl-monitor-2026-11-15.md"), "w") as h:
            h.write("- a\n- b\n")
        rows = jobs_page.effort_rows({"pl-weekly": 7200 * 4}, jobs_page.yields(d, datetime.date(2026, 11, 22)))
        pl = next(r for r in rows if r["edition"] == "pl-monitor")
        self.assertEqual(pl["label"], "Poland")
        self.assertAlmostEqual(pl["hours_week"], 2.0)
        status = {"generated_at": "2026-11-23T06:45:00+00:00", "summary": {"headline": "1 item(s) need attention"},
                  "jobs": [{"job": "pl-weekly", "status": "failed", "last_outcome": "FAILED at collect: timeout",
                            "last_run": "2026-11-22T01:00:00+00:00", "next_slot": "2026-11-29T01:00:00+00:00"},
                           {"job": "alerts", "status": "ok", "last_run": "2026-11-22T12:00:00+00:00"}]}
        page = jobs_page.render(status, rows)
        self.assertIn("FAILED at collect: timeout", page)
        self.assertIn('class="jb-t r"', page)
        self.assertLess(page.index("pl-weekly"), page.index(">alerts<"))
        self.assertIn("Effort versus yield", page)

    def test_next_slot(self):
        slots = [{"Weekday": 1, "Hour": 6, "Minute": 45}]
        now = datetime.datetime(2026, 11, 22, 22, 0, tzinfo=UTC)          # a Sunday
        self.assertEqual(status_feed.next_slot(slots, now), datetime.datetime(2026, 11, 23, 6, 45, tzinfo=UTC))


if __name__ == "__main__":
    unittest.main()
