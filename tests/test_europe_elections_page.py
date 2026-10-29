"""Elections pages for the EU and 13 European editions (src/europe_elections_page.py,
29 October 2026), from config/europe_elections.yaml. No network, no store."""

import datetime
import os
import re
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import europe_elections_page as eep  # noqa: E402

TODAY = datetime.date(2026, 10, 29)
CODES = ("eu", "de", "fr", "es", "it", "pt", "nl", "be", "at", "ch", "pl", "sk", "hr", "hu")
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class Config(unittest.TestCase):
    def setUp(self):
        self.eds = eep.load()

    def test_every_edition(self):
        self.assertEqual(set(self.eds), set(CODES))

    def test_every_fact_is_checked_or_marked(self):
        for code, ed in self.eds.items():
            facts = list(ed["last"]) + [ed["next"]] + list(ed.get("rules") or [])
            for f in facts:
                self.assertTrue(f.get("checked") or f.get("tbc"), (code, f.get("name") or f.get("topic")))

    def test_dates_are_iso_text(self):
        for code, ed in self.eds.items():
            for f in list(ed["last"]) + [ed["next"]]:
                for k in ("date", "from", "to"):
                    if f.get(k):
                        self.assertTrue(isinstance(f[k], str) and ISO.match(f[k]), (code, k, f[k]))
                if f.get("from"):
                    self.assertLess(f["from"], f["to"], code)

    def test_next_kinds(self):
        for code, ed in self.eds.items():
            nx = ed["next"]
            self.assertIn(nx["kind"], eep.KINDS, code)
            if nx["kind"] in ("called", "fixed"):
                self.assertTrue(nx.get("date"), code)
            elif nx["kind"] == "window":
                self.assertTrue(nx.get("from") and nx.get("to"), code)
            else:
                self.assertTrue(nx.get("by"), code)
                self.assertFalse(nx.get("date"), code)    # a "due" election never carries a day

    def test_known_dates(self):
        self.assertEqual(self.eds["es"]["next"]["date"], "2026-11-29")       # Real Decreto 806/2026, art. 2
        self.assertEqual(self.eds["ch"]["next"]["date"], "2027-10-24")       # BPR art. 19: second-last Sunday in October
        d = datetime.date(2027, 10, 24)
        self.assertEqual(d.weekday(), 6)
        self.assertEqual((d + datetime.timedelta(days=7)).month, 10)
        self.assertNotEqual((d + datetime.timedelta(days=14)).month, 10)


class Page(unittest.TestCase):
    def test_writes_each_edition(self):
        with tempfile.TemporaryDirectory() as site:
            for code in CODES:
                paths = eep.write(site, code, code.upper(), None, TODAY)
                self.assertEqual(len(paths), 1, code)
                html = open(paths[0], encoding="utf-8").read()
                self.assertIn('id="coming-up"', html)
                self.assertIn('id="results"', html)
                body = eep.page_html(code, eep.load()[code], code.upper(), TODAY).split("<script>")[0]
                self.assertIsNone(re.search(r">None<|None</|None –|– None", body), code)   # no Python None leaks

    def test_other_codes_write_nothing(self):
        with tempfile.TemporaryDirectory() as site:
            self.assertEqual(eep.write(site, "ca", "Canada", None, TODAY), [])
            self.assertEqual(eep.write(site, "uk", "UK", None, TODAY), [])
            self.assertFalse(os.path.exists(os.path.join(site, "ca", "elections.html")))

    def test_called_date_has_countdown_and_tbc_badge_shows(self):
        eds = eep.load()
        es = eep.page_html("es", eds["es"], "Spain", TODAY)
        self.assertIn('data-cd="2026-11-29"', es)
        self.assertIn("BOE-A-2026-20742", es)
        hu = eep.page_html("hu", eds["hu"], "Hungary", TODAY)
        self.assertIn("to be confirmed", hu)
        self.assertNotIn("data-cd=", hu.split("<script>")[0])     # nothing dated, no countdown

    def test_window(self):
        eds = eep.load()
        de = eep.page_html("de", eds["de"], "Germany", TODAY)
        self.assertIn("25 Jan 2029", de)
        self.assertIn("25 Mar 2029", de)

    def test_marks_unchecked_fact(self):
        ed = {"chamber": "X", "last": [{"name": "GE", "date": "2024-01-01"}],
              "next": {"kind": "due", "by": "2028", "name": "Next", "tbc": "not read"}, "rules": []}
        html = eep.page_html("xx", ed, "X", TODAY)
        self.assertIn('<span class="eu-tbc" title="not read">to be confirmed</span>', html)
        self.assertIn('<span class="eu-tbc">to be confirmed</span>', html)   # the last election: neither checked nor marked
        self.assertEqual(eep.tbc_count(ed), 2)


if __name__ == "__main__":
    unittest.main()
