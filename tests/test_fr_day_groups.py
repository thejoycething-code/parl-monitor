"""A French speech carries the group the deputy sat in that day (16 December 2026)."""
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import fr_chamber as fr  # noqa: E402
from src import db  # noqa: E402


class DayGroupsTest(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(sqlite3.connect(":memory:"))
        fr.cs.ensure_schema(self.conn, "fr")
        for ref, abbr, start, end in (("G1", "UMP", "2012-06-26", "2015-06-01"),
                                      ("G2", "LES-REP", "2015-06-02", "2017-06-20"),
                                      ("G3", "DR", "2024-07-18", None)):
            self.conn.execute("INSERT INTO fr_groups (organe_ref, chamber, abbr, date_start, date_end) "
                              "VALUES (?,'an',?,?,?)", (ref, abbr, start, end))
        for key, leg, date, group in (("an-14-1", 14, "2013-02-01", "G1"), ("an-14-2", 14, "2015-06-10", "G2"),
                                      ("an-17-1", 17, "2025-01-10", "G3")):
            self.conn.execute("INSERT INTO fr_divisions (division_key, chamber, legislature, number, date) "
                              "VALUES (?,'an',?,1,?)", (key, leg, date))
            self.conn.execute("INSERT INTO fr_votes (division_key, acteur_ref, position, group_ref) "
                              "VALUES (?,'PA1','pour',?)", (key, group))

    def test_the_vote_nearest_the_day_names_the_group(self):
        days = fr.DayGroups(self.conn)
        self.assertEqual(days.of("PA1", "2013-04-23"), "UMP")
        self.assertEqual(days.of("PA1", "2015-05-30"), "UMP")        # nearer the second vote, before the group was formed
        self.assertEqual(days.of("PA1", "2016-01-01"), "LES-REP")
        self.assertEqual(days.of("PA1", "2026-01-01"), "DR")
        self.assertIsNone(days.of("PA1", "2018-01-01"))              # no vote in that legislature
        self.assertIsNone(days.of("PA2", "2013-04-23"))

    def test_what_the_collector_stores(self):
        days, roster = fr.DayGroups(self.conn), {"PA1": "DR", "PA3": "DR"}
        self.assertEqual(fr.group_of(roster, days, "PA1", "M. X", None, "2013-04-23"), "UMP")
        self.assertIsNone(fr.group_of(roster, days, "PA3", "M. Y", None, "2013-04-23"))   # today's group is not then's
        self.assertEqual(fr.group_of(roster, days, "PA3", "M. Y", None, "2026-01-01"), "DR")
        self.assertEqual(fr.group_of(roster, days, "PA3", "M. Y (SOC)", None, "2019-01-01"), "SOC")

    def test_stored_speeches(self):
        rows = (("a", "2013-04-23", "PA1", None, "member"), ("b", "2013-04-23", "PA1", "DR", "rapporteur"),
                ("c", "2013-04-23", "PA1", None, "ministre de l\u2019intérieur"), ("d", "2013-04-23", "PA9", None, "member"))
        for sid, date, actor, party, role in rows:
            self.conn.execute("INSERT INTO fr_speeches (speech_id, doc_id, date, speaker, party, role, person_id) "
                              "VALUES (?,'x',?,'M. X',?,?,?)", (sid, date, party, role, actor))
        self.assertEqual(fr.fill_groups(self.conn), 2)
        self.assertEqual([r[0] for r in self.conn.execute("SELECT party FROM fr_speeches ORDER BY speech_id")],
                         ["UMP", "UMP", None, None])
        self.assertEqual(fr.fill_groups(self.conn), 0)


if __name__ == "__main__":
    unittest.main()
