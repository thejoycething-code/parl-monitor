"""Australia's Constituencies pages (29 October 2026): the AEC boundary
conversion (tools/fetch_boundaries.py --au), the results puller
(tools/pull_au_seat_results.py: read once, gaps keep rows) and the pages
(src/au_constituencies.py), on the AEC Tally Room's own pages and downloads
as read from the Mac Mini on 29 October 2026 (tests/fixtures/au_seat_results/).
No network."""

import datetime
import gzip
import json
import os
import re
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tests"))

import fetch_boundaries as fb  # noqa: E402
import pull_au_seat_results as pull  # noqa: E402
from src import au_constituencies as ac, au_parties, au_store, country_site, db  # noqa: E402
from src.http import FetchError  # noqa: E402
from test_ca_constituencies import dbf, shapefile  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "au_seat_results")
STAMP = "2026-10-29T11:00:00+00:00"
TODAY = datetime.date(2026, 10, 29)
R = "https://results.aec.gov.au/"
PAGES = {pull.INDEX_URL: "index.html",
         R + "31496/Website/HouseDefault-31496.htm": "HouseDefault-31496.htm",
         R + "31496/Website/HouseDownloadsMenu-31496-Csv.htm": "HouseDownloadsMenu-31496-Csv.htm",
         R + "31496/Website/Downloads/HouseFirstPrefsByCandidateByVoteTypeDownload-31496.csv":
             "HouseFirstPrefsByCandidateByVoteTypeDownload-31496.csv",
         R + "31496/Website/Downloads/HouseTcpByCandidateByVoteTypeDownload-31496.csv":
             "HouseTcpByCandidateByVoteTypeDownload-31496.csv",
         R + "31633/Website/HouseDivisionPage-31633-118.htm": "HouseDivisionPage-31633-118.htm",
         R + "13813/Website/Default.htm": "Default-13813.htm",
         R + "13813/Website/HouseDownloadsMenu-13813-csv.htm": "HouseDownloadsMenu-13813-csv.htm",
         R + "13813/Website/Downloads/HouseTcpByCandidateByPollingPlaceDownload-13813.csv":
             "HouseTcpByCandidateByPollingPlaceDownload-13813.csv",
         R + "12426/Default.htm": "Default-12426.htm"}


def fixture(name):
    with gzip.open(os.path.join(FIX, name + ".gz"), "rt", encoding="utf-8") as fh:
        return fh.read()


class Client:
    """Canned answers; a URL with no fixture answers 404, `refuse` ones 403."""

    def __init__(self, refuse=()):
        self.refuse, self.asked = set(refuse), []

    def get_text(self, url, feed, slug, **_kw):
        self.asked.append(url)
        if url in self.refuse:
            raise FetchError(url, feed, slug, 1, "HTTP Error 403: Forbidden")
        if url not in PAGES:
            raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")
        return fixture(PAGES[url])


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    au_store.ensure_schema(conn)
    for r in (("10910", "David Smith", "Australian Labor Party", "Bean"),
              ("11063", "David Farley", "Pauline Hanson's One Nation Party", "Farrer"),
              ("10007", "Anthony Albanese", "Australian Labor Party", "Grayndler")):
        conn.execute("INSERT INTO au_members (person_id, name, party, house, electorate, current) VALUES (?,?,?,'house',?,1)", r)
    return conn


def quiet(*_a, **_k):
    pass


