"""Scottish and Northern Irish court rulings (src/ingest/uk_courts.py, tools/uk_courts.py)."""

import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt  # noqa: E402
from src.ingest import uk_courts as uc  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "uk_courts")


def fixture(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as f:
        return f.read()


class ScotlandTests(unittest.TestCase):
    def test_search_reply(self):
        rulings, pages = uc.parse_sc(fixture("sc_search.json"))
        self.assertEqual(len(rulings), 3)
        self.assertEqual(pages, 4446)
        first = rulings[0]
        self.assertEqual(first.court, "High Court of Justiciary")
        self.assertEqual(first.decided, "2026-12-11")
        self.assertEqual(first.ncn, "[2026] HCJAC 56")
        self.assertTrue(first.pdf_url.startswith("https://www.scotcourts.gov.uk/media/"))
        self.assertTrue(first.key.startswith("sc:/media/"))
        self.assertIn("Lady Carmichael", first.judges)

    def test_ncn_from_file_name(self):
        self.assertEqual(uc.sc_ncn("/media/x/2013csih36-motion.pdf"), "[2013] CSIH 36")
        self.assertEqual(uc.sc_ncn("/media/x/2026scgla59-the-fiscal.pdf"), "[2026] SCGLA 59")
        self.assertIsNone(uc.sc_ncn("/media/x/appeal-by-spuc-pro-life.pdf"))

    def test_search_body_lists_everything_newest_first(self):
        import json
        body = json.loads(uc.sc_body(3))
        self.assertEqual((body["query"], body["indexType"], body["page"], body["limit"]),
                         ("", "Judgments", 3, 50))


class NorthernIrelandTests(unittest.TestCase):
    def test_year_listing(self):
        page = fixture("ni_list_2015.html")
        rulings = uc.parse_ni_list(page)
        self.assertEqual(len(rulings), 20)
        first = rulings[0]
        self.assertEqual((first.key, first.decided, first.ncn), ("ni:2015-niqb-106", "2015-12-21", "[2015] NIQB 106"))
        self.assertEqual(first.court, "High Court (Queen's Bench)")
        self.assertEqual(first.title, "Beechview Aviation Limited v Axa Insurance Limited")
        tribunal = [r for r in rulings if r.key == "ni:nivt-2614"][0]
        self.assertEqual((tribunal.court, tribunal.ncn), ("Valuation Tribunal", None))
        self.assertEqual(uc.ni_last_page(page), 16)
        self.assertEqual(uc.ni_last_page("<p>no pager</p>"), 0)

    def test_decision_page(self):
        pdf, ncn, decided = uc.parse_ni_decision(fixture("ni_decision_2026_nica_54.html"))
        self.assertTrue(pdf.startswith("https://www.judiciaryni.uk/files/judiciaryni/2026-12/"))
        self.assertTrue(pdf.endswith(".pdf"))
        self.assertEqual((ncn, decided), ("[2026] NICA 54", "2026-12-08"))


class GateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
        cls.wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))

    def test_one_stray_mention_is_not_a_ruling_on_our_ground(self):
        text = ("The pursuer sued for damages after a road traffic accident. " * 40
                + "Counsel mentioned abortion once in passing. "
                + "The court awarded damages for loss of earnings. " * 40)
        self.assertIsNone(uc.classify(filt, self.tax, self.wl, "Smith v Jones", text))

    def test_a_ruling_about_our_issue_is_kept(self):
        para = ("The petition challenges the buffer zone around the clinic under the Abortion "
                "Services (Safe Access Zones) (Scotland) Act 2024, and the regulation of abortion "
                "services. ")
        text = (para * 3 + "\n\n" + "Unrelated procedural history. " * 60 + "\n\n") * 4
        hit = uc.classify(filt, self.tax, self.wl, "Petition for judicial review", text)
        self.assertIsNotNone(hit)
        result, terms, _excerpt = hit
        self.assertTrue(result.issue_areas)
        self.assertTrue(terms)


class StoreTests(unittest.TestCase):
    def test_store_and_skip_held(self):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import uk_courts as tool
        conn = sqlite3.connect(":memory:")
        db.init_db(conn)
        tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
        wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
        r = uc.parse_sc(fixture("sc_search.json"))[0][0]
        tool.store(conn, r, tax, wl, "", "title", "2026-12-14T10:00:00")
        row = conn.execute("SELECT jurisdiction, ncn, areas, read FROM uk_court_rulings").fetchone()
        self.assertEqual(row, ("scotland", "[2026] HCJAC 56", "[]", "title"))
        self.assertEqual(tool.held(conn), {r.key})
        self.assertEqual(tool.newest(conn, "scotland"), "2026-12-11")
        self.assertEqual(tool.default_since(conn, "scotland"), "2026-11-20")


if __name__ == "__main__":
    unittest.main()
