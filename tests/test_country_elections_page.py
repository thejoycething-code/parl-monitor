"""The Canada edition's Elections page (src/country_elections_page.py, 28
October 2026), from a store filled by tools/ca_elections.py's fixture run."""

import os
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from src import country_elections_page as cep  # noqa: E402
import test_ca_elections as tce  # noqa: E402

TODAY = tce.TODAY


def filled():
    conn = tce.store()
    old = tce.ce.GE45_MIN_ROWS
    tce.ce.GE45_MIN_ROWS = 50
    try:
        run = tce.ce.Run(conn, tce.FakeClient(), TODAY, log=lambda *a, **k: None)
        run.results()
        run.byelections()
        run.config(tce.ce.load_config(), offline=True)
    finally:
        tce.ce.GE45_MIN_ROWS = old
    # a floor-crosser: the seat's winner sat as an Independent at the end
    conn.execute("INSERT INTO ca_members (person_id, name, party, constituency) VALUES "
                 "('1', 'Cathay Wagantall', 'Independent', 'Yorkton—Melville')")
    conn.execute("UPDATE ca_members SET as_of = '2026-06-17T15:30:00'")
    conn.execute("INSERT INTO ca_elections (election_key, kind, jurisdiction, district_number, district, province, status, "
                 "vacancy_date, call_from, call_by, earliest_poll, url, last_seen) VALUES ('fed-by-47014-2026-09-01', 'fed-by', 'ca', "
                 "'47014', 'Yorkton–Melville', 'Saskatchewan', 'vacant', '2026-09-01', '2026-09-12', '2027-02-28', '2026-10-19', 'r', 's')")
    conn.commit()
    return conn


class Data(unittest.TestCase):
    def setUp(self):
        self.conn = filled()

    def test_coming_up(self):
        cards = cep.coming_up(self.conn, TODAY)
        brant = next(c for c in cards if c["area"] == "Brantford–Brant South")
        self.assertIsNone(brant["d"])
        self.assertEqual(brant["defending"], "Conservative")
        self.assertIn("Larry Brock, the 2025 general election", brant["note"])
        self.assertIn("between 2 Oct 2026 and 20 Mar 2027", brant["line"])
        york = next(c for c in cards if c["area"] == "Yorkton–Melville")
        self.assertIn("sat as Independent in the House's last record of them (17 Jun 2026)", york["note"])
        ge = next(c for c in cards if c["kind"] == "Federal general election")
        self.assertEqual(ge["d"], "2029-10-15")
        # Quebec voted on 5 October 2026: its next is 2030; Ontario's 2029
        self.assertEqual(next(c for c in cards if c["area"] == "Quebec")["d"], "2030-10-07")
        self.assertTrue(all(c["d"] is None or c["d"] >= TODAY.isoformat() for c in cards))
        nwt = next(c for c in cards if c["kind"] == "Territorial by-election")
        self.assertEqual((nwt["area"], nwt["d"]), ("Inuvik Twin Lakes", "2026-11-24"))
        # the held by-elections of 31 August are not coming up
        self.assertFalse(any(c["area"] == "Beaches–East York" for c in cards))

    def test_recent_results(self):
        rows = cep.byelection_results(self.conn)
        terre = next(r for r in rows if r["seat"] == "Terrebonne")
        self.assertEqual((terre["party"], terre["result"]), ("Liberal", "hold"))
        pending = [r for r in rows if not r["official"]]
        self.assertEqual(sorted(r["seat"] for r in pending), ["Beaches–East York", "Chicoutimi–Le Fjord", "North Vancouver–Capilano"])
        chic = next(r for r in pending if r["seat"] == "Chicoutimi–Le Fjord")
        self.assertEqual(chic["prev"], "Conservative")


class Page(unittest.TestCase):
    def test_written_for_canada_only_and_with_data(self):
        conn = filled()
        with tempfile.TemporaryDirectory() as site:
            paths = cep.write(site, "ca", "Canada", conn, TODAY)
            with open(paths[0], encoding="utf-8") as h:
                page = h.read()
            self.assertIn("Elections · Canada", page)
            self.assertIn("Provinces and territories at a glance", page)
            self.assertIn("official results not yet published", page)
            self.assertIn("Open Government Licence – Canada", page)
            self.assertIn('data-cd="2029-10-15"', page)
            body = cep.page_html(conn, "Canada", TODAY)
            self.assertNotIn("—", body[body.index("<body>"):body.index("<script>")])     # no em dashes
            self.assertEqual(cep.write(site, "us", "United States", conn, TODAY), [])
            self.assertEqual(cep.write(site, "ca", "Canada", tce.store(), TODAY), [])
            self.assertFalse(os.path.exists(os.path.join(site, "ca", "elections.html")))

    def test_sidebar_links_it_before_5ca(self):
        from src import country_site
        with tempfile.TemporaryDirectory() as site:
            os.makedirs(os.path.join(site, "ca"))
            for f in ("elections.html", "5ca.html"):
                open(os.path.join(site, "ca", f), "w").close()
            with mock.patch.object(country_site, "SITE_DIR", site):
                ed = country_site.edition("ca")
            labels = [t[1] for t in ed["tools"]]
            self.assertLess(labels.index("Elections"), labels.index("5CA"))
            self.assertEqual(country_site.country_active(ed, "elections.html"), "/ca/elections.html")


if __name__ == "__main__":
    unittest.main()
