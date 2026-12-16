"""A Polish speech carries the club the deputy sat in that day (16 December 2026)."""
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import pl_chamber as pl  # noqa: E402
from src import db  # noqa: E402


class DayClubsTest(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(sqlite3.connect(":memory:"))
        pl.cs.ensure_schema(self.conn, "pl")
        for key, term, at, club in (("pl-7-1-1", 7, "2012-01-10T10:00:00", "PiS"), ("pl-7-9-1", 7, "2014-01-10T10:00:00", "SP"),
                                    ("pl-7-90-1", 7, "2015-09-10T10:00:00", "niez."), ("pl-8-1-1", 8, "2015-11-19T10:00:00", "PO")):
            self.conn.execute("INSERT INTO pl_divisions (division_key, term, sitting, number, voted_at, kind) "
                              "VALUES (?,?,1,1,?,'ELECTRONIC')", (key, term, at))
            self.conn.execute("INSERT INTO pl_votes (division_key, mp_key, position, club) VALUES (?,?,'YES',?)",
                              (key, "{0}/5".format(term), club))

    def test_the_vote_nearest_the_day_names_the_club(self):
        clubs = pl.DayClubs(self.conn)
        self.assertEqual([clubs.of("7/5", d) for d in ("2012-03-01", "2014-02-01", "2015-10-30")], ["PiS", "SP", "niez."])
        self.assertIsNone(clubs.of("7/6", "2012-03-01"))             # no vote of theirs
        self.assertIsNone(clubs.of(None, "2012-03-01"))

    def test_stored_speeches(self):
        for sid, key, party in (("a", "7/5", "niez."), ("b", "7/6", "PSL"), ("c", None, None)):
            self.conn.execute("INSERT INTO pl_speeches (speech_id, doc_id, date, speaker, person_id, party, role) "
                              "VALUES (?,'x','2012-03-01','X',?,?,'member')", (sid, key, party))
        self.assertEqual(pl.fill_clubs(self.conn), 1)
        self.assertEqual([r[0] for r in self.conn.execute("SELECT party FROM pl_speeches ORDER BY speech_id")],
                         ["PiS", "PSL", None])
        self.assertEqual(pl.fill_clubs(self.conn), 0)


if __name__ == "__main__":
    unittest.main()
