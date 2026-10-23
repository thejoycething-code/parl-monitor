"""Wikimedia Commons for every chamber (22 October 2026: Chris, Commons for
every chamber): src/wikidata_members.py, the COMMONS_CHAMBERS table and the
fallback routes of src/member_photos.py, the Italian Senate asked again, and
tools/member_photos.py commons-dry-run. Fixtures only, no network."""
import json
import os
import sys
import unittest
from urllib.parse import parse_qsl, urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from src import member_photos as mph  # noqa: E402
from src import wikidata_members as wm  # noqa: E402
from test_member_photos import Base, FakeClient, JPEG, US, YesRobots  # noqa: E402


def binding(qid, name, term=None, start=None, end=None, district=None, image=None, ext=None):
    b = {"item": {"value": "http://www.wikidata.org/entity/" + qid},
         "itemLabel": {"value": name}}
    if term:
        b["term"] = {"value": "http://www.wikidata.org/entity/" + term}
    if start:
        b["start"] = {"value": start + "T00:00:00Z"}
    if end:
        b["end"] = {"value": end + "T00:00:00Z"}
    if district:
        b["districtLabel"] = {"value": district}
    if image:
        b["image"] = {"value": "http://commons.wikimedia.org/wiki/Special:FilePath/"
                               + image.replace(" ", "%20")}
    if ext:
        b["ext"] = {"value": ext}
    return b


def reply(*bindings):
    return {"results": {"bindings": list(bindings)}}


def commons_reply(files, licence="cc-by-sa-4.0", artist="Lens Person"):
    pages = []
    for f in files:
        meta = {"License": {"value": licence}, "LicenseShortName": {"value": "CC BY-SA 4.0"},
                "LicenseUrl": {"value": "https://creativecommons.org/licenses/by-sa/4.0"},
                "Artist": {"value": artist}, "AttributionRequired": {"value": "true"}}
        pages.append({"title": "File:" + f, "imageinfo": [{
            "thumburl": "https://upload.wikimedia.org/thumb/" + f.replace(" ", "_"),
            "descriptionurl": "https://commons.wikimedia.org/wiki/File:" + f.replace(" ", "_"),
            "mime": "image/jpeg", "extmetadata": meta}]})
    return {"query": {"pages": pages}}


CFG = wm.Chamber(positions=("Q1",), terms=("Q9",), since="2024-01-01", recent="2020-01-01",
                 langs="es,en")


class QueryTests(unittest.TestCase):
    def test_query_asks_the_positions_the_term_and_the_dates(self):
        q = wm.query(wm.Chamber(("Q1", "Q2"), terms=("Q9",), since="2024-01-01",
                                recent="2020-01-01", id_prop="P4123", langs="fr,en"))
        self.assertIn("VALUES ?pos { wd:Q1 wd:Q2 }", q)
        self.assertIn("?term IN (wd:Q9)", q)
        self.assertIn('"2020-01-01T00:00:00Z"^^xsd:dateTime', q)
        self.assertIn("OPTIONAL { ?item wdt:P4123 ?ext }", q)
        self.assertIn("(BOUND(?ext) && !BOUND(?end))", q)
        self.assertIn('wikibase:language "fr,en"', q)
        self.assertNotIn("UNION", q)
        self.assertEqual(wm.query(CFG), wm.query(CFG))          # the same URL each run
        self.assertTrue(wm.query_url(CFG).startswith("https://query.wikidata.org/sparql?format=json"))

    def test_the_senat_reads_every_item_with_a_matricule(self):
        cfg = next(r[4] for r in mph.COMMONS_CHAMBERS if r[:2] == ("fr", "Sénat"))
        q = wm.query(cfg)
        self.assertIn("UNION", q)
        self.assertIn('FILTER(REGEX(?ext, "[0-9]{5}[a-z]$"))', q)
        rows = wm.parse(reply(binding("Q5", "Marie-Do Aeschlimann",
                                      ext="senateur/aeschlimann_marie_do21071f")), cfg)
        got = wm.match([("21071F", "Marie-Do Aeschlimann", "21071F", "Hauts-de-Seine")], rows, cfg)
        self.assertEqual({k: how for k, (_r, how) in got.items()}, {"21071F": "id"})

    def test_parse_marks_current_and_recent_statements(self):
        rows = {r["qid"]: r for r in wm.parse(reply(
            binding("Q10", "Ana Pérez", term="Q9", district="Departamento de Guatemala",
                    image="Ana Pérez.jpg"),
            binding("Q11", "Luis Gómez", start="2021-01-14", end="2024-01-14"),
            binding("Q12", "Old Member", start="2016-01-14", end="2019-12-31"),
            binding("Q13", "No Label", start="2024-01-14", district="Q999")), CFG)}
        self.assertTrue(rows["Q10"]["current"] and rows["Q10"]["recent"])
        self.assertEqual(rows["Q10"]["image"], "Ana Pérez.jpg")
        self.assertEqual(rows["Q10"]["districts"], ["Departamento de Guatemala"])
        self.assertFalse(rows["Q11"]["current"])
        self.assertTrue(rows["Q11"]["recent"])                  # the outgoing chamber
        self.assertFalse(rows["Q12"]["current"] or rows["Q12"]["recent"])
        self.assertEqual(rows["Q13"]["districts"], [])           # an unlabelled item id


