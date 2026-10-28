import os
import sqlite3
import sys
import tempfile
import unittest
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_sittings_page as csp, db, sittings_page as sp  # noqa: E402

TODAY = date(2026, 10, 28)


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.execute("INSERT INTO country_agenda_runs (cc, run_date, items, on_ground, horizon, next_sitting, note) "
                 "VALUES ('pl', '2026-10-26', 3, 0, '2026-11-20', NULL, '')")
    rows = [("pl", "a", "2026-11-04", "Plenary, sitting 44 (3 days, to 6 Nov)", "plenary", "2026-10-26"),
            ("pl", "b", "2026-11-10", "Komisja Zdrowia", "committee", "2026-10-26"),
            ("pl", "c", "2026-11-18", "Plenary, sitting 45", "plenary", "2026-10-19"),    # dropped since: not in the latest run
            ("pl", "d", "2026-10-20", "Plenary, sitting 43", "plenary", "2026-10-19")]    # past, read at the time
    for cc, key, day, body, kind, seen in rows:
        conn.execute("INSERT INTO country_agenda (cc, item_id, date, body, kind, title, first_seen, last_seen) "
                     "VALUES (?,?,?,?,?,'x',?,?)", (cc, key, day, body, kind, seen, seen))
    conn.commit()
    return conn


class Calendar(unittest.TestCase):
    def test_confirmed_days_and_horizon(self):
        d = csp.calendar_data(store(), "pl", TODAY)
        self.assertEqual(len(d["legs"]), 1)
        leg = d["legs"][0]
        self.assertEqual((leg["pattern"], leg["listed"], leg["upto"]), ([], True, "2026-11-20"))
        days = [r[2] for r in d["rows"]]
        self.assertEqual(days, ["2026-10-20", "2026-11-04", "2026-11-05", "2026-11-06"])
        k = leg["k"]
        self.assertEqual(sp.status(d, k, "2026-11-05")["s"], "sit")
        self.assertEqual(sp.status(d, k, "2026-11-10")["s"], "off")       # committees only: not a sitting
        self.assertEqual(sp.status(d, k, "2026-11-18")["s"], "off")       # dropped from the agenda
        self.assertEqual(sp.status(d, k, "2026-11-25")["s"], "unknown")   # beyond the published agenda

    def test_page_written_only_with_sittings(self):
        with tempfile.TemporaryDirectory() as site:
            paths = csp.write(site, "pl", "Poland", store(), TODAY)
            with open(paths[0], encoding="utf-8") as h:
                page = h.read()
            self.assertIn("Sitting calendar · Poland", page)
            self.assertNotIn("Expected to sit", page)
            self.assertEqual(csp.write(site, "pl", "Poland", db.init_db(sqlite3.connect(":memory:")), TODAY), [])
            self.assertFalse(os.path.exists(os.path.join(site, "pl", "sittings.html")))


if __name__ == "__main__":
    unittest.main()
