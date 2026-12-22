"""Northern Ireland Industrial Tribunals and Fair Employment Tribunal decisions
(src/ingest/ni_tribunals.py, tools/ni_tribunals.py), 22 December 2026."""

import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import courts_page, db, filter as filt  # noqa: E402
from src.ingest import ni_tribunals as nt  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "ni_tribunals")
TAX = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
WL = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
FILLER = "The tribunal heard evidence about the rota and the payslips. " * 30


def page():
    with open(os.path.join(FIX, "results_2024_sex_p1.html"), encoding="utf-8") as f:
        return f.read()


class ListingTests(unittest.TestCase):
    def test_parse_results_page(self):
        p = page()
        self.assertEqual(nt.total(p), 246)
        rows = nt.parse(p)
        self.assertEqual(len(rows), 10)
        for d in rows:
            self.assertTrue(d.key.startswith("nit:"))
            self.assertRegex(d.decided, r"^2024-\d\d-\d\d$")
            self.assertRegex(d.target, r"^ctl00\$ContentPlaceHolder1\$lvResults\$ctrl\d\$lbViewDoc$")
            self.assertTrue(d.claimant and d.respondents)
        self.assertEqual(rows[0].target, "ctl00$ContentPlaceHolder1$lvResults$ctrl0$lbViewDoc")
        self.assertIn("Discrimination - Sex", rows[0].claims)

    def test_next_page_and_last_page(self):
        p = page()
        self.assertEqual(nt.next_page(p), "ctl00$ContentPlaceHolder1$lvResults$dpResults$ctl02$ctl00")
        last = p.replace(">Next</a>", ">2</a>")
        self.assertIsNone(nt.next_page(last))
        self.assertIsNone(nt.next_page("<html>no results</html>"))

    def test_forms(self):
        p = page()
        f = nt.add_claim(p, 2024, nt.CLAIMS[0])
        self.assertEqual(f["__VIEWSTATE"], "VIEWSTATE-CUT")
        self.assertEqual(f[nt.P + "ddlJurisdiction"], "Religious Belief/Political Opinion")
        self.assertEqual(f[nt.P + "txtDecisionIssuedYr"], "2024")
        self.assertIn(nt.P + "btnAddToSearch", f)
        s = nt.search(p, 2024)
        self.assertEqual(s[nt.P + "ddlJurisdiction"], "")
        self.assertIn(nt.P + "btnSearch", s)
        b = nt.postback(p, 2024, "x$y")
        self.assertEqual((b["__EVENTTARGET"], b["__EVENTARGUMENT"]), ("x$y", ""))
        self.assertTrue(nt.is_error("An error has occurred with the page you are trying to view."))

    def test_court_from_case_reference(self):
        d = nt.Decision("65/24FET", "A", "B", "", "2025-12-09", "t")
        self.assertEqual(d.court, "Fair Employment Tribunal")
        self.assertEqual(nt.Decision("1234/24IT", "A", "B", "", "", "t").court, "Industrial Tribunal")