class MatchTests(unittest.TestCase):
    def rows(self, *b, cfg=CFG):
        return wm.parse(reply(*b), cfg)

    def test_the_parliaments_own_id_first(self):
        cfg = wm.Chamber(("Q1",), id_prop="P4123", id_strip="PA")
        rows = self.rows(binding("Q1", "Antoine Golliot", ext="841605"),
                         binding("Q2", "Someone Else", ext="793872"), cfg=cfg)
        got = wm.match([("PA841605", "Antoine Golliot", "PA841605", None),
                        ("PA793872", "Nathalie Oziol", "PA793872", None)], rows, cfg)
        # Nathalie Oziol's ID sits on an item named otherwise: a wrong ID, no match.
        self.assertEqual({k: (r["qid"], how) for k, (r, how) in got.items()},
                         {"PA841605": ("Q1", "id")})

    def test_area_and_name_for_the_outgoing_chamber(self):
        rows = self.rows(binding("Q20", "Allan Rodríguez", start="2020-01-14",
                                 district="Departamento de Sololá"))
        got = wm.match([("1", "Allan Estuardo Rodríguez Reyes", None, "Sololá")], rows, CFG)
        self.assertEqual(got["1"][1], "area and name")
        # the outgoing chamber's item never matches by the name alone
        self.assertEqual(wm.match([("1", "Allan Estuardo Rodríguez Reyes", None, "Petén")],
                                  rows, CFG), {})

    def test_an_area_alone_never_matches(self):
        rows = self.rows(binding("Q21", "Pedro Ruiz", term="Q9", district="Departamento de Sololá"))
        self.assertEqual(wm.match([("1", "María López", None, "Sololá")], rows, CFG), {})

    def test_name_alone_only_when_one_fits_both_ways(self):
        rows = self.rows(binding("Q30", "Elena Motta", term="Q9"),
                         binding("Q31", "Juan Pérez", term="Q9"))
        members = [("1", "Elena Sofia Motta Kolleff", None, None),
                   ("2", "Juan Carlos Pérez Gómez", None, None),
                   ("3", "Juan Antonio Pérez Ruiz", None, None)]
        got = wm.match(members, rows, CFG)
        self.assertEqual({k: how for k, (_r, how) in got.items()}, {"1": "name"})

    def test_a_one_word_name_never_matches(self):
        rows = self.rows(binding("Q40", "Motta", term="Q9"))
        self.assertEqual(wm.match([("1", "Elena Motta", None, None)], rows, CFG), {})

    def test_surname_first_and_comma_names(self):
        self.assertTrue(wm.names_fit("ABDALA SCHWARZ, PABLO DANIEL", "Pablo Abdala"))
        self.assertTrue(wm.names_fit("Šimečka, Michal", "Michal Šimečka"))
        self.assertTrue(wm.names_fit("Dorothee Bär", "Dorothee Baer"))
        self.assertFalse(wm.names_fit("Juan Pérez", "Juan Gómez"))
        self.assertEqual(wm.norm_id("S:00032600", "S:"), "32600")


