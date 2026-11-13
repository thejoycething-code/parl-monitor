"""The 13 November 2026 Australia gap fixes: the history plan reads the 46th
and 47th Parliaments' House days and NSW back to 2010 (tools/au_nsw_history.py)."""

import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import history_plans  # noqa: E402
import au_nsw_history  # noqa: E402
import au_states  # noqa: E402


def au_votes():
    return [p for p in history_plans.VOTES if p.cc == "au" and p.kind == "votes"][0]


class PlanTests(unittest.TestCase):
    def test_the_house_of_the_46th_and_47th_is_read_first(self):
        periods = au_votes().periods
        self.assertEqual([p.label for p in periods[:2]], ["47-house", "46-house"])
        argv = periods[0].argv
        self.assertIn("--chamber", argv)
        self.assertEqual(argv[argv.index("--chamber") + 1], "house")
        self.assertNotIn("--refill", argv)            # never read: no short days to refill

    def test_nsw_years_reach_2010(self):
        labels = [p.label for p in au_votes().periods if p.label.startswith("nsw-")]
        self.assertEqual(labels[-1], "nsw-2010")
        self.assertIn("api.parliament.nsw.gov.au", au_votes().hosts)


class NswHistoryTests(unittest.TestCase):
    def test_reads_only_the_year_asked_and_exits_3_on_gaps(self):
        seen = {}

        def fake_pull(conn, client, today, tax, budget, years):
            seen["years"] = years
            return 0, 0, 0, 0, 1

        real_pull, real_client = au_states.pull_nsw, au_states.make_client
        au_states.pull_nsw, au_states.make_client = fake_pull, lambda raw_dir=None: object()
        try:
            with tempfile.TemporaryDirectory() as d:
                rc = au_nsw_history.main(["--year", "2019", "--db", os.path.join(d, "s.db"),
                                          "--date", "2026-11-13"])
        finally:
            au_states.pull_nsw, au_states.make_client = real_pull, real_client
        self.assertEqual(seen["years"], [2019])
        self.assertEqual(rc, 3)


if __name__ == "__main__":
    unittest.main()
