"""5CA Comments cells capped to what a sheet can hold (src/fca_cells.py)."""

import os
import tempfile
import unittest

from src import fca_cells


class Cap(unittest.TestCase):
    def test_short_cell_unchanged(self):
        self.assertEqual(fca_cells.cap("a | b"), "a | b")

    def test_keeps_whole_items_in_order_and_counts_the_rest(self):
        items = ["FLAG"] + ["2026-11-{0:02d} VOTE: {1}".format(i, "x" * 80) for i in range(30, 0, -1)]
        out = fca_cells.cap(" | ".join(items), limit=500)
        self.assertTrue(out.startswith("FLAG | 2026-11-30 VOTE"))
        kept = out.split(" | ")[:-1]
        self.assertEqual(kept, items[:len(kept)])
        self.assertTrue(out.endswith("more items: the full record is on the member's profile"))
        self.assertIn("+{0} more".format(len(items) - len(kept)), out)
        self.assertLess(len(out), 600)

    def test_one_huge_item_is_cut(self):
        out = fca_cells.cap("word " * 1000, limit=100)
        self.assertLessEqual(len(out), 100)

    def test_compact_csv(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x-5ca.csv")
            with open(p, "w", encoding="utf-8") as h:
                h.write('Decision-Maker,Comments\n"A","{0}"\n"B","short"\n'.format(" | ".join(["e" * 50] * 100)))
            self.assertGreater(fca_cells.compact_csv(p, limit=200), 0)
            self.assertEqual(fca_cells.compact_csv(p, limit=200), 0)        # already capped
            text = open(p, encoding="utf-8").read()
            self.assertIn("short", text)
            self.assertIn("more items", text)


if __name__ == "__main__":
    unittest.main()
