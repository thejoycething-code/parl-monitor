"""Belgium's Senate (28 October 2026: Chris, "Store senators, cards and
portraits"): tools/be_senators.py's roster from the Dutch Wikipedia keyed by
Wikidata item, the senators on the Belgian member cards, and their Commons
portraits (src/member_photos.py). Fixtures only (tests/fixtures/be_senate/,
read 28 October 2026), no network."""
import gzip
import json
import os
import sqlite3
import sys
import unittest
from urllib.parse import parse_qsl, unquote, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from src import be_store, member_photos as mph, member_profiles as mp  # noqa: E402
from src import robots_guard  # noqa: E402
from tools import be_senators as bs  # noqa: E402
from test_member_photos import Base, FakeClient, JPEG  # noqa: E402
from test_member_photos_commons import commons_reply  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "be_senate")
TODAY = "2026-10-28"


def fixture(name):
    with gzip.open(os.path.join(FIX, name), "rt", encoding="utf-8") as f:
        return json.load(f)


PARSE = fixture("nl_parse.json.gz")
LINKS = fixture("nl_links.json.gz")


def roster():
    rows = bs.parse_roster(PARSE["parse"]["wikitext"])
    return bs.resolve(rows, bs.parse_items(LINKS))


class Web:
    """The two Wikipedia requests and the Wikidata one, from the fixtures."""

    def __init__(self, ids=None):
        self.calls, self.ids = [], ids or {}

    def get_json(self, url, feed, slug, archive=True, **kw):
        self.calls.append(url)
        q = dict(parse_qsl(urlsplit(url).query))
        if url.startswith(bs.API) and q.get("action") == "parse":
            return PARSE
        if url.startswith(bs.API) and q.get("generator") == "links":
            return LINKS
        if url.startswith(bs.SPARQL):
            return {"results": {"bindings": [
                {"item": {"value": "http://www.wikidata.org/entity/" + k}, "id": {"value": v}}
                for k, v in self.ids.items()]}}
        raise AssertionError(url)


