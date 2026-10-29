"""The US Ministers page (29 October 2026): src/us_ministers.py (parse, store,
the Congress.gov confirmation hook), tools/pull_us_ministers.py (gaps keep
rows) and the page through src/country_ministers_page.py, on the White
House's and congress-legislators' files as read from the Mac Mini on 29
October 2026 (tests/fixtures/us_ministers/). No network."""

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

from src import country_ministers_page as cmp, country_site, db, us_store  # noqa: E402
from src import us_ministers as um  # noqa: E402
from src.http import FetchError  # noqa: E402
import pull_us_ministers as pull  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "us_ministers")
STAMP = "2026-10-29T18:00:00+00:00"
TODAY = datetime.date(2026, 10, 29)


def fixture(name):
    with gzip.open(os.path.join(FIX, name + ".gz"), "rt", encoding="utf-8") as fh:
        return fh.read()


PAGES = {um.CABINET_URL: "wh-cabinet.html", um.EXECUTIVE_URL: "executive.json",
         um.LEGISLATORS_URL: "legislators-current.json"}


class Client:
    """Canned answers; `refuse` URLs raise as a 403 would, `swap` replaces a body."""

    def __init__(self, refuse=(), swap=None, api=None):
        self.refuse, self.swap, self.api, self.asked, self.headers = set(refuse), dict(swap or {}), api or {}, [], []

    def get_text(self, url, feed, slug, **_kw):
        self.asked.append(url)
        if url in self.refuse:
            raise FetchError(url, feed, slug, 1, "HTTP Error 403: Forbidden")
        if url in self.swap:
            return self.swap[url]
        return fixture(PAGES[url])

    def get_bytes(self, url, feed, slug, headers=None, **_kw):
        self.asked.append(url)
        self.headers.append(headers or {})
        return json.dumps(self.api.get(url, {"nominations": []})).encode("utf-8")


def store():
    return us_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))


def quiet(*_a, **_k):
    pass


class ParseTests(unittest.TestCase):
    def test_cabinet_names_and_titles_only(self):
        rows = um.parse_cabinet(fixture("wh-cabinet.html"))
        self.assertEqual(len(rows), 21)
        self.assertEqual(rows[0], {"name": "Scott Bessent", "title": "Secretary of the Treasury", "position": 1})
        self.assertIn({"name": "Marco Rubio", "title": "Secretary of State", "position": 16}, rows)
        self.assertEqual(rows[-1]["title"], "Administrator of the Environmental Protection Agency")
        # Nothing of the biographies (which name spouses and children) is kept.
        self.assertFalse(any("married" in (r["name"] + r["title"]).lower() for r in rows))
        self.assertEqual(set(rows[0]), {"name", "title", "position"})

    def test_challenge_or_empty_is_unreadable(self):
        with self.assertRaises(um.Unreadable):
            um.parse_cabinet("<html><title>Just a moment...</title></html>")
        with self.assertRaises(um.Unreadable):
            um.parse_cabinet("<html><main><h1>The Cabinet</h1></main></html>")

    def test_executive_in_office(self):
        rows = um.parse_executive(json.loads(fixture("executive.json")), TODAY)
        self.assertEqual([(r["title"], r["name"], r["party"], r["started"]) for r in rows],
                         [("President", "Donald Trump", "R", "2025-01-20"), ("Vice President", "J.D. Vance", "R", "2025-01-20")])
        self.assertEqual(rows[1]["person_key"], "V000137")          # a former senator: his bioguide

    def test_leadership_current_roles(self):
        rows = um.parse_leadership(json.loads(fixture("legislators-current.json")), TODAY)
        got = {(r["title"], r["name"]) for r in rows}
        self.assertIn(("Speaker of the House", "Mike Johnson"), got)
        self.assertIn(("Senate Minority Leader", "Charles E. Schumer"), got)
        self.assertIn(("House Minority Leader", "Hakeem S. Jeffries"), got)
        self.assertEqual(len(rows), 28)
        speaker = next(r for r in rows if r["title"] == "Speaker of the House")
        self.assertEqual((speaker["chamber"], speaker["party"], speaker["started"], speaker["person_key"]),
                         ("house", "R", "2025-01-03", "J000299"))


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()

    def count(self, kind):
        return self.conn.execute("SELECT COUNT(*) FROM us_gov_posts WHERE kind = ? AND gone_seen IS NULL",
                                 (kind,)).fetchone()[0]

    def test_a_full_read(self):
        gaps = pull.run(self.conn, Client(), STAMP, log=quiet)
        self.assertEqual(gaps, [])
        self.assertEqual((self.count("executive"), self.count("cabinet"), self.count("leadership")), (2, 21, 28))

    def test_a_refused_page_is_a_gap_that_keeps_rows(self):
        pull.run(self.conn, Client(), STAMP, log=quiet)
        later = "2026-11-05T18:00:00+00:00"
        gaps = pull.run(self.conn, Client(refuse={um.CABINET_URL}), later, log=quiet)
        self.assertEqual(len(gaps), 1)
        self.assertIn("unreadable", gaps[0])
        self.assertEqual(self.count("cabinet"), 21)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM gaps WHERE feed = 'us-ministers'").fetchone()[0], 1)

    def test_a_departure_and_a_short_list(self):
        pull.run(self.conn, Client(), STAMP, log=quiet)
        page = fixture("wh-cabinet.html")
        cut = page.replace("<strong>Lee Zeldin</strong>", "").replace(
            "Administrator of the Environmental Protection Agency</strong>", "</strong>")
        pull.run(self.conn, Client(swap={um.CABINET_URL: cut}), "2026-11-05T18:00:00+00:00", log=quiet)
        gone = self.conn.execute("SELECT name, gone_seen FROM us_gov_posts WHERE gone_seen IS NOT NULL").fetchall()
        self.assertEqual(gone, [("Lee Zeldin", "2026-11-05")])
        # A page listing two of 20 is not a reshuffle: stored, nobody marked gone.
        short = '<main><h2 class="wp-block-heading"><strong>A B</strong></h2><h3 class="wp-block-heading"><strong>Secretary of X</strong></h3>' \
                '<h2 class="wp-block-heading">C D</h2><h3 class="wp-block-heading">Secretary of Y</h3></main>'
        gaps = pull.run(self.conn, Client(swap={um.CABINET_URL: short}), "2026-11-12T18:00:00+00:00", log=quiet)
        self.assertTrue(any("under half" in g for g in gaps))
        self.assertEqual(self.count("cabinet"), 22)


