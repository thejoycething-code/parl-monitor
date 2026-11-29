"""Chile members: a stored name is stable, and unresolved printed senators get no profile (29 Nov 2026)."""
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import cl_rollcalls as c  # noqa: E402
from src import member_profiles as mp  # noqa: E402


def conn():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE cl_members (member_key TEXT PRIMARY KEY, chamber TEXT NOT NULL, source_id TEXT, "
               "name TEXT, party TEXT, sex TEXT, region TEXT, district TEXT, as_of TEXT, first_seen TEXT, "
               "last_seen TEXT)")
    db.execute("CREATE TABLE cl_party_spells (member_key TEXT, party TEXT, party_name TEXT, start TEXT, end TEXT, "
               "PRIMARY KEY (member_key, party, start))")
    return db


class TestStableName(unittest.TestCase):
    def test_first_name_stays_when_another_source_spells_it_differently(self):
        db = conn()
        c.store_member(db, {"member_key": "S-1514", "source_id": "1514", "name": "Beatriz Sánchez Muñoz"},
                       "senado", "2026-11-19")
        c.store_member(db, {"member_key": "S-1514", "source_id": "1514",
                            "name": "Beatriz de Jesús Sánchez Muñoz"}, "senado", "2026-11-26")
        self.assertEqual(db.execute("SELECT name FROM cl_members").fetchone()[0], "Beatriz Sánchez Muñoz")

    def test_an_empty_name_is_filled(self):
        db = conn()
        c.store_member(db, {"member_key": "S-1", "name": None}, "senado", "2026-11-19")
        c.store_member(db, {"member_key": "S-1", "name": "Ana Pérez"}, "senado", "2026-11-26")
        self.assertEqual(db.execute("SELECT name FROM cl_members").fetchone()[0], "Ana Pérez")
        db.execute("UPDATE cl_members SET name=''")
        c.store_member(db, {"member_key": "S-1", "name": "Ana Pérez"}, "senado", "2026-11-27")
        self.assertEqual(db.execute("SELECT name FROM cl_members").fetchone()[0], "Ana Pérez")

    def test_party_still_updates(self):
        db = conn()
        c.store_member(db, {"member_key": "D-1", "name": "A B", "party": "X"}, "camara", "2026-11-19")
        c.store_member(db, {"member_key": "D-1", "name": "A B", "party": "Y"}, "camara", "2026-11-26")
        self.assertEqual(db.execute("SELECT party FROM cl_members").fetchone()[0], "Y")


class TestNoStubProfiles(unittest.TestCase):
    def test_unresolved_printed_senator_gets_no_profile(self):
        stub = mp.Member("S-?castro p juan", "Castro P., Juan")
        stub.votes = [{"key": "x"}]
        real = mp.Member("S-1514", "Beatriz Sánchez Muñoz")
        real.votes = [{"key": "x"}]
        self.assertFalse(mp.has_record(stub))
        self.assertTrue(mp.has_record(real))


if __name__ == "__main__":
    unittest.main()
