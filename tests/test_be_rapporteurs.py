"""A Belgian rapporteur takes the group their own speeches print (16 December 2026)."""
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import be_chamber as be  # noqa: E402


class Rapporteurs(unittest.TestCase):
    def test_the_nearest_speech_of_the_legislature(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE be_speeches (speech_id, doc_id, date, speaker, party, role)")
        conn.executemany("INSERT INTO be_speeches VALUES (?,?,?,?,?,?)", [
            ("a", "54/282", "2019-04-24", "Leen Dierick", None, "rapporteur"), ("b", "54/100", "2016-01-01", "Leen Dierick", "X", "member"),
            ("c", "54/280", "2019-04-01", "Leen Dierick", "CD&V", "member"), ("d", "55/1", "2019-07-01", "Leen Dierick", "cd&v", "member"),
            ("e", "52/1", "2009-01-01", "Leen Dierick", None, "rapporteuse"), ("f", "54/1", "2015-01-01", "Koen Geens", None, "ministre")])
        self.assertEqual(be.fill_rapporteurs(conn), 1)
        self.assertEqual([r[0] for r in conn.execute("SELECT party FROM be_speeches ORDER BY speech_id")],
                         ["CD&V", "X", "CD&V", "cd&v", None, None])

    def test_one_countrys_fault_costs_the_others_nothing(self):
        import speech_parties
        from src import db
        conn = db.init_db(db.connect(":memory:"))
        kept = be.fill_rapporteurs

        def broken(_conn):
            raise sqlite3.OperationalError("no such column")
        be.fill_rapporteurs = broken
        try:
            got = speech_parties.run(conn)
        finally:
            be.fill_rapporteurs = kept
        self.assertNotIn("be", got)
        self.assertIn("fr groups", got)


if __name__ == "__main__":
    unittest.main()