class StoreTests(unittest.TestCase):
    def test_store_held_and_courts_page(self):
        import ni_tribunals as tool
        conn = db.init_db(sqlite3.connect(":memory:"))
        ours = nt.Decision("12/24FET", "Mr A", "B Ltd", "Religious Belief/Political Opinion", "2024-05-01", "t")
        text = ("The claimant is a committed Christian and holds Christian beliefs about marriage. " + FILLER +
                "He was dismissed after sharing his Christian beliefs about marriage between a man and a woman. "
                + FILLER)
        self.assertTrue(tool.store(conn, ours, text, TAX, WL, "2026-12-22T04:00:00"))
        off = nt.Decision("99/24FET", "Ms C", "D Ltd", "Religious Belief/Political Opinion", "2024-06-01", "t")
        self.assertFalse(tool.store(conn, off, "Holiday pay and the rota. " + FILLER, TAX, WL, "2026-12-22T04:00:00"))
        self.assertEqual(tool.held(conn), {"nit:12/24FET:2024-05-01", "nit:99/24FET:2024-06-01"})
        row = conn.execute("SELECT jurisdiction, court, ncn, url, pdf_url, read FROM uk_court_rulings "
                           "WHERE key='nit:12/24FET:2024-05-01'").fetchone()
        self.assertEqual(row, ("northern-ireland", "Fair Employment Tribunal", "12/24FET", nt.SEARCH, None, "read"))
        rows = courts_page.stored_rulings(conn)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["c"], "trib")
        self.assertIn("12/24FET", rows[0]["ul"])
        self.assertEqual(rows[0]["t"], "Mr A v B Ltd (12/24FET)")

    def test_a_sectarian_claim_is_not_our_ground(self):
        import ni_tribunals as tool
        conn = db.init_db(sqlite3.connect(":memory:"))
        d = nt.Decision("5/24FET", "Mr P", "Q Ltd", "FET - Religious Belief / Political Opinion", "2024-02-01", "t")
        text = ("The claimant is of the Roman Catholic faith and the respondent's staff were Protestant. " + FILLER +
                "He said he was treated less favourably because of his Roman Catholic faith. " + FILLER)
        self.assertFalse(tool.store(conn, d, text, TAX, WL, "2026-12-22T08:00:00"))

    def test_regate_takes_held_sectarian_rows_off(self):
        import json
        import ni_tribunals as tool
        from src import court_gate
        conn = db.init_db(sqlite3.connect(":memory:"))
        for key, terms, areas in (("nit:1/10FET:2010-01-01", ["Catholic faith"], [8]),
                                  ("nit:2/10FET:2010-01-02", ["Ashers", "Christian belief"], [8, 9])):
            conn.execute("INSERT INTO uk_court_rulings (key, jurisdiction, court, title, areas, matched_terms, excerpt, "
                         "first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?)",
                         (key, "northern-ireland", "Fair Employment Tribunal", "A v B", json.dumps(areas),
                          json.dumps(terms), "x", "x", "x"))
        self.assertEqual(court_gate.regate_held(conn, "nit:", TAX, WL, tool.DROP), (2, 1))
        rows = dict(conn.execute("SELECT key, areas FROM uk_court_rulings").fetchall())
        self.assertEqual(rows["nit:1/10FET:2010-01-01"], "[]")
        self.assertNotEqual(rows["nit:2/10FET:2010-01-02"], "[]")

    def test_words_refuses_what_is_not_a_decision(self):
        import ni_tribunals as tool
        with self.assertRaises(ValueError):
            tool.words(b"<html>error</html>")

    def test_words_reads_a_docx(self):
        import io
        import zipfile
        import ni_tribunals as tool
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("word/document.xml", "<w:document><w:body><w:p><w:r><w:t>FAIR EMPLOYMENT</w:t></w:r></w:p>"
                                            "<w:p><w:r><w:t>TRIBUNAL</w:t></w:r></w:p></w:body></w:document>")
        self.assertEqual(tool.words(buf.getvalue()), "FAIR EMPLOYMENT TRIBUNAL")

    def test_words_reads_an_old_word_doc(self):
        import shutil
        import ni_tribunals as tool
        if not (shutil.which("textutil") or shutil.which("soffice") or shutil.which("libreoffice")):
            self.skipTest("no .doc converter on this machine")
        with open(os.path.join(FIX, "decision_40_10FET.doc"), "rb") as f:
            text = tool.words(f.read())
        self.assertIn("CASE REF: 40/10FET", text)
        self.assertIn("Perfecseal Limited", text)


class NoIndexTests(unittest.TestCase):
    def test_site_sends_noindex_on_every_path(self):
        import json
        from src import partner
        conf = json.loads(partner.vercel_json())
        rule = [h for h in conf["headers"] if h["source"] == "/(.*)"]
        self.assertEqual(rule[0]["headers"], [{"key": "X-Robots-Tag", "value": "noindex, nofollow"}])


if __name__ == "__main__":
    unittest.main()
