"""The US Constituencies pages (29 October 2026): tools/pull_us_seat_results.py
(the House Clerk's roll, congress-legislators' House terms, the FEC's
results), the boundary reader (tools/fetch_boundaries.us_seat) and the pages
(src/us_constituencies.py). Fixtures (tests/fixtures/us_seats/) are the
Clerk's MemberData.xml and the FEC's results index as read from the Mac Mini
on 29 October 2026, congress-legislators' files cut to the members of five
districts, and the FEC's 2016, 2020 and 2022 House sheets cut to the same
districts (the real header and rows, re-written as small .xlsx files). No
network."""

import datetime
import gzip
import json
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import country_site, db, us_store  # noqa: E402
from src import us_constituencies as uc  # noqa: E402
from src.http import FetchError  # noqa: E402
import fetch_boundaries as fb  # noqa: E402
import pull_us_seat_results as pr  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "us_seats")
STAMP = "2026-10-29T18:00:00+00:00"
TODAY = datetime.date(2026, 10, 29)


def raw(name):
    with gzip.open(os.path.join(FIX, name + ".gz"), "rb") as fh:
        return fh.read()


FILES = {pr.MEMBERDATA_URL: "MemberData.xml", pr.LEGISLATORS.format("current"): "legislators-current.json",
         pr.LEGISLATORS.format("historical"): "legislators-historical.json", pr.FEC_INDEX: "fec-results-index.html",
         pr.FEC_FILES["2016"]: "fec-2016-sample.xlsx", pr.FEC_FILES["2020"]: "fec-2020-sample.xlsx",
         pr.FEC_FILES["2022"]: "fec-2022-sample.xlsx"}


class Client:
    def __init__(self, refuse=()):
        self.refuse, self.asked = set(refuse), []

    def _get(self, url, feed, slug):
        self.asked.append(url)
        if url in self.refuse or url not in FILES:
            raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found" if url not in FILES else "HTTP Error 403: Forbidden")
        return raw(FILES[url])

    def get_text(self, url, feed, slug, **_kw):
        return self._get(url, feed, slug).decode("utf-8")

    def get_bytes(self, url, feed, slug, **_kw):
        return self._get(url, feed, slug)


def store(client=None, full=False):
    conn = us_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))
    old = pr.MIN_RESULT_ROWS
    pr.MIN_RESULT_ROWS = 5                  # the fixtures hold five districts, not 435
    try:
        gaps = pr.run(conn, client or Client(refuse={pr.FEC_FILES["2018"]}), STAMP, full=full, log=lambda *a, **k: None)
    finally:
        pr.MIN_RESULT_ROWS = old
    return conn, gaps


class Parse(unittest.TestCase):
    def test_the_roll(self):
        rows, published = pr.parse_memberdata(raw("MemberData.xml"))
        self.assertEqual(published, "October 1, 2026")
        self.assertEqual(len(rows), 441)
        by = {r["seat"]: r for r in rows}
        self.assertEqual((by["NY17"]["name"], by["NY17"]["party"], by["NY17"]["sworn_date"]), ("Michael Lawler", "R", "2025-01-03"))
        fl20 = by["FL20"]
        self.assertEqual((fl20["vacant"], fl20["predecessor"], fl20["predecessor_party"], fl20["vacated"]),
                         (1, "Sheila Cherfilus-McCormick", "D", "2026-04-21"))
        self.assertIn("AS00", by)                           # the Clerk's AQ00
        self.assertNotIn("AQ00", by)
        self.assertEqual(sum(r["vacant"] for r in rows), 2)

    def test_terms(self):
        terms = pr.parse_terms(json.loads(raw("legislators-historical.json")), "historical")
        self.assertTrue(all(t["seat"][:2] in ("NY", "AK", "FL", "GA") for t in terms))
        lowey = [t for t in terms if t["name"] and "Lowey" in t["name"]]
        self.assertTrue(lowey and all(t["seat"] in ("NY20", "NY18", "NY17") for t in lowey))
        self.assertEqual(pr.seat("AK", 0), "AK00")
        self.assertEqual(pr.seat("NY", "17"), "NY17")
        self.assertEqual(pr.seat("AL", -1), "AL00")

    def test_fec_house_sheet(self):
        rows = pr.parse_fec_house(raw("fec-2020-sample.xlsx"), "2020", "u")
        ny = [r for r in rows if r["seat"] == "NY17"]
        jones = ny[0]
        # On the Democratic and Working Families lines: the FEC's combined total, once, under the Democrats.
        self.assertEqual((jones["candidate"], jones["party"], jones["votes"], jones["elected"]), ("Mondaire Jones", "D", 197354, 1))
        self.assertEqual(sum(1 for r in ny if r["candidate"] == "Mondaire Jones"), 1)
        # Primary-only candidates are left out; write-ins are one row.
        self.assertNotIn("Adam P. Schleifer", [r["candidate"] for r in ny])
        self.assertEqual([r["candidate"] for r in ny].count("Write-ins"), 1)
        self.assertAlmostEqual(sum(r["share"] for r in ny), 100.0, delta=0.1)
        fl5 = [r for r in rows if r["seat"] == "FL05"]
        self.assertTrue(any(r["note"] and "unopposed" in r["note"] for r in fl5) or fl5[0]["votes"])

    def test_fec_index_link(self):
        index = raw("fec-results-index.html").decode("utf-8")
        self.assertIsNone(pr.fec_links(index, 2024))          # no 2024 results page linked on 29 October 2026
        self.assertTrue(pr.fec_links(index, 2022).endswith("federal-elections-2022/"))

    def test_boundary_codes(self):
        self.assertEqual(fb.us_seat("12", "20"), "FL20")
        self.assertEqual(fb.us_seat("02", "00"), "AK00")
        self.assertEqual(fb.us_seat("11", "98"), "DC00")
        self.assertIsNone(fb.us_seat("99", "01"))


