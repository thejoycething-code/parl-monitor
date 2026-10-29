"""Ireland's Constituencies pages (29 October 2026): tools/fetch_ie_boundaries.py
(dissolve and simplify), tools/pull_ie_seat_history.py (the Oireachtas members
API and the Wikipedia articles, as read from the Mac Mini on 29 October 2026:
tests/fixtures/ie_constituencies/) and src/ie_constituencies.py. No network."""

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

from src import db, ie_constituencies as iec  # noqa: E402
from src.http import FetchError  # noqa: E402
import fetch_ie_boundaries as fib  # noqa: E402
import pull_ie_seat_history as pull  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "ie_constituencies")
STAMP = "2026-10-29T11:00:00+00:00"
TODAY = datetime.date(2026, 10, 29)
NAMES = [("dublin-north-west", "Dublin North-West"), ("galway-west", "Galway West")]


def fixture(name):
    with gzip.open(os.path.join(FIX, name + ".json.gz"), "rt", encoding="utf-8") as fh:
        return json.load(fh)


def wikitext(name):
    return fixture(name)["query"]["pages"][0]["revisions"][0]["slots"]["main"]["content"]


class Client:
    """The Dáil lists (1 and 34 recorded; the rest answer with no members) and Wikipedia."""

    def __init__(self, refuse=()):
        self.refuse, self.asked = set(refuse), []

    def get_json(self, url, feed, slug, **_kw):
        self.asked.append(url)
        if any(r in url for r in self.refuse):
            raise FetchError(url, feed, slug, 1, "HTTP Error 403: Forbidden")
        if "api.oireachtas.ie" in url:
            no = int(url.split("house_no=")[1].split("&")[0])
            return fixture("members-dail-{0}".format(no)) if no in (1, 34) else {"results": []}
        gw, dnw = fixture("wiki-galway-west"), fixture("wiki-dublin-north-west")
        pages = [gw["query"]["pages"][0], dnw["query"]["pages"][0]]
        if "content" not in url:
            pages = [{"title": p["title"], "revisions": [{"revid": p["revisions"][0]["revid"]}]} for p in pages]
        return {"query": {"redirects": [{"from": "Galway West (Dáil constituency)", "to": pages[0]["title"]},
                                        {"from": "Dublin North-West (Dáil constituency)", "to": pages[1]["title"]}],
                          "pages": pages}}


def quiet(*_a, **_k):
    pass


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    for r in fixture("members-dail-34")["results"]:
        m = r["member"]
        x = m["memberships"][0]["membership"]
        if x.get("dateRange", {}).get("end"):
            continue
        rep = ", ".join(p["represent"]["showAs"] for p in x.get("represents") or [])
        party = (x.get("parties") or [{}])[-1].get("party", {}).get("showAs")
        conn.execute("INSERT INTO ie_members (member_code, name, last_name, house, house_no, party, represents) "
                     "VALUES (?,?,?,?,?,?,?)", (m["memberCode"], m["fullName"], m.get("lastName"), "dail", 34, party, rep))
    return conn


class BoundaryTests(unittest.TestCase):
    def test_parts_dissolve_into_one_constituency_and_small_islands_go(self):
        sq = lambda x, y, d: [[x, y], [x + d, y], [x + d, y + d], [x, y + d], [x, y]]   # noqa: E731
        raw = [{"properties": {"ENG_NAME_VALUE": "Galway West (5)", "GLE_NAME_VALUE": "Gaillimh Thiar (5)"},
                "geometry": {"type": "Polygon", "coordinates": [sq(-9.5, 53.2, 0.3)]}},
               {"properties": {"ENG_NAME_VALUE": "Galway West (5)", "GLE_NAME_VALUE": "Gaillimh Thiar (5)"},
                "geometry": {"type": "Polygon", "coordinates": [sq(-10.0, 53.1, 0.05)]}},          # an island, kept
               {"properties": {"ENG_NAME_VALUE": "Galway West (5)", "GLE_NAME_VALUE": "Gaillimh Thiar (5)"},
                "geometry": {"type": "Polygon", "coordinates": [sq(-10.2, 53.0, 0.001)]}}]         # a rock, dropped
        feats = fib.features(raw)
        self.assertEqual(len(feats), 1)
        p = feats[0]["properties"]
        self.assertEqual((p["cd"], p["n"], p["ng"], p["seats"]), ("galway-west", "Galway West", "Gaillimh Thiar", 5))
        self.assertEqual(feats[0]["geometry"]["type"], "MultiPolygon")
        self.assertEqual(len(feats[0]["geometry"]["coordinates"]), 2)

    def test_the_committed_file(self):
        with open(os.path.join(ROOT, "data", "geo", "ie-dail.geojson"), encoding="utf-8") as fh:
            feats = json.load(fh)["features"]
        self.assertEqual(len(feats), 43)
        self.assertEqual(sum(f["properties"]["seats"] for f in feats), 174)
        self.assertLess(os.path.getsize(os.path.join(ROOT, "data", "geo", "ie-dail.geojson")), 600000)


