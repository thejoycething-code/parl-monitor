"""Judgments published on judiciary.uk (tools/uk_judiciary.py), 22 December 2026."""

import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import uk_judiciary as jud  # noqa: E402
from src import courts_page, db, filter as filt  # noqa: E402

TAX = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
WL = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
FILLER = "The tribunal considered the evidence of the claimant and of the respondent with care. " * 30
HEAD = ('<p>Neutral Citation Number: [2026] EWCA Civ 1562</p><p>Case No: CA-2025-001</p>'
        '<p>IN THE COURT OF APPEAL (CIVIL DIVISION)</p><p>27 November 2026</p>')
REPLY = [{"id": 99, "date": "2026-12-01T10:00:00", "link": "https://www.judiciary.uk/judgments/ngole/",
          "title": {"rendered": "Felix Ngole -v- Touchstone Leeds"}, "content": {"rendered": HEAD}}]


class JudiciaryTests(unittest.TestCase):
    def test_listing_and_heads(self):
        self.assertIn("/wp/v2/judgment?", jud.page_url(2))
        pid, published, link, title, text = jud.parse(json.dumps(REPLY))[0]
        self.assertEqual((pid, published, title), (99, "2026-12-01", "Felix Ngole -v- Touchstone Leeds"))
        ncn = jud.ncn_of(text)
        self.assertEqual(ncn, "[2026] EWCA Civ 1562")
        self.assertEqual(jud.court_of(text, ncn), "Court of Appeal")
        self.assertEqual(jud.decided_of(text, published), "2026-11-27")
        self.assertEqual(jud.ncn_of("Neutral Citation Number: [2020] EWHC 3274 (Admin)"), "[2020] EWHC 3274 (Admin)")
        self.assertEqual(jud.court_of("In the Crown Court at Preston\nSentencing remarks", None), "Crown Court")
        self.assertEqual(jud.decided_of("no date", "2021-01-02"), "2021-01-02")

    def test_store_and_page_once(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        text = (HEAD + " Mr Ngole holds a Christian belief that same-sex marriage is wrong. " + FILLER +
                "His Christian belief on same-sex marriage was the reason for the withdrawal of the offer. " + FILLER)
        row = (99, "2026-12-01", "https://www.judiciary.uk/judgments/ngole/", "Felix Ngole -v- Touchstone Leeds", text)
        self.assertTrue(jud.store(conn, row, TAX, WL, "2026-12-22T09:00:00"))
        self.assertEqual(jud.held(conn), {"jud:99"})
        rows = courts_page.rows(conn)
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["c"], rows[0]["n"]), ("ca", "[2026] EWCA Civ 1562"))
        self.assertNotIn("jud", rows[0])
        # Find Case Law holds the same judgment: the page shows it once, from there.
        conn.execute("INSERT INTO items (id, captured_at, source_feed, item_type, title, url, event_date, issue_areas, extra) "
                     "VALUES ('fcl1', '2026-11-28', 'judgment', 'judgment', 'Ngole v Touchstone Leeds [2026] EWCA Civ 1562', "
                     "'https://caselaw.example/1', '2026-11-27', '[3]', ?)",
                     (json.dumps({"court": "Court of Appeal", "ncn": "[2026] EWCA Civ 1562"}),))
        rows = courts_page.rows(conn)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["u"], "https://caselaw.example/1")

    def test_tribunal_twin_shows_once(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        for key, title in (("et:young", "Ms L Young v Manchester City Council: 2401234/2024"),
                           ("jud:7", "Ms L Young -v- Manchester City Council")):
            conn.execute("INSERT INTO uk_court_rulings (key, jurisdiction, court, title, decided, url, areas, first_seen, last_seen) "
                         "VALUES (?, 'england-and-wales', 'Employment Tribunal', ?, '2026-11-23', 'https://x', '[3]', 'x', 'x')",
                         (key, title))
        rows = courts_page.rows(conn)
        self.assertEqual([r["t"] for r in rows], ["Ms L Young v Manchester City Council: 2401234/2024"])


if __name__ == "__main__":
    unittest.main()
