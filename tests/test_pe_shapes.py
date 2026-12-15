"""A vote mark on a rough scan told by its shape (src/pe_shapes.py)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import pe_shapes, pe_sicr  # noqa: E402

try:
    import numpy as np
except ImportError:
    np = None

GLYPHS = {"SI": ("####....#", "#.......#", "####....#", "...#....#", "####....#"),
          "AUS": ("###.#.#.#", "#.#.#.#.#", "###.#.#..", "#.#.#.#.#", "#.#.###.#"),
          "NO": ("#..#.####", "##.#.#..#", "#.##.#..#", "#..#.#..#", "#..#.####")}
MARK_X = 0.2


def scan(marks):
    """A grey page 1,600 wide with one mark a row, each a little off its line
    and speckled, and the cells that go with it."""
    rng = np.random.default_rng(7)
    grey = np.full((1200, 1600), 235.0)
    cells = []
    for i, (glyph, said) in enumerate(marks):
        y = 60 + i * 30
        if glyph:
            art = np.kron(np.array([[c == "#" for c in r] for r in GLYPHS[glyph]]), np.ones((3, 3)))
            dy, dx = int(rng.integers(-3, 4)), int(rng.integers(-4, 5))
            top, left = y - 7 + dy, int(MARK_X * 1600) + dx
            grey[top:top + art.shape[0], left:left + art.shape[1]] -= art * 180
        cells.append({"name_raw": "M{0}, X".format(i), "position": said, "bancada": "AP", "at": (0, y / 1600)})
    grey += rng.normal(0, 12, grey.shape)
    return np.clip(grey, 0, 255), {"kind": "vote", "cells": cells, "marks_x": [MARK_X, None, None]}


@unittest.skipIf(np is None, "numpy not installed")
class ShapeTests(unittest.TestCase):
    KNOWN = [("SI", "SI")] * 6 + [("AUS", "AUS")] * 5

    def test_a_mark_in_doubt_is_the_one_it_matches(self):
        grey, rec = scan(self.KNOWN + [("SI", None), ("AUS", None), ("SI", "SR")])
        self.assertEqual(pe_shapes.marks(grey, rec, [{13: "SI"}]), {11: "SI", 12: "AUS", 13: "SI"})

    def test_what_has_nothing_to_be_compared_with_is_left(self):
        grey, rec = scan(self.KNOWN + [("NO", None), (None, None)])
        self.assertEqual(pe_shapes.marks(grey, rec, []), {})            # no 'NO' known; an empty row
        grey, rec = scan(self.KNOWN + [("SI", "SUS")])
        self.assertEqual(pe_shapes.marks(grey, rec, [{11: "AUS"}]), {})  # 'SI' is what no reading said
        grey, rec = scan([("SI", "SI")] * 6 + [("SI", None)])
        self.assertEqual(pe_shapes.marks(grey, rec, []), {})            # one kind of mark only

    def test_nothing_without_the_pixels(self):
        _, rec = scan(self.KNOWN + [("SI", None)])
        self.assertEqual(pe_shapes.marks(None, rec, []), {})
        self.assertEqual(pe_shapes.marks(np.zeros((9, 9)), dict(rec, marks_x=None), []), {})

    def test_the_printed_totals_still_decide(self):
        grey, rec = scan(self.KNOWN + [("SI", None)])
        real, sizes = pe_shapes.pe_nominal.pixels, pe_sicr.SIZES
        pe_shapes.pe_nominal.pixels, pe_sicr.SIZES = (lambda data, name: grey), sizes + (12,)
        try:
            page = dict(rec, record=None, date=None, time=None, unread=1, head=[])
            right = dict(page, totals={"SI": 7, "AUS": 5})
            got = pe_shapes.settle(b"", "p.png", right, [], [])
            self.assertEqual((got["cells"][11]["position"], got["unread"]), ("SI", 0))
            for totals in ({"SI": 6, "AUS": 6}, {"SI": None, "AUS": 5}, {"SI": 6, "AUS": 5, "SR": 1}):
                self.assertIsNone(pe_shapes.settle(b"", "p.png", dict(page, totals=totals), [], []), totals)
        finally:
            pe_shapes.pe_nominal.pixels, pe_sicr.SIZES = real, sizes


if __name__ == "__main__":
    unittest.main()
