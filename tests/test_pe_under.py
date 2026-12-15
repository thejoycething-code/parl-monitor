"""src/pe_under.py: marks under the Relatoría's stamp. The page here is drawn."""
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import pe_nominal, pe_sicr, pe_under  # noqa: E402

try:
    import numpy as np
except ImportError:
    np = None

W, X = 2400, 1500
BARS = {"SI": (0, 20, 50, 70), "NO": (5, 30, 60, 65), "AUS": (10, 24, 38, 44)}      # each kind's strokes


@unittest.skipIf(np is None, "numpy not installed")
class UnderTests(unittest.TestCase):
    def page(self, marks, hidden):
        ink = np.zeros((1700, W), bool)
        cells = []
        for i, m in enumerate(marks):
            y = 100 + 60 * i
            for x in BARS[m]:
                ink[y:y + 20, X + x:X + x + 5] = True
            ink[y + 8:y + 11, X + BARS[m][0]:X + BARS[m][-1]] = True
            cells.append({"bancada": "F", "name_raw": "M {0}, A".format(i), "at": (0, (y + 10) / W),
                          "position": None if i in hidden else m})
        totals = dict({k: 0 for k in pe_sicr.TOTALS}, **{k: marks.count(k) for k in BARS})
        return ink, {"kind": "vote", "cells": cells, "marks_x": [X / W], "totals": totals, "unread": len(hidden)}

    def settle(self, ink, rec):
        with mock.patch.object(pe_nominal, "pixels", return_value=np.where(ink, 0, 255)):
            return pe_under.settle(b"", "p.tiff", rec)

    MARKS = ["SI", "AUS", "NO"] * 6 + ["SI", "AUS"]

    def stamp(self, ink):
        for k in range(0, 130, 23):
            ink[100 + 60 * 18 + k:100 + 60 * 18 + k + 4, X - 40:X + 150] = True
        return ink

    def test_two_marks_under_the_stamp(self):
        ink, rec = self.page(self.MARKS, (18, 19))
        got = self.settle(self.stamp(ink), rec)
        self.assertEqual([c["position"] for c in got["cells"][18:]], ["SI", "AUS"])
        self.assertTrue(pe_sicr.adds_up(got))
        self.assertIsNone(rec["cells"][18]["position"])

    def test_a_kind_with_no_clean_mark_tells_nothing(self):
        ink, rec = self.page(["SI", "NO"] * 9 + ["AUS", "SI"], (18, 19))
        self.assertIsNone(self.settle(self.stamp(ink), rec))

    def test_ink_that_hides_them_tells_nothing(self):
        ink, rec = self.page(self.MARKS, (18, 19))
        ink[100 + 60 * 18 - 20:100 + 60 * 19 + 40, X - 40:X + 150] = True
        self.assertIsNone(self.settle(ink, rec))

    def test_marks_that_are_not_the_ones_lacking_tell_nothing(self):
        ink, rec = self.page(self.MARKS, (18, 19))
        rec["totals"].update(SI=rec["totals"]["SI"] - 1, NO=rec["totals"]["NO"] + 1)
        self.assertEqual(pe_under.lacking(rec), ([18, 19], ["NO", "AUS"]))
        self.assertIsNone(self.settle(ink, rec))

    def test_a_total_not_read_or_too_many_marks_is_no_case(self):
        _, rec = self.page(self.MARKS, (18, 19))
        self.assertIsNone(pe_under.lacking(dict(rec, totals=dict(rec["totals"], LP=None))))
        self.assertIsNone(pe_under.lacking(dict(rec, totals=dict(rec["totals"], SI=9))))
        self.assertIsNone(pe_under.lacking(self.page(self.MARKS, (19,))[1]))
        self.assertIsNone(pe_under.lacking(self.page(self.MARKS, range(14, 20))[1]))


if __name__ == "__main__":
    unittest.main()
