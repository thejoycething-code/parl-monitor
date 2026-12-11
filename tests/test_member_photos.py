"""Official member photos for the member cards (src/member_photos.py,
tools/member_photos.py, jobs/member-photos.sh, the deploy's pack step).
Fixtures only, no network: a fake client serves pages, indexes and images,
and a fake robots answers allowed."""
import base64
import json
import os
import plistlib
import re
import shutil
import sqlite3
import sys
import tempfile
import types
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import member_photos as mph  # noqa: E402
from src import portraits as pt  # noqa: E402
from src.http import FetchError  # noqa: E402

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64


def thumb(raw):
    return b"\xff\xd8\xff\xdb" + raw[-8:]      # a stand-in for sips: small, still a JPEG


class FakeClient:
    def __init__(self, files):
        self.files, self.calls = files, []

    def _get(self, url, feed, slug):
        self.calls.append(url)
        body = self.files.get(url)
        if isinstance(body, int) or body is None:
            raise FetchError(url, feed, slug, 1, types.SimpleNamespace(code=body or 404))
        return body

    def get_text(self, url, feed, slug, archive=True, **kw):
        body = self._get(url, feed, slug)
        return body.decode() if isinstance(body, bytes) else body

    def get_json(self, url, feed, slug, archive=True, **kw):
        return json.loads(self.get_text(url, feed, slug))

    def get_bytes(self, url, feed, slug, archive=True, **kw):
        body = self._get(url, feed, slug)
        return body.encode() if isinstance(body, str) else body


class YesRobots:
    def __init__(self, refuse=()):
        self.refuse = refuse

    def allowed(self, url):
        return not any(url.startswith(r) for r in self.refuse)


def store(path):
    conn = sqlite3.connect(path)
    conn.executescript("""
        CREATE TABLE us_members (bioguide TEXT, name TEXT, party TEXT, state TEXT, district TEXT,
            chamber TEXT, lis_id TEXT, as_of TEXT, first_seen TEXT, last_seen TEXT);
        INSERT INTO us_members VALUES ('A000001','Ann Able','D','NY',NULL,'house',NULL,NULL,'x','2026-10-21');
        INSERT INTO us_members VALUES ('B000002','Bob Baker','R','TX',NULL,'senate',NULL,NULL,'x','2026-10-21');
        INSERT INTO us_members VALUES ('C000003','Cy Gone','R','TX',NULL,'house',NULL,NULL,'x','2026-01-01');
        CREATE TABLE ca_members (person_id TEXT, name TEXT, party TEXT, constituency TEXT,
            province TEXT, first_seen TEXT, last_seen TEXT, sitting INTEGER, as_of TEXT);
        INSERT INTO ca_members VALUES ('123','Pat Commons','Liberal','X','ON','x','x',1,NULL);
        CREATE TABLE ca_senators (person_id TEXT, name TEXT, affiliation TEXT, province TEXT,
            first_seen TEXT, last_seen TEXT);
        INSERT INTO ca_senators VALUES ('senator-2753','Ringuette, Pierrette','ISG','NB','x','2026-10-02');
    """)
    conn.commit()
    return conn


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.photos = os.path.join(self.tmp, "photos")
        self.manifests = os.path.join(self.tmp, "manifests")
        self.conn = store(os.path.join(self.tmp, "store.db"))
        mph.clear_cache()

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.tmp)
        mph.clear_cache()

    def run_country(self, client, cc, today="2026-10-22", **kw):
        run = mph.Run(client, today, photos_dir=self.photos, manifest_dir=self.manifests,
                      shrink_fn=thumb, robots=kw.pop("robots", YesRobots()), log=lambda *a: None,
                      **kw)
        return run.country(self.conn, cc)


US = "https://unitedstates.github.io/images/congress/225x275/{0}.jpg"


def wd_url(cc, chamber=None):
    """The Wikidata query URL of a country's Commons fallback."""
    from src import wikidata_members as wm
    row = next(r for r in mph.COMMONS_CHAMBERS if r[0] == cc and (chamber is None or
                                                                   r[1] == chamber))
    return wm.query_url(row[4])