class TableTests(unittest.TestCase):
    # Chris's list (22 October 2026): every chamber with no photo route, and the
    # fallbacks behind the partial official routes.
    WANT = {("au", "House of Representatives and Senate"), ("bo", "Cámara de Diputados"),
            ("cl", "Cámara de Diputadas y Diputados"), ("cl", "Senado"),
            ("co", "Cámara de Representantes"), ("co", "Senado"),
            ("do", "Cámara de Diputados and Senado"), ("ec", "Asamblea Nacional"),
            ("fr", "Assemblée nationale"), ("fr", "Sénat"), ("gt", "Congreso de la República"),
            ("hn", "Congreso Nacional"), ("hu", "Országgyűlés"), ("mx", "Cámara de Diputados"),
            ("sk", "Národná rada SR"), ("sv", "Asamblea Legislativa"),
            ("uy", "Cámara de Representantes"), ("ar", "Cámara de Diputados"),
            ("eu", "European Parliament"), ("us", "Congress"), ("de", "Bundestag"),
            ("it", "Camera dei deputati"), ("it", "Senato della Repubblica"), ("pl", "Sejm"),
            # the UK's devolved chambers (23 October 2026)
            ("sd", "Senedd Cymru"), ("sp", "Scottish Parliament"),
            ("ni", "Northern Ireland Assembly")}

    def test_every_chamber_has_its_commons_route(self):
        have = {(r[0], r[1]) for r in mph.COMMONS_CHAMBERS}
        self.assertEqual(have, self.WANT)
        for cc, chamber in self.WANT:
            r = next(r for r in mph.ROUTES[cc] if r.chamber == chamber + " (Wikimedia Commons)")
            self.assertTrue(r.usable and r.fallback and r.per_photo and r.index)
            self.assertEqual((r.licence_class, r.terms_url), ("attribution", mph.COMMONS_TERMS))
            # a fallback comes after the country's official routes
            self.assertFalse(any(not x.fallback for x in
                                 mph.ROUTES[cc][mph.ROUTES[cc].index(r):]))

    def test_id_chambers_name_the_parliaments_own_property(self):
        ids = {(r[0], r[1]): r[4].id_prop for r in mph.COMMONS_CHAMBERS}
        self.assertEqual(ids[("fr", "Assemblée nationale")], "P4123")
        self.assertEqual(ids[("fr", "Sénat")], "P1808")
        self.assertEqual(ids[("au", "House of Representatives and Senate")], "P10020")
        self.assertEqual(ids[("hu", "Országgyűlés")], "P4966")
        self.assertEqual(ids[("eu", "European Parliament")], "P1186")
        self.assertEqual(ids[("us", "Congress")], "P1157")
        self.assertEqual(ids[("de", "Bundestag")], "P5355")
        self.assertEqual(ids[("it", "Senato della Repubblica")], "P2549")
        self.assertEqual(ids[("it", "Camera dei deputati")], "P1341")

    def test_the_italian_senate_is_official_again(self):
        sen = next(r for r in mph.ROUTES["it"] if r.rid == "senato-della-repubblica")
        self.assertTrue(sen.usable)
        self.assertEqual(sen.licence_class, "internal")
        self.assertEqual(sen.photo("S:28543", "Mario Monti", None, None),
                         ("https://www.senato.it/leg/19/Immagini/Senatori/00028543.jpg",
                          "https://dati.senato.it/senatore/28543"))
        self.assertEqual(sen.photo("C:207", "x", None, None), (None, None))


