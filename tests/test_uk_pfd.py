"""Coroners' prevention of future deaths reports (tools/uk_pfd.py), 22 December 2026."""

import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import uk_pfd as pfd  # noqa: E402
from src import courts_page, db, filter as filt  # noqa: E402

TAX = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
WL = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
FILLER = "The coroner heard evidence from the trust and the family about the referral. " * 30
REPLY = [{"id": 134807, "date": "2026-12-18T14:55:05", "link": "https://www.judiciary.uk/prevention-of-future-death-reports/a-b/",
          "title": {"rendered": "Alice B : Prevention of Future Deaths Report"},
          "content": {"rendered": "<p>Date of report: 08/07/2026</p><p>Ref: 2026-0507</p><p>Deceased name: Alice B</p>"}}]
PAGE = ('<a href="https://www.judiciary.uk/wp-content/uploads/2023/12/2023-0001-Response-from-NHS.pdf">r</a>'
        '<a href="https://www.judiciary.uk/wp-content/uploads/2023/12/Alice-B-Prevention-of-future-deaths-report.pdf">x</a>')


class PfdTests(unittest.TestCase):
    def test_listing(self):
        url = pfd.page_url(3)
        self.assertTrue(url.startswith("https://www.judiciary.uk/wp-json/wp/v2/pfd?"))
        self.assertIn("page=3", url)
        self.assertIn("order=desc", url)
        rows = pfd.parse(json.dumps(REPLY))
        self.assertEqual(len(rows), 1)
        pid, published, link, title, text = rows[0]
        self.assertEqual((pid, published, title), (134807, "2026-12-18", "Alice B"))
        self.assertEqual(pfd.report_date(text, published), "2026-07-08")
        self.assertEqual(pfd.ref_of(text), "2026-0507")
        self.assertEqual(pfd.report_date("no date", "2020-01-01"), "2020-01-01")

    def test_report_pdf_skips_responses(self):
        self.assertTrue(pfd.report_pdf(PAGE).endswith("Alice-B-Prevention-of-future-deaths-report.pdf"))
        self.assertIsNone(pfd.report_pdf("<p>nothing</p>"))

    def test_store_and_page(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        text = ("Alice had waited three years for the gender identity clinic and her gender dysphoria went "
                "untreated. " + FILLER + "The gender identity service waiting list was the subject of concern. " + FILLER)
        row = (1, "2023-12-05", "https://www.judiciary.uk/prevention-of-future-death-reports/a/", "Alice B", text)
        self.assertTrue(pfd.store(conn, row, TAX, WL, "2026-12-22T09:00:00"))
        self.assertFalse(pfd.store(conn, (2, "2023-12-06", "https://x/b/", "Carl D", "A fall on the stairs. " + FILLER),
                                   TAX, WL, "2026-12-22T09:00:00"))
        self.assertEqual(pfd.held(conn), {"pfd:1", "pfd:2"})
        rows = courts_page.stored_rulings(conn)
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["c"], rows[0]["st"]), ("coroner", "Report"))
        self.assertIn(("coroner", "Coroners' reports"), courts_page.GROUPS)


if __name__ == "__main__":
    unittest.main()