class HeldHostsTests(unittest.TestCase):
    def test_the_hosts_we_must_never_ask(self):
        for url in ("https://www.aph.gov.au/x",
                    "https://parlinfo.aph.gov.au/x", "https://www.nrsr.sk/web/x"):
            self.assertTrue(mph.held(url), url)
        # The Italian Senate is asked again (22 October 2026: Chris, Commons for
        # every chamber), paced and left at its first refusal.
        for url in ("https://www.senato.it/x", "https://dati.senato.it/x"):
            self.assertIsNone(mph.held(url), url)
        self.assertGreaterEqual(mph.HOST_PACE["www.senato.it"], 2.5)
        self.assertEqual(mph.HOST_STRIKE_LIMIT["www.senato.it"], 1)
        self.assertIsNone(mph.held("https://www.nrsr.sk/opendata/x"))
        self.assertIsNone(mph.held("https://sencanada.ca/media/x.jpg"))
        # 8 November 2026: www.ourcommons.ca answers again; its portraits are asked.
        self.assertIsNone(mph.held("https://www.ourcommons.ca/Content/x.jpg"))
        # 17 November 2026: the rest of the House answers again too.
        for url in ("https://www.noscommunes.ca/x", "https://www.parl.ca/x"):
            self.assertIsNone(mph.held(url), url)
            self.assertEqual(mph.HOST_STRIKE_LIMIT[url.split("/")[2]], 1)

    def test_hcdn_is_the_minis_only(self):
        url = "https://parlamentaria.hcdn.gob.ar/image/1.png"
        self.assertTrue(mph.held(url, {"GITHUB_ACTIONS": "true", "JOB_TIMEOUT": "3600"}))
        self.assertTrue(mph.held(url, {}))

    def test_a_held_host_is_never_requested(self):
        client = FakeClient({})
        g = mph._Guarded(client, YesRobots(), __import__("threading").Lock())
        with self.assertRaises(mph.Held):
            g.get_bytes("https://www.aph.gov.au/x.jpg", "f", "s")
        self.assertEqual(client.calls, [])

    def test_no_usable_route_builds_a_url_on_a_held_host(self):
        samples = {"us": "A000001", "ie": "Ann-Able.D.2024-11-29", "eu": "28150", "be": "00636",
                   "ar": "sen/285", "pl": "10/1", "pt": "77", "nl": "cf6c0969-6741-4130-bd75-"
                   "ee65ad71ad1d", "br": "camara-1", "es": "Abascal Conde, Santiago",
                   "it": "C:1", "ch": "491", "bo": "senado/78"}
        hints = {"es": "317", "it": "200291", "ch": None, "bo": None}
        for cc, key in samples.items():
            for r in mph.ROUTES[cc]:
                if not r.usable or not r.photo or r.per_photo:
                    continue                 # Commons thumbnails: upload.wikimedia.org
                if r.rid == "senato-della-repubblica":
                    key = "S:32600"
                ix = {"ch": "2513", "bo": "images/x.jpeg"}.get(cc)
                img, page = r.photo(key, "Name", hints.get(cc), ix)
                self.assertTrue(img, (cc, key))
                self.assertIsNone(mph.held(img), img)


class RouteTableTests(unittest.TestCase):
    EDITIONS = ("ca", "us", "ie", "au", "eu", "de", "fr", "es", "it", "pt", "nl", "be", "at",
                "ch", "pl", "sk", "hr", "hu", "br", "ar", "mx", "cl", "co", "pe", "ec", "gt",
                "sv", "uy", "do", "hn", "bo", "pa", "sp", "sd", "ni")

    def test_every_edition_has_a_route(self):
        for cc in self.EDITIONS:
            self.assertIn(cc, mph.ROUTES, cc)

    def test_classes_holds_and_credits(self):
        for cc, routes in mph.ROUTES.items():
            for r in routes:
                self.assertIn(r.licence_class, pt.CLASSES, (cc, r.chamber))
                self.assertTrue(r.terms_url.startswith("https://"), (cc, r.chamber))
                if r.licence_class == "not_allowed":
                    self.assertTrue(r.hold, (cc, r.chamber))
                    self.assertFalse(r.usable)
                if r.usable:
                    self.assertTrue(r.credit, (cc, r.chamber))
                    self.assertNotIn("—", r.credit)          # no em dashes on the site
                    self.assertTrue(r.photo or r.photo_from_page)
                else:
                    self.assertTrue(r.hold or r.licence_class not in pt.USABLE, (cc, r.chamber))

    def test_the_blocked_chambers_are_held(self):
        held = {(cc, r.rid) for cc, rs in mph.ROUTES.items() for r in rs if r.hold}
        for want in (("au", "parliament-of-australia"),
                     ("fr", "assemblee-nationale-and-senat"),
                     ("sk", "narodna-rada-sr")):
            self.assertIn(want, held)

    def test_canada_house_is_official_first_commons_after(self):
        # 8 November 2026 (Chris, "Find and add house portraits for all. Use
        # Wikimedia and others as the fallback"): the House's own portraits,
        # then free Commons files, each with its credit.
        house = next(r for r in mph.ROUTES["ca"] if r.rid == "house-of-commons")
        self.assertTrue(house.usable and house.photo_from_page and not house.fallback)
        self.assertEqual(house.licence_class, "unclear_used")
        commons = next(r for r in mph.ROUTES["ca"]
                       if r.rid == "house-of-commons-wikimedia-commons")
        self.assertTrue(commons.usable and commons.per_photo and commons.index and commons.fallback)
        self.assertIn("commons.wikimedia.org", commons.terms_url)

    def test_credit_joins_the_fetched_routes(self):
        commons = next(r for r in mph.ROUTES["ca"]
                       if r.rid == "house-of-commons-wikimedia-commons")
        self.assertIn("House of Commons of Canada (official portrait; non-commercial use)",
                      mph.credit("ca"))
        self.assertIn("Senate of Canada (official portrait; non-commercial use)", mph.credit("ca"))
        # France's official photos stay unread; since 22 October 2026 its cards
        # can show free Wikimedia Commons photos, each with its own credit.
        self.assertEqual(mph.credit("fr"), commons.credit)
        self.assertEqual(mph.credit("sk"), commons.credit)


