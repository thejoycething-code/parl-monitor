"""Australia's Elections page (29 October 2026): src/au_elections.py (parse,
date, store, the latest polling day), tools/pull_au_elections.py (gaps keep
rows, results read once) and src/country_elections_page.py, on the AEC Tally
Room's and the Parliamentary Handbook's own answers as read from the Mac Mini
on 29 October 2026 (tests/fixtures/au_elections/). No network."""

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

from src import au_elections as ae, au_store, country_elections_page as cep, country_site, db  # noqa: E402
from src.http import FetchError  # noqa: E402
import pull_au_elections as pull  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "au_elections")
STAMP = "2026-10-29T11:00:00+00:00"
TODAY = datetime.date(2026, 10, 29)
R = "https://results.aec.gov.au/"


def fixture(name):
    with gzip.open(os.path.join(FIX, name + ".gz"), "rt", encoding="utf-8") as fh:
        return fh.read()


TEXT = {ae.INDEX_URL: "index.html",
        R + "31496/Website/HouseDefault-31496.htm": "HouseDefault-31496.htm",
        R + "31496/Website/HouseDownloadsMenu-31496-Csv.htm": "HouseDownloadsMenu-31496-Csv.htm",
        R + "31496/Website/Downloads/HouseMembersElectedDownload-31496.csv": "HouseMembersElectedDownload-31496.csv",
        R + "31633/Website/HouseDivisionPage-31633-118.htm": "HouseDivisionPage-31633-118.htm",
        R + "13813/Website/Default.htm": "Default-13813.htm",
        R + "13813/Website/HouseDownloadsMenu-13813-csv.htm": "HouseDownloadsMenu-13813-csv.htm",
        R + "13813/Website/Downloads/HouseTcpByCandidateByPollingPlaceDownload-13813.csv":
            "HouseTcpByCandidateByPollingPlaceDownload-13813.csv",
        R + "12426/Default.htm": "Default-12426.htm"}
JSON = {ae.HANDBOOK_PARLIAMENTS: "handbook-parliaments.json", ae.HANDBOOK_BYELECTIONS: "handbook-byelections.json"}


class Client:
    """Canned answers; a URL with no fixture answers 404, `refuse` ones 403."""

    def __init__(self, refuse=()):
        self.refuse, self.asked = set(refuse), []

    def _get(self, url, feed, slug, table):
        self.asked.append(url)
        if url in self.refuse:
            raise FetchError(url, feed, slug, 1, "HTTP Error 403: Forbidden")
        if url not in table:
            raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")
        return fixture(table[url])

    def get_text(self, url, feed, slug, **_kw):
        return self._get(url, feed, slug, TEXT)

    def get_json(self, url, feed, slug, **_kw):
        return json.loads(self._get(url, feed, slug, JSON))


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    au_store.ensure_schema(conn)
    conn.execute("INSERT INTO au_parliaments (parliament, name, election, opening) VALUES "
                 "(48, 'Forty-eighth Parliament', '2025-05-03', '2025-07-22')")
    return conn


def quiet(*_a, **_k):
    pass


