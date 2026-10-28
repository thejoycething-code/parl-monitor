import os
import sqlite3
import sys
import tempfile
import unittest
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_courts_page as ccp, courts, db  # noqa: E402


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    for stmt in courts.schema("pt"):
        conn.execute(stmt)
    rows = [("pt:1", "Tribunal Constitucional", "ruling", "847/2026", "2026-10-06", "Acórdão 847", "Não declara", "[2]"),
            ("pt:2", "Tribunal Constitucional", "hearing", "900/2026", "2026-11-02", "Audiência", "", "[1]"),
            ("pt:3", "Tribunal Constitucional", "press", "", "2026-10-01", "Nota", "", "[1]"),
            ("pt:4", "Tribunal Constitucional", "ruling", "1/2026", "2026-01-01", "Vistos", "", "[11]"),
            ("pt:5", "Tribunal Constitucional", "ruling", "2/2026", None, "Sem data", "", "[3]")]
    for key, court, kind, no, day, title, dec, areas in rows:
        conn.execute("INSERT INTO pt_rulings (ruling_key, court, kind, case_no, date, title, decision, url, areas, first_seen, last_seen) "
                     "VALUES (?,?,?,?,?,?,?,'https://tc/x',?,'2026-10-20','2026-10-27')", (key, court, kind, no, day, title, dec, areas))
    conn.commit()
    return conn


class Rows(unittest.TestCase):
    def test_kinds_ground_and_dates(self):
        got = {r["t"]: r for r in ccp.rows(store(), "pt")}
        self.assertEqual(sorted(got), ["Acórdão 847", "Audiência", "Sem data"])     # press and migration-only out
        self.assertEqual((got["Acórdão 847"]["k"], got["Audiência"]["k"]), ("judgment", "pending"))
        self.assertEqual(got["Sem data"]["d"], "2026-10-20")
        self.assertIn("gives no date", got["Sem data"]["w"])

    def test_page(self):
        with tempfile.TemporaryDirectory() as site:
            paths = ccp.write(site, "pt", "Portugal", store(), {2: "Assisted dying"}, date(2026, 10, 28))
            with open(paths[0], encoding="utf-8") as h:
                page = h.read()
            self.assertIn("Courts · Portugal", page)
            self.assertIn("Assisted dying", page)
            self.assertEqual(ccp.write(site, "pt", "Portugal", db.init_db(sqlite3.connect(":memory:")), {}, date(2026, 10, 28)), [])


if __name__ == "__main__":
    unittest.main()