class FallbackWeb(FakeClient):
    """US images from `files`, Wikidata and Commons answered from fixtures."""

    def __init__(self, files, wikidata, free=True):
        super().__init__(files)
        self.wikidata, self.free, self.throttles = wikidata, free, {}

    def set_host_throttle(self, host, s):
        self.throttles[host] = s

    def get_json(self, url, feed, slug, archive=True, **kw):
        if url.startswith(wm.SPARQL):
            self.calls.append(url)
            return self.wikidata
        if url.startswith(mph.COMMONS_API):
            self.calls.append(url)
            q = dict(parse_qsl(urlsplit(url).query))
            assert q["maxlag"] == "5"
            files = [t[5:] for t in q["titles"].split("|")]
            return commons_reply(files, licence="cc-by-sa-4.0" if self.free else "")
        return super().get_json(url, feed, slug)

    def get_bytes(self, url, feed, slug, archive=True, **kw):
        if url.startswith("https://upload.wikimedia.org/"):
            self.calls.append(url)
            return JPEG + b"commons"
        return super().get_bytes(url, feed, slug)


BOB = reply(binding("Q2", "Bob Baker", term="Q113893555", image="Bob Baker.jpg", ext="B000002"))


class FallbackRunTests(Base):
    def files(self):
        return {US.format("A000001"): JPEG + b"ann", US.format("B000002"): 404}

    def test_commons_covers_what_the_official_route_left(self):
        web = FallbackWeb(self.files(), BOB)
        got = self.run_country(web, "us")
        self.assertEqual((got["sitting"], got["fetched"], got["left"]), (2, 2, 0))
        m = mph.load_manifest("us", self.manifests)
        self.assertEqual(m["members"]["A000001"]["route"], "congress")
        bob = m["members"]["B000002"]
        self.assertEqual(bob["route"], "congress-wikimedia-commons")
        self.assertEqual(bob["credit"], "Lens Person, CC BY-SA 4.0, via Wikimedia Commons")
        self.assertEqual(bob["wikidata"], "Q2")
        # the official route's 404 no longer stands as a missing photo
        self.assertEqual(m["missing"], {})
        self.assertEqual(web.throttles.get("query.wikidata.org"), 1.0)
        # only Bob's file was looked up: Ann has the official photo
        commons = [u for u in web.calls if u.startswith(mph.COMMONS_API)]
        self.assertEqual(len(commons), 1)
        self.assertIn("Bob", commons[0])
        mph.clear_cache()
        self.assertEqual(mph.own_credit("us", "B000002", self.manifests), bob["credit"])

    def test_the_official_photo_is_tried_again_and_replaces_commons(self):
        self.run_country(FallbackWeb(self.files(), BOB), "us")
        web = FallbackWeb(self.files(), BOB)
        self.run_country(web, "us", today="2026-10-29")
        self.assertNotIn(US.format("B000002"), web.calls)       # a week on: not yet
        files = dict(self.files(), **{US.format("B000002"): JPEG + b"bob"})
        web = FallbackWeb(files, BOB)
        got = self.run_country(web, "us", today="2026-11-22")   # a month on: asked again
        self.assertIn(US.format("B000002"), web.calls)
        self.assertEqual(got["fetched"], 1)
        m = mph.load_manifest("us", self.manifests)
        self.assertEqual(m["members"]["B000002"]["route"], "congress")
        self.assertNotIn("credit", m["members"]["B000002"])

    def test_nothing_asked_of_wikimedia_when_nothing_is_due(self):
        web = FallbackWeb(self.files(), reply())                # Wikidata knows nobody
        self.run_country(web, "us")
        m = mph.load_manifest("us", self.manifests)
        self.assertIn("congress-wikimedia-commons", m["missing"]["B000002"]["checked_by"])
        self.assertEqual(m["missing"]["B000002"]["checked"], "2026-10-22")   # the official try
        web = FallbackWeb(self.files(), reply())
        self.run_country(web, "us", today="2026-10-29")
        self.assertEqual(web.calls, [])

    def test_a_file_that_loses_its_licence_loses_the_photo(self):
        self.run_country(FallbackWeb(self.files(), BOB), "us")
        self.run_country(FallbackWeb(self.files(), BOB, free=False), "us", today="2026-10-29")
        m = mph.load_manifest("us", self.manifests)
        self.assertNotIn("B000002", m["members"])
        self.assertEqual(m["missing"]["B000002"]["why"], "no freely licensed photo listed now")