def nominations(*items):
    return {"nominations": [dict(congress=119, nominationType={"isCivilian": True}, **i) for i in items],
            "pagination": {"count": len(items)}}


class ConfirmationTests(unittest.TestCase):
    """The hook, on replies shaped as Congress.gov's documented /v3/nomination
    list (no key on the Mini yet, so none recorded)."""

    def setUp(self):
        self.conn = store()
        pull.run(self.conn, Client(), STAMP, log=quiet)

    def test_no_key_waits_quietly(self):
        lines = []
        client = Client()
        gaps = pull.run(self.conn, client, STAMP, key=None, log=lines.append)
        self.assertEqual(gaps, [])
        self.assertTrue(any("no congress_api_key" in x for x in lines))
        self.assertFalse(any("api.congress.gov" in u for u in client.asked))

    def test_matched_by_surname_and_title(self):
        reply = nominations(
            {"citation": "PN12-1", "number": 12, "description": "Marco Rubio, of Florida, to be Secretary of State.",
             "latestAction": {"actionDate": "2025-01-20", "text": "Confirmed by the Senate by Yea-Nay Vote. 99 - 0."}},
            {"citation": "PN30-1", "number": 30, "description": "Jamieson Greer, of Maryland, to be United States Trade "
             "Representative, with the rank of Ambassador Extraordinary and Plenipotentiary.",
             "latestAction": {"actionDate": "2025-02-26", "text": "Confirmed by the Senate by Yea-Nay Vote. 56 - 43."}},
            # The Deputy Attorney General is not the Attorney General.
            {"citation": "PN40-1", "number": 40, "description": "Todd Blanche, of Florida, to be Deputy Attorney General.",
             "latestAction": {"actionDate": "2025-03-05", "text": "Confirmed by the Senate by Yea-Nay Vote. 52 - 46."}},
            # Not confirmed: no date.
            {"citation": "PN50-1", "number": 50, "description": "Lee Zeldin, of New York, to be Administrator of the "
             "Environmental Protection Agency.", "latestAction": {"actionDate": "2025-01-20", "text": "Received in the Senate."}})
        url = um.NOMINATIONS_URL.format(119, 0)
        client = Client(api={url: reply})
        pull.run(self.conn, client, STAMP, key="k-test", log=quiet)
        got = dict(self.conn.execute("SELECT name, confirmed FROM us_gov_posts WHERE kind = 'cabinet' "
                                     "AND confirmed IS NOT NULL").fetchall())
        self.assertEqual(got, {"Marco Rubio": "2025-01-20", "Jamieson Greer": "2025-02-26"})
        self.assertIn(url, client.asked)
        self.assertIn(um.NOMINATIONS_URL.format(118, 0), client.asked)
        # The key went as a header, never in a URL.
        self.assertTrue(all(h.get("X-Api-Key") == "k-test" for h in client.headers))
        self.assertFalse(any("k-test" in u for u in client.asked))
        html = PageTests.page(self)
        self.assertIn("confirmed by the Senate 20 Jan 2025", html)
        self.assertIn("2 of 21 matched", html)


class PageTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        pull.run(self.conn, Client(), STAMP, log=quiet)

    def page(self, today=TODAY):
        site = tempfile.mkdtemp()
        paths = cmp.write(site, "us", "United States", self.conn, {}, today)
        self.assertEqual(len(paths), 1)
        with open(paths[0], encoding="utf-8") as fh:
            return fh.read()

    def test_tabs_and_teams(self):
        html = self.page()
        for tab in ("Cabinet", "House leadership", "Senate leadership", "Recent changes"):
            self.assertIn(">{0}</button>".format(tab), html)
        self.assertIn("Government of the United States · as of 29 Oct 2026", html)
        cab = html.split('data-t="cabinet"')[1].split('data-t="house"')[0]
        self.assertIn("Donald Trump", cab)
        self.assertIn("President · since 20 Jan 2025", cab)
        self.assertIn("Secretary of the Treasury", cab)
        self.assertIn("21 Cabinet members", cab)
        self.assertIn("confirmation dates will be added from Congress.gov", cab)
        house = html.split('data-t="house"')[1].split('data-t="senate"')[0]
        self.assertIn("Republican leadership (the majority party in the House)", house)
        self.assertIn("Democratic leadership (the minority party in the House)", house)
        self.assertLess(house.index("Mike Johnson"), house.index("Steve Scalise"))
        senate = html.split('data-t="senate"')[1].split('data-t="recent"')[0]
        self.assertIn("President Pro Tempore of the Senate", senate)
        self.assertIn("John Thune", senate)
        # Sanders sits as an Independent and holds a Democratic post: it is the Democrats' leadership.
        dem = senate.split("Democratic leadership")[1]
        self.assertIn("Bernard Sanders", dem)
        self.assertNotIn("Independent leadership", senate)
        self.assertNotIn("shadow cabinet</h3>", html)
        self.assertIn("no shadow cabinet", html)

    def test_recent_changes_are_dated_and_the_baseline_is_not_a_change(self):
        rec = self.page().split('data-t="recent"')[1]
        self.assertNotIn("First listed", rec)
        # The leadership's own dates are 3 January 2025, outside the window.
        self.assertIn("No appointment or departure", rec)
        page = fixture("wh-cabinet.html").replace("<strong>Lee Zeldin</strong>", "<strong>Jane Example</strong>")
        pull.run(self.conn, Client(swap={um.CABINET_URL: page}), "2026-11-05T18:00:00+00:00", log=quiet)
        rec = self.page(datetime.date(2026, 11, 5)).split('data-t="recent"')[1]
        self.assertIn("First listed", rec)
        self.assertIn("Jane Example", rec)
        self.assertIn("No longer listed", rec)
        self.assertIn("the White House gives no date", rec)

    def test_no_rows_no_page(self):
        self.assertEqual(cmp.write(tempfile.mkdtemp(), "us", "United States", store(), {}, TODAY), [])

    def test_the_sidebar_links_it(self):
        site = tempfile.mkdtemp()
        cmp.write(site, "us", "United States", self.conn, {}, TODAY)
        old = country_site.SITE_DIR
        try:
            country_site.use_site(site)
            ed = country_site.edition("us")
        finally:
            country_site.use_site(old)
        self.assertIn("Ministers & departments", [t[1] for t in ed["government"]])
        self.assertEqual(country_site.country_active(ed, "ministers.html"), "/us/ministers.html")


if __name__ == "__main__":
    unittest.main()