class RosterTests(unittest.TestCase):
    def test_sixty_senators_every_one_on_its_wikidata_item(self):
        got, missing = roster()
        self.assertEqual((len(got), missing), (60, []))
        self.assertEqual(len({r["key"] for r in got}), 60)
        self.assertEqual(sum(r["coopted"] for r in got), 10)
        groups = {}
        for r in got:
            groups[r["language_group"]] = groups.get(r["language_group"], 0) + 1
        self.assertEqual(groups, {"Nederlands": 35, "Frans": 24, "Duits": 1})

    def test_the_article_title_decides_not_the_printed_name(self):
        got, _ = roster()
        marc = next(r for r in got if r["name"] == "Marc Hendrickx")
        self.assertEqual((marc["title"], marc["key"]), ("Marc Hendrickx (advocaat)", "Q2692897"))
        self.assertEqual(marc["notes"], "Vervangt vanaf 25 april 2025 de ontslagnemende "
                                        "Koen Dillen.")

    def test_cells_are_plain_text(self):
        got, _ = roster()
        by = {r["name"]: r for r in got}
        self.assertEqual(by["Katrien Partyka"]["party"], "CD&V")
        self.assertEqual(by["Katrien Partyka"]["key"], "Q2709142")
        self.assertEqual(by["Liesa Scholzen"]["designation"],
                         "Door en uit het Parlement van de Duitstalige Gemeenschap")
        self.assertEqual(by["Bob De Brabandere"]["designation"],
                         "Door het Vlaams Parlement uit de Nederlandse taalgroep van het "
                         "Brussels Hoofdstedelijk Parlement")
        self.assertEqual(by["Arnout Coel"]["notes"], None)
        self.assertEqual((by["An Capoen"]["designation"], by["An Capoen"]["coopted"]),
                         ("Gecoöpteerd", 1))

    def test_departed_senators_have_no_row(self):
        got, _ = roster()
        names = {r["name"] for r in got}
        for gone in ("Koen Dillen", "Joke Schauvliege", "Sander Loones", "Gilles Verstraeten"):
            self.assertNotIn(gone, names)

    def test_a_row_without_an_item_is_not_stored(self):
        links = json.loads(json.dumps(LINKS))
        links["query"]["pages"] = [p for p in links["query"]["pages"]
                                   if p["title"] != "Mauro Michielsen"]
        got, missing = bs.resolve(bs.parse_roster(PARSE["parse"]["wikitext"]),
                                  bs.parse_items(links))
        self.assertEqual(len(got), 59)
        self.assertEqual([r["name"] for r in missing], ["Mauro Michielsen"])

    def test_redirects_and_first_letters_resolve(self):
        items = bs.parse_items({"query": {
            "redirects": [{"from": "Ann Old", "to": "Ann New"}],
            "pages": [{"title": "Ann New", "pageprops": {"wikibase_item": "Q7"}}]}})
        self.assertEqual(items[bs.title_key("ann Old")], "Q7")

    def test_two_rows_on_one_item_trust_neither(self):
        rows = [{"name": "A B", "title": "A B"}, {"name": "A  B", "title": "A B"}]
        got, missing = bs.resolve(rows, {"A B": "Q1"})
        self.assertEqual((got, len(missing)), ([], 2))

    def test_the_two_wikipedia_requests(self):
        q = dict(parse_qsl(urlsplit(bs.parse_url()).query))
        self.assertEqual((q["action"], q["page"]), ("parse", bs.PAGE))
        q = dict(parse_qsl(urlsplit(bs.links_url()).query))
        self.assertEqual((q["generator"], q["ppprop"], q["redirects"]),
                         ("links", "wikibase_item", "1"))

    def test_only_the_documented_api_path(self):
        self.assertIn(bs.API, robots_guard.DOCUMENTED_APIS)
        self.assertFalse(any("senate.be" in a for a in robots_guard.DOCUMENTED_APIS))


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute("CREATE TABLE gaps (edition TEXT, feed TEXT, detail TEXT)")
        be_store.ensure_schema(self.conn)

    def tearDown(self):
        self.conn.close()

    def test_stored_with_the_senates_own_id(self):
        web = Web(ids={"Q2709142": "4321"})
        rows, missing, revid = bs.read_roster(web)
        ids = bs.senate_ids(web, [r["key"] for r in rows])
        self.assertEqual(revid, 71643795)
        self.assertEqual(bs.store(self.conn, rows, ids, TODAY), 60)
        row = self.conn.execute("SELECT name, party, senate_id, legislature, current FROM "
                                "be_senators WHERE senator_key = 'Q2709142'").fetchone()
        self.assertEqual(row, ("Katrien Partyka", "CD&V", "4321", 8, 1))
        self.assertEqual(len(web.calls), 3)
        self.assertIn("wdt%3AP3298", web.calls[-1])

    def test_a_senator_who_leaves_is_no_longer_current(self):
        rows, _m, _r = bs.read_roster(Web())
        bs.store(self.conn, rows, {}, TODAY)
        self.conn.execute("INSERT INTO be_senators (senator_key, name, current) "
                          "VALUES ('Q1', 'Gone Senator', 1)")
        bs.store(self.conn, rows, {}, "2026-11-04")
        self.assertEqual(self.conn.execute("SELECT current FROM be_senators WHERE "
                                           "senator_key = 'Q1'").fetchone(), (0,))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM be_senators WHERE "
                                           "current = 1").fetchone(), (60,))

    def test_a_short_roster_stores_nothing(self):
        rows, _m, _r = bs.read_roster(Web())
        bs.store(self.conn, rows, {}, TODAY)
        with self.assertRaises(ValueError):
            bs.store(self.conn, rows[:20], {}, "2026-11-04")
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM be_senators WHERE "
                                           "current = 1").fetchone(), (60,))

    def test_a_senate_id_once_known_is_kept(self):
        rows, _m, _r = bs.read_roster(Web())
        bs.store(self.conn, rows, {"Q2709142": "4321"}, TODAY)
        bs.store(self.conn, rows, {}, "2026-11-04")
        self.assertEqual(self.conn.execute("SELECT senate_id FROM be_senators WHERE "
                                           "senator_key = 'Q2709142'").fetchone(), ("4321",))

    def test_senate_ids_must_be_numbers(self):
        got = bs.parse_senate_ids({"results": {"bindings": [
            {"item": {"value": "http://www.wikidata.org/entity/Q1"}, "id": {"value": "77"}},
            {"item": {"value": "http://www.wikidata.org/entity/Q2"}, "id": {"value": "x"}}]}})
        self.assertEqual(got, {"Q1": "77"})


