"""Four alternatives to the House of Commons' refused hosts (22 October 2026:
Chris, 'Build all 4'). Fixtures only, no network.

  1. ParlInfo (tools/ca_parlinfo.py): Wikidata's ParlInfo ids, and one
     profile request that records Cloudflare's bot check as a gap.
  2. openparliament.ca's meeting pages (tools/ca_openparliament.py part 9):
     each meeting ahead's study titles, into the week ahead.
  3. The Thursday Business of the House (part 10, src/agendas/ca.py): the
     Government House Leader's answer parsed into business ahead, and
     sitting days while the calendar refuses us.
  4. Wikimedia Commons photos for the House's MPs via Wikidata
     (src/ca_wikidata.py, src/member_photos.py), free licences only, each
     with its own credit.

The fixtures (tests/fixtures/ca_alt_sources/) follow the shapes read live on
22 October 2026 (query.wikidata.org, commons.wikimedia.org/w/api.php,
openparliament.ca's meeting pages and /speeches/), with names, files,
studies and words invented.
"""

import datetime
import importlib.util
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import types
import unittest
from urllib.parse import parse_qsl, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import agenda, ca_store, ca_wikidata as cw, db, member_cards, member_photos as mph  # noqa: E402
from src import robots_guard as rg  # noqa: E402
from src.agendas import ca as ag  # noqa: E402
from src.http import FetchError  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "ca_alt_sources")
TODAY = "2026-10-22"
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64


