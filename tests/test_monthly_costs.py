"""H4: the monthly cost lines in the health DM (22 November 2026)."""

import datetime
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]

import health_summary as hs  # noqa: E402

UTC = datetime.timezone.utc


class MonthlyCostTests(unittest.TestCase):
    def test_once_a_month_one_line_each_and_never_raises(self):
        marker = tempfile.mkdtemp()
        now = datetime.datetime(2026, 12, 1, 7, 30, tzinfo=UTC)
        mins = [(datetime.datetime(2026, 11, 10, tzinfo=UTC), "workflow_dispatch", 12.0),
                (datetime.datetime(2026, 11, 20, tzinfo=UTC), "workflow_dispatch", 8.0),
                (datetime.datetime(2026, 10, 20, tzinfo=UTC), "workflow_dispatch", 99.0)]
        http = lambda url, headers: {"deployments": [{"state": "READY"}, {"state": "ERROR"}]}   # noqa: E731
        with mock.patch.dict(os.environ, {"VERCEL_TOKEN": "t"}):
            out = hs.monthly_cost_lines(now, db_path="/nonexistent.db", marker_dir=marker, minutes=mins,
                                        http=http, pg_size=lambda: 2_500_000_000)
        text = "\n".join(out)
        self.assertIn("November 2026", text)
        self.assertIn("GitHub Actions: 20 minutes", text)
        self.assertIn("Supabase (the MCP copy): 2.50 GB", text)
        self.assertIn("Vercel: 2 deployment(s) of the staff site, 1 failed", text)
        self.assertIn("Meta Ad Library token", text)
        self.assertIn("X: not read", text)
        self.assertEqual(hs.monthly_cost_lines(now, marker_dir=marker), [])


if __name__ == "__main__":
    unittest.main()