class MatchTests(unittest.TestCase):
    def test_unique_name_match(self):
        members = {"1": "Knut Abraham", "2": "Dorothee Bär", "3": "Anna Müller", "4": "Anna Müller"}
        cands = {"u1": {"abraham", "knut"}, "u2": {"baer", "dorothee"}, "u3": {"mueller", "anna"}}
        got = mph.match_unique(members, cands)
        self.assertEqual(got, {"1": "u1", "2": "u2"})       # two Anna Müllers: neither

    def test_a_candidate_fitting_two_names_matches_neither(self):
        got = mph.match_unique({"1": "Jan Smit", "2": "Jan Pieter Smit"}, {"u": {"jan", "smit"}})
        self.assertEqual(got, {})


class FetchTests(Base):
    def files(self, **extra):
        f = {US.format("A000001"): JPEG + b"ann", US.format("B000002"): 404}
        f.update(extra)
        return f

    def test_fetch_counts_manifest_and_content_named_files(self):
        client = FakeClient(self.files())
        got = self.run_country(client, "us")
        self.assertEqual((got["sitting"], got["fetched"], got["missing"], got["have"]), (2, 1, 1, 1))
        m = mph.load_manifest("us", self.manifests)
        row = m["members"]["A000001"]
        self.assertEqual(row["image_url"], US.format("A000001"))
        self.assertTrue(row["sitting"])
        self.assertTrue(os.path.exists(os.path.join(self.photos, "us", row["file"])))
        self.assertEqual(row["file"], mph.file_for(thumb(JPEG + b"ann")))
        self.assertIn("B000002", m["missing"])
        self.assertNotIn("C000003", m["members"])            # not sitting: never asked
        self.assertNotIn(US.format("C000003"), client.calls)
        self.assertEqual(m["routes"][0]["credit"], mph.ROUTES["us"][0].credit)

    def test_second_run_asks_only_what_is_due(self):
        # Wikidata knows nobody: the Commons fallback for B000002 finds none
        # and asks again only after RECHECK_MISSING_DAYS.
        empty = {wd_url("us"): json.dumps({"results": {"bindings": []}})}
        self.files = lambda f=self.files: dict(f(), **empty)
        self.run_country(FakeClient(self.files()), "us")
        client = FakeClient(self.files())
        got = self.run_country(client, "us", today="2026-10-29")
        self.assertEqual(got["fetched"] + got["missing"], 0)
        self.assertEqual(got["not_due"], 2)
        self.assertEqual(client.calls, [])
        got = self.run_country(FakeClient(self.files()), "us", today="2026-11-30")   # 30-day recheck
        self.assertEqual(got["missing"], 1)
        got = self.run_country(FakeClient(self.files()), "us", today="2027-05-01")   # 180-day refresh
        self.assertEqual(got["fetched"], 1)

    def test_a_lost_thumbnail_is_fetched_again(self):
        self.run_country(FakeClient(self.files()), "us")
        shutil.rmtree(os.path.join(self.photos, "us"))
        got = self.run_country(FakeClient(self.files()), "us", today="2026-10-23")
        self.assertEqual(got["fetched"], 1)

    def test_member_who_left_is_kept_but_not_sitting(self):
        self.run_country(FakeClient(self.files()), "us")
        self.conn.execute("UPDATE us_members SET last_seen = '2026-10-01' WHERE bioguide = 'A000001'")
        self.conn.execute("UPDATE us_members SET last_seen = '2026-11-01' WHERE bioguide = 'B000002'")
        self.run_country(FakeClient(self.files()), "us", today="2026-11-02")
        m = mph.load_manifest("us", self.manifests)
        self.assertFalse(m["members"]["A000001"]["sitting"])
        mph.clear_cache()
        self.assertIsNone(mph.photo_url("us", "A000001", self.manifests, self.photos))

    SENATE = {"https://sencanada.ca/en/in-the-chamber/votes/senator/2753/":
              '<img src="/media/ab/sen_pho_ringuette_official.jpg?quality=95&amp;width=155">',
              "https://sencanada.ca/media/ab/sen_pho_ringuette_official.jpg?"
              "quality=95&width=155": JPEG + b"pr"}
    HOUSE_PAGE = "https://www.ourcommons.ca/Members/en/123"
    HOUSE_IMG = ("https://www.ourcommons.ca/Content/Parliamentarians/Images/OfficialMPPhotos/"
                 "45/CommonsPat_Lib.jpg")

    def test_canadian_house_official_portrait_first(self):
        # 8 November 2026: the MP's own page on www.ourcommons.ca (/Members/,
        # capital M) names the official portrait; Commons is not asked.
        client = FakeClient(dict(self.SENATE, **{
            self.HOUSE_PAGE: '<img class="ce-mip-mp-picture visible-lg" '
                             'src="/Content/Parliamentarians/Images/OfficialMPPhotos/45/'
                             'CommonsPat_Lib.jpg" alt="Photo">',
            self.HOUSE_IMG: JPEG + b"pat"}))
        got = self.run_country(client, "ca")
        self.assertEqual((got["sitting"], got["fetched"]), (2, 2))
        row = mph.load_manifest("ca", self.manifests)["members"]["123"]
        self.assertEqual((row["route"], row["image_url"], row["page_url"]),
                         ("house-of-commons", self.HOUSE_IMG, self.HOUSE_PAGE))
        self.assertFalse(any("wikidata" in u or "openparliament" in u for u in client.calls))

    def test_a_portrait_named_with_an_accent_is_percent_encoded(self):
        img = ("https://www.ourcommons.ca/Content/Parliamentarians/Images/OfficialMPPhotos/45/"
               "BlanchetYves-Fran%C3%A7ois_BQ.jpg")
        client = FakeClient(dict(self.SENATE, **{
            self.HOUSE_PAGE: '<img src="/Content/Parliamentarians/Images/OfficialMPPhotos/45/'
                             'BlanchetYves-Fran\u00e7ois_BQ.jpg">', img: JPEG + b"yf"}))
        got = self.run_country(client, "ca")
        self.assertEqual(got["fetched"], 2)
        self.assertIn(img, client.calls)
        self.assertEqual(mph._ascii_url(img), img)            # already encoded: kept

    def test_canadian_house_page_without_portrait_takes_commons_and_a_gap(self):
        # No portrait on the page: the Commons fallback is asked; Wikidata
        # unreadable is a gap for the House and never costs the Senate's photos.
        client = FakeClient(dict(self.SENATE, **{self.HOUSE_PAGE: "<p>no picture</p>"}))
        got = self.run_country(client, "ca")
        self.assertEqual((got["sitting"], got["held"], got["fetched"]), (2, 0, 1))
        self.assertIn(self.HOUSE_PAGE, client.calls)
        self.assertTrue(any(g.startswith("House of Commons (Wikimedia Commons): index failed")
                            for g in got["gaps"]), got["gaps"])
        self.assertFalse(any("openparliament" in u for u in client.calls))

    def test_the_commons_photos_of_the_only_route_are_moved_and_asked_now(self):
        # The manifest as 22 October 2026 left it: Commons under 'house-of-commons'.
        os.makedirs(self.manifests, exist_ok=True)
        with open(mph.manifest_path("ca", self.manifests), "w", encoding="utf-8") as fh:
            json.dump({"members": {"123": {
                "name": "Pat Commons", "route": "house-of-commons", "file": "x.jpg",
                "image_url": "https://upload.wikimedia.org/x.jpg", "fetched": "2026-10-22",
                "sitting": True, "source_file": "Pat.jpg", "credit": "A, CC0"}},
                "missing": {"999": {"checked": "2026-10-22", "why": "no photo for this member"}}},
                fh)
        m = mph.load_manifest("ca", self.manifests)
        self.assertEqual(m["members"]["123"]["route"], "house-of-commons-wikimedia-commons")
        self.assertTrue(m["members"]["123"]["official_due"])
        self.assertEqual(m["missing"]["999"], {"checked_by": {
            "house-of-commons-wikimedia-commons": "2026-10-22"}, "why": "no photo for this member"})
        client = FakeClient(dict(self.SENATE, **{
            self.HOUSE_PAGE: '<img src="/Content/Parliamentarians/Images/OfficialMPPhotos/45/'
                             'CommonsPat_Lib.jpg">', self.HOUSE_IMG: JPEG + b"pat"}))
        self.run_country(client, "ca", today="2026-11-08")         # 17 days on: asked anyway
        m = mph.load_manifest("ca", self.manifests)
        self.assertEqual(m["members"]["123"]["route"], "house-of-commons")
        self.assertNotIn("official_due", m["members"]["123"])
        self.assertEqual(m["migrated"], ["house-of-commons-wikimedia-commons",
                                         "house-of-commons-wikimedia-commons/2"])

    def test_the_first_runs_dropped_flags_are_set_again(self):
        # The manifest the first run of 8 November 2026 left: flags dropped.
        os.makedirs(self.manifests, exist_ok=True)
        with open(mph.manifest_path("ca", self.manifests), "w", encoding="utf-8") as fh:
            json.dump({"migrated": ["house-of-commons-wikimedia-commons"], "members": {"123": {
                "name": "Pat Commons", "route": "house-of-commons-wikimedia-commons",
                "file": "x.jpg", "image_url": "https://upload.wikimedia.org/x.jpg",
                "fetched": "2026-10-22", "sitting": True, "source_file": "Pat.jpg"}},
                "missing": {}}, fh)
        self.assertTrue(mph.load_manifest("ca", self.manifests)["members"]["123"]["official_due"])
        # The House refuses: the Commons photo stays.
        client = FakeClient(dict(self.SENATE, **{self.HOUSE_PAGE: 403}))
        self.run_country(client, "ca", today="2026-11-08")
        row = mph.load_manifest("ca", self.manifests)["members"]["123"]
        self.assertEqual(row["route"], "house-of-commons-wikimedia-commons")

    def test_robots_refusal(self):
        got = self.run_country(FakeClient(self.files()), "us",
                               robots=YesRobots(refuse=("https://unitedstates.github.io/",)))
        self.assertEqual(got["refused"], 2)
        self.assertEqual(got["fetched"], 0)

    def test_a_host_answering_with_challenges_is_left_for_the_run(self):
        rows = [("A{0:06d}".format(i), "M {0}".format(i), "house") for i in range(10)]
        self.conn.execute("DELETE FROM us_members")
        for k, n, ch in rows:
            self.conn.execute("INSERT INTO us_members (bioguide, name, chamber, last_seen) VALUES "
                              "(?,?,?,'2026-10-21')", (k, n, ch))
        client = FakeClient({US.format(k): b"" for k, _n, _c in rows})   # a WAF's empty 202
        got = self.run_country(client, "us")
        images = [u for u in client.calls if "unitedstates.github.io" in u]
        self.assertEqual(len(images), mph.HOST_STRIKES)
        self.assertEqual(got["left"], 10 - mph.HOST_STRIKES)
        self.assertTrue(any("not images" in g for g in got["gaps"]))

    def test_deadline_and_cap_leave_members_for_next_week(self):
        got = self.run_country(FakeClient(self.files()), "us", max_per_country=1)
        self.assertEqual((got["fetched"] + got["missing"], got["left"]), (1, 1))


