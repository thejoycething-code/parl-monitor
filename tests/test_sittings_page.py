"""The sitting calendar (src/sittings_page.py, 26 October 2026)."""

import datetime
import json
import os
import re
import sqlite3
import tempfile
import unittest

from src import db, sitting_days, sittings_page

TODAY = datetime.date(2026, 10, 26)
STAMP = "2026-10-26T00:25:14Z"
ROWS = [
    ("Commons", "recess", "2026-11-05", "2026-11-09", "Recess - Commons", "whatson-api"),
    ("Lords", "recess", "2026-11-05", "2026-11-06", "Recess - Lords", "whatson-api"),
    ("Commons", "non-sitting", "2026-10-30", "2026-10-30", "Non-sitting Friday - Commons", "whatson-api"),
    ("Holyrood", "chamber", "2026-10-27", "2026-10-27", "2pm", "data.parliament.scot"),
    ("Holyrood", "chamber", "2026-10-29", "2026-10-29", "1.30pm", "data.parliament.scot"),
    ("Holyrood", "recess", "2026-12-19", "2027-01-03", "S7M-00153", "data.parliament.scot"),
    ("Senedd", "plenary", "2026-11-03", "2026-11-03", "16420", "senedd-ws"),
    ("Senedd", "plenary", "2026-11-04", "2026-11-04", "16421", "senedd-ws"),
    ("NI Assembly", "recess", "2026-10-24", "2026-11-01", "Halloween 2026", "niassembly"),
    ("NI Assembly", "plenary", "2026-11-03", "2026-11-03", "12:00-17:30", "niassembly"),
    ("NI Assembly", "recess", "2026-08-01", "2026-08-31", "Summer 2026", "niassembly"),     # long past: left out
]


def store():
    conn = sqlite3.connect(":memory:")
    db.init_db(conn)
    sitting_days.ensure_table(conn)
    conn.executemany('INSERT INTO sitting_calendar (legislature, kind, start, "end", label, source, fetched_at) '
                     "VALUES (?, ?, ?, ?, ?, ?, ?)", [r + (STAMP,) for r in ROWS])
    return conn


class SittingsPage(unittest.TestCase):
    def build(self, conn=None):
        with tempfile.TemporaryDirectory() as site:
            path = sittings_page.build(site, conn or store(), today=TODAY)
            self.assertTrue(path.endswith("sittings.html"))
            with open(path, encoding="utf-8") as handle:
                return handle.read()

    def data(self, page):
        return json.loads(re.search(r"window\.SC = (\{.*?\});\n", page, re.S).group(1))

    def test_confirmed_days_carry_their_stored_times(self):
        d = self.data(self.build())
        st = sittings_page.status(d, "Holyrood", "2026-10-27")
        self.assertEqual((st["s"], st["r"][6]), ("sit", "2pm"))
        self.assertEqual(sittings_page.status(d, "Holyrood", "2026-10-29")["r"][6], "1.30pm")
        ni = sittings_page.status(d, "NI Assembly", "2026-11-03")
        self.assertEqual((ni["s"], ni["r"][6]), ("sit", "12:00-17:30"))
        sen = sittings_page.status(d, "Senedd", "2026-11-03")
        self.assertEqual((sen["s"], sen["r"][5], sen["r"][6]), ("sit", "16420", ""))
        self.assertIn("MId=16420", sen["r"][7])

    def test_inside_a_published_list_an_unlisted_day_is_not_a_sitting(self):
        d = self.data(self.build())
        legs = {x["k"]: x for x in d["legs"]}
        self.assertEqual((legs["Holyrood"]["upto"], legs["Senedd"]["upto"], legs["NI Assembly"]["upto"]),
                         ("2026-10-29", "2026-11-04", "2026-11-03"))
        self.assertIsNone(legs["Commons"]["upto"])
        self.assertEqual(sittings_page.status(d, "Holyrood", "2026-10-28")["s"], "off")       # Wednesday, unlisted
        self.assertEqual(sittings_page.status(d, "Senedd", "2026-10-27")["s"], "off")

    def test_beyond_the_lists_the_usual_pattern_is_expected(self):
        d = self.data(self.build())
        S = sittings_page.status
        self.assertEqual(S(d, "Holyrood", "2026-11-03")["s"], "exp")       # Tuesday
        self.assertEqual(S(d, "Holyrood", "2026-11-02")["s"], "off")       # Monday: no Chamber
        self.assertEqual(S(d, "NI Assembly", "2026-11-09")["s"], "exp")    # Monday
        self.assertEqual(S(d, "NI Assembly", "2026-11-11")["s"], "off")    # Wednesday
        self.assertEqual(S(d, "Senedd", "2026-11-10")["s"], "unknown")     # beyond its list: never expected
        self.assertEqual(S(d, "Commons", "2026-10-26")["s"], "exp")        # Westminster: always expected
        self.assertEqual(S(d, "Commons", "2026-10-30")["s"], "nonsit")
        self.assertEqual(S(d, "Lords", "2026-10-30")["s"], "exp")
        self.assertEqual(S(d, "Commons", "2026-10-31")["s"], "weekend")

    def test_recesses_named_as_their_sources_name_them(self):
        page = self.build()
        d = self.data(page)
        rec = {(r[0], r[2]): r for r in d["rows"] if r[1] == "recess"}
        self.assertEqual(rec[("NI Assembly", "2026-10-24")][4], "Halloween 2026")
        self.assertEqual(rec[("Commons", "2026-11-05")][4], "Recess")
        hol = rec[("Holyrood", "2026-12-19")]
        self.assertEqual((hol[4], hol[5]), ("Recess", "S7M-00153"))
        self.assertIn("votes-and-motions/S7M-00153", hol[7])
        self.assertNotIn(("NI Assembly", "2026-08-01"), rec)
        self.assertEqual(sittings_page.status(d, "NI Assembly", "2026-10-27")["s"], "recess")
        self.assertEqual(sittings_page.status(d, "NI Assembly", "2026-10-25")["s"], "recess")   # a recess weekend stays shaded
        nonsit = [r for r in d["rows"] if r[1] == "non-sitting"][0]
        self.assertEqual(nonsit[4], "Non-sitting Friday")

    def test_page_shell_footer_and_rule(self):
        page = self.build()
        self.assertIn('id="sc-grid"', page)
        self.assertIn('id="sc-rec"', page)
        self.assertIn('id="sc-legs"', page)
        self.assertIn("Confirmed or expected.", page)
        for src in ("whatson.parliament.uk", "data.parliament.scot", "business.senedd.wales", "niassembly.gov.uk"):
            self.assertIn(src, page)
        self.assertIn("(read 26 Oct 2026)", page)
        legs = [x["k"] for x in self.data(page)["legs"]]
        self.assertEqual(legs, ["Commons", "Lords", "Holyrood", "Senedd", "NI Assembly"])

    def test_no_table_builds_an_empty_calendar(self):
        page = self.build(sqlite3.connect(":memory:"))
        d = self.data(page)
        self.assertEqual(d["rows"], [])
        self.assertIn("not read yet", page)


if __name__ == "__main__":
    unittest.main()
