"""EU roll calls 2010 to June 2019 from Parltrack's dumps (17 December 2026). No network."""

import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import eu_parltrack_votes as pt  # noqa: E402
from src import db  # noqa: E402

VOTES = [
    {"ts": "2013-02-06T12:01:00", "voteid": 51234, "title": "B7-0045/2013 - Résolution",
     "epref": ["2013/2524(RSP)"],
     "votes": {"+": {"total": 2, "groups": {"S&D": [{"mepid": 1001}, {"mepid": 1002}]}},
               "-": {"total": 1, "groups": {"PPE": [{"name": "López", "obscure_id": 6648}]}},
               "0": {"total": 1, "groups": {"PPE": [{"mepid": 1003}]}}}},
    {"ts": "2013-02-06T12:05:00", "voteid": 51235, "title": "A7-0001/2013 - Fisheries",
     "epref": ["2012/0001(COD)"],
     "votes": {"+": {"total": 1, "groups": {"S&D": [{"mepid": 1001}]}}}},
    {"ts": "2020-01-15T12:00:00", "voteid": 99999, "title": "Abortion - later term",
     "votes": {"+": {"total": 1, "groups": {"S&D": [{"mepid": 1001}]}}}},
]
TITLES = {"2013/2524(RSP)": "Resolution on abortion and sexual and reproductive health and rights",
          "2012/0001(COD)": "Fisheries in the Baltic Sea"}
NAMES = {"1001": "Ana GOMES", "1002": "Mary HONEYBALL", "1003": "Anna ZÁBORSKÁ"}


class ParltrackTests(unittest.TestCase):
    def test_label_takes_the_procedure_title(self):
        v = pt.to_vote(VOTES[0], TITLES)
        self.assertTrue(v["label"].startswith("Resolution on abortion"))
        self.assertEqual(v["members"]["favor"], ["1001", "1002"])
        self.assertEqual(v["unknown"], {"López (6648)"})
        self.assertEqual(v["counts"], {"favor": 2, "against": 1, "abstention": 1})

    def test_only_our_ground_in_range_is_stored_with_names(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        seen, stored, positions, gaps = pt.run(conn, VOTES, TITLES, NAMES, "2026-12-17",
                                               log=lambda *a: None)
        self.assertEqual((seen, stored, positions), (2, 1, 3))
        self.assertEqual(len(gaps), 1)
        row = conn.execute("SELECT vote_id, sitting_id, outcome FROM eu_divisions").fetchone()
        self.assertEqual(tuple(row), ("PT-51234", "MTG-PL-2013-02-06", None))
        self.assertEqual(conn.execute("SELECT name FROM eu_meps WHERE person_id='1003'").fetchone()[0],
                         "Anna ZÁBORSKÁ")
        pt.run(conn, VOTES, TITLES, NAMES, "2026-12-18", log=lambda *a: None)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM eu_votes").fetchone()[0], 3)


if __name__ == "__main__":
    unittest.main()
