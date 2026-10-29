"""Ireland's Ministers page (29 October 2026): src/ie_ministers.py (parse, match,
store), tools/pull_ie_ministers.py (gaps keep rows) and
src/country_ministers_page.ie_sections, on the Oireachtas members API and the
Wikipedia articles as read from the Mac Mini on 29 October 2026
(tests/fixtures/ie_ministers/). No network."""

import datetime
import gzip
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import country_ministers_page as cmp, db, ie_ministers as im  # noqa: E402
from src.http import FetchError  # noqa: E402
import pull_ie_ministers as pull  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "ie_ministers")
STAMP = "2026-10-29T11:00:00+00:00"
TODAY = datetime.date(2026, 10, 29)


def fixture(name):
    with gzip.open(os.path.join(FIX, name + ".json.gz"), "rt", encoding="utf-8") as fh:
        return json.load(fh)


PAGES = {im.MEMBERS_URL.format("dail", 34): "members-dail-34", im.MEMBERS_URL.format("seanad", 27): "members-seanad-27",
         im.WIKI_API.format(quote("Tánaiste")): "wiki-tanaiste",
         im.WIKI_API.format(quote("Sinn Féin Front Bench")): "wiki-sinn-fein",
         im.WIKI_API.format(quote("Labour Party Front Bench (Ireland)")): "wiki-labour",
         im.WIKI_API.format(quote("Social Democrats Front Bench (Ireland)")): "wiki-social-democrats"}


class Client:
    """Canned answers; `refuse` URLs raise as a 403 would, `swap` replaces a reply."""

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
    """A store whose ie_members are the fixture's sitting members (as tools/ie_rollcalls.py stores them)."""
    conn = db.init_db(sqlite3.connect(":memory:"))
    for chamber, name in (("dail", "members-dail-34"), ("seanad", "members-seanad-27")):
        for r in fixture(name)["results"]:
            m = r["member"]
            x = m["memberships"][0]["membership"]
            rep = ", ".join(p["represent"]["showAs"] for p in x.get("represents") or [])
            party = (x.get("parties") or [{}])[-1].get("party", {}).get("showAs")
            conn.execute("INSERT OR IGNORE INTO ie_members (member_code, name, house, house_no, party, represents, end_date) "
                         "VALUES (?,?,?,?,?,?,NULL)", (m["memberCode"], m["fullName"], chamber,
                                                       34 if chamber == "dail" else 27, party, rep))
    return conn


def quiet(*_a, **_k):
    pass


class ParseTests(unittest.TestCase):
    def test_the_dail_offices(self):
        rows = im.parse_offices(fixture("members-dail-34"), "dail", 34)
        self.assertEqual(len(rows), 77)
        now = [r for r in rows if not r["ended"]]
        self.assertEqual(len(now), 43)
        kinds = {k: sum(1 for r in now if r["kind"] == k) for k in ("taoiseach", "minister", "minister_of_state", "chair")}
        self.assertEqual(kinds, {"taoiseach": 1, "minister": 17, "minister_of_state": 23, "chair": 2})
        t = next(r for r in now if r["kind"] == "taoiseach")
        self.assertEqual((t["name"], t["started"]), ("Micheál Martin", "2025-01-23"))
        self.assertFalse(any(r["office"] == "Tánaiste" for r in rows))     # not an office in the API

    def test_an_empty_answer_is_unreadable(self):
        with self.assertRaises(im.Unreadable):
            im.parse_offices({"head": {}, "results": []}, "dail", 34)

    def test_the_tanaiste_infobox(self):
        text = im.wiki_page(fixture("wiki-tanaiste"))[3]
        self.assertEqual(im.parse_tanaiste(text), {"name": "Simon Harris", "since": "2025-01-23"})

    def test_the_front_benches(self):
        title, rev, _ts, text = im.wiki_page(fixture("wiki-sinn-fein"))
        self.assertEqual((title, rev), ("Sinn Féin Front Bench", "1348257882"))
        rows = im.parse_front_bench(text)
        self.assertEqual(len(rows), 33)
        doherty = next(r for r in rows if r["name"] == "Pearse Doherty")
        self.assertEqual((doherty["chamber"], doherty["constituency"], doherty["roles"]),
                         ("dail", "Donegal", ["Deputy leader of Sinn Féin in the Dáil", "Spokesperson on Finance"]))
        farrell = next(r for r in rows if r["name"] == "Mairéad Farrell")      # '[[... (politician)|...]]'
        self.assertEqual(farrell["constituency"], "Galway West")
        whip = next(r for r in rows if r["name"] == "Pádraig Mac Lochlainn")   # the {{small}} note dropped
        self.assertEqual(whip["section"], "Chief Whip")
        lab = im.parse_front_bench(im.wiki_page(fixture("wiki-labour"))[3])
        mep = next(r for r in lab if r["name"] == "Aodhán Ó Ríordáin")
        self.assertIsNone(mep["chamber"])                                       # an MEP: not an Oireachtas member
        sd = im.parse_front_bench(im.wiki_page(fixture("wiki-social-democrats"))[3])
        farrelly = next(r for r in sd if r["name"] == "Aidan Farrelly")         # a cell over two lines
        self.assertEqual(farrelly["roles"], ["Spokesperson for Youth", "Spokesperson for Transport"])

    def test_a_page_without_the_table_is_unreadable(self):
        with self.assertRaises(im.Unreadable):
            im.parse_front_bench("Some prose and no table.")


class MatchTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()

    def test_name_and_constituency(self):
        self.assertEqual(im.match(self.conn, "Pearse Doherty", "dail", "Donegal"), "Pearse-Doherty.S.2007-07-23")   # the memberCode carries the first membership
        self.assertIsNone(im.match(self.conn, "Pearse Doherty", "dail", "Kerry"))       # the wrong seat: no match
        self.assertIsNone(im.match(self.conn, "Nobody Atall", "dail", "Donegal"))
        self.assertIsNone(im.match(self.conn, "Aodhán Ó Ríordáin", None, None))

    def test_two_candidates_are_no_match(self):
        self.conn.execute("INSERT INTO ie_members (member_code, name, house, represents) VALUES "
                          "('X.D.2024-11-29', 'Pat Doherty', 'dail', 'Donegal')")
        self.assertIsNone(im.match(self.conn, "P. Doherty", "dail", "Donegal"))


class PullTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()

    def test_a_full_read(self):
        gaps = pull.run(self.conn, Client(), STAMP, log=quiet)
        self.assertEqual(gaps, [])
        n = lambda sql: self.conn.execute(sql).fetchone()[0]  # noqa: E731
        self.assertEqual(n("SELECT COUNT(*) FROM ie_gov_posts WHERE ended IS NULL AND kind = 'minister'"), 17)
        self.assertEqual(n("SELECT member_code FROM ie_gov_posts WHERE office = 'Tánaiste'"), "Simon-Harris.D.2011-03-09")
        self.assertEqual(n("SELECT source FROM ie_gov_posts WHERE office = 'Tánaiste'"), "wikipedia")
        self.assertEqual(n("SELECT COUNT(DISTINCT member_code) FROM ie_spokespeople"), 33 + 13 + 13)
        self.assertEqual(n("SELECT COUNT(*) FROM ie_spokespeople WHERE name = 'Aodhán Ó Ríordáin'"), 0)

    def test_a_refused_article_is_a_gap_that_keeps_its_rows(self):
        pull.run(self.conn, Client(), STAMP, log=quiet)
        sql = "SELECT COUNT(*) FROM ie_spokespeople WHERE article = 'Sinn Féin Front Bench' AND gone_seen IS NULL"
        before = self.conn.execute(sql).fetchone()[0]
        url = im.WIKI_API.format(quote("Sinn Féin Front Bench"))
        gaps = pull.run(self.conn, Client(refuse=[url]), "2026-11-05T11:00:00+00:00", log=quiet)
        self.assertEqual(len(gaps), 1)
        self.assertIn("Sinn Féin Front Bench", gaps[0])
        self.assertEqual(self.conn.execute(sql).fetchone()[0], before)
        self.assertGreater(before, 33)                      # one row a portfolio
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM gaps WHERE feed = 'ie-ministers'").fetchone()[0], 1)

    def test_an_unmatched_entry_is_a_gap_not_a_row(self):
        self.conn.execute("DELETE FROM ie_members WHERE name = 'Holly Cairns'")
        gaps = pull.run(self.conn, Client(), STAMP, log=quiet)
        self.assertTrue(any("Holly Cairns" in g and "not stored" in g for g in gaps))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM ie_spokespeople WHERE name = 'Holly Cairns'").fetchone()[0], 0)

    def test_a_dropped_spokesperson_is_marked_gone_and_shown_as_a_change(self):
        pull.run(self.conn, Client(), STAMP, log=quiet)
        url = im.WIKI_API.format(quote("Social Democrats Front Bench (Ireland)"))
        reply = fixture("wiki-social-democrats")
        page = reply["query"]["pages"][0]["revisions"][0]["slots"]["main"]
        start = page["content"].index("|[[Gary Gannon]]")
        row_start = page["content"].rindex("|-", 0, start)
        row_end = page["content"].index("|-", start)
        page["content"] = page["content"][:row_start] + page["content"][row_end:]
        pull.run(self.conn, Client(swap={url: reply}), "2026-11-05T11:00:00+00:00", log=quiet)
        gone = self.conn.execute("SELECT gone_seen FROM ie_spokespeople WHERE name = 'Gary Gannon'").fetchone()[0]
        self.assertEqual(gone, "2026-11-05")
        recent = cmp.ie_recent(self.conn, datetime.date(2026, 11, 6))
        self.assertTrue(any(r[1] == "gone" and r[3] == "Gary Gannon" for r in recent))


class PageTests(unittest.TestCase):
    def test_the_page(self):
        conn = store()
        pull.run(conn, Client(), STAMP, log=quiet)
        site = tempfile.mkdtemp()
        paths = cmp.write(site, "ie", "Ireland", conn, {}, TODAY)
        self.assertEqual(paths, [os.path.join(site, "ie", "ministers.html")])
        with open(paths[0], encoding="utf-8") as fh:
            page = fh.read()
        for text in ("Micheál Martin", "Simon Harris", "Tánaiste", "Minister for Health", "Ministers of State",
                     "Pearse Doherty", "Spokesperson on Finance", "CC BY-SA 4.0", "oldid=1348257882",
                     "Jennifer Murnane O&#x27;Connor" if "&#x27;" in page else "Jennifer Murnane O"):
            self.assertIn(text, page)
        self.assertNotIn("Aodhán Ó Ríordáin", page)
        # The Minister for Health's card names the Ministers of State at her department.
        card = page[page.index("Jennifer Carroll MacNeill"):]
        card = card[:card.index('<div class="mn-p"', 10)]
        self.assertIn("Kieran O", card)

    def test_no_page_without_rows(self):
        site = tempfile.mkdtemp()
        self.assertEqual(cmp.write(site, "ie", "Ireland", store(), {}, TODAY), [])


if __name__ == "__main__":
    unittest.main()
