"""Who spoke in which EU plenary debate, 2010 to June 2021, from Parltrack (17 December 2026). No network."""

import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import eu_parltrack_speeches as sp  # noqa: E402
from src import db  # noqa: E402

ACTIVITIES = [
    {"mep_id": 96766, "CRE": [
        {"date": "2016-11-22T19:07:00", "reference": "P7_CRE(2013)12-10(15)",
         "title": "Sexual and reproductive health and rights (A7-0426/2013 - Edite Estrela) (debate)",
         "url": "http://www.europarl.europa.eu/sides/getDoc.do?x"},
        {"date": "2016-11-22T19:07:00", "reference": "P8_CRE-REV(2018)06-12(2-527-0000)",
         "title": "EU-NATO relations (debate)", "url": "u2"},
        {"date": "2016-11-22T19:07:00", "reference": "P6_CRE(2008)07-09(12)",
         "title": "Abortion in Europe (debate)", "url": "u3"}]},
]


class ParltrackSpeechTests(unittest.TestCase):
    def test_date_comes_from_the_reference(self):
        self.assertEqual(sp.sitting_date("P8_CRE-REV(2018)06-12(2-527-0000)"), "2018-06-12")
        self.assertEqual(sp.debate_title("Situation in Iran SV"), "Situation in Iran")
        self.assertEqual(sp.debate_title("Tibet (debate)"), "Tibet")

    def test_only_our_ground_in_range_is_stored_once(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        seen, stored = sp.run(conn, ACTIVITIES, "2026-12-17", log=lambda *a: None)
        self.assertEqual((seen, stored), (2, 1))       # 2008 is out of range; NATO off our ground
        row = conn.execute("SELECT person_id, date, debate FROM eu_debate_turns").fetchone()
        self.assertEqual(tuple(row), ("96766", "2013-12-10",
                                      "Sexual and reproductive health and rights "
                                      "(A7-0426/2013 - Edite Estrela)"))
        sp.run(conn, ACTIVITIES, "2026-12-18", log=lambda *a: None)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM eu_debate_turns").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
