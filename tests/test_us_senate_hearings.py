"""tools/us_senate_hearings.py: Senate hearings and witnesses from GovInfo (Chris, 24 November 2026)."""
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, filter as filt, us_store  # noqa: E402
import us_schedule  # noqa: E402
import us_senate_hearings as tool  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "govinfo")


def mods(pkg):
    with open(os.path.join(FIX, "govinfo-{0}-mods.xml".format(pkg)), "rb") as fh:
        return tool.parse_mods(fh.read(), pkg)


class ParseTests(unittest.TestCase):
    def test_witnesses_with_roles_at_the_top(self):
        h = mods("CHRG-119shrg64395")
        self.assertEqual(h["title"], "Liability or Deniability? Platform Power as Section 230 Turns 30")
        self.assertEqual((h["date"], h["committee"], h["code"]), ("2026-03-18", "Commerce, Science, and Transportation", "SSCM"))
        self.assertEqual(h["witnesses"][0]["name"], "Daphne Keller")
        self.assertTrue(h["witnesses"][0]["role"].endswith("Stanford Law School"))
        self.assertEqual(len(h["witnesses"]), 4)

    def test_surname_first_witnesses_in_a_constituent(self):
        h = mods("CHRG-119shrg65582")
        self.assertEqual([w["name"] for w in h["witnesses"]],
                         ["David R McAtee", "Chris Miller", "Mark Nelson", "Michael J Romano", "Dan Schwager"])
        self.assertIsNone(h["witnesses"][0]["role"])
        self.assertEqual(h["committee"], "Judiciary")
        self.assertIn("Jack Smith's", h["title"])

    def test_split(self):
        self.assertEqual(tool.split_witness("Hon. Jane Doe, Secretary, Department of X"), ("Hon. Jane Doe", "Secretary, Department of X"))
        self.assertEqual(tool.split_witness("Doe, Jane"), ("Jane Doe", None))
        self.assertEqual(tool.split_witness("Jane Doe, President"), ("Jane Doe", "President"))


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        db.init_db(self.conn)
        us_store.ensure_schema(self.conn)
        self.tax = filt.load_taxonomy(us_schedule.TAXONOMY)
        self.wl = filt.Watchlist(entities=[], bill_titles=[], act_shorts=[])

    def test_a_new_meeting_with_its_witnesses(self):
        key, n = tool.store(self.conn, "CHRG-119shrg64395", mods("CHRG-119shrg64395"), self.tax, self.wl, "2026-11-25")
        self.assertEqual((key, n), ("senate-chrg-119shrg64395", 4))
        row = self.conn.execute("SELECT chamber, kind, date, status, url FROM us_meetings WHERE meeting_key = ?",
                                (key,)).fetchone()
        self.assertEqual(row[:4], ("senate", "hearing", "2026-03-18", "held"))
        self.assertIn("govinfo.gov/app/details/CHRG-119shrg64395", row[4])
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM us_witnesses WHERE meeting_key = ?", (key,)).fetchone()[0], 4)
        self.assertEqual(tool.last_read(self.conn), "2026-11-25")

    def test_a_scheduled_meeting_takes_the_witnesses(self):
        self.conn.execute("INSERT INTO us_meetings (meeting_key, chamber, committee, date, first_seen, last_seen) "
                          "VALUES ('senate-338001', 'senate', 'Commerce, Science, and Transportation', '2026-03-18', 'x', 'x')")
        key, n = tool.store(self.conn, "CHRG-119shrg64395", mods("CHRG-119shrg64395"), self.tax, self.wl, "2026-11-25")
        self.assertEqual((key, n), ("senate-338001", 4))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM us_meetings").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
