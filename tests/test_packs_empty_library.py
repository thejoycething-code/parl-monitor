"""The empty debate-pack library of an edition with no pack yet (23 October
2026: Chris, 'source the data where we are short')."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


class EmptyPackLibraryTests(unittest.TestCase):
    """An edition with no pack yet still gets its library page, saying what
    makes one (23 October 2026)."""

    def test_empty_library_names_the_trigger(self):
        from src import country_pages as cp
        page = cp.packs_library("fr", [])
        self.assertNotIn(cp.EMPTY_UK, page)
        self.assertIn("No debate pack yet for France", page)
        self.assertIn("next 56 days", page)

    def test_no_note_where_no_weekly_makes_packs(self):
        from src import country_pages as cp
        self.assertIsNone(cp.empty_library_note("latam"))



if __name__ == "__main__":
    unittest.main()
