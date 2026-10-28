import os
import sqlite3
import sys
import tempfile
import unittest
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_coverage_page as ccv, db, home_page  # noqa: E402


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.executemany("INSERT INTO source_runs (source, last_run, run_id, note) VALUES (?,?,?,?)", [
        ("Germany weekly", "2026-10-21T08:00:00", None, "ok"), ("DE chamber", "2026-10-20T08:00:00", None, ""),
        ("France weekly", "2026-10-24T08:00:00", None, ""), ("Sunday pull", "2026-10-25T08:00:00", None, "")])
    conn.executemany("INSERT INTO gaps (edition, feed, detail) VALUES (?,?,?)", [
        ("2026-10-24", "de-agenda", "fetch failed"), ("2026-10-23", "de-agenda", "fetch failed"),
        ("2026-10-24", "fr-rollcalls", "403"), ("2026-09-01", "de-courts", "old")])
    conn.execute("INSERT INTO gov_docs (cc, doc_id, title, url, areas, first_seen, last_seen) VALUES "
                 "('de', '1', 'Entwurf', 'u', '[1]', '2026-10-01', '2026-10-27'), ('fr', '2', 'Projet', 'u', '[1]', '2026-10-01', '2026-10-27')")
    conn.commit()
    return conn


class Collect(unittest.TestCase):
    def test_only_the_editions_own(self):
        d = ccv.collect(store(), "de", date(2026, 10, 28))
        self.assertEqual(sorted(r["s"] for r in d["runs"]), ["DE chamber", "Germany weekly"])
        self.assertEqual([(g["f"], g["n"]) for g in d["gaps"]], [("de-agenda", 2)])   # de-courts is older than 14 days
        gov = [t for t in d["tables"] if t["t"] == "gov_docs"]
        self.assertEqual((gov[0]["n"], gov[0]["d"]), (1, "2026-10-27"))

    def test_page_and_sidebar_footer(self):
        with tempfile.TemporaryDirectory() as site:
            paths = ccv.write(site, "de", "Germany", store(), date(2026, 10, 28))
            with open(paths[0], encoding="utf-8") as h:
                page = h.read()
        self.assertIn("Coverage · Germany", page)
        self.assertIn("Germany weekly", page)
        self.assertNotIn("France weekly", page)
        ed = {"code": "de", "name": "Germany", "base": "/de/", "tools": (), "health": "/de/coverage.html"}
        self.assertIn('href="/de/coverage.html">Data health', home_page.sidebar(edition=ed))
        self.assertIn('href="/coverage.html">Data health', home_page.sidebar())


if __name__ == "__main__":
    unittest.main()