class PageAndIndexRouteTests(unittest.TestCase):
    def guarded(self, files):
        return mph._Guarded(FakeClient(files), YesRobots(), __import__("threading").Lock())

    def test_de_sitemap_index_and_bio_page(self):
        sm = ("<sitemapindex><sitemap><loc>https://www.bundestag.de/s1.xml.gz</loc></sitemap>"
              "</sitemapindex>")
        import gzip
        part = gzip.compress(
            b"<urlset><url><loc>https://www.bundestag.de/abgeordnete/biografien/A/abraham_knut-1043342"
            b"</loc></url><url><loc>https://www.bundestag.de/abgeordnete/biografien/B/baer_dorothee-"
            b"1043000</loc></url><url><loc>https://www.bundestag.de/abgeordnete/biografien/ausgeschiedene"
            b"</loc></url></urlset>")
        g = self.guarded({mph.DE_SITEMAP: sm, "https://www.bundestag.de/s1.xml.gz": part})
        ix = mph._de_index(g, {"1": ("Knut Abraham", None), "2": ("Dorothee Bär", None),
                               "3": ("Nobody Here", None)}, lambda *a: None)
        self.assertEqual(ix, {
            "1": "https://www.bundestag.de/abgeordnete/biografien/A/abraham_knut-1043342",
            "2": "https://www.bundestag.de/abgeordnete/biografien/B/baer_dorothee-1043000"})
        base = "https://www.bundestag.de/resource/image/1052356/3x4/{0}/{1}/aa/BB/abraham_knut.jpg"
        page = '"image": ["{0}", "{1}", "{2}"]'.format(base.format(282, 376), base.format(564, 752),
                                                       base.format(100, 133))
        g = self.guarded({ix["1"]: page})
        img, pg = mph._de_photo(g, "1", "Knut Abraham", None, ix["1"])
        self.assertEqual(img, base.format(282, 376))              # smallest at least 120 px wide
        self.assertEqual(pg, ix["1"])

    def test_a_glued_double_url_is_read_as_the_last_one(self):
        page = "https://www.bundestag.de/abgeordnete/biografien/H/heil_hubertus-1"
        g = self.guarded({page: '<meta property="og:image" content="https://www.bundestag.de'
                                'https://www.bundestag.de/resource/image/1/2x3/316/475/a/B/heil.jpg"/>'})
        img, _ = mph._de_photo(g, "1", "Hubertus Heil", None, page)
        self.assertEqual(img, "https://www.bundestag.de/resource/image/1/2x3/316/475/a/B/heil.jpg")

    def test_ch_index_gives_the_person_id_code(self):
        g = self.guarded({mph.CH_ODATA: json.dumps({"d": {"results": [
            {"PersonNumber": 491, "PersonIdCode": 2513}, {"PersonNumber": 10801,
                                                          "PersonIdCode": 10801}]}})})
        ix = mph._ch_index(g, {"491": ("x", None), "10801": ("y", None)}, None)
        self.assertEqual(ix, {"491": "2513", "10801": "10801"})
        self.assertTrue(mph._ch_photo("491", "x", None, "2513")[0].endswith("/portrait-260/2513.jpg"))

    def test_bo_index_by_the_apis_own_id(self):
        g = self.guarded({mph.BO_API: json.dumps({"data": [
            {"id": 1, "foto_perfil": "images/old.jpeg"}, {"id": 78, "foto_perfil": "images/new.jpeg"}]})})
        ix = mph._bo_index(g, {"senado/78": ("Diego", None)}, None)
        self.assertEqual(ix, {"senado/78": "images/new.jpeg"})
        self.assertEqual(mph._bo_photo("senado/78", "", None, ix["senado/78"])[0],
                         "https://apisi.senado.gob.bo/images/new.jpeg")

    def test_es_by_cod_parlamentario(self):
        mph._es_cache.clear()
        g = self.guarded({mph.ES_SEARCH.format(leg=mph.ES_LEG): json.dumps({"data": [
            {"apellidosNombre": "Abascal Conde, Santiago", "codParlamentario": 317, "fchBaja": ""},
            {"apellidosNombre": "Gone, Ana", "codParlamentario": 9, "fchBaja": "01/01/2025"}]})})
        self.assertEqual(mph._es_members(g, None, None),
                         [("Abascal Conde, Santiago", "Abascal Conde, Santiago", "317")])
        ix = mph._es_index(g, {"Abascal Conde, Santiago": ("", None)}, None)
        self.assertEqual(mph._es_photo("Abascal Conde, Santiago", "", None, ix["Abascal Conde, Santiago"])[0],
                         "https://www.congreso.es/docu/imgweb/diputados/317_15.jpg")
        mph._es_cache.clear()

    def test_mx_sitl_curricula_photo_through_the_route(self):
        # 10 December 2026: SITL read through the Mexican in-country route;
        # the curricula page names the photo by its own number, relative to
        # the page (trimmed from dipt 102's page, read through the route).
        page = "https://sitl.diputados.gob.mx/LXVI_leg/curricula.php?dipt=102"
        g = self.guarded({page: '<img src="images/logo_lxvi.webp" width="260" alt="Logo">'
                                '<img alt="" src= ./fotos_lxviconfondo/194_foto_chica.jpg '
                                'class="header-image" data-aos="zoom-in">'
                                '<img src="images/morena.webp" class="header-gp" alt="">'})
        route = mph.ROUTES["mx"][0]
        self.assertTrue(route.usable)
        self.assertFalse(route.hold)
        self.assertIn("dipt > 0", route.members)
        self.assertEqual(route.photo_from_page(g, "66/102", "", None, None),
                         ("https://sitl.diputados.gob.mx/LXVI_leg/fotos_lxviconfondo/194_foto_chica.jpg",
                          page))

    def test_pe_og_image_and_pa_upload(self):
        pe = "https://diputados.congreso.gob.pe/diputado/x/"
        g = self.guarded({pe: '<meta property="og:image" content="https://diputados.congreso.gob.pe/'
                              'wp-content/uploads/2026/07/X.png"/>'})
        route = mph.ROUTES["pe"][0]
        self.assertEqual(route.photo_from_page(g, "diputados/x", "", pe, None)[0],
                         "https://diputados.congreso.gob.pe/wp-content/uploads/2026/07/X.png")
        pa = "https://www.asamblea.gob.pa/diputados/Marco_Castillero"
        g = self.guarded({pa: '<img src="/Uploads/ConfigFiles/Logo.png"><img src="/Uploads/diputado/'
                              'imagenes/1/publicacion_1_0.jpg">'})
        self.assertEqual(mph._pa_page(g, "1", "", "Marco_Castillero", None)[0],
                         "https://www.asamblea.gob.pa/Uploads/diputado/imagenes/1/publicacion_1_0.jpg")
        self.assertEqual(mph._pa_page(g, "1", "", "../etc", None), (None, None))


