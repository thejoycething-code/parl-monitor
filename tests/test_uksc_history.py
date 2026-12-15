"""tools/pull_judgments.py --years: the walk of each year's case numbers."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import pull_judgments as pj  # noqa: E402


class WalkTests(unittest.TestCase):
    def test_year_range(self):
        self.assertEqual(pj.year_range("2009-2011"), [2009, 2010, 2011])
        self.assertEqual(pj.year_range("2015"), [2015])
        with self.assertRaises(ValueError):
            pj.year_range("x")

    def test_walk_stops_after_a_run_of_misses_and_skips_held(self):
        found = {"UKSC/2018/0003", "UKSC/2018/0050", "UKSC/2018/0200"}
        asked = []

        def fetch(cid):
            asked.append(cid)
            return "page" if cid in found else None
        got = [c for c, _ in pj.walk_ids(2018, {"UKSC/2018/0050"}, fetch)]
        self.assertEqual(got, ["UKSC/2018/0003", "UKSC/2018/0200"])
        self.assertNotIn("UKSC/2018/0050", asked)
        self.assertEqual(asked[-1], "UKSC/2018/{0:04d}".format(200 + pj.WALK_MISSES))


if __name__ == "__main__":
    unittest.main()
