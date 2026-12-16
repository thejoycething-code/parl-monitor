"""A Slovak speech carries the club the member sat in that day (16 December 2026)."""
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import sk_chamber as sk  # noqa: E402
from src import db  # noqa: E402


class DayClubsTest(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(sqlite3.connect(":memory:"))
        sk.cs.ensure_schema(self.conn, "sk")
        self.conn.execute("INSERT INTO sk_members (mp_id, name, club) VALUES (23, 'Bugár, Béla', '-')")
        for i, date, club in ((1, "2016-04-01T10:00:00", "MOST-HÍD"), (2, "2019-11-20T10:00:00", "MOST - HÍD"),
                              (3, "2019-12-03T10:00:00", None), (4, "2012-05-01", "SMER \u2013 SD")):
            self.conn.execute("INSERT INTO sk_divisions (voting_id, term, date) VALUES (?,7,?)", (i, date))
            self.conn.execute("INSERT INTO sk_votes (voting_id, mp_id, position, club) VALUES (?,23,'Z',?)", (i, club))

    def test_the_vote_nearest_the_day_names_the_club(self):
        clubs = sk.DayClubs(self.conn)
        self.assertEqual(clubs.of("23", "2016-09-14"), "MOST - HÍD")
        self.assertEqual(clubs.of("23", "2019-12-05"), sk.NO_CLUB)
        self.assertEqual(clubs.of("23", "2013-01-01"), "SMER - SD")
        self.assertIsNone(clubs.of("23", "2021-01-01"))             # no vote in that term
        self.assertIsNone(clubs.of(None, "2016-09-14"))

    def test_stored_speeches(self):
        for sid, who, person, party, role in (("a", "Bugár, Béla", "23", None, "member"), ("b", "Bugár, Béla", None, "X", "member"),
                                              ("c", "Nikto, Ján", None, "SAS", "member"), ("d", "Bugár, Béla", "23", None, "minister")):
            self.conn.execute("INSERT INTO sk_speeches (speech_id, doc_id, date, speaker, person_id, party, role) "
                              "VALUES (?,'x','2016-09-14',?,?,?,?)", (sid, who, person, party, role))
        self.assertEqual(sk.fill_clubs(self.conn), 3)
        self.assertEqual(self.conn.execute("SELECT person_id, party FROM sk_speeches ORDER BY speech_id").fetchall(),
                         [("23", "MOST - HÍD"), ("23", "MOST - HÍD"), (None, "SaS"), ("23", None)])
        self.assertEqual(sk.fill_clubs(self.conn), 0)

    def test_a_party_stays_when_the_member_sat_in_no_club(self):
        for sid, party in (("a", "MOST-HID"), ("b", None), ("c", "-")):
            self.conn.execute("INSERT INTO sk_speeches (speech_id, doc_id, date, speaker, person_id, party, role) "
                              "VALUES (?,'x','2019-12-05','Bugár, Béla','23',?,'member')", (sid, party))
        sk.fill_clubs(self.conn)
        self.assertEqual([r[0] for r in self.conn.execute("SELECT party FROM sk_speeches ORDER BY speech_id")],
                         ["MOST - HÍD", sk.NO_CLUB, sk.NO_CLUB])


if __name__ == "__main__":
    unittest.main()