class PackTests(Base):
    def test_pack_one_file_per_country_and_the_credits_page(self):
        client = FakeClient({US.format("A000001"): JPEG + b"ann", US.format("B000002"): 404})
        self.run_country(client, "us")
        site = os.path.join(self.tmp, "site")
        os.makedirs(os.path.join(site, mph.PACK_SUBDIR))
        stale = os.path.join(site, mph.PACK_SUBDIR, "fr.json")
        open(stale, "w").write("{}")
        got = mph.pack(site, self.manifests, self.photos, log=lambda *a: None)
        self.assertEqual(got, {"us": 1})
        self.assertFalse(os.path.exists(stale))
        self.assertEqual(sorted(os.listdir(os.path.join(site, mph.PACK_SUBDIR))), ["us", "us.json"])
        data = json.load(open(os.path.join(site, mph.PACK_SUBDIR, "us.json")))
        self.assertEqual(list(data["photos"]), ["A000001"])
        self.assertNotIn("files", data)
        path = data["photos"]["A000001"]
        self.assertRegex(path, r"^/member-photos/us/[0-9a-f]{16}\.jpg$")
        with open(os.path.join(site, path.lstrip("/")), "rb") as fh:
            self.assertEqual(fh.read(), thumb(JPEG + b"ann"))       # one copy, on the site
        self.assertEqual(data["credits"][0]["credit"], mph.ROUTES["us"][0].credit)
        page = open(os.path.join(site, mph.CREDITS_PAGE), encoding="utf-8").read()
        self.assertIn("U.S. Government Publishing Office", page)
        self.assertIn("1 on the site", page)
        self.assertIn("UK Parliament (CC BY 3.0)", page)
        self.assertNotIn("—", page)
        for r in mph.ROUTES["fr"] + mph.ROUTES["sk"]:
            self.assertNotIn(r.chamber, page)                    # not allowed: not credited
        self.assertNotIn("Congress (Wikimedia Commons)", page)   # a fallback with no photo yet

    def test_photo_url_and_photo(self):
        self.run_country(FakeClient({US.format("A000001"): JPEG + b"ann"}), "us")
        mph.clear_cache()
        path = mph.photo_url("us", "A000001", self.manifests, self.photos)
        self.assertRegex(path, r"^/member-photos/us/[0-9a-f]{16}\.jpg$")   # never a data URI
        got = mph.photo("us", "A000001", self.manifests, self.photos)
        self.assertEqual(got["credit"], mph.ROUTES["us"][0].credit)
        self.assertEqual(got["page_url"], "https://bioguide.congress.gov/search/bio/A000001")
        self.assertIsNone(mph.photo_url("us", "B000002", self.manifests, self.photos))
        self.assertIsNone(mph.photo_url("us", None, self.manifests, self.photos))
        self.assertIsNone(mph.photo_url("zz", "1", self.manifests, self.photos))
        self.assertEqual(mph.pack_path("us"), "member-photos/us.json")
        os.remove(os.path.join(self.photos, "us", path.rsplit("/", 1)[1]))
        mph.clear_cache()
        self.assertIsNone(mph.photo_url("us", "A000001", self.manifests, self.photos))   # nothing to copy

    def test_pack_keeps_one_copy_and_sweeps_the_rest(self):
        self.run_country(FakeClient({US.format("A000001"): JPEG + b"ann"}), "us")
        site = os.path.join(self.tmp, "site")
        folder = os.path.join(site, mph.PACK_SUBDIR, "us")
        os.makedirs(folder)
        open(os.path.join(folder, "0000000000000000.jpg"), "wb").write(b"old")
        mph.pack(site, self.manifests, self.photos, log=lambda *a: None)
        names = os.listdir(folder)
        self.assertEqual(len(names), 1)                          # the stale one is gone
        mph.pack(site, self.manifests, self.photos, log=lambda *a: None)
        self.assertEqual(os.listdir(folder), names)              # a second pack changes nothing
        m = mph.load_manifest("us", self.manifests)
        for row in m["members"].values():
            row["sitting"] = False
        mph.save_manifest("us", m, self.manifests)
        mph.clear_cache()
        self.assertEqual(mph.pack(site, self.manifests, self.photos, log=lambda *a: None), {})
        self.assertFalse(os.path.exists(folder))                 # nobody sitting: no folder


