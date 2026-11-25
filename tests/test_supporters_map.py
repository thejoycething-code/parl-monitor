"""CitizenGO supporters on the tracker's seat map (src/constituencies.py),
marketable and not told apart (Chris, 22 November 2026)."""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import constituencies as cs  # noqa: E402
import pressure_map as pm  # noqa: E402

DV = {"stormont": [], "holyrood": [], "senedd": []}
DEV = {"hol": {}, "sen": {}, "reg": {}}


def seats():
    return {"E1": {"n": "Ynys Môn", "s": "ynys-mon"}, "E2": {"n": "St Albans", "s": "st-albans"}}


class SupportersMapTests(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "s.csv")

    def test_each_seat_gets_all_marketable_and_not(self):
        pm.store({"Ynys Mon": 400, "St. Albans": 120}, "t", "2026-11-28", self.path,
                 {"Ynys Mon": 300, "St. Albans": 118})
        got = cs.add_supporters(seats(), self.path)
        self.assertEqual(got["E1"]["sup"], [400, 300, 100, False])
        self.assertEqual(got["E2"]["sup"], [120, 118, 0, False])          # 2 not marketable: shown as fewer than 5
        page = cs.index_page([], DV, [], [], got, DEV)
        self.assertIn('<button data-c="sup">Supporters</button>', page)
        self.assertIn('<button data-s="mk">Marketable</button><button data-s="nm">Not marketable</button>', page)
        self.assertIn("marketable ones are those a UK send reaches", page)
        self.assertNotIn("—", page.split("<script")[0])

    def test_projected_figures_are_marked_as_projected(self):
        pm.store({"Ynys Mon": 400, "St. Albans": 100}, "t", "2026-11-28", self.path,
                 {"Ynys Mon": 300, "St. Albans": 50}, {"all": 1000, "marketable": 700})
        got = cs.add_supporters(seats(), self.path)
        self.assertEqual(got["E1"]["sup"], [800, 600, 200, True])
        self.assertEqual(got["E2"]["sup"], [200, 100, 100, True])
        page = cs.index_page([], DV, [], [], got, DEV)
        self.assertIn("Figures are projected: supporters with no usable postcode", page)
        self.assertIn("Projected: those with no usable postcode shared out in proportion", page)

    def test_without_marketable_there_is_no_split_and_without_counts_no_mode(self):
        pm.store({"Ynys Mon": 400}, "t", "2026-11-28", self.path)
        got = cs.add_supporters(seats(), self.path)
        self.assertEqual(got["E1"]["sup"], [400, None, None, False])
        page = cs.index_page([], DV, [], [], got, DEV)
        self.assertIn('data-c="sup"', page)
        self.assertNotIn('data-s="mk"', page)
        bare = cs.add_supporters(seats(), os.path.join(tempfile.mkdtemp(), "none.csv"))
        self.assertNotIn('data-c="sup"', cs.index_page([], DV, [], [], bare, DEV))


if __name__ == "__main__":
    unittest.main()
