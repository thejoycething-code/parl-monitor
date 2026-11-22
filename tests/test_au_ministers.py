"""Australia's Ministers page (29 October 2026): src/au_ministers.py (parse,
store, read), tools/pull_au_ministers.py (gaps keep rows) and
src/country_ministers_page.py, on the Parliamentary Handbook's own answers as
read from the Mac Mini on 29 October 2026 (tests/fixtures/au_ministers/).
No network."""

import copy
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

from src import au_ministers as am, au_parties, au_store, country_ministers_page as cmp, country_site, db  # noqa: E402
from src.http import FetchError  # noqa: E402
import pull_au_ministers as pull  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "au_ministers")
STAMP = "2026-10-29T11:00:00+00:00"
TODAY = datetime.date(2026, 10, 29)


def fixture(name):
    with gzip.open(os.path.join(FIX, name + ".json.gz"), "rt", encoding="utf-8") as fh:
        return json.load(fh)


PAGES = {am.MINISTRIES_URL: "ministries", am.SHADOW_MINISTRIES_URL: "shadowministries",
         am.RECORDS_URL.format(75): "ministryrecords-75", am.SHADOW_RECORDS_URL.format(48): "shadowministryrecords-48"}


class Client:
    """Canned answers; `refuse` URLs raise as a 403 would, `swap` replaces a body."""

    def __init__(self, refuse=(), swap=None):
        self.refuse, self.swap, self.asked = set(refuse), dict(swap or {}), []

    def get_json(self, url, feed, slug, **_kw):
        self.asked.append(url)
        if url in self.refuse:
            raise FetchError(url, feed, slug, 1, "HTTP Error 403: Forbidden")
        if url in self.swap:
            return self.swap[url]
        return fixture(PAGES[url])


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    au_store.ensure_schema(conn)
    rows = [("10007", "Anthony Albanese", "Australian Labor Party", "house", "Grayndler", "R36"),
            ("10060", "Chris Bowen", "Australian Labor Party", "house", "McMahon", "DZS"),
            ("10423", "Richard Marles", "Australian Labor Party", "house", "Corio", "HWQ"),
            ("20001", "Angus Taylor", "Liberal Party", "house", "Hume", "231027"),
            ("20002", "Michaelia Cash", "Liberal Party", "senate", "WA", "I0M")]
    for r in rows:
        conn.execute("INSERT INTO au_members (person_id, name, party, house, electorate, phid, current) "
                     "VALUES (?,?,?,?,?,?,1)", r)
    return conn


def quiet(*_a, **_k):
    pass


class ParseTests(unittest.TestCase):
    def test_the_ministries(self):
        rows = am.parse_ministries(fixture("ministries"))
        self.assertEqual(len(rows), 75)
        cur = am.current(rows)
        self.assertEqual((cur["mid"], cur["name"], cur["started"]), (75, "Albanese Ministry (2nd)", "2025-05-13"))
        shadow = am.current(am.parse_ministries(fixture("shadowministries"), "SMID"))
        self.assertEqual((shadow["mid"], shadow["name"]), (48, "Taylor Shadow Ministry"))

    def test_the_records(self):
        rows = am.parse_records(fixture("ministryrecords-75"))
        self.assertEqual(len(rows), 101)
        self.assertEqual(sum(r["role"] == "Cabinet Minister" for r in rows), 23)
        self.assertEqual(len({r["phid"] for r in rows}), 42)
        self.assertIn("Minister for the Arts", {r["title"] for r in rows})
        self.assertIn("Vice-President of the Executive Council", {r["title"] for r in rows})

    def test_plain_names(self):
        self.assertEqual(am.plain_name("BOWEN, the Hon. Christopher (Chris) Eyles"), "Chris Bowen")
        self.assertEqual(am.plain_name("McGRATH, the Hon. James"), "James McGrath")
        self.assertEqual(am.plain_name("O'BRIEN, Edward (Ted) Lynam"), "Ted O'Brien")
        self.assertEqual(am.plain_name("CHALMERS, the Hon. Dr James (Jim) Edward"), "Jim Chalmers")

    def test_an_empty_answer_is_unreadable(self):
        with self.assertRaises(am.Unreadable):
            am.parse_records({"value": []})
        with self.assertRaises(am.Unreadable):
            am.parse_ministries({"error": "x"})

    def test_parties(self):
        self.assertEqual(au_parties.info("Australian Labor Party")[1], "ALP")
        self.assertEqual(au_parties.info("The Nationals")[2], "National Party")
        self.assertEqual(au_parties.info("Somebody New")[0], au_parties.GREY)


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()

    def count(self, kind):
        return self.conn.execute("SELECT COUNT(*) FROM au_gov_posts WHERE kind = ? AND gone_seen IS NULL",
                                 (kind,)).fetchone()[0]

    def test_a_full_read(self):
        self.assertEqual(pull.run(self.conn, Client(), STAMP, log=quiet), [])
        self.assertEqual(self.count("ministry"), 101)
        self.assertEqual(self.count("shadow"), 167)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM au_ministries").fetchone()[0], 75 + 48)

    def test_a_refused_answer_is_a_gap_that_keeps_its_rows(self):
        pull.run(self.conn, Client(), STAMP, log=quiet)
        gaps = pull.run(self.conn, Client(refuse={am.RECORDS_URL.format(75)}), "2026-11-05T11:00:00+00:00", log=quiet)
        self.assertEqual(len(gaps), 1)
        self.assertIn("unreadable", gaps[0])
        self.assertEqual(self.count("ministry"), 101)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM gaps WHERE feed = 'au-ministers'").fetchone()[0], 1)

    def test_a_dropped_post_is_dated_by_the_read_that_noticed(self):
        pull.run(self.conn, Client(), STAMP, log=quiet)
        body = copy.deepcopy(fixture("ministryrecords-75"))
        body["value"] = [r for r in body["value"] if not (r["PHID"] == "DZS" and r["Role"] == "Minister")]
        pull.run(self.conn, Client(swap={am.RECORDS_URL.format(75): body}), "2026-11-05T11:00:00+00:00", log=quiet)
        gone = self.conn.execute("SELECT title, gone_seen FROM au_gov_posts WHERE phid = 'DZS' AND gone_seen IS NOT NULL").fetchall()
        self.assertEqual(gone, [("Minister for Climate Change and Energy", "2026-11-05")])

    def test_a_read_cut_short_marks_nobody_gone(self):
        pull.run(self.conn, Client(), STAMP, log=quiet)
        body = copy.deepcopy(fixture("ministryrecords-75"))
        body["value"] = body["value"][:10]
        gaps = pull.run(self.conn, Client(swap={am.RECORDS_URL.format(75): body}), "2026-11-05T11:00:00+00:00", log=quiet)
        self.assertTrue(any("under half" in g for g in gaps))
        self.assertEqual(self.count("ministry"), 101)


class PageTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        pull.run(self.conn, Client(), STAMP, log=quiet)
        self.site = tempfile.mkdtemp()

    def page(self, today=TODAY):
        paths = cmp.write(self.site, "au", "Australia", self.conn, {}, today)
        self.assertEqual(len(paths), 1)
        with open(paths[0], encoding="utf-8") as fh:
            return fh.read()

    def test_tabs_and_teams(self):
        html = self.page()
        for tab in ("Cabinet", "Outer ministry", "Assistant ministers", "Recent changes", "Opposition"):
            self.assertIn(">{0}</button>".format(tab), html)
        self.assertIn("Government of Australia · as of 29 Oct 2026", html)
        cab = html.split('data-t="cabinet"')[1].split('data-t="outer"')[0]
        self.assertEqual(cab.count('class="mn-p"'), 23)
        self.assertIn("23 ministers with a Cabinet record", cab)
        # The Prime Minister first, the Deputy next; members' names and electorates by PHID.
        self.assertLess(cab.index("Anthony Albanese"), cab.index("Richard Marles"))
        self.assertLess(cab.index("Richard Marles"), cab.index("Chris Bowen"))
        self.assertIn("Member for Grayndler", cab)
        self.assertIn("as it records them", cab)
        outer = html.split('data-t="outer"')[1].split('data-t="assistant"')[0]
        asst = html.split('data-t="assistant"')[1].split('data-t="recent"')[0]
        self.assertEqual(outer.count('class="mn-p"') + asst.count('class="mn-p"'), 42 - 23)
        self.assertIn("Cabinet Secretary", outer)                 # Charlton: an assistant minister and Cabinet Secretary
        # A PHID no member carries: the Handbook's own name, unlinked.
        self.assertIn("Matt Thistlethwaite", asst + outer)
        opp = html.split('data-t="opposition"')[1]
        self.assertIn("Taylor Shadow Ministry", opp)
        self.assertLess(opp.index("Angus Taylor"), opp.index("Michaelia Cash"))
        self.assertIn("Senator for WA", opp)
        self.assertIn("handbookapi.aph.gov.au", html)

    def test_recent_changes(self):
        rec = self.page().split('data-t="recent"')[1].split('data-t="opposition"')[0]
        self.assertNotIn("First listed", rec)                    # the first read is the baseline
        self.assertIn("No appointment or departure in the last 120 days", rec)
        # The shadow ministry's own dates: 16 March 2026 is in a window that reaches it.
        rec = self.page(datetime.date(2026, 5, 1)).split('data-t="recent"')[1].split('data-t="opposition"')[0]
        self.assertIn("Left", rec)
        self.assertIn("Shadow ministry: Shadow Minister for Water", rec)
        self.assertNotIn("the Handbook gives no date", rec)
        body = copy.deepcopy(fixture("ministryrecords-75"))
        body["value"] = [r for r in body["value"] if not (r["PHID"] == "DZS" and r["Role"] == "Minister")]
        pull.run(self.conn, Client(swap={am.RECORDS_URL.format(75): body}), "2026-11-05T11:00:00+00:00", log=quiet)
        rec = self.page(datetime.date(2026, 11, 5)).split('data-t="recent"')[1].split('data-t="opposition"')[0]
        self.assertIn("No longer listed", rec)
        self.assertIn("Chris Bowen", rec)
        self.assertIn("the Handbook gives no date", rec)

    def test_no_store_rows_no_page(self):
        self.assertEqual(cmp.write(self.site, "au", "Australia", store(), {}, TODAY), [])

    def test_the_sidebar_links_it(self):
        self.page()
        old = country_site.SITE_DIR
        try:
            country_site.use_site(self.site)
            ed = country_site.edition("au")
        finally:
            country_site.use_site(old)
        self.assertIn("Ministers & departments", [t[1] for t in ed["government"]])
        self.assertEqual(country_site.country_active(ed, "ministers.html"), "/au/ministers.html")


if __name__ == "__main__":
    unittest.main()