class SenateTests(Base):
    def setUp(self):
        super().setUp()
        self.conn.executescript("""
            CREATE TABLE it_members (member_key TEXT, chamber TEXT, name TEXT, grp TEXT,
                groups TEXT, first_seen TEXT, last_seen TEXT, camera_id TEXT);
            INSERT INTO it_members VALUES ('S:28543','senato','Mario Monti',NULL,NULL,'x','2026-10-21',NULL);
            INSERT INTO it_members VALUES ('S:32600','senato','Maria Domenica Castellone',NULL,NULL,'x','2026-10-21',NULL);
            INSERT INTO it_members VALUES ('S:1','senato','Ugo Uno',NULL,NULL,'x','2026-10-21',NULL);
        """)

    def test_the_first_refusal_stops_the_senate_and_commons_covers(self):
        sen = "https://www.senato.it/leg/19/Immagini/Senatori/{0:08d}.jpg"
        wikidata = reply(
            binding("Q1", "Mario Monti", term="Q114381503", image="Mario Monti.jpg", ext="28543"),
            binding("Q2", "Maria Domenica Castellone", term="Q114381503",
                    image="Castellone.jpg", ext="32600"),
            binding("Q3", "Ugo Uno", term="Q114381503", image="Uno.jpg", ext="1"))
        web = FallbackWeb({sen.format(28543): b"", sen.format(32600): b"", sen.format(1): b""},
                          wikidata)
        got = self.run_country(web, "it")
        senate = [u for u in web.calls if u.startswith("https://www.senato.it/")]
        self.assertEqual(len(senate), 1)                       # the first answer was empty
        self.assertEqual(web.throttles.get("www.senato.it"), 2.5)
        self.assertTrue(any("first refusal" in g for g in got["gaps"]))
        m = mph.load_manifest("it", self.manifests)
        self.assertEqual({k: r["route"] for k, r in m["members"].items()},
                         {k: "senato-della-repubblica-wikimedia-commons"
                          for k in ("S:1", "S:28543", "S:32600")})
        self.assertEqual(got["left"], 0)


class DryRunTests(Base):
    def test_counts_without_images_or_writes(self):
        import tools.member_photos as tool
        web = FallbackWeb({}, BOB)
        lines = []
        orig = mph.pt.Robots
        mph.pt.Robots = lambda client, log=None: YesRobots()
        try:
            rc = tool.main(["commons-dry-run", "--country", "us", "--db",
                            os.path.join(self.tmp, "store.db"), "--manifests", self.manifests],
                           client=web, log=lines.append)
        finally:
            mph.pt.Robots = orig
        self.assertEqual(rc, 0)
        self.assertFalse(os.path.exists(self.manifests))
        self.assertFalse(any(u.startswith("https://upload.wikimedia.org/") or "github.io" in u
                             for u in web.calls))
        row = next(x for x in lines if x.startswith("us  Congress"))
        self.assertEqual(row.split()[2:7], ["2", "2", "1", "1", "1"])
        self.assertTrue(any("query.wikidata.org 1" in x for x in lines))


if __name__ == "__main__":
    unittest.main()
