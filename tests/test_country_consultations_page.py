import os
import sqlite3
import sys
import tempfile
import unittest
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_consultations_page as ccp, db  # noqa: E402


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    rows = [
        ("pl", "1", "Projekt ustawy - Kodeks karny", "bill_draft", "Sejm", "2026-10-08", "2026-11-07", "https://x/1", "[7]"),
        ("pl", "2", "Projekt o cudzoziemcach", "bill_draft", "Sejm", "2026-09-01", "2026-11-30", "https://x/2", "[11]"),
        ("pl", "3", "Komunikat prasowy", "press_release", "MZ", "2026-10-01", None, "https://x/3", "[1]"),
        ("pl", "4", "Stary projekt", "regulation_draft", "MZ", "2026-01-01", "2026-02-01", "https://x/4", "[1]"),
        ("pl", "5", "Projekt bez obszaru", "regulation_draft", "MZ", "2026-10-01", "2026-11-01", "https://x/5", "[]"),
    ]
    conn.executemany("INSERT INTO gov_docs (cc, doc_id, title, doc_type, body, published, closing_date, url, areas, "
                     "first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,'2026-10-20','2026-10-27')", rows)
    conn.commit()
    return conn


class Entries(unittest.TestCase):
    def test_on_our_issues_only(self):
        rows = sorted(ccp.entries(store(), "pl", {7: "Free speech"}), key=lambda r: r["t"])
        self.assertEqual([r["t"] for r in rows], ["Projekt ustawy - Kodeks karny", "Stary projekt"])
        self.assertEqual(rows[0]["k"], "Draft bill")
        self.assertEqual(rows[0]["a"], ["Free speech"])
        self.assertEqual(rows[0]["g"], "government")

    def test_page_drops_old_and_writes_nothing_when_empty(self):
        with tempfile.TemporaryDirectory() as site:
            paths = ccp.write(site, "pl", "Poland", store(), {}, date(2026, 10, 28))
            self.assertEqual(len(paths), 1)
            with open(paths[0], encoding="utf-8") as h:
                page = h.read()
            self.assertIn("Kodeks karny", page)
            self.assertNotIn("Stary projekt", page)          # closed more than 60 days ago
            self.assertIn("Drafts out for comment", page)
            empty = db.init_db(sqlite3.connect(":memory:"))
            self.assertEqual(ccp.write(site, "pl", "Poland", empty, {}, date(2026, 10, 28)), [])
            self.assertFalse(os.path.exists(os.path.join(site, "pl", "consultations.html")))


if __name__ == "__main__":
    unittest.main()
