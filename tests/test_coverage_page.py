import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import coverage_page, db  # noqa: E402


class Coverage(unittest.TestCase):
    def test_runs_gaps_and_tables(self):
        import datetime
        conn = db.init_db(sqlite3.connect(":memory:"))
        conn.execute("INSERT INTO source_runs (source, last_run, run_id, note) VALUES ('NI Assembly weekly', '2026-10-24', '', '')")
        for detail in ("robots.txt unreachable (502)", "Holyrood: no recess date parsed", "page changed shape"):
            conn.execute("INSERT INTO gaps (edition, feed, detail) VALUES ('2026-10-26', 'sitting-days', ?)", (detail,))
        conn.execute("INSERT INTO gaps (edition, feed, detail) VALUES ('2026-08-01', 'old-feed', 'too old')")
        data = coverage_page.collect(conn, datetime.date(2026, 10, 26))
        self.assertEqual(data["runs"], [{"s": "NI Assembly weekly", "r": "2026-10-24", "n": ""}])
        self.assertEqual([(g["f"], g["n"], sorted(g["ex"])) for g in data["gaps"]],      # one day's lines come in no set order
                         [("sitting-days", 3, sorted(["robots.txt unreachable (502)", "Holyrood: no recess date parsed", "page changed shape"]))])
        self.assertIn({"t": "items", "w": "Tracked items (questions, events, statements, judgments)", "n": 0, "d": None}, data["tables"])
        with tempfile.TemporaryDirectory() as site:
            path = coverage_page.build(site, conn)
            with open(path, encoding="utf-8") as h:
                page = h.read()
        self.assertIn("Data health", page)
        self.assertIn('href="/coverage.html"', page)          # the footer link, beside Index


if __name__ == "__main__":
    unittest.main()
