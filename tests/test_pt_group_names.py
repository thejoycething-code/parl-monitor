"""'Heloísa Apolónia (Os Verdes)' is a member of PEV, not an office (16 December 2026)."""
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import pt_chamber as pt  # noqa: E402


class GroupNames(unittest.TestCase):
    def test_a_group_printed_by_its_name(self):
        turns = pt.dar_turns("A Sr.ª Heloísa Apolónia (Os Verdes): \u2014 Sr. Presidente, o aborto. "
                             "O Sr. Ministro da Saúde (Paulo Macedo): \u2014 Sr.ª Deputada, não.")
        self.assertEqual([(t["name"], t["party"], t["office"]) for t in turns],
                         [("Heloísa Apolónia", "PEV", None), ("Paulo Macedo", None, "Ministro da Saúde")])

    def test_stored_speeches(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE pt_speeches (speech_id, speaker, party, role)")
        conn.executemany("INSERT INTO pt_speeches VALUES (?,?,?,?)", [
            ("a", "Os Verdes", None, "José Luís Ferreira"), ("b", "Paulo Macedo", None, "Ministro da Saúde"),
            ("c", "X", "CDP-PP", "member")])
        self.assertEqual(pt.relabel(conn), 2)
        self.assertEqual(conn.execute("SELECT speaker, party, role FROM pt_speeches ORDER BY 1").fetchall(), [
            ("José Luís Ferreira", "PEV", "member"), ("Paulo Macedo", None, "Ministro da Saúde"), ("X", "CDS-PP", "member")])
        self.assertEqual(pt.relabel(conn), 0)


if __name__ == "__main__":
    unittest.main()
