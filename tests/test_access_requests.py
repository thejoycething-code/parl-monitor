"""Access requests on the Data health pages (src/access_requests.py, 2 December 2026)."""

import os
import sqlite3
import sys
import unittest
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import access_requests as A, country_coverage_page as ccv, coverage_page as cv, db  # noqa: E402


class AccessRequestsTests(unittest.TestCase):
    def test_the_chamber_and_tasmania_are_pending(self):
        asks = {r["id"]: r for r in A.load()}
        self.assertEqual(asks["ar-hcdn"]["cc"], "ar")
        self.assertEqual(asks["au-tas"]["cc"], "au")
        self.assertEqual(asks["ar-hcdn"]["last"], "2026-11-25")
        for r in asks.values():
            self.assertTrue(r["what"] and r["asked"] and r["feeds"])
            self.assertNotIn("@", r["with"])                     # an office, never an address

    def test_a_matching_gap_is_badged_and_others_are_not(self):
        asks = A.load()
        gaps = [{"f": "au-states", "ex": ["tas votes 2012: robots.txt disallows"]},
                {"f": "au-states", "ex": ["sa votes: library timed out"]},
                {"f": "ar-hcdn-actas", "ex": ["www.hcdn.gob.ar: 403"]}]
        A.tag(gaps, asks)
        self.assertEqual([g.get("pending") for g in gaps], ["au-tas", None, "ar-hcdn"])

    def test_each_page_shows_its_own(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        conn.execute("INSERT INTO source_runs (source, last_run, run_id, note) VALUES ('Argentina weekly', '2026-11-28', NULL, '')")
        conn.execute("INSERT INTO gaps (edition, feed, detail) VALUES ('2026-11-28', 'ar-hcdn-actas', 'www.hcdn.gob.ar: 403')")
        d = ccv.collect(conn, "ar", date(2026, 12, 2))
        self.assertEqual([r["id"] for r in d["access"]], ["ar-hcdn"])
        self.assertEqual(d["gaps"][0]["pending"], "ar-hcdn")
        uk = cv.collect(conn, date(2026, 12, 2))
        self.assertEqual({r["id"] for r in uk["access"]}, {"ar-hcdn", "au-tas"})
        self.assertIn("cv-access", cv.page(uk))


if __name__ == "__main__":
    unittest.main()
