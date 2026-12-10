"""Austria's Bundesgesetzblatt plan: the years past the RIS reader's 10-page
cap are read as two halves that join without a gap (10 December 2026)."""
import datetime
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import history_plans as hp  # noqa: E402


class AtBgblTests(unittest.TestCase):
    def setUp(self):
        self.by = {p.label: p for p in hp.at_bgbl_periods()}

    def test_busy_years_are_halves(self):
        for y in hp.AT_BGBL_BUSY:
            self.assertNotIn(str(y), self.by)
            self.assertIn("{0}-h1".format(y), self.by)
            self.assertIn("{0}-h2".format(y), self.by)
        self.assertIn("2019", self.by)        # done already; its label must not change

    def test_every_search_window_reaches_its_start(self):
        for p in self.by.values():
            if not p.end:
                continue
            argv = list(p.argv)
            upto = datetime.date.fromisoformat(argv[argv.index("--date") + 1])
            days = int(argv[argv.index("--window-days") + 1])
            self.assertLessEqual((upto - datetime.timedelta(days=days)).isoformat(), p.start, p.label)
            self.assertEqual(upto.isoformat(), p.end)

    def test_plan_uses_them(self):
        plan = [p for p in hp.OTHER if (p.cc, p.kind) == ("at", "secondary")]
        self.assertEqual([x.label for x in plan[0].periods], [p.label for p in hp.at_bgbl_periods()])


if __name__ == "__main__":
    unittest.main()
