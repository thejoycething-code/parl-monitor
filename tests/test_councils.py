import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)

import pull_councils as pc  # noqa: E402
from src import councils, db  # noqa: E402


class Control(unittest.TestCase):
    def test_open_council_data_codes(self):
        self.assertEqual(councils.control("LAB")["label"], "Labour majority")
        self.assertTrue(councils.control("LAB")["firm"])
        self.assertEqual(councils.control("CON min")["label"], "Conservative minority")
        self.assertFalse(councils.control("CON min")["firm"])
        self.assertEqual(councils.control("LD/IND")["label"], "Lib Dem–Independent coalition")
        self.assertEqual(councils.control("LAB Mayor")["label"], "Labour mayor")
        self.assertEqual(councils.control("SNP plurality")["label"], "No overall control (SNP largest)")
        for none in ("", None, "NOC", "NULL"):
            self.assertEqual(councils.control(none)["label"], "No overall control")

    def test_party_names_and_types(self):
        self.assertEqual(councils.party("Conservative and Unionist"), "Conservative")
        self.assertEqual(councils.party("Green Party (E&W)"), "Green Party")
        self.assertEqual(councils.party("Democratic Unionist Party - D.U.P."), "DUP")
        self.assertEqual(councils.party("Independent / Other"), "Independent or other")
        self.assertEqual(councils.type_of("E10000003"), "County council")
        self.assertEqual(councils.type_of("N09000003"), "Northern Ireland council")


class Collector(unittest.TestCase):
    def test_names(self):
        self.assertEqual(pc.norm("Abbey ED"), pc.norm("Abbey"))
        self.assertEqual(pc.norm("St. Mary's Ward"), "st marys")
        self.assertEqual(pc.council_key("Blackburn with Darwen Borough Council"), pc.council_key("Blackburn with Darwen"))
        self.assertEqual(pc.council_key("Kingston upon Thames London Borough Council"), "kingston upon thames")
        self.assertEqual(pc.council_key("City of London"), "city of london")
        self.assertEqual(pc.council_key("City of York Council"), pc.council_key("York"))
        self.assertNotEqual(pc.council_key("New York City Council"), pc.council_key("York"))

    def test_ward_results(self):
        text = ("{{Election box begin |title=Audley & Queen's Park (3 seats)}}"
                "{{Election box winning candidate with party link|party=Independent politician|candidate=Aadil Chopdat|votes=886|percentage=38.3}}"
                "{{Election box candidate with party link|party=Labour Party (UK)|candidate=Ehsan Raja*|votes=427|percentage=18.4}}"
                "{{Election box end}}")
        self.assertEqual(pc.ward_results(text), [("Audley & Queen's Park", [
            {"candidate": "Aadil Chopdat", "party": "Independent politician", "votes": 886, "share": 38.3, "elected": 1},
            {"candidate": "Ehsan Raja*", "party": "Labour Party", "votes": 427, "share": 18.4, "elected": 0}])])


class Pages(unittest.TestCase):
    def test_council_page_and_seat_councillors(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        conn.execute("INSERT INTO council (code, name, year, total, seats, control, next_election, last_election, wiki_url) VALUES "
                     "('E06000008', 'Blackburn with Darwen', 2026, 51, '{\"lab\": 20, \"other\": 31}', 'IND min', '2027-05-06', '2026', 'https://en.wikipedia.org/x')")
        conn.execute("INSERT INTO council_history (code, name, year, total, seats, control) VALUES "
                     "('E06000008', 'Blackburn with Darwen', 2025, 51, '{\"lab\": 30, \"other\": 21}', 'LAB'), "
                     "('E06000008', 'Blackburn with Darwen', 2026, 51, '{\"lab\": 20, \"other\": 31}', 'IND min')")
        conn.execute("INSERT INTO council_wards (ward_code, ward, lad_code, pcon_code) VALUES ('E05001', 'Audley', 'E06000008', 'E14001102')")
        conn.execute("INSERT INTO councillors (council_code, ward, ward_code, name, party) VALUES "
                     "('E06000008', 'Audley', 'E05001', 'Aadil Chopdat', 'Independent / Other')")
        conn.execute("INSERT INTO local_results VALUES ('E06000008', '2026', 'Audley', 1, 'Aadil Chopdat', 'Independent politician', 886, 38.3, 1, 'https://en.wikipedia.org/x')")
        self.assertEqual(councils.seat_councillors(conn), {"E14001102": [("E06000008", "Audley", [["Aadil Chopdat", "Independent or other"]])]})
        data = councils.map_data(conn)["E06000008"]
        self.assertEqual((data["ctl"], data["firm"], data["s"]), ("Independent minority", False, "blackburn-with-darwen"))
        with tempfile.TemporaryDirectory() as site:
            self.assertEqual(councils.write(site, conn, {"E14001102": "Blackburn"}), 1)
            with open(os.path.join(site, "councils", "blackburn-with-darwen.html"), encoding="utf-8") as h:
                page = h.read()
        self.assertIn("Independent minority", page)
        self.assertIn("Aadil Chopdat", page)
        self.assertIn("2026 election, by ward", page)
        self.assertIn('/constituencies/blackburn.html', page)
        self.assertIn("Share of seats since 2025", page)


if __name__ == "__main__":
    unittest.main()