class CardTests(unittest.TestCase):
    def test_senators_join_the_belgian_members(self):
        conn = sqlite3.connect(":memory:")
        be_store.ensure_schema(conn)
        conn.execute("INSERT INTO be_members (member_key, name, party_group, current) "
                     "VALUES ('07757', 'Aerts Staf', 'Groen', 1)")
        conn.execute("INSERT INTO be_senators (senator_key, name, party, designation, current) "
                     "VALUES ('Q2709142', 'Katrien Partyka', 'CD&V', "
                     "'Door en uit het Vlaams Parlement', 1)")
        rows = conn.execute(mp.SPECS["be"].members).fetchall()
        self.assertIn(("07757", "Aerts Staf", "Groen", "Chambre / Kamer", None, 1), rows)
        self.assertIn(("Q2709142", "Katrien Partyka", "CD&V", "Sénat / Senaat",
                       "Door en uit het Vlaams Parlement", 1), rows)
        conn.close()


class PhotoWeb(FakeClient):
    def __init__(self, images, free=True):
        super().__init__({})
        self.images, self.free, self.throttles = images, free, {}

    def set_host_throttle(self, host, s):
        self.throttles[host] = s

    def get_json(self, url, feed, slug, archive=True, **kw):
        self.calls.append(url)
        if url.startswith("https://query.wikidata.org/sparql"):
            asked = unquote(url)
            return {"results": {"bindings": [
                {"item": {"value": "http://www.wikidata.org/entity/" + k},
                 "image": {"value": "http://commons.wikimedia.org/wiki/Special:FilePath/"
                                    + f.replace(" ", "%20")}}
                for k, f in self.images.items() if "wd:" + k + " " in asked]}}
        if url.startswith(mph.COMMONS_API):
            q = dict(parse_qsl(urlsplit(url).query))
            return commons_reply([t[5:] for t in q["titles"].split("|")],
                                 licence="cc-by-sa-4.0" if self.free else "")
        raise AssertionError(url)

    def get_bytes(self, url, feed, slug, archive=True, **kw):
        self.calls.append(url)
        if url.startswith("https://upload.wikimedia.org/"):
            return JPEG + b"senator"
        raise AssertionError(url)


class PortraitTests(Base):
    def setUp(self):
        super().setUp()
        be_store.ensure_schema(self.conn)
        self.conn.executescript("""
            INSERT INTO be_senators (senator_key, name, current) VALUES ('Q2709142', 'Katrien Partyka', 1);
            INSERT INTO be_senators (senator_key, name, current) VALUES ('Q2692897', 'Marc Hendrickx', 1);
            INSERT INTO be_senators (senator_key, name, current) VALUES ('Q2247771', 'Joke Schauvliege', 0);
        """)
        self.conn.commit()

    def route(self):
        return next(r for r in mph.ROUTES["be"] if r.chamber == "Sénat / Senaat")

    def test_the_route_reads_commons_never_senate_be(self):
        r = self.route()
        self.assertTrue(r.usable and r.per_photo and r.index and not r.fallback)
        self.assertEqual((r.licence_class, r.terms_url), ("attribution", mph.COMMONS_TERMS))
        self.assertNotIn("senate.be", str(r.members) + r.terms_url)

    def test_sitting_senators_get_their_commons_portrait(self):
        web = PhotoWeb({"Q2709142": "Katrien Partyka.jpg", "Q2247771": "Joke.jpg"})
        got = self.run_country(web, "be", today=TODAY)
        m = mph.load_manifest("be", self.manifests)
        row = m["members"]["Q2709142"]
        self.assertEqual(row["route"], "senat-senaat")
        self.assertEqual(row["credit"], "Lens Person, CC BY-SA 4.0, via Wikimedia Commons")
        self.assertNotIn("Q2247771", m["members"])               # not sitting: not asked
        self.assertNotIn("Q2692897", m["members"])               # no image on Wikidata
        self.assertFalse(any("senate.be" in u for u in web.calls))
        self.assertFalse(any("Q2247771" in unquote(u) for u in web.calls))
        self.assertEqual(web.throttles.get("query.wikidata.org"), 1.0)
        self.assertGreaterEqual(got["fetched"], 1)

    def test_a_file_that_loses_its_licence_loses_the_photo(self):
        self.run_country(PhotoWeb({"Q2709142": "Katrien Partyka.jpg"}), "be", today=TODAY)
        self.run_country(PhotoWeb({"Q2709142": "Katrien Partyka.jpg"}, free=False), "be",
                         today="2026-11-04")
        m = mph.load_manifest("be", self.manifests)
        self.assertNotIn("Q2709142", m["members"])


if __name__ == "__main__":
    unittest.main()