class Store(unittest.TestCase):
    def test_a_run(self):
        conn, gaps = store()
        self.assertEqual(len(gaps), 1)                      # the 2018 file refused: a gap, read again next run
        self.assertIn("2018", gaps[0])
        q = lambda sql: conn.execute(sql).fetchall()  # noqa: E731
        self.assertEqual(q("SELECT COUNT(*), SUM(vacant) FROM us_house_roll")[0], (441, 2))
        self.assertEqual({r[0] for r in q("SELECT DISTINCT election FROM us_seat_results")}, {"2016", "2020", "2022"})
        self.assertTrue(q("SELECT COUNT(*) FROM us_seat_terms WHERE source = 'historical'")[0][0] > 100)

    def test_the_next_run_reads_only_what_is_missing(self):
        conn, _gaps = store()
        client = Client()
        old = pr.MIN_RESULT_ROWS
        pr.MIN_RESULT_ROWS = 5
        try:
            pr.run(conn, client, "2026-11-05T18:00:00+00:00", log=lambda *a, **k: None)
        finally:
            pr.MIN_RESULT_ROWS = old
        self.assertNotIn(pr.LEGISLATORS.format("historical"), client.asked)
        self.assertNotIn(pr.FEC_FILES["2016"], client.asked)
        self.assertIn(pr.FEC_FILES["2018"], client.asked)      # the cycle that failed
        self.assertIn(pr.FEC_INDEX, client.asked)              # 2024 looked for, not yet linked

    def test_a_refused_roll_keeps_the_stored_one(self):
        conn, _gaps = store()
        gaps = pr.run(conn, Client(refuse={pr.MEMBERDATA_URL}), "2026-11-05T18:00:00+00:00", log=lambda *a, **k: None)
        self.assertTrue(any("member file" in g for g in gaps))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM us_house_roll").fetchone()[0], 441)


class Pages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.conn, _gaps = store()
        cls.site = tempfile.mkdtemp()
        cls.paths = uc.write(cls.site, "us", cls.conn, TODAY)

    def read(self, rel):
        with open(os.path.join(self.site, rel), encoding="utf-8") as fh:
            return fh.read()

    def test_written(self):
        self.assertEqual(sum(1 for p in self.paths if "/constituencies/" in p), 441)
        self.assertTrue(os.path.exists(os.path.join(self.site, "geo", "us-cd.geojson")))
        self.assertEqual(uc.write(self.site, "ca", self.conn, TODAY), [])

    def test_index(self):
        html = self.read("us/constituencies.html")
        self.assertIn("Constituencies", html)
        self.assertIn("not yet published its 2024 House results", html)
        self.assertIn("on the lines in force then", html)
        data = json.JSONDecoder().raw_decode(html.split("window.CS = ")[1])[0]
        ny = data["seats"]["NY17"]
        self.assertEqual((ny["mp"], ny["pt"], ny["maj"], ny["lab"]), ("Michael Lawler", "Republican", 1820, "2022 general election"))
        fl = data["seats"]["FL20"]
        self.assertEqual(fl["pt"], "Vacant")
        self.assertIn("resignation of Sheila Cherfilus-McCormick", fl["cause"])
        self.assertTrue(data["seats"]["DC00"]["del"])

    def test_a_district_page(self):
        html = self.read("us/constituencies/new-york-17.html")
        self.assertIn("New York&#x27;s 17th district", html)
        self.assertIn("Vote share since 2016", html)
        self.assertIn("2020 general election", html)
        self.assertIn("Mondaire Jones", html)
        self.assertIn("Members for this number", html)
        self.assertIn("Nita M. Lowey", html)
        self.assertIn("The number is not the place", html)
        vacant = self.read("us/constituencies/florida-20.html")
        self.assertIn("Vacant on the Clerk", vacant)

    def test_names(self):
        self.assertEqual(uc.seat_name("AK00"), "Alaska at large")
        self.assertEqual(uc.seat_name("PR00"), "Puerto Rico (resident commissioner)")
        self.assertEqual(uc.slug("FL20"), "florida-20")
        self.assertEqual(uc.short_name("AK00"), "AK-AL")

    def test_the_sidebar(self):
        old = country_site.SITE_DIR
        try:
            country_site.use_site(self.site)
            ed = country_site.edition("us")
        finally:
            country_site.use_site(old)
        self.assertEqual(country_site.country_active(ed, "constituencies/new-york-17.html"), "/us/constituencies.html")


if __name__ == "__main__":
    unittest.main()