class ToolTests(Base):
    def test_pack_reports_no_deploy_size(self):
        """The pack runs before the wrap slims the site, so a size from it is
        the unslimmed one (a false 2 GB [gap] on 23 November 2026)."""
        import importlib.util
        spec = importlib.util.spec_from_file_location("mp_tool", os.path.join(ROOT, "tools", "member_photos.py"))
        tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tool)
        lines = []
        site = os.path.join(self.tmp, "site")
        os.makedirs(site)
        args = types.SimpleNamespace(site=site, manifests=self.manifests, photos=self.photos)
        self.assertEqual(tool.cmd_pack(args, log=lines.append), 0)
        self.assertFalse([l for l in lines if "deploy size" in str(l)])

    def test_fetch_exit_codes(self):
        import tools.member_photos as tool
        lines = []
        db = os.path.join(self.tmp, "store.db")
        client = FakeClient({US.format("A000001"): JPEG + b"ann", US.format("B000002"): 404})
        old = pt.Robots
        pt.Robots = lambda client, log=None: YesRobots()
        old_shrink = pt.shrink
        pt.shrink = lambda raw, size=None: thumb(raw)
        try:
            rc = tool.main(["fetch", "--country", "us", "--db", db, "--photos", self.photos,
                            "--manifests", self.manifests, "--date", "2026-10-22"],
                           client=client, log=lines.append)
            self.assertEqual(rc, 0)
            rc = tool.main(["fetch", "--country", "us", "--db", db, "--photos", self.photos,
                            "--manifests", self.manifests, "--date", "2027-06-01", "--max", "1"],
                           client=FakeClient({}), log=lines.append)
            self.assertEqual(rc, 3)                                   # one left for next week
            self.assertTrue(any(ln.startswith("member-photos us: 2 sitting") for ln in lines))
            self.assertEqual(tool.main(["fetch", "--db", "/nonexistent.db"], client=client,
                                       log=lines.append), 1)
        finally:
            pt.Robots, pt.shrink = old, old_shrink