def _load(name):
    spec = importlib.util.spec_from_file_location(name + "_alt", os.path.join(ROOT, "tools", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


op = _load("ca_openparliament")
pi = _load("ca_parlinfo")


def fixture(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as fh:
        return json.load(fh) if name.endswith(".json") else fh.read()


MEMBERS = (("101", "Ana Ames", "Alpha—Bay", 1), ("102", "Steven Brook", "Cedar River", 1),
           ("103", "Cy Cole", "Delta North", 1), ("104", "Dee Dunn", "Echo Lake", 1),
           ("105", "Old Member", "Fox Hills", 0), ("106", "Eve Eads", "Gulf Coast—Shore", 1),
           ("108", "Kim Kerr", "Isle South", 1), ("109", "Gil Grey", "Jade Bay", 1))


def make_store(path):
    conn = ca_store.ensure_schema(db.init_db(db.connect(path)))
    for pid, name, riding, sitting in MEMBERS:
        conn.execute("INSERT INTO ca_members (person_id, name, constituency, sitting, first_seen, "
                     "last_seen) VALUES (?,?,?,?,?,?)", (pid, name, riding, sitting, TODAY, TODAY))
    conn.commit()
    return conn


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.conn = make_store(os.path.join(self.tmp, "store.db"))
        mph.clear_cache()

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.tmp)
        mph.clear_cache()


# --- 4. Wikidata and Wikimedia Commons -------------------------------------------------

class WikidataTests(Base):
    def test_parse_keeps_open_statements_once(self):
        rows = cw.parse(fixture("wikidata-house.json"))
        qids = [r["qid"] for r in rows]
        self.assertNotIn("Q105", qids)                      # the ended statement: left
        self.assertEqual(qids.count("Q109"), 1)
        ana = next(r for r in rows if r["qid"] == "Q101")
        self.assertEqual((ana["image"], ana["parlinfo_id"], ana["districts"], ana["start"]),
                         ("Ana Ames 2024 (cropped).jpg", "9001", ["Alpha—Bay"], "2025-04-28"))

    def test_match_by_riding_and_name_never_guessed(self):
        got = cw.match(self.conn, cw.parse(fixture("wikidata-house.json")))
        self.assertEqual({k: v["qid"] for k, v in got.items()},
                         {"101": "Q101", "102": "Q102", "103": "Q103", "104": "Q104",
                          "106": "Q106", "109": "Q109"})
        # Fay Fox in Kim Kerr's riding: the riding alone never matches.
        self.assertNotIn("108", got)

    def test_a_name_two_members_share_matches_neither(self):
        members = [("1", "Sam Same", "North"), ("2", "Sam Same", "South")]
        rows = [{"qid": "Q1", "name": "Sam Same", "districts": ["Elsewhere"], "image": None,
                 "parlinfo_id": None, "start": None}]
        self.assertEqual(cw.match(members, rows), {})

    def test_query_names_the_position_and_the_45th_parliament(self):
        url = cw.query_url()
        self.assertTrue(url.startswith("https://query.wikidata.org/sparql?format=json&query="))
        self.assertIn(cw.HOUSE_POSITION, cw.QUERY)
        self.assertIn(cw.PARLIAMENT_45, cw.QUERY)
        self.assertTrue(rg.is_documented_api(url))


class ParlInfoNotYetTests(Base):
    def test_a_404_is_a_profile_not_published_yet_not_a_failure(self):
        # 8 December 2026: the newest ParlInfo ids answer 404 three in a row
        # and stopped the run with a gap.
        from src.http import FetchError
        for pid, lop in (("101", 20400), ("102", 20401), ("103", 20403)):
            self.conn.execute("INSERT INTO ca_parlinfo_ids (person_id, parlinfo_id) VALUES (?,?)",
                              (pid, lop))

        class NotYet:
            def get_text(self, url, feed, slug, **kw):
                raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")
        read, failed, stop = pi.read_profiles(self.conn, NotYet(), [("101", 20400), ("102", 20401),
                                                                   ("103", 20403)], TODAY,
                                              log=lambda *a: None)
        self.assertEqual((read, failed, stop), (0, [], None))
        self.assertEqual({r[0] for r in self.conn.execute("SELECT answer FROM ca_parlinfo_ids")},
                         {"not published yet (404)"})


class CommonsLicenceTests(unittest.TestCase):
    def meta(self, **kw):
        return {k: {"value": v} for k, v in kw.items()}

    def test_free_licences_only(self):
        for code in ("cc0", "pd", "pd-usgov", "cc-by-4.0", "cc-by-sa-3.0", "cc-by-sa-2.5-ca",
                     "cc-by-2.0"):
            self.assertIsNotNone(mph.commons_licence(self.meta(License=code, Artist="A")), code)
        for code in ("", "fair use", "cc-by-nc-4.0", "cc-by-nd-4.0", "cc-by-nc-sa-2.0", "arr",
                     "gfdl"):
            self.assertIsNone(mph.commons_licence(self.meta(License=code, Artist="A")), code)

    def test_the_european_parliaments_own_template_is_accepted(self):
        # 23 October 2026: Chris, "Yes do accept those".
        got = mph.commons_licence(self.meta(
            License="", LicenseShortName="European Parliament",
            Artist="European Parliament", AttributionRequired="true"))
        self.assertEqual(got["code"], "european-parliament")
        self.assertEqual(got["url"], mph.COMMONS_EP_TERMS)
        self.assertEqual(got["credit"], "European Parliament, via Wikimedia Commons")
        # Only that exact template: another uncoded licence is still refused.
        self.assertIsNone(mph.commons_licence(self.meta(
            License="", LicenseShortName="Open Scottish Parliament Licence", Artist="A")))
        self.assertIsNone(mph.commons_licence(self.meta(
            License="", LicenseShortName="European Parliament", Artist="A",
            Restrictions="trademarked")))

    def test_restrictions_and_missing_author(self):
        self.assertIsNotNone(mph.commons_licence(self.meta(License="cc0", Restrictions="personality")))
        self.assertIsNone(mph.commons_licence(self.meta(License="cc-by-4.0", Artist="A",
                                                        Restrictions="trademarked")))
        self.assertIsNone(mph.commons_licence(self.meta(License="cc-by-4.0",
                                                        AttributionRequired="true")))

    def test_credit_line_from_extmetadata(self):
        got = mph.commons_licence(self.meta(
            License="cc-by-sa-4.0", LicenseShortName="CC BY-SA 4.0",
            Artist='<a href="//commons.wikimedia.org/wiki/User:Lens">Lens Person</a>',
            LicenseUrl="https://creativecommons.org/licenses/by-sa/4.0", AttributionRequired="true"))
        self.assertEqual(got["credit"], "Lens Person, CC BY-SA 4.0, via Wikimedia Commons")
        self.assertEqual(got["url"], "https://creativecommons.org/licenses/by-sa/4.0")
        self.assertNotIn("—", got["credit"])

    def test_parse_commons(self):
        got = mph.parse_commons(fixture("commons-imageinfo.json"))
        self.assertEqual(sorted(got), ["Ana Ames 2024 (cropped).jpg", "Brook portrait.jpg",
                                       "Eve Eads.jpg", "Fay.jpg"])
        ana = got["Ana Ames 2024 (cropped).jpg"]
        self.assertEqual(ana["thumb"], "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/ab/"
                                       "Ana_Ames_2024_(cropped).jpg/250px-Ana_Ames_2024_(cropped).jpg")
        self.assertEqual(ana["page"], "https://commons.wikimedia.org/wiki/File:Ana_Ames_2024_(cropped).jpg")
        self.assertEqual(got["Eve Eads.jpg"]["credit"], "Public domain, via Wikimedia Commons")

    def test_the_api_is_documented_and_the_rest_of_commons_is_not(self):
        url = mph.commons_url(["A.jpg", "B C.jpg"])
        q = dict(parse_qsl(urlsplit(url).query))
        self.assertEqual((q["maxlag"], q["formatversion"], q["titles"]), ("5", "2", "File:A.jpg|File:B C.jpg"))
        self.assertTrue(rg.is_documented_api(url))
        self.assertFalse(rg.is_documented_api("https://commons.wikimedia.org/wiki/File:A.jpg"))
        self.assertFalse(rg.is_documented_api("https://upload.wikimedia.org/wikipedia/commons/a/ab/A.jpg"))


class FakeWeb:
    """Wikidata, Commons and image bytes from the fixtures; anything else fails."""

    def __init__(self, test, commons=None):
        self.test, self.calls, self.throttles = test, [], {}
        self.commons = commons or fixture("commons-imageinfo.json")

    def set_host_throttle(self, host, s):
        self.throttles[host] = s

    def get_json(self, url, feed, slug, archive=True, **kw):
        self.calls.append(url)
        if url.startswith(cw.SPARQL):
            return fixture("wikidata-house.json")
        if url.startswith(mph.COMMONS_API):
            q = dict(parse_qsl(urlsplit(url).query))
            self.test.assertEqual(q["maxlag"], "5")
            self.test.assertLessEqual(len(q["titles"].split("|")), mph.COMMONS_BATCH)
            return self.commons
        raise FetchError(url, feed, slug, 1, types.SimpleNamespace(code=404))

    def get_text(self, url, *a, **kw):
        return json.dumps(self.get_json(url, *a, **kw))

    def get_bytes(self, url, feed, slug, archive=True, **kw):
        self.calls.append(url)
        host = urlsplit(url).netloc
        self.test.assertIn(host, ("thumb.wikimedia.org", "upload.wikimedia.org"), url)
        self.test.assertNotIn("utm_", url)
        return JPEG + url[-6:].encode()


class Yes:
    def allowed(self, url):
        return True


class CommonsRouteTests(Base):
    def run_ca(self, client, today=TODAY):
        run = mph.Run(client, today, photos_dir=os.path.join(self.tmp, "photos"),
                      manifest_dir=os.path.join(self.tmp, "m"),
                      shrink_fn=lambda raw: b"\xff\xd8\xff\xdb" + raw[-8:], robots=Yes(),
                      log=lambda *a: None)
        return run.country(self.conn, "ca")

    def test_free_photos_with_their_own_credit(self):
        web = FakeWeb(self)
        got = self.run_ca(web)
        self.assertEqual(got["fetched"], 3)                     # Ana, Steven Brook, Eve
        # The House's own page is asked first (8 November 2026) and fails here,
        # so Commons is the fallback; openparliament.ca is never asked.
        self.assertFalse(any("openparliament" in u for u in web.calls))
        self.assertTrue(all(u.startswith(mph.CA_HOUSE_PAGE.format(""))
                            for u in web.calls if "ourcommons" in u))
        self.assertEqual(web.throttles.get("commons.wikimedia.org"), 1.0)
        m = mph.load_manifest("ca", os.path.join(self.tmp, "m"))
        ana = m["members"]["101"]
        self.assertEqual((ana["credit"], ana["licence"], ana["wikidata"]),
                         ("Lens Person, CC BY-SA 4.0, via Wikimedia Commons", "CC BY-SA 4.0", "Q101"))
        self.assertEqual(ana["page_url"], "https://commons.wikimedia.org/wiki/File:Ana_Ames_2024_(cropped).jpg")
        self.assertNotIn("103", m["members"])                   # Cy Cole's file is not free
        self.assertNotIn("109", m["members"])                   # trademarked
        mph.clear_cache()
        p = mph.photo("ca", "101", os.path.join(self.tmp, "m"), os.path.join(self.tmp, "photos"))
        self.assertEqual((p["credit"], p["terms_url"]), (ana["credit"], ana["licence_url"]))
        self.assertEqual(mph.own_credit("ca", "101", os.path.join(self.tmp, "m")), ana["credit"])

    def test_a_file_that_loses_its_free_licence_loses_the_photo(self):
        self.run_ca(FakeWeb(self))
        later = fixture("commons-imageinfo.json")
        for p in later["query"]["pages"]:
            if p["title"].startswith("File:Ana Ames"):
                p["imageinfo"][0]["extmetadata"]["License"]["value"] = "cc-by-nc-4.0"
        mph.clear_cache()
        self.run_ca(FakeWeb(self, later), today="2026-10-29")
        m = mph.load_manifest("ca", os.path.join(self.tmp, "m"))
        self.assertNotIn("101", m["members"])
        self.assertEqual(m["missing"]["101"]["why"], "no freely licensed photo listed now")
        self.assertIn("102", m["members"])

    def test_pack_and_credits_page_list_each_photo(self):
        self.run_ca(FakeWeb(self))
        site = os.path.join(self.tmp, "site")
        mph.pack(site, os.path.join(self.tmp, "m"), os.path.join(self.tmp, "photos"),
                 log=lambda *a: None)
        with open(os.path.join(site, "member-photos", "ca.json"), encoding="utf-8") as fh:
            pack = json.load(fh)
        self.assertEqual(pack["photo_credits"]["101"], "Lens Person, CC BY-SA 4.0, via Wikimedia Commons")
        with open(os.path.join(site, mph.CREDITS_PAGE), encoding="utf-8") as fh:
            page = fh.read()
        self.assertIn("Photos under free licences", page)
        self.assertIn("Lens Person, CC BY-SA 4.0, via Wikimedia Commons", page)
        self.assertIn('href="https://creativecommons.org/licenses/by-sa/4.0"', page)
        self.assertIn("Steven Brook", page)

    def test_the_card_shows_the_photos_own_credit(self):
        orig = mph.own_credit
        mph.own_credit = lambda cc, key, *a: "Lens Person, CC BY-SA 4.0, via Wikimedia Commons" \
            if key == "101" else None
        orig_src = member_cards.photo_source
        member_cards.photo_source = lambda: (lambda cc, key: "data:image/jpeg;base64,AA"
                                             if key in ("101", "104") else None)
        try:
            cards = member_cards.fields(self.conn, "ca", [("101", "Ana Ames"), ("104", "Dee Dunn")],
                                        TODAY)
        finally:
            mph.own_credit = orig
            member_cards.photo_source = orig_src
        self.assertEqual(cards["101"]["phc"], "Lens Person, CC BY-SA 4.0, via Wikimedia Commons")
        self.assertNotIn("phc", cards["104"])
        with open(os.path.join(ROOT, "templates", "country-votes.html"), encoding="utf-8") as fh:
            self.assertIn("c.phc", fh.read())


# --- 2. openparliament.ca's meeting pages ------------------------------------------------

class SiteClient:
    """openparliament.ca's main site (meeting pages) and API (speeches)."""

    def __init__(self, test, pages=None, speeches=None):
        self.test, self.urls = test, []
        self.pages = pages or {}
        self.speeches = speeches or {}

    def get_text(self, url, feed, slug, archive=True, **kw):
        self.urls.append(url)
        parts = urlsplit(url)
        self.test.assertEqual(parts.netloc, "openparliament.ca", url)
        self.test.assertFalse(parts.path.startswith("/search"), url)
        if parts.path not in self.pages:
            raise FetchError(url, feed, slug, 1, types.SimpleNamespace(code=404))
        return self.pages[parts.path]

    def get_json(self, url, feed, slug, archive=True, **kw):
        self.urls.append(url)
        parts = urlsplit(url)
        self.test.assertEqual(parts.netloc, "api.openparliament.ca", url)
        q = dict(parse_qsl(parts.query))
        self.test.assertEqual(q.get("version"), "v1")
        got = self.speeches.get(q.get("document"))
        if got is None:
            raise FetchError(url, feed, slug, 1, types.SimpleNamespace(code=404))
        return got


def add_meetings(conn):
    conn.execute("INSERT INTO ca_openparl_committees (slug, name, read_at) VALUES "
                 "('health','Health',?), ('justice','Justice',?)", (TODAY, TODAY))
    for url, comm, acr, n, date, camera in (
            ("/committees/health/45-1/41/", "health", "HESA", 41, "2026-10-27", 0),
            ("/committees/justice/45-1/33/", "justice", "JUST", 33, "2026-10-28", 1),
            ("/committees/justice/45-1/34/", "justice", "JUST", 34, "2026-10-29", 0),
            ("/committees/health/45-1/40/", "health", "HESA", 40, "2026-10-20", 0)):
        conn.execute("INSERT INTO ca_openparl_meetings (url, committee, acronym, session, number, "
                     "date, in_camera, has_evidence, meeting_key, first_seen, read_at) VALUES "
                     "(?,?,?,?,?,?,?,?,?,?,?)", (url, comm, acr, "45-1", n, date, camera, 0,
                                                 "45-1-{0}-{1}".format(acr, n), TODAY, TODAY))
    conn.commit()


class StudiesTests(Base):
    PAGES = {"/committees/health/45-1/41/": fixture("op-meeting-ahead.html"),
             "/committees/justice/45-1/33/": fixture("op-meeting-business.html")}

    def test_site_url_is_meeting_pages_only(self):
        self.assertEqual(op.site_url("/committees/health/45-1/41/"),
                         "https://openparliament.ca/committees/health/45-1/41/")
        for bad in ("/search/?q=x", "/committees/health/", "/committees/activities/9101/",
                    "https://www.ourcommons.ca/committees/health/45-1/41/"):
            with self.assertRaises(ValueError):
                op.site_url(bad)
        self.assertFalse(rg.is_documented_api("https://openparliament.ca/committees/health/45-1/41/"))

    def test_parse_meeting_page(self):
        studies, when = op.parse_meeting_page(fixture("op-meeting-ahead.html"))
        self.assertEqual(studies, [("9101", "Bill C-301, An Act to amend the Criminal Code "
                                            "(medical assistance in dying)"),
                                   ("9102", "Palliative Care Access in Rural Canada")])
        self.assertEqual(when, "15:30")
        self.assertEqual(op.parse_meeting_page(fixture("op-meeting-business.html")),
                         ([("9201", "Committee Business")], "11:00"))
        self.assertEqual(op.parse_meeting_page("<html>no agenda</html>"), ([], None))

    def test_pull_studies_reads_meetings_ahead_once_a_day(self):
        add_meetings(self.conn)
        client = SiteClient(self, self.PAGES)
        r = op.pull_studies(self.conn, client, TODAY, log=lambda *a: None)
        # Three meetings ahead (the 20 October one is past); 34's page is missing: a gap.
        self.assertEqual((r["due"], r["read"], r["titled"], r["studies"], r["gaps"]), (3, 2, 2, 3, 1))
        rows = self.conn.execute("SELECT meeting_url, title FROM ca_openparl_meeting_studies "
                                 "ORDER BY meeting_url, seq").fetchall()
        self.assertEqual(len(rows), 3)
        self.assertEqual(self.conn.execute("SELECT time FROM ca_openparl_meetings WHERE number=41")
                         .fetchone()[0], "15:30")
        client.urls.clear()
        r = op.pull_studies(self.conn, client, TODAY, log=lambda *a: None)
        self.assertEqual(client.urls, ["https://openparliament.ca/committees/justice/45-1/34/"])
        r = op.pull_studies(self.conn, client, TODAY, log=lambda *a: None, limit=0)
        self.assertEqual(r["read"], 0)

    def test_parts_and_trigger(self):
        self.assertIn("studies", op.PARTS)
        self.assertIn("business", op.PARTS)
        self.assertEqual(op.TRIGGERS["studies"], op.TRIGGERS["committees"])
        self.assertEqual(op.SITE_THROTTLE_S, 2.0)


class WeekAheadCommitteesTests(Base):
    def fetched(self, *labels):
        return agenda.fetched([], gaps=["{0}: refused; HTTP Error 403: Forbidden".format(x)
                                        for x in labels])

    def test_meetings_ahead_carry_their_studies(self):
        add_meetings(self.conn)
        op.pull_studies(self.conn, SiteClient(self, StudiesTests.PAGES), TODAY, log=lambda *a: None)
        got = ag.fill_from_store(self.conn, TODAY, 14, self.fetched(ag.HOUSE_MEETINGS_GAP),
                                 log=lambda *a: None)
        by = {p["item_id"]: p for p in got.points}
        hesa = by["oparl-mtg-45-1-HESA-41"]
        self.assertEqual(hesa["title"], "Bill C-301, An Act to amend the Criminal Code (medical "
                                        "assistance in dying); Palliative Care Access in Rural Canada")
        self.assertEqual((hesa["refs"], hesa["time"], hesa["body"]),
                         (["45-1/C-301"], "15:30", "House committee: Health"))
        self.assertIn("medical assistance in dying", hesa["text"])
        self.assertEqual(by["oparl-mtg-45-1-JUST-34"]["title"], "Meeting 34")
        self.assertIn("2 with study titles", got.note)
        self.assertIn(ca_store.OPENPARLIAMENT_CREDIT, got.note)

    def test_nothing_refused_nothing_added(self):
        f = agenda.fetched([], gaps=[])
        self.assertIs(ag.fill_from_store(self.conn, TODAY, 14, f, log=lambda *a: None), f)


# --- 3. The Business of the House --------------------------------------------------------

STATED = "2026-10-15"


def stored_business(test):
    speeches = fixture("speeches-business.json")["objects"]
    got = op.business_statements(speeches, {"dee-dunn": "104"})
    op.store_business(test.conn, got, STATED, "45-1-140", "/debates/2026/10/15/", TODAY)
    test.conn.commit()
    return got


class BusinessStatementTests(Base):
    def test_statements_under_the_heading(self):
        got = stored_business(self)
        self.assertEqual([g["speech_id"] for g in got], ["2002", "2003", "2004", "p2005"])
        self.assertEqual([g["answer"] for g in got], [0, 1, 0, 0])
        self.assertEqual(got[1]["person_id"], "104")
        self.assertEqual(got[0]["bills"], [["42-1", "C-69"]])
        self.assertIn(["45-1", "S-210"], got[1]["bills"])
        self.assertEqual(self.conn.execute("SELECT found FROM ca_house_business_read").fetchone()[0], 4)

    def test_pull_business_reads_each_unread_thursday_once(self):
        for n, date in ((139, "2026-10-14"), (140, "2026-10-15"), (130, "2026-09-24")):
            self.conn.execute("INSERT INTO ca_sittings (sitting_key, parliament, session, number, date) "
                              "VALUES (?,?,?,?,?)", ("45-1-{0}".format(n), 45, 1, n, date))
        self.conn.commit()
        client = SiteClient(self, speeches={"/debates/2026/10/15/": fixture("speeches-business.json")})
        r = op.pull_business(self.conn, client, TODAY, log=lambda *a: None)
        # 14 October is a Wednesday; 24 September is past the fortnight.
        self.assertEqual((r["due"], r["read"], r["found"], r["answers"]), (1, 1, 4, 1))
        self.assertEqual(len(client.urls), 1)
        self.assertIn("document=%2Fdebates%2F2026%2F10%2F15%2F", client.urls[0])
        r = op.pull_business(self.conn, client, TODAY, log=lambda *a: None)
        self.assertEqual(r["due"], 0)

    def test_debate_url(self):
        self.assertEqual(op.debate_url("2026-10-08"), "/debates/2026/10/8/")


class BusinessPointsTests(Base):
    def rows(self):
        stored_business(self)
        return ag.latest_business(self.conn, TODAY)

    def test_latest_answer_parsed_into_business_ahead(self):
        date, rows, url = self.rows()
        self.assertEqual((date, url), (STATED, "/debates/2026/10/15/"))
        pts = ag.business_points(rows, date)
        got = {(p["date"], p["title"]) for p in pts}
        self.assertEqual(got, {
            ("2026-10-15", "Bill C-20, the clean rivers act"),
            ("2026-10-16", "Bill C-21, the safe streets act: third reading"),
            ("2026-10-19", "Bill C-301, the dignity at end of life act"),
            ("2026-10-19", "Bill S-210"),
            ("2026-10-19", "Ways and Means motion No. 4"),
            ("2026-10-22", "Allotted day (opposition day)")})
        c301 = next(p for p in pts if "C-301" in p["title"])
        self.assertEqual(c301["refs"], ["45-1/C-301"])
        self.assertIn("for next week (the day is not given)", c301["status"])
        self.assertIn("Thursday 15 October 2026", c301["detail"])
        # Bill C-12 "has now passed": not business ahead. C-69 is the question's, and 42-1's.
        self.assertFalse(any("C-12" in p["title"] or "C-69" in p["title"] for p in pts))
        for p in pts:
            self.assertNotIn("—", p["title"] + (p["status"] or ""))

    def test_a_constituency_week_moves_the_return(self):
        rows = [("When we return from constituency week, priority will be given to Bill C-40. "
                 "On Tuesday we will debate Bill C-41.", "[]")]
        got = {(p["date"], p["title"]) for p in ag.business_points(rows, "2026-10-08")}
        self.assertEqual(got, {("2026-10-19", "Bill C-40"), ("2026-10-20", "Bill C-41")})

    def test_named_days(self):
        _d, rows, _u = self.rows()
        self.assertEqual(ag.named_days(rows, STATED), ["2026-10-16", "2026-10-22"])

    def test_week_ahead_while_the_projected_order_and_calendar_refuse_us(self):
        stored_business(self)
        self.conn.execute("INSERT INTO ca_sittings (sitting_key, parliament, session, number, date) "
                          "VALUES ('45-1-141', 45, 1, 141, '2026-10-19')")
        self.conn.commit()
        gaps = ["{0}: refused; HTTP Error 403: Forbidden".format(x)
                for x in (ag.PROJECTED_GAP, ag.CALENDAR_GAP)]
        got = ag.fill_from_store(self.conn, "2026-10-19", 7, agenda.fetched([], gaps=gaps),
                                 log=lambda *a: None)
        titles = {(p["date"], p["title"]) for p in got.points}
        self.assertIn(("2026-10-19", "Bill S-210"), titles)
        self.assertIn(("2026-10-22", "Allotted day (opposition day)"), titles)
        self.assertNotIn(("2026-10-16", "Bill C-21, the safe streets act: third reading"), titles)
        days = sorted(p["date"] for p in got.points if p["item_id"].startswith("house-sitting-"))
        self.assertEqual(days, ["2026-10-19", "2026-10-22"])
        self.assertEqual(got.next_sitting, "2026-10-19")
        self.assertIn("Business of the House statement of 2026-10-15", got.note)
        self.assertIn("calendar was not read", got.note)
        self.assertIn(ca_store.OPENPARLIAMENT_CREDIT, got.note)

    def test_an_old_statement_is_not_used(self):
        stored_business(self)
        self.assertIsNone(ag.latest_business(self.conn, "2026-10-30"))


# --- 1. ParlInfo -------------------------------------------------------------------------

class LopClient:
    def __init__(self, test, answer):
        self.test, self.answer, self.urls = test, answer, []

    def get_json(self, url, feed, slug, archive=True, **kw):
        self.urls.append(url)
        self.test.assertTrue(url.startswith(cw.SPARQL), url)
        return fixture("wikidata-house.json")

    def get_text(self, url, feed, slug, archive=True, **kw):
        self.urls.append(url)
        self.test.assertTrue(url.startswith("https://lop.parl.ca/sites/ParlInfo/default/en_CA/"
                                            "People/Profile?personId=")
                             or url.startswith("https://lop.parl.ca/ParlinfoWebAPI/Person/"
                                               "GetPersonWebProfile/"), url)
        if "ParlinfoWebAPI" in url:
            return getattr(self, "api_answer", '{"Person": {}}')
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


class ParlInfoTests(Base):
    def gaps(self):
        return [r[0] for r in self.conn.execute("SELECT detail FROM gaps WHERE feed='ca-parlinfo'")]

    def test_ids_from_wikidata_and_one_request_a_run(self):
        err = FetchError("u", "ca-parlinfo", "s", 1, types.SimpleNamespace(code=403))
        client = LopClient(self, err)
        n = pi.run(self.conn, client, TODAY, log=lambda *a: None)
        self.assertEqual(n, 1)
        ids = dict(self.conn.execute("SELECT person_id, parlinfo_id FROM ca_parlinfo_ids"))
        self.assertEqual(ids, {"101": "9001", "102": "9002", "103": "9003", "104": "9004",
                               "106": "9006", "109": "9009"})
        lop = [u for u in client.urls if "lop.parl.ca" in u]
        self.assertEqual(lop, ["https://lop.parl.ca/sites/ParlInfo/default/en_CA/People/"
                               "Profile?personId=9001"])
        self.assertIn("bot check", self.gaps()[0])
        self.assertIn("never worked around", self.gaps()[0])
        # The next run asks the next MP, never the same one within the month.
        pi.run(self.conn, LopClient(self, err), "2026-10-29", log=lambda *a: None)
        asked = [r[0] for r in self.conn.execute(
            "SELECT person_id FROM ca_parlinfo_ids WHERE asked_at IS NOT NULL ORDER BY person_id")]
        self.assertEqual(asked, ["101", "102"])

    def test_a_challenge_page_is_a_gap_and_a_real_page_opens_the_web_api(self):
        pi.run(self.conn, LopClient(self, "<title>Just a moment...</title>"), TODAY,
               log=lambda *a: None)
        self.assertIn("challenge page", self.gaps()[-1])
        # The page answers (a script shell, 3 November 2026): every due MP's
        # profile is then read from the web API, three seconds apart.
        client = LopClient(self, "<html><h1>Profile</h1></html>")
        client.api_answer = json.dumps(fixture("parlinfo-webapi-10060.json"))
        n = pi.run(self.conn, client, "2026-10-29", log=lambda *a: None)
        self.assertEqual(n, 0)
        lop = [u for u in client.urls if "lop.parl.ca" in u]
        self.assertEqual(lop[0], "https://lop.parl.ca/sites/ParlInfo/default/en_CA/People/Profile?personId=9002")
        self.assertEqual(sorted(u.rsplit("/", 1)[1] for u in lop[1:]), ["9002", "9003", "9004", "9006", "9009"])
        rows = self.conn.execute("SELECT member_key, kind, group_name, role, start, end FROM mi_groups "
                                 "WHERE cc='ca' AND source='parlinfo' AND member_key='102' "
                                 "ORDER BY kind, start").fetchall()
        roles = {(r[2], r[3]) for r in rows}
        self.assertIn(("Women and Gender Equality", "Critic"), roles)
        self.assertIn(("Special Joint Committee on Medical Assistance in Dying", "Member, 44-1"), roles)
        self.assertIn(("National Assembly of Quebec", "Minister of Tourism"), roles)
        self.assertIn(("National Assembly of Quebec", "Member for Bellechasse (no end date in ParlInfo)"), roles)
        # Never the seat or party rows, never birth, gender or addresses.
        self.assertFalse([r for r in rows if r[3] in ("Constituency Member", "Party Member")])
        self.assertFalse(self.conn.execute("SELECT 1 FROM mi_groups WHERE source='parlinfo' AND "
                                           "(group_name LIKE '%1967%' OR group_name LIKE '%Kennedy%')").fetchone())
        # A committee seat from ParlInfo is never an attendance membership.
        self.assertTrue(all(r[0].startswith("parlinfo-") for r in self.conn.execute(
            "SELECT group_key FROM mi_groups WHERE source='parlinfo' AND kind='committee'")))

    def test_a_profile_replaces_that_mps_rows_and_restamps_the_source(self):
        # Written through member_intel.replace_member (10 November 2026: the
        # deploy gate's undeclared-table check failed on raw writes here).
        g = dict(member_ref=None, name="A", kind="committee", group_type="Committee (ParlInfo)",
                 group_key="parlinfo-1", group_name="JUST", role="Member, 45-1",
                 start=None, end=None)
        pi.store_profile(self.conn, "102", [g, dict(g, group_key="parlinfo-2")], TODAY)
        pi.store_profile(self.conn, "103", [g], TODAY)
        pi.store_profile(self.conn, "102", [g], TODAY)   # read again: replaced, not added
        rows = self.conn.execute("SELECT member_key, COUNT(*) FROM mi_groups WHERE cc='ca' AND "
                                 "source='parlinfo' GROUP BY member_key ORDER BY member_key").fetchall()
        self.assertEqual([tuple(r) for r in rows], [("102", 1), ("103", 1)])
        run = self.conn.execute("SELECT groups, interests, full_ran, note FROM mi_runs "
                                "WHERE cc='ca' AND source='parlinfo'").fetchone()
        self.assertEqual(tuple(run), (2, 0, None, "2 MP(s) read from ParlInfo"))

    def test_one_failing_record_is_that_mps_gap_not_everyones(self):
        class Flaky(LopClient):
            def get_text(self, url, feed, slug, archive=True, **kw):
                if url.endswith("/9002"):
                    self.urls.append(url)
                    raise FetchError(url, feed, slug, 1, types.SimpleNamespace(code=500))
                return LopClient.get_text(self, url, feed, slug, archive, **kw)
        client = Flaky(self, "<html><h1>Profile</h1></html>")
        client.api_answer = json.dumps(fixture("parlinfo-webapi-10060.json"))
        pi.run(self.conn, client, TODAY, log=lambda *a: None)
        answers = dict(self.conn.execute("SELECT person_id, answer FROM ca_parlinfo_ids"))
        self.assertEqual(answers["102"], "error")
        self.assertTrue(answers["103"].startswith("read"))
        self.assertTrue([g for g in self.gaps() if "9002" in g])

    def test_a_challenged_web_api_is_never_worked_around(self):
        client = LopClient(self, "<html><h1>Profile</h1></html>")
        client.api_answer = "<title>Just a moment...</title>"
        pi.run(self.conn, client, TODAY, log=lambda *a: None)
        self.assertIn("never worked around", self.gaps()[-1])
        self.assertIn("web API", self.gaps()[-1])
        # The challenge stops the run: one web API request, no more.
        self.assertEqual(len([u for u in client.urls if "ParlinfoWebAPI" in u]), 1)

    def test_ids_only_asks_parlinfo_nothing(self):
        client = LopClient(self, AssertionError("never"))
        self.assertEqual(pi.run(self.conn, client, TODAY, ids_only=True, log=lambda *a: None), 0)
        self.assertFalse(any("lop.parl.ca" in u for u in client.urls))

    def test_pace_and_portraits(self):
        self.assertGreaterEqual(pi.PACE_S, 3.0)
        self.assertEqual(pi.REFRESH_DAYS, 28)
        self.assertNotIn("Photo", pi.PROFILE)

    def test_wired_into_the_weekly(self):
        with open(os.path.join(ROOT, "jobs", "ca-weekly.sh"), encoding="utf-8") as fh:
            job = fh.read()
        self.assertIn("collect python3 tools/ca_parlinfo.py", job)
        self.assertLess(job.index("tools/ca_parlinfo.py"), job.index("tools/member_service.py ca"))


if __name__ == "__main__":
    unittest.main()
