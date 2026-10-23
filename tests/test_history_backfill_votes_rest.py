"""Votes plans for the rest of the needs-code list (23 October 2026: Chris,
"backfill everyone back to 2010")."""

import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import history_plans  # noqa: E402


class SwissBusinessesTests(unittest.TestCase):
    def test_an_earlier_period_reads_its_businesses_whole(self):
        import ch_rollcalls as ch
        import sqlite3
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE ch_businesses (modified TEXT)")
        conn.execute("INSERT INTO ch_businesses VALUES ('2026-10-20T00:00:00')")
        urls = []
        with mock.patch.object(ch, "fetch_all", side_effect=lambda c, url, slug: urls.append(url) or []), \
                mock.patch.object(ch, "_pair", return_value=[]):
            try:
                ch.pull_businesses(conn, None, None, "2026-10-23", 49, full=True)
            except Exception:                           # noqa: BLE001 - only the query matters
                pass
        self.assertIn("SubmissionLegislativePeriod eq 49", urls[0].replace("%20", " "))
        src = open(os.path.join(ROOT, "tools", "ch_rollcalls.py"), encoding="utf-8").read()
        self.assertIn("full=int(args.period) != CURRENT_PERIOD", src)


class PlanStatusTests(unittest.TestCase):
    def test_statuses(self):
        p = history_plans.all_plans()
        self.assertEqual(p[("mx", "votes")].status, "na")         # never a GitHub dispatch
        self.assertEqual(p[("co", "votes")].status, "na")
        self.assertEqual(p[("do", "votes")].status, "ready")
        self.assertEqual(p[("sv", "votes")].status, "ready")
        self.assertNotIn("--no-businesses", p[("ch", "votes")].periods[0].argv)
        self.assertEqual(p[("ch", "questions")].status, "ready")


if __name__ == "__main__":
    unittest.main()