def _read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


class JobAndDeployTests(unittest.TestCase):
    def test_one_script_two_callers_and_no_store_publish(self):
        job = _read("jobs", "member-photos.sh")
        flow = _read(".github", "workflows", "member-photos.yml")
        self.assertIn("run: bash jobs/member-photos.sh", flow)
        self.assertIn("uses: ./.github/workflows/mini-check.yml", flow)
        self.assertIn("job: MEMBER_PHOTOS", flow)
        self.assertNotRegex(job + flow, re.compile(r"^[^#\n]*db_state\.py --push", re.M))
        self.assertIn("tools/collector_budget.sh", job)
        self.assertLess(job.index("tools/member_photos.py fetch"), job.index("raw_state.py --push"))
        self.assertIn("git add data/member-photos data/raw.json", flow)

    def test_the_slot_is_free(self):
        mine_path = os.path.join(ROOT, "ops", "launchd", "net.citizengo.parlmonitor.member-photos.plist")
        with open(mine_path, "rb") as fh:
            doc = plistlib.load(fh)
        self.assertEqual(doc["ProgramArguments"][-1], "member-photos")
        mine = doc["StartCalendarInterval"]
        self.assertEqual((mine["Weekday"], mine["Hour"], mine["Minute"]), (2, 14, 10))
        import glob
        for path in glob.glob(os.path.join(ROOT, "ops", "launchd", "*.plist")):
            if path == mine_path:
                continue
            with open(path, "rb") as fh:
                theirs = plistlib.load(fh).get("StartCalendarInterval") or []
            for t in theirs if isinstance(theirs, list) else [theirs]:
                if t.get("Weekday") in (None, 2) and "Day" not in t:
                    self.assertNotEqual((t.get("Hour"), t.get("Minute", 0)), (14, 10), path)

    def test_deploy_packs_after_the_raw_pull_and_before_the_wrap(self):
        flow = _read("jobs", "deploy-tracker.sh")
        pull = flow.index("tools/raw_state.py --pull")
        pack = flow.index("tools/member_photos.py pack partner_site")
        wrap = flow.index("tools/wrap_site.py partner_site")
        self.assertLess(pull, pack)
        self.assertLess(pack, wrap)

    def test_packs_and_credits_page_are_not_committed(self):
        ignore = _read(".gitignore")
        self.assertIn("partner_site/member-photos/", ignore)
        self.assertIn("partner_site/photo-credits.html", ignore)

    def test_sidebar_foot_links_the_credits(self):
        from src import home_page
        side = home_page.sidebar("home")
        self.assertIn('<div class="foot"><a href="/site-index.html">Index</a> · <a href="/coverage.html">Data health</a> · <a href="/jobs.html">Jobs</a> · <a href="/photo-credits.html">Photo credits</a> · Staff only</div>', side)
        # F5 with F7 (25 Oct 2026): no "Built" date, even when a page passes one
        page = "<html><body>" + home_page.sidebar("home", built="1 Jan") + "</body></html>"
        self.assertNotIn("Built 1 Jan", home_page._refresh(page, "issues.html"))


if __name__ == "__main__":
    unittest.main()