class ParseTests(unittest.TestCase):
    def test_the_index(self):
        events = ae.parse_index(fixture("index.html"))
        self.assertEqual(sum(e["kind"] == "ge" for e in events), 9)
        self.assertEqual(sum(e["kind"] == "by" for e in events), 25)       # the referendum and the WA Senate election left out
        farrer = next(e for e in events if e["event_id"] == "31633")
        self.assertEqual((farrer["division"], farrer["year"]), ("Farrer", 2026))
        self.assertEqual(farrer["url"], R + "31633/Website/HouseDivisionPage-31633-118.htm")

    def test_polling_days_are_the_handbooks(self):
        events = ae.date_events(ae.parse_index(fixture("index.html")),
                                ae.parse_parliaments(json.loads(fixture("handbook-parliaments.json"))),
                                ae.parse_byelection_records(json.loads(fixture("handbook-byelections.json"))))
        day = {e["name"]: e["poll_date"] for e in events}
        self.assertEqual(day["2025 federal election"], "2025-05-03")
        self.assertEqual(day["2001 federal election"], "2001-11-10")
        self.assertEqual(day["2026 Farrer by-election"], "2026-05-09")
        self.assertEqual(day["2018 Mayo by-election"], "2018-07-28")
        self.assertIsNone(day["2008 Lyne by-election"])                    # no Handbook record: never guessed

    def test_the_downloads(self):
        rows = ae.parse_members_elected(fixture("HouseMembersElectedDownload-31496.csv"))
        self.assertEqual(len(rows), 150)
        self.assertIn({"division": "Adelaide", "state": "SA", "candidate": "Steve Georganas",
                       "party": "Australian Labor Party", "party_ab": "ALP", "votes": None, "share": None,
                       "elected": 1}, rows)
        tcp = ae.parse_tcp_page(fixture("HouseDivisionPage-31633-118.htm"))
        self.assertEqual([(r["candidate"], r["party"], r["votes"], r["share"], r["elected"]) for r in tcp],
                         [("Michelle Milthorpe", "Independent", 42992, 42.45, 0),
                          ("David Farley", "One Nation", 58294, 57.55, 1)])
        pp = ae.parse_tcp_pp(fixture("HouseTcpByCandidateByPollingPlaceDownload-13813.csv"))
        self.assertEqual({(r["candidate"], r["elected"]) for r in pp}, {("Darren McCubbin", 0), ("Darren Chester", 1)})

    def test_a_page_without_its_table_is_unreadable(self):
        with self.assertRaises(ae.Unreadable):
            ae.parse_tcp_page(fixture("Default-12426.htm"))
        with self.assertRaises(ae.Unreadable):
            ae.parse_members_elected("<html>Not found</html>")


class LawTests(unittest.TestCase):
    rules = ae.load_rules()

    def test_the_latest_polling_day_from_the_first_meeting(self):
        got = ae.latest_general("2025-07-22", None, self.rules)
        self.assertEqual(got["expiry"], datetime.date(2028, 7, 21))
        self.assertEqual(got["writs_by"], datetime.date(2028, 7, 31))
        self.assertEqual(got["nominations_by"], datetime.date(2028, 8, 27))
        self.assertEqual(got["polling_by"], datetime.date(2028, 9, 27))
        self.assertEqual(got["poll"], datetime.date(2028, 9, 23))         # the Saturday on or before
        # The 47th Parliament first met on 26 July 2022: the rule gives 27 September 2025, as the AEC said.
        self.assertEqual(ae.latest_general("2022-07-26", None, self.rules)["poll"], datetime.date(2025, 9, 27))

    def test_from_a_dissolution(self):
        got = ae.latest_general("2025-07-22", "2028-03-01", self.rules)
        self.assertEqual((got["start_kind"], got["writs_by"]), ("dissolution", datetime.date(2028, 3, 11)))
        self.assertEqual(got["poll"].weekday(), 5)
        self.assertTrue(got["polling_by"] - datetime.timedelta(days=7) < got["poll"] <= got["polling_by"])

    def test_the_half_senate_window(self):
        self.assertEqual(ae.half_senate_window(self.rules), (datetime.date(2027, 7, 1), datetime.date(2028, 6, 30)))


class RunTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()

    def test_a_run_reads_what_answers_and_marks_what_never_will(self):
        client = Client()
        gaps = pull.run(self.conn, client, STAMP, budget=1e9, log=quiet)
        n = lambda sql: self.conn.execute(sql).fetchone()[0]  # noqa: E731
        self.assertEqual(n("SELECT COUNT(*) FROM au_elections"), 34)
        self.assertEqual(n("SELECT COUNT(*) FROM au_election_results WHERE event_id = '31496'"), 150)
        self.assertEqual(self.conn.execute("SELECT candidate, party FROM au_election_results WHERE event_id = '31633' "
                                           "AND elected = 1").fetchone(), ("David Farley", "One Nation"))
        self.assertEqual(n("SELECT COUNT(*) FROM au_election_results WHERE event_id = '13813' AND elected = 1"), 1)
        self.assertTrue(n("SELECT results_source FROM au_elections WHERE event_id = '12426'").startswith("none:"))
        self.assertIsNone(n("SELECT results_read FROM au_elections WHERE event_id = '10822'"))   # 2001: no CSVs, not asked
        self.assertTrue(any("2008 Lyne by-election" in g for g in gaps))
        self.assertTrue(any("404" in g for g in gaps))                    # events with no fixture: asked again next run
        # Read once: a second run asks the index and the Handbook, and only what is still unread.
        again = Client()
        pull.run(self.conn, again, "2026-11-05T11:00:00+00:00", budget=1e9, log=quiet)
        self.assertNotIn(R + "31633/Website/HouseDivisionPage-31633-118.htm", again.asked)
        self.assertIn(ae.INDEX_URL, again.asked)

    def test_a_refused_index_is_a_gap_that_keeps_the_events(self):
        pull.run(self.conn, Client(), STAMP, budget=1e9, log=quiet)
        gaps = pull.run(self.conn, Client(refuse={ae.INDEX_URL}), "2026-11-05T11:00:00+00:00", budget=0, log=quiet)
        self.assertTrue(gaps[0].startswith("the Tally Room's index"))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM au_elections").fetchone()[0], 34)

    def test_the_budget_leaves_the_rest_for_next_week(self):
        ticks = iter(range(0, 10000, 100))
        pull.run(self.conn, Client(), STAMP, budget=150, log=quiet, clock=lambda: next(ticks))
        self.assertGreater(self.conn.execute("SELECT COUNT(*) FROM au_elections WHERE results_read IS NULL "
                                             "AND year >= 2004").fetchone()[0], 20)


class PageTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        pull.run(self.conn, Client(), STAMP, budget=1e9, log=quiet)
        self.site = tempfile.mkdtemp()

    def page(self):
        paths = cep.write(self.site, "au", "Australia", self.conn, TODAY)
        self.assertEqual(len(paths), 1)
        with open(paths[0], encoding="utf-8") as fh:
            return fh.read()

    def test_coming_up_results_and_the_glance(self):
        html = self.page()
        self.assertIn("Elections · Australia · as of 29 Oct 2026", html)
        up = html.split('id="coming-up"')[1].split('id="results"')[0]
        self.assertIn("Saturday 23 Sep 2028", up)
        self.assertIn("Constitution s. 28", up)
        self.assertIn("s. 158: it is a Saturday", up)
        self.assertIn("Between 1 Jul 2027 and 30 Jun 2028", up)
        res = html.split('id="results"')[1].split('id="glance"')[0]
        self.assertIn("Farrer", res)
        self.assertIn("David Farley", res)
        self.assertIn("57.5%", res)
        self.assertIn('class="el-tag gain">gain</span> <span class="el-mu">from LIB', res)   # Sussan Ley's seat in 2025
        self.assertIn("ALP</span> 94", res)
        glance = html.split('id="glance"')[1]
        self.assertIn("no CSV downloads for this election", glance)            # 2001
        self.assertIn("Gippsland", glance)
        self.assertIn("Australian Electoral Commission", html)
        self.assertIn("Creative Commons Attribution 4.0", html)

    def test_no_events_no_page(self):
        self.assertEqual(cep.write(self.site, "au", "Australia", store(), TODAY), [])

    def test_the_sidebar_links_it(self):
        self.page()
        old = country_site.SITE_DIR
        try:
            country_site.use_site(self.site)
            ed = country_site.edition("au")
        finally:
            country_site.use_site(old)
        self.assertIn("Elections", [t[1] for t in ed["tools"]])
        self.assertEqual(country_site.country_active(ed, "elections.html"), "/au/elections.html")


if __name__ == "__main__":
    unittest.main()
