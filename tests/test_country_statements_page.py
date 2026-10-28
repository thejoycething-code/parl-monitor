import os
import sqlite3
import sys
import tempfile
import unittest
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_statements_page as csp, db  # noqa: E402


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    rows = [("de", "1", "Pressemitteilung", "press_release", "BMFSFJ", "2026-10-15", "u1", "[5]", "Text"),
            ("de", "2", "Visa", "regulation", "BMI", "2026-10-14", "u2", "[11]", ""),
            ("de", "3", "Ohne Bezug", "publication", "BMJ", "2026-10-13", "u3", "[]", ""),
            ("de", "4", "Ohne Datum", "publication", "BMJ", None, "u4", "[5]", "")]
    conn.executemany("INSERT INTO gov_docs (cc, doc_id, title, doc_type, body, published, url, areas, summary, tier, first_seen, last_seen) "
                     "VALUES (?,?,?,?,?,?,?,?,?,1,'2026-10-20','2026-10-27')", rows)
    conn.commit()
    return conn


class Statements(unittest.TestCase):
    def test_on_our_issues_and_dated_only(self):
        got = csp.entries(store(), "de", {5: "Marriage and family"})
        self.assertEqual([(r["t"], r["k"], r["a"]) for r in got], [("Pressemitteilung", "press_release", ["Marriage and family"])])
        self.assertEqual(got[0]["x"], "Text")

    def test_page(self):
        with tempfile.TemporaryDirectory() as site:
            paths = csp.write(site, "de", "Germany", store(), {}, date(2026, 10, 28))
            with open(paths[0], encoding="utf-8") as h:
                page = h.read()
            self.assertIn("Statements and publications · Germany", page)
            self.assertIn("No statements to the parliament are collected", page)
            self.assertEqual(csp.write(site, "de", "Germany", db.init_db(sqlite3.connect(":memory:")), {}, date(2026, 10, 28)), [])


if __name__ == "__main__":
    unittest.main()