class ParseTests(unittest.TestCase):
    def test_galway_west(self):
        r = pull.parse_results(wikitext("wiki-galway-west"))
        self.assertEqual(len(r), 29)
        self.assertIn("2026 by-election", r)
        ge = r["2024"]
        self.assertEqual(sum(x["elected"] for x in ge), 5)
        self.assertEqual((ge[0]["candidate"], ge[0]["party"], ge[0]["votes"], ge[0]["share"], ge[0]["quota"]),
                         ("Mairéad Farrell", "Sinn Féin", 8164, 13.5, 10047))
        self.assertEqual(next(x for x in ge if x["candidate"] == "Noel Grealish")["party"], "Independent")
        self.assertEqual(sum(x["elected"] for x in r["1937"]), 3)

    def test_a_stray_brace_does_not_swallow_the_article(self):
        r = pull.parse_results(wikitext("wiki-dublin-north-west"))
        self.assertEqual(len(r), 28)
        self.assertEqual(r["2024"][1]["party"], "Social Democrats")
        self.assertIn("Nov 1982", r)

    def test_labels(self):
        self.assertEqual(pull.label_of("2024 general election"), "2024")
        self.assertEqual(pull.label_of("February 1982 general election"), "Feb 1982")
        self.assertEqual(pull.label_of("1975 by-election"), "1975 by-election")
        self.assertIsNone(pull.label_of("TDs since 1981"))


class PullTests(unittest.TestCase):
    def test_a_full_read(self):
        conn = store()
        gaps = pull.run(conn, Client(), STAMP, names=NAMES, log=quiet)
        self.assertEqual([g for g in gaps if "members unreadable" not in g], [])      # Dáils 2-33 answer empty here
        n = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
        self.assertEqual(n("SELECT COUNT(DISTINCT election) FROM ie_seat_results WHERE current = 'galway-west'"), 29)
        self.assertEqual(n("SELECT COUNT(*) FROM ie_seat_holders WHERE house_no = 34 AND current = 'galway-west'"), 6)   # Catherine Connolly left; Seán Kyne came in
        self.assertTrue(n("SELECT url FROM ie_seat_results LIMIT 1").startswith("https://en.wikipedia.org/w/index.php?title="))

    def test_an_unchanged_revision_is_not_read_again(self):
        conn = store()
        pull.run(conn, Client(), STAMP, names=NAMES, log=quiet)
        client = Client()
        pull.run(conn, client, "2026-11-05T11:00:00+00:00", names=NAMES, log=quiet)
        self.assertFalse(any("content" in u for u in client.asked))
        asked = [u for u in client.asked if "house_no=" in u]
        self.assertNotIn(pull.MEMBERS_URL.format(1), asked)                         # a Dáil held is not read again
        self.assertIn(pull.MEMBERS_URL.format(34), asked)                           # the current one is, every week

    def test_a_refused_wikipedia_keeps_the_rows(self):
        conn = store()
        pull.run(conn, Client(), STAMP, names=NAMES, log=quiet)
        before = conn.execute("SELECT COUNT(*) FROM ie_seat_results").fetchone()[0]
        conn.execute("UPDATE ie_seat_articles SET rev = 'old'")
        gaps = pull.run(conn, Client(refuse=["content"]), "2026-11-05T11:00:00+00:00", names=NAMES, log=quiet)
        self.assertTrue(any("Wikipedia articles unreadable" in g for g in gaps))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM ie_seat_results").fetchone()[0], before)


class PageTests(unittest.TestCase):
    def test_the_pages(self):
        conn = store()
        pull.run(conn, Client(), STAMP, names=NAMES, log=quiet)
        site = tempfile.mkdtemp()
        paths = iec.write(site, "ie", conn, TODAY)
        self.assertIn(os.path.join(site, "ie", "constituencies.html"), paths)
        self.assertEqual(len([p for p in paths if "/constituencies/" in p]), 43)
        with open(os.path.join(site, "ie", "constituencies", "galway-west.html"), encoding="utf-8") as fh:
            page = fh.read()
        for text in ("Galway West", "Seán Kyne", "First-preference share", "CC BY-SA 4.0", "Mairéad Farrell",
                     "2026 by-election", "Tailte Éireann", "constituency of the same name", "oldid="):
            self.assertIn(text, page)
        with open(os.path.join(site, "ie", "constituencies.html"), encoding="utf-8") as fh:
            index = fh.read()
        self.assertIn("43 Dáil constituencies", index)
        seats = iec.seats_data(conn)
        self.assertEqual(sum(len(s["tds"]) for s in seats.values()), 174)
        self.assertEqual(len(seats["galway-west"]["tds"]), 5)

    def test_largest_party_and_split(self):
        self.assertEqual(iec.largest([("a", "A", "Fine Gael"), ("b", "B", "Fine Gael"), ("c", "C", "Sinn Féin")])[0], "Fine Gael")
        self.assertEqual(iec.largest([("a", "A", "Fine Gael"), ("c", "C", "Sinn Féin")])[0], iec.SPLIT)
        self.assertEqual(iec.largest([("a", "A", "Fine Gael"), ("c", "C", "Sinn Féin")],
                                     {"Fine Gael": 20.1, "Sinn Féin": 24.0})[0], "Sinn Féin")

    def test_other_editions_get_nothing(self):
        self.assertEqual(iec.write(tempfile.mkdtemp(), "ca", store(), TODAY), [])


if __name__ == "__main__":
    unittest.main()