class BoundaryTests(unittest.TestCase):
    def test_features_from_a_degree_shapefile(self):
        # two squares of about 10 km at Canberra's latitude sharing a border, clockwise (shapefile outers)
        west = [(149.0, -35.3), (149.0, -35.2), (149.1, -35.2), (149.1, -35.25), (149.1, -35.3), (149.0, -35.3)]
        east = [(149.1, -35.3), (149.1, -35.25), (149.1, -35.2), (149.2, -35.2), (149.2, -35.3), (149.1, -35.3)]
        feats = fb.au_features(dbf([("Bean",), ("Fenner",)], fields=(("Elect_div", 20),)),
                               shapefile([[west], [east]]), tol=50.0, min_area=1.0)
        self.assertEqual([f["properties"]["cd"] for f in feats], ["bean", "fenner"])
        p = feats[0]["properties"]
        self.assertTrue(149.0 < p["x"] < 149.1 and -35.3 < p["y"] < -35.2, p)
        ring = feats[0]["geometry"]["coordinates"][0]
        self.assertEqual(ring[0], ring[-1])
        self.assertIn([149.1, -35.3], ring)

    def test_the_sinusoidal_round_trip(self):
        x, y = fb._sinu([(151.2093, -33.8688)])[0]
        lon, lat = fb._unsinu(x, y)
        self.assertAlmostEqual(lon, 151.2093, 9)
        self.assertAlmostEqual(lat, -33.8688, 9)

    def test_the_committed_file(self):
        with open(os.path.join(ROOT, "data", "geo", "au-fed.geojson"), encoding="utf-8") as fh:
            feats = json.load(fh)["features"]
        self.assertEqual(len(feats), 150)
        self.assertIn("eden-monaro", {f["properties"]["cd"] for f in feats})


class ParseTests(unittest.TestCase):
    def test_the_index(self):
        events = pull.parse_index(fixture("index.html"))
        self.assertEqual((sum(e["kind"] == "ge" for e in events), sum(e["kind"] == "by" for e in events)), (9, 25))

    def test_a_general_election(self):
        got = pull.parse_general(fixture("HouseFirstPrefsByCandidateByVoteTypeDownload-31496.csv"),
                                 fixture("HouseTcpByCandidateByVoteTypeDownload-31496.csv"))
        self.assertEqual(len(got), 150)
        bean = got[("Bean", "ACT")]
        self.assertNotIn("Informal", [r["candidate"] for r in bean])
        self.assertEqual(sum(r["elected"] for r in bean), 1)
        self.assertEqual(sum(1 for r in bean if r["tcp_votes"]), 2)

    def test_a_by_election_page(self):
        got = pull.parse_division_page(fixture("HouseDivisionPage-31633-118.htm"))
        rows = got[("Farrer", "NSW")]
        win = [r for r in rows if r["elected"]]
        self.assertEqual([(r["candidate"], r["party"], r["votes"], r["tcp_votes"]) for r in win],
                         [("David Farley", "One Nation", 40042, 58294)])
        self.assertFalse(any(r["candidate"].startswith(".") for r in rows))     # a party's swing row, no candidate

    def test_an_older_by_election_keeps_its_own_division(self):
        got = pull.parse_tcp_pp(fixture("HouseTcpByCandidateByPollingPlaceDownload-13813.csv"), "Gippsland")
        self.assertEqual({(r["candidate"], r["elected"], r["votes"]) for r in got[("Gippsland", "VIC")]},
                         {("Darren Chester", 1, None), ("Darren McCubbin", 0, None)})
        self.assertEqual(pull.parse_tcp_pp(fixture("HouseTcpByCandidateByPollingPlaceDownload-13813.csv"), "Lyne"), {})


class RunTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()

    def test_read_once_and_marked_once(self):
        gaps = pull.run(self.conn, Client(), STAMP, budget=1e9, log=quiet)
        n = lambda sql: self.conn.execute(sql).fetchone()[0]  # noqa: E731
        self.assertEqual(n("SELECT COUNT(DISTINCT seat) FROM au_seat_results WHERE event_id = '31496'"), 150)
        self.assertEqual(n("SELECT COUNT(*) FROM au_seat_results WHERE event_id = '31496' AND elected = 1"), 150)
        farrer = self.conn.execute("SELECT candidate, share, tcp_share, majority FROM au_seat_results WHERE event_id = '31633' "
                                   "AND elected = 1").fetchone()
        self.assertEqual(farrer, ("David Farley", 39.53, 57.55, 15302))
        self.assertTrue(n("SELECT source FROM au_seat_events WHERE event_id = '12426'").startswith("none:"))
        self.assertTrue(any("404" in g for g in gaps))
        again = Client()
        pull.run(self.conn, again, "2026-11-05T11:00:00+00:00", budget=1e9, log=quiet)
        self.assertNotIn(R + "31633/Website/HouseDivisionPage-31633-118.htm", again.asked)
        self.assertNotIn(R + "12426/Default.htm", again.asked)

    def test_a_refused_index_keeps_the_rows(self):
        pull.run(self.conn, Client(), STAMP, budget=1e9, log=quiet)
        before = self.conn.execute("SELECT COUNT(*) FROM au_seat_results").fetchone()[0]
        gaps = pull.run(self.conn, Client(refuse={pull.INDEX_URL}), "2026-11-05T11:00:00+00:00", log=quiet)
        self.assertTrue(gaps[0].startswith("the Tally Room's index"))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM au_seat_results").fetchone()[0], before)

    def test_if_empty(self):
        path = os.path.join(tempfile.mkdtemp(), "s.db")
        conn = au_store.ensure_schema(db.init_db(db.connect(path)))
        conn.execute("INSERT INTO au_seat_results (event_id, seat, position, candidate) VALUES ('1', 'X', 1, 'Y')")
        conn.commit()
        conn.close()
        self.assertEqual(pull.main(["--db", path, "--if-empty"]), 0)


class PageTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        pull.run(self.conn, Client(), STAMP, budget=1e9, log=quiet)
        self.site = tempfile.mkdtemp()
        self.paths = ac.write(self.site, "au", self.conn, TODAY)

    def read(self, rel):
        with open(os.path.join(self.site, rel), encoding="utf-8") as fh:
            return fh.read()

    def test_the_index_and_a_page_per_division(self):
        self.assertEqual(len(self.paths), 1 + 1 + 150)                  # the geojson, the index, 150 divisions
        html = self.read("au/constituencies.html")
        seats = json.loads(re.search(r"window\.CS = (.*?);\n", html, re.S).group(1))["seats"]
        self.assertEqual(len(seats), 150)
        self.assertEqual((seats["bean"]["mp"], seats["bean"]["st"], seats["bean"]["redist"]), ("David Smith", "ACT", True))
        self.assertEqual(seats["farrer"]["by"][1], "2026 by-election")   # undated without the Elections collector's store
        self.assertEqual(seats["kooyong"]["pt"], "Vacant")               # no sitting member in this test's roster
        self.assertIn("CC BY 4.0", html)
        self.assertIn("A division's history is every result under its name", html)
        self.assertIn("October 2026", html)

    def test_a_seat_page(self):
        page = self.read("au/constituencies/farrer.html")
        self.assertIn("2026 by-election", page)
        self.assertIn("David Farley", page)
        self.assertIn("15,302", page)
        self.assertIn('<span class="sp-gain">gain</span>', page)          # from the Liberals' 2025 result
        self.assertIn("/geo/au-fed.geojson", page)

    def test_by_elections_take_the_elections_pages_polling_day(self):
        # au_elections is the Elections page's table (tools/pull_au_elections.py); read where it exists.
        self.conn.execute("CREATE TABLE IF NOT EXISTS au_elections (event_id TEXT PRIMARY KEY, kind TEXT, year INTEGER, poll_date TEXT)")
        self.conn.execute("INSERT INTO au_elections (event_id, kind, year, poll_date) VALUES ('31633', 'by', 2026, '2026-05-09')")
        ac.write(self.site, "au", self.conn, TODAY)
        self.assertIn("May 2026 by-election", self.read("au/constituencies/farrer.html"))

    def test_party_families(self):
        self.assertEqual(ac.family("Liberal National Party of Queensland"), "Liberal National Party")
        self.assertEqual(ac.family("One Nation"), "Pauline Hanson's One Nation Party")
        self.assertEqual(ac.family("Legalise Cannabis Party"), "Others")
        self.assertEqual(au_parties.info("CLP - The Territory Party")[1], "CLP")

    def test_no_results_no_pages(self):
        self.assertEqual(ac.write(tempfile.mkdtemp(), "au", store(), TODAY), [])
        self.assertEqual(ac.write(tempfile.mkdtemp(), "ca", self.conn, TODAY), [])

    def test_the_sidebar_links_it(self):
        old = country_site.SITE_DIR
        try:
            country_site.use_site(self.site)
            ed = country_site.edition("au")
        finally:
            country_site.use_site(old)
        self.assertIn("Constituencies", [t[1] for t in ed["tools"]])
        self.assertEqual(country_site.country_active(ed, "constituencies.html"), "/au/constituencies.html")


if __name__ == "__main__":
    unittest.main()
