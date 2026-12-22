"""Spain's regional layer (tools/es_regions.py, src/es_regions_store.py, the
regional section of src/editions/es.py). No network: trimmed real replies
under tests/fixtures/es_regions/ (the BOE's open-data summary of 6 October
and 29 August 2026, and the five parliaments' lists as served on 12 October
2026), the repo's own Spanish taxonomy, an in-memory store."""
import json
import os
import sqlite3
import sys
import unittest
import urllib.error
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import es_regions as R  # noqa: E402
from src import country_edition as ce, db, drain, es_regions_store as esr  # noqa: E402
from src.editions import es  # noqa: E402
from src.http import FetchError  # noqa: E402
from tests.robots_fakes import guarded  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "es_regions")
TODAY = "2026-10-12"


def fixture(name, mode="r"):
    with open(os.path.join(FIX, name), mode) as fh:
        return fh.read()


class FakeClient:
    """get_text for the BOE (one issue served, the rest 404), get_bytes for
    the lists; records every URL asked for."""

    def __init__(self, days=None, lists=None):
        self.days = days or {}
        self.lists = lists or {}
        self.asked = []

    def get_text(self, url, feed, slug, headers=None, **kw):
        self.asked.append(url)
        assert headers == {"Accept": "application/json"}
        day = url.rsplit("/", 1)[1]
        if day in self.days:
            return self.days[day]
        raise FetchError(url, feed, slug, 1, urllib.error.HTTPError(url, 404, "Not Found", {}, None))

    def get_bytes(self, url, feed, slug, **kw):
        self.asked.append(url)
        for key, body in self.lists.items():
            if R.SOURCES[key] == url:
                if isinstance(body, Exception):
                    raise body
                return body
        raise AssertionError("unexpected URL " + url)


def store():
    conn = db.init_db(db.connect(":memory:"))
    return conn


class ParseBoe(unittest.TestCase):
    def test_section_one_communities_only(self):
        laws = R.parse_boe(json.loads(fixture("boe-sumario-20261006.json")), "2026-10-06")
        self.assertEqual([(x["boe_id"], x["region"], x["rank"]) for x in laws],
                         [("BOE-A-2026-20746", "as", "ley"), ("BOE-A-2026-20747", "nc", "ley")])
        self.assertEqual(laws[0]["heading"], "Derechos y prestaciones vitales")
        self.assertEqual(laws[0]["department"], "8150")
        self.assertTrue(laws[0]["url_pdf"].endswith("BOE-A-2026-20746.pdf"))
        self.assertTrue(laws[1]["title"].startswith("Ley Foral 15/2026"))

    def test_madrid_laws(self):
        laws = R.parse_boe(json.loads(fixture("boe-sumario-20260829.json")), "2026-08-29")
        self.assertEqual({x["region"] for x in laws}, {"md"})
        self.assertTrue(any("concebido" in x["title"] for x in laws))

    def test_ranks(self):
        for title, rank in (("Ley Foral 15/2026, de 24 de septiembre", "ley"),
                            ("Ley del Principado de Asturias 6/2026", "ley"),
                            ("Decreto-ley 2/2026, de 29 de julio", "decreto-ley"),
                            ("Decreto-ley Foral 1/2026, de 15 de abril", "decreto-ley"),
                            ("Decreto Legislativo 1/2026", "decreto legislativo"),
                            ("Decreto 163/2026, de 9 de septiembre", "decreto"),
                            ("Corrección de errores del Decreto 105/2026", "correction"),
                            ("Resolución ISP/300/2026, de 6 de febrero", "other")):
            self.assertEqual(R.rank_of(title), rank, title)

    def test_departments(self):
        for name, code in (("COMUNIDAD AUTÓNOMA DE ANDALUCÍA", "an"),
                           ("COMUNIDAD DE CASTILLA Y LEÓN", "cl"),
                           ("COMUNIDAD AUTÓNOMA DE CASTILLA-LA MANCHA", "cm"),
                           ("COMUNIDAD AUTÓNOMA DE CATALUÑA", "ct"),
                           ("COMUNIDAD AUTÓNOMA DE LAS ILLES BALEARS", "ib"),
                           ("COMUNIDAD AUTÓNOMA DE LA REGIÓN DE MURCIA", "mc"),
                           ("COMUNIDAD FORAL DE NAVARRA", "nc"),
                           ("COMUNITAT VALENCIANA", "vc"),
                           ("CIUDAD DE CEUTA", None),
                           ("MINISTERIO DE DEFENSA", None)):
            self.assertEqual(R.region_of_department(name), code, name)


class ParseLists(unittest.TestCase):
    def test_andalucia_rss_latin1(self):
        bills = R.parse_an(R.decode(fixture("an-iniciativas.rss", "rb")))
        self.assertEqual([b["expediente"] for b in bills],
                         ["13-26/PPL-000002", "13-26/PPL-000001", "13-26/ILPA-000001"])
        self.assertEqual(bills[0]["kind"], "proposición de ley")
        self.assertEqual(bills[2]["kind"], "ilp")
        self.assertTrue(bills[0]["title"].startswith("Proposición de Ley relativa a acoso"))
        self.assertEqual(bills[0]["presented"], "2026-09-08")
        self.assertNotIn("utm_", bills[0]["url"])

    def test_canarias_list(self):
        bills = R.parse_cn(fixture("cn-leyes.html"))
        self.assertEqual(len(bills), 12)
        first = {b["expediente"]: b for b in bills}
        self.assertEqual(first["11L/DL-0026"]["kind"], "decreto-ley")
        self.assertEqual(first["11L/PL-0012"]["title"], "Proyecto de Ley Canaria de la Ciencia.")
        self.assertTrue(first["11L/PL-0016"]["title"].startswith("Proyecto de Ley de modificación"))
        self.assertEqual(first["11L/PPL-0007"]["kind"], "proposición de ley")
        self.assertTrue(first["11L/PPL-0007"]["url"].startswith("https://www.parcan.es/iniciativas/"))

    def test_la_rioja_list(self):
        bills = R.parse_ri(fixture("ri-proyectos.html"))
        self.assertEqual([(b["expediente"], b["status"], b["presented"]) for b in bills],
                         [("11L/PL-0020", "en tramitación", "2026-09-29"),
                          ("11L/PL-0019", "en tramitación", "2026-09-29"),
                          ("11L/PL-0008", "cerrado", "2024-11-05")])
        self.assertEqual(bills[0]["proponent"], "Gobierno de La Rioja")
        self.assertTrue(bills[2]["title"].startswith("Proyecto de Ley de garantías"))

    def test_cantabria_dossiers(self):
        bills = R.parse_cb(fixture("cb-dossieres.html"))
        self.assertEqual(bills[0]["expediente"], "180/XI")
        self.assertEqual(bills[0]["presented"], "2026-10-05")
        self.assertEqual({b["kind"] for b in bills}, {"proyecto de ley"})
        self.assertTrue(any("LGTBI" in b["title"] for b in bills))

    def test_valencia_is_valencian(self):
        bills = R.parse_vc(fixture("vc-iniciatives.html"))
        self.assertEqual(len(bills), 2)
        self.assertEqual({b["lang"] for b in bills}, {"ca"})
        self.assertEqual(bills[0]["expediente"], "205133716300936")
        self.assertEqual(bills[0]["presented"], "2026-09-30")
        self.assertEqual(bills[1]["kind"], "proposición de ley")


class ParlamentoVasco(unittest.TestCase):
    def bills(self):
        return {b["expediente"]: b for b in
                R.parse_pv(R.decode(fixture("pv-iniciativas.xml", "rb")))}

    def test_the_open_data_file(self):
        b = self.bills()
        self.assertEqual(len(b), 6)
        got = b["13/09/02/02/00001"]
        self.assertEqual(got["title"], "De modificación de la Ley 11/2019, de 20 de diciembre, de "
                                       "Cooperativas de Euskadi")
        self.assertEqual((got["kind"], got["presented"], got["lang"]),
                         ("proposición de ley", "2024-11-14", "es"))
        self.assertEqual(got["proponent"], "GP EA-NV, GP EH Bildu, GP SV-ES, GP Mixto-Sumar")
        self.assertEqual(got["url"], "https://www.legebiltzarra.eus/ords/f?p=CTP:INICIATIVA_DETALLE"
                                     "::::SESSION:RESETBRCRMB,P18_ID:Y,84969&p_lang=es")

    def test_statuses_and_kinds(self):
        b = {k: (v["kind"], v["status"]) for k, v in self.bills().items()}
        self.assertEqual(b, {
            "13/09/02/02/00001": ("proposición de ley", "cerrado: Ley 7/2024, de 19 de diciembre"),
            "13/09/02/02/00006": ("proposición de ley", "cerrado: rechazada"),
            "13/09/02/02/00015": ("proposición de ley", "en tramitación (Pleno)"),
            "13/09/01/01/00002": ("proyecto de ley", "cerrado: Ley 8/2024, de 20 de diciembre"),
            "13/09/01/01/00005": ("proyecto de ley",
                                  "en tramitación (Comisión de Hacienda y Presupuestos, Pleno)"),
            "13/09/02/04/00002": ("ilp", "cerrado: rechazada")})

    def pull(self, pages):
        class Client:
            def get_bytes(self, url, feed, slug, **kw):
                n = R.SOURCES["pv"].index(url)
                if pages[n] is None:
                    raise FetchError(url, feed, slug, 1, "timed out")
                return pages[n]
        conn = store()
        got = R.pull_list(conn, Client(), TODAY, None, "pv")
        return got, conn.execute("SELECT COUNT(*) FROM esr_bills").fetchone()[0], \
            conn.execute("SELECT detail FROM gaps").fetchall()

    def test_every_file_is_read(self):
        full, empty = fixture("pv-iniciativas.xml", "rb"), b"<iniciativas_open_data/>"
        self.assertEqual(self.pull([full, empty, empty, empty]), ((6, 0, 0), 6, []))

    def test_a_file_that_fails_is_a_gap_and_the_rest_is_kept(self):
        got, rows, gaps = self.pull([fixture("pv-iniciativas.xml", "rb"), None, None, None])
        self.assertEqual((got, rows, len(gaps)), ((6, 0, 1), 6, 1))
        self.assertIn("timed out", gaps[0][0])


class Boparl(unittest.TestCase):
    """The seventeen parliaments' monthly bulletin: six pages of November 2026's."""

    PAGE = ('<a href="/sites/default/files/2026-12/BOPARL_noviembre_2026.pdf">'
            '<a href="/sites/default/files/2026-09/BOPARL_julio_agosto_2026.pdf">'
            '<a href="/sites/default/files/2023-01/BOPARL_dic._2022.pdf">'
            '<a href="/sites/default/files/2024-03/BOPARL_febrero_2024_1.pdf">')
    URL = "https://www.cepc.gob.es/sites/default/files/2026-12/BOPARL_noviembre_2026.pdf"

    def pages(self):
        return fixture("boparl-noviembre-2026.txt").split("\f")

    def test_the_issues(self):
        self.assertEqual([m for m, _ in R.boparl_issues(self.PAGE)], ["2026-11", "2026-08", "2024-02", "2022-12"])
        self.assertEqual(R.boparl_issues(self.PAGE)[0][1], self.URL)

    def test_acts_by_parliament_and_kind(self):
        acts = R.parse_boparl(self.pages())
        self.assertEqual({a[0] for a in acts}, {"as", "ib", "cb"})
        tax = [a for a in acts if "Estancias" in a[2]][0]
        # a title's own wrapped lines, "Asturias" among them, are kept whole
        self.assertTrue(tax[2].endswith("Estancias Turísticas del Principado de Asturias."))
        self.assertEqual((tax[0], tax[1], tax[3]), ("as", "proyecto de ley", [("2026-11-27", "Enmiendas a la totalidad")]))
        housing = [a for a in acts if a[2].endswith("Asturias de Vivienda.")][0]
        self.assertEqual(len(housing[3]), 5)
        cuba = [a for a in acts if "Cuba" in a[2]][0]          # a page on, still Asturias' motions
        self.assertEqual((cuba[0], cuba[1], cuba[4]), ("as", R.MOTION, 3))

    def test_a_parliament_with_its_own_list_gives_motions_only(self):
        bills = R.boparl_bills(self.pages(), self.URL)
        self.assertEqual({b["kind"] for r, b in bills if r == "cb"}, {R.MOTION})
        coast = [b for r, b in bills if "litoral" in b["title"]][0]
        self.assertEqual((coast["status"], coast["url"], coast["presented"], coast["lang"]),
                         ("Rechazo de enmiendas (27/11/2026)", self.URL + "#page=4", None, "es"))

    def pull(self, conn, floor=2, **kw):
        test = self

        class Client:
            def get_text(self, url, *a, **k):
                return test.PAGE.split("<a")[0] + "<a" + test.PAGE.split("<a")[1]

            def get_bytes(self, url, *a, **k):
                return b"%PDF"
        with mock.patch.object(R, "boparl_pages", lambda blob: test.pages()), \
                mock.patch.object(R, "BOPARL_FLOOR", floor):
            return R.pull_boparl(conn, Client(), TODAY, {"es": R.load_taxonomy(), "ca": None}, **kw)

    def test_read_once(self):
        conn = store()
        n, ours, gaps = self.pull(conn)
        self.assertEqual((n > 20, ours >= 1, gaps), (True, True, 0))
        self.assertEqual(tuple(conn.execute("SELECT last_day, status FROM esr_reads WHERE source='boparl'").fetchone()),
                         ("2026-11-01", "ok"))
        row = conn.execute("SELECT areas, seed FROM esr_bills WHERE title LIKE '%matrimonio igualitario%'").fetchone()
        self.assertEqual((5 in json.loads(row[0]), row[1]), (True, 1))
        self.assertEqual(self.pull(conn), (0, 0, 0))

    def test_an_issue_not_understood_is_a_gap_and_not_counted_read(self):
        conn = store()
        self.assertEqual(self.pull(conn, floor=10), (0, 0, 1))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM esr_reads WHERE last_day IS NOT NULL").fetchone()[0], 0)


class Collect(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        self.tax = R.load_taxonomy()
        self.assertIsNotNone(self.tax, "config/taxonomy-es.yaml is part of the repo")

    def test_boe_pull_skips_sundays_and_404s(self):
        client = FakeClient(days={"20261006": fixture("boe-sumario-20261006.json")})
        read, stored, ours, gaps = R.pull_boe(self.conn, client, TODAY, self.tax,
                                              drain.Budget(60), days=7)
        self.assertEqual((read, stored, gaps), (1, 2, 0))
        self.assertFalse(any(u.endswith("20261011") for u in client.asked))   # a Sunday
        row = self.conn.execute("SELECT last_day, items, status FROM esr_reads WHERE source='boe'").fetchone()
        self.assertEqual(tuple(row), ("2026-10-06", 2, "ok"))
        # The next run starts from the newest issue read, less the re-read.
        days = R.boe_days(self.conn, "2026-10-14")
        self.assertEqual(days[0].isoformat(), "2026-10-05")

    def test_boe_backfill_resumes_and_leaves_the_weekly_pointer(self):
        client = FakeClient(days={"20261006": fixture("boe-sumario-20261006.json")})
        r, s, o, g, left = R.pull_boe_range(self.conn, client, TODAY, self.tax, drain.Budget(60),
                                            "2026-10-05", "2026-10-07")
        self.assertEqual((r, s, g, left), (1, 2, 0, 0))
        self.assertIsNone(self.conn.execute("SELECT 1 FROM esr_reads WHERE source='boe'").fetchone())
        self.assertEqual(self.conn.execute(
            "SELECT last_day FROM esr_reads WHERE source='boe-backfill'").fetchone()[0], "2026-10-07")
        client.asked[:] = []
        r, s, o, g, left = R.pull_boe_range(self.conn, client, TODAY, self.tax, drain.Budget(60),
                                            "2026-10-05", "2026-10-09")
        self.assertEqual([u[-8:] for u in client.asked], ["20261008", "20261009"])   # resumed

    def test_boe_backfill_stops_at_a_failed_issue(self):
        class Down(FakeClient):
            def get_text(self, url, feed, slug, headers=None, **kw):
                raise FetchError(url, feed, slug, 4, OSError("timed out"))
        r, s, o, g, left = R.pull_boe_range(self.conn, Down(), TODAY, self.tax, drain.Budget(60),
                                            "2026-10-05", "2026-10-07")
        self.assertEqual((r, g, left), (0, 1, 3))
        self.assertIsNone(self.conn.execute("SELECT 1 FROM esr_reads WHERE source='boe-backfill'").fetchone())

    def test_boe_failure_is_a_gap(self):
        class Down(FakeClient):
            def get_text(self, url, feed, slug, headers=None, **kw):
                raise FetchError(url, feed, slug, 4, OSError("timed out"))
        _, _, _, gaps = R.pull_boe(self.conn, Down(), TODAY, self.tax, drain.Budget(60), days=3)
        self.assertEqual(gaps, 2)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM gaps WHERE feed='es-regions'").fetchone()[0], 2)

    def test_lgbti_law_is_on_our_ground(self):
        law = {"boe_id": "BOE-A-2026-8073", "region": "ct", "department": "8070",
               "published": "2026-04-11", "rank": "ley", "heading": "Derechos LGBTI",
               "title": "Ley 13/2025, de 29 de diciembre, de los derechos de las personas LGBTI "
                        "y la erradicación de la LGBTI-fobia.", "url_html": None, "url_pdf": None}
        self.assertTrue(R.on_our_ground(R.store_law(self.conn, self.tax, law, TODAY)))

    def test_seed_then_new(self):
        lists = {"cb": fixture("cb-dossieres.html", "rb")}
        n, _, g = R.pull_list(self.conn, FakeClient(lists=lists), "2026-10-05", self.tax, "cb")
        self.assertEqual((n, g), (6, 0))
        self.assertEqual(self.conn.execute("SELECT MIN(seed) FROM esr_bills").fetchone()[0], 1)
        # A week later one more dossier, with no date: new, not seed.
        extra = (b'<li class="list-group-item node-bop"><div class="views-field views-field-title">'
                 b'<span class="field-content"><a href="/informacion-general/181xi-legislatura" '
                 b'hreflang="es">181/XI Legislatura</a></span></div><div class="views-field '
                 b'views-field-field-t-tulo"><div class="field-content">Proyecto de Ley de '
                 b'protecci\xc3\xb3n de la familia de Cantabria.</div></div></li>')
        body = lists["cb"].replace(b"<ul>\n", b"<ul>\n" + extra + b"\n", 1)
        R.pull_list(self.conn, FakeClient(lists={"cb": body}), "2026-10-12", self.tax, "cb")
        row = self.conn.execute("SELECT seed, first_seen, presented FROM esr_bills "
                                "WHERE bill_key='cb:181/XI'").fetchone()
        self.assertEqual(tuple(row), (0, "2026-10-12", None))
        old = self.conn.execute("SELECT first_seen, last_seen FROM esr_bills "
                                "WHERE bill_key='cb:180/XI'").fetchone()
        self.assertEqual(tuple(old), ("2026-10-05", "2026-10-12"))

    def test_valencian_titles_are_classified_in_catalan(self):
        # 12 October 2026: taxonomy-ca. Before it the two were stored with
        # areas NULL; now both are classified, on nobody's ground (land and
        # forests), so '[]' rather than NULL.
        R.pull_list(self.conn, FakeClient(lists={"vc": fixture("vc-iniciatives.html", "rb")}),
                    TODAY, self.tax, "vc")
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(*) FROM esr_bills WHERE region='vc' AND areas IS NULL").fetchone()[0], 0)
        self.assertEqual([r[0] for r in self.conn.execute(
            "SELECT areas FROM esr_bills WHERE region='vc'")], ["[]", "[]"])

    def test_catalan_titles_on_our_ground(self):
        for n, (title, area) in enumerate((
                ("Proposició de llei de regulació de l’eutanàsia i la mort digna", 2),
                ("Proposició de llei de suport a la família i a la natalitat", 9),
                ("Proposició de llei de la interrupció voluntària de l'embaràs", 1),
                ("Projecte de llei de l'escola concertada valenciana", 6),
                ("Proposició de llei de drets de les persones LGTBI", 5))):
            areas = R.store_bill(self.conn, self.tax, "vc", {
                "expediente": str(n), "title": title, "kind": None, "status": None,
                "presented": TODAY, "proponent": None, "url": None, "lang": "ca"}, TODAY, False)
            self.assertIn(area, areas, title)

    def test_bare_familia_is_not_our_ground_in_catalan(self):
        for n, title in enumerate(("Llei de serveis socials per a famílies vulnerables",
                                   "Projecte de llei d'habitatge per a la família jove")):
            areas = R.store_bill(self.conn, self.tax, "vc", {
                "expediente": str(n), "title": title, "kind": None, "status": None,
                "presented": TODAY, "proponent": None, "url": None, "lang": "ca"}, TODAY, False)
            self.assertEqual(areas, [], title)

    def test_spanish_list_does_not_read_catalan_titles(self):
        # The Spanish list on a Catalan title would be guessing; a language
        # with no list (Basque, Galician) stays unclassified.
        self.assertIs(R.taxonomy_for(self.tax, "es"), self.tax)
        self.assertIsNot(R.taxonomy_for(self.tax, "ca"), self.tax)
        self.assertIsNone(R.taxonomy_for(self.tax, "gl"))
        areas = R.store_bill(self.conn, self.tax, "ga", {
            "expediente": "1", "title": "Proposición de lei de apoio á familia galega", "kind": None,
            "status": None, "presented": TODAY, "proponent": None, "url": None, "lang": "gl"},
            TODAY, False)
        self.assertIsNone(areas)

    def test_reclassify_classifies_stored_valencian_rows(self):
        R.pull_list(self.conn, FakeClient(lists={"vc": fixture("vc-iniciatives.html", "rb")}),
                    TODAY, self.tax, "vc")
        # As stored before taxonomy-ca existed.
        self.conn.execute("UPDATE esr_bills SET areas=NULL, matched_terms='[]', tier=NULL")
        _n, catalan, ours = R.reclassify(self.conn, self.tax)
        self.assertEqual((catalan, ours), (2, 0))
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(*) FROM esr_bills WHERE areas IS NULL").fetchone()[0], 0)

    def test_madrid_law_on_the_conceived_child_is_on_our_ground(self):
        # Taxonomy-es v0.3 (12 October 2026): "del concebido" and "apoyo a la
        # familia" for Madrid's Ley 5/2026 (BOE 29 August 2026), which the
        # Spanish list missed.
        for law in R.parse_boe(json.loads(fixture("boe-sumario-20260829.json")), "2026-08-29"):
            if "concebido" in law["title"]:
                areas = R.store_law(self.conn, self.tax, law, TODAY)
                self.assertEqual(areas, [1, 9])
                return
        self.fail("Ley 5/2026 not in the fixture")

    def test_empty_list_is_a_gap(self):
        n, _, g = R.pull_list(self.conn, FakeClient(lists={"an": b"<rss></rss>"}), TODAY,
                              self.tax, "an")
        self.assertEqual((n, g), (0, 1))
        self.assertEqual(self.conn.execute("SELECT status FROM esr_reads WHERE source='an'")
                         .fetchone()[0], "empty")

    def test_refused_list_is_a_gap(self):
        err = FetchError(R.SOURCES["cn"], R.FEED, "list-cn", 1,
                         urllib.error.HTTPError(R.SOURCES["cn"], 503, "x", {}, None))
        n, _, g = R.pull_list(self.conn, FakeClient(lists={"cn": err}), TODAY, self.tax, "cn")
        self.assertEqual((n, g), (0, 1))

    def test_reclassify_offline(self):
        R.pull_list(self.conn, FakeClient(lists={"cb": fixture("cb-dossieres.html", "rb")}),
                    TODAY, self.tax, "cb")
        self.conn.execute("UPDATE esr_bills SET areas=NULL")
        R.reclassify(self.conn, self.tax)
        self.assertGreater(self.conn.execute(
            "SELECT COUNT(*) FROM esr_bills WHERE areas IS NOT NULL").fetchone()[0], 0)


class Edition(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        tax = R.load_taxonomy()
        client = FakeClient(days={"20261006": fixture("boe-sumario-20261006.json")},
                            lists={"cb": fixture("cb-dossieres.html", "rb"),
                                   "an": fixture("an-iniciativas.rss", "rb"),
                                   "vc": fixture("vc-iniciatives.html", "rb")})
        R.pull_boe(self.conn, client, TODAY, tax, drain.Budget(60), days=7)
        for src in ("cb", "an", "vc"):
            R.pull_list(self.conn, client, TODAY, tax, src)
        R.store_law(self.conn, tax, {
            "boe_id": "BOE-A-2026-8073", "region": "ct", "department": "8070",
            "published": "2026-10-10", "rank": "ley", "heading": None,
            "title": "Ley 13/2025, de 29 de diciembre, de los derechos de las personas LGBTI "
                     "y la erradicación de la LGBTI-fobia.", "url_html": "https://x", "url_pdf": None},
            TODAY)
        self.conn.commit()
        self.dir = os.path.join(FIX, "no-editions-here")

    def render(self, since):
        return ce.render(self.conn, es.COUNTRY, TODAY, since=since, directory=self.dir)

    def test_section_on_a_quiet_congreso_week(self):
        text = self.render("2026-09-01")
        self.assertIn("**A quiet", text)
        self.assertIn("## Regional parliaments", text)
        self.assertIn("### Regional laws in the BOE", text)
        self.assertIn("Law of Cataluña, published in the BOE on 10 October 2026", text)
        self.assertIn("### New regional bills", text)
        self.assertIn("an:13-26/PPL-000002", text)
        self.assertIn("Members' bill in the Parlamento de Andalucía", text)
        # Cantabria's dossiers dated before the window stay out, seed or not.
        self.assertNotIn("cb:175/XI", text)
        # The two Valencian bills are classified with the Catalan/Valencian
        # list (12 October 2026), counted, and not shown: neither is ours.
        self.assertIn("Classified with the Catalan/Valencian term list (an unmeasured draft): 2 new "
                      "bill(s) in this period (2 Corts Valencianes, 0 on our ground).", text)
        self.assertNotIn("Not classified", text)
        self.assertNotIn("Pojecte de llei", text)
        self.assertNotIn("—", text)

    def test_a_valencian_bill_on_our_ground_is_shown(self):
        R.store_bill(self.conn, R.load_taxonomy(), "vc", {
            "expediente": "999", "title": "Proposició de llei de regulació de l'eutanàsia",
            "kind": "proposición de ley", "status": "BOC 1", "presented": "2026-10-09",
            "proponent": None, "url": "https://x", "lang": "ca"}, TODAY, False)
        self.conn.commit()
        text = self.render("2026-10-05")
        self.assertIn("vc:999", text)
        self.assertIn("in the Corts Valencianes", text)
        self.assertIn("(1 Corts Valencianes, 1 on our ground)", text)

    def test_a_language_with_no_list_is_counted_not_classified(self):
        self.conn.execute(
            "INSERT INTO esr_bills (bill_key, region, expediente, title, presented, lang, areas, seed) "
            "VALUES ('ga:1', 'ga', '1', 'Proposición de lei', '2026-10-09', 'gl', NULL, 0)")
        text = self.render("2026-10-05")
        self.assertIn("Not classified, published in a language with no term list: 1 new bill(s) in "
                      "this period (1 Parlamento de Galicia).", text)

    def test_window_is_the_editions(self):
        text = self.render("2026-10-08")
        self.assertIn("BOE-A-2026-8073", text)
        self.assertNotIn("an:13-26/PPL-000002", text)    # presented 8 September

    def test_section_sits_before_the_watchlist(self):
        self.conn.execute(
            "INSERT INTO es_initiatives (initiative_key, legislature, expediente, tipo, objeto, "
            "presentada, areas, matched_terms, tier) VALUES ('15/122/000201', 15, '122/000201', "
            "'Proposición de ley de Grupos Parlamentarios del Congreso', 'Proposición de Ley "
            "para penalizar las terapias de conversión.', '2026-10-09', '[5]', "
            "'[\"terapias de conversión\"]', 1)")
        text = self.render("2026-10-05")
        self.assertLess(text.index("## New on our ground"), text.index("## Regional parliaments"))
        self.assertLess(text.index("## Regional parliaments"), text.index("## Watchlist"))
        self.assertEqual(text.count("## Regional parliaments"), 1)

    def test_dm_line(self):
        line = es.regional_dm_line(self.conn, TODAY, directory=self.dir)
        self.assertTrue(line.startswith("_Regional parliaments:"))
        self.assertIn("in the edition", line)

    def test_no_layer_yet(self):
        conn = store()
        text = ce.render(conn, es.COUNTRY, TODAY, since="2026-10-05", directory=self.dir)
        self.assertIn("The regional layer has not run yet", text)
        self.assertIsNone(es.regional_dm_line(conn, TODAY, directory=self.dir))


class RobotsAtRunTime(unittest.TestCase):
    """robots.txt is asked on every run, per host, before any request
    (src/robots_guard), not only when the collector was built."""

    def setUp(self):
        self.conn = store()
        self.tax = R.load_taxonomy()

    def gaps(self):
        return [r[0] for r in self.conn.execute("SELECT detail FROM gaps WHERE feed='es-regions'")]

    def test_a_disallowed_path_is_skipped_with_a_gap(self):
        inner = FakeClient(lists={"cn": b"never read", "cb": fixture("cb-dossieres.html", "rb")})
        client, serving = guarded(inner, {"www.parcan.es": fixture("../robots/parcan-disallow-leyes.txt")},
                                  R.FEED)
        n, _, g = R.pull_list(self.conn, client, TODAY, self.tax, "cn")
        self.assertEqual((n, g), (0, 1))
        self.assertNotIn(R.SOURCES["cn"], inner.asked)
        self.assertIn("robots.txt disallows " + R.SOURCES["cn"], self.gaps()[0])
        self.assertEqual(serving.host_throttles["www.parcan.es"], 3.0)   # Crawl-delay honoured
        # another host on the same run is unaffected
        n, _, g = R.pull_list(self.conn, client, TODAY, self.tax, "cb")
        self.assertGreater(n, 0)
        self.assertEqual(g, 0)

    def test_a_503_robots_txt_skips_the_host(self):
        inner = FakeClient(days={"20261006": fixture("boe-sumario-20261006.json")})
        client, _ = guarded(inner, {"www.boe.es": 503}, R.FEED)
        read, stored, _, gaps = R.pull_boe(self.conn, client, TODAY, self.tax, drain.Budget(60), days=7)
        self.assertEqual((read, stored, gaps), (0, 0, 1))
        self.assertEqual(inner.asked, [])
        self.assertEqual(len(self.gaps()), 1)
        self.assertIn("unreachable (503)", self.gaps()[0])

    def test_a_404_robots_txt_allows(self):
        inner = FakeClient(days={"20261006": fixture("boe-sumario-20261006.json")})
        client, serving = guarded(inner, {}, R.FEED)
        read, stored, _, gaps = R.pull_boe(self.conn, client, TODAY, self.tax, drain.Budget(60), days=7)
        self.assertEqual((read, stored, gaps), (1, 2, 0))
        self.assertEqual(serving.robots_asked, ["www.boe.es"])   # once per host per run
        self.assertEqual(self.gaps(), [])


class LawsToBills(unittest.TestCase):
    def test_a_law_links_to_the_one_bill_it_passed_as(self):
        conn = store()
        for key, title, presented in (
                ("cm:11/PL-1", "Proyecto de Ley de Medidas Administrativas y Tributarias de Castilla-La Mancha.", "2025-10-01"),
                ("cm:11/PL-2", "Proyecto de Ley de espectáculos públicos y actividades recreativas de Castilla-La Mancha.", "2026-11-01"),
                ("cm:11/PNL-3", "Proposición no de ley sobre medidas administrativas y tributarias de Castilla-La Mancha.", None)):
            conn.execute("INSERT INTO esr_bills (bill_key, region, expediente, kind, title, presented) VALUES (?,?,?,?,?,?)",
                         (key, "cm", key[3:], R.kind_of(title), title, presented))
        for boe_id, title, published in (
                ("BOE-A-1", "Ley 1/2026, de 26 de marzo, de Medidas Administrativas y Tributarias de Castilla-La Mancha.", "2026-04-10"),
                ("BOE-A-2", "Ley 6/2026, de 1 de octubre, de Espectáculos Públicos y Actividades Recreativas de Castilla-La Mancha.", "2026-10-20"),
                ("BOE-A-3", "Ley 9/2026, de 2 de diciembre, de Caza de Castilla-La Mancha.", "2026-12-10")):
            conn.execute("INSERT INTO esr_laws (boe_id, region, published, rank, title) VALUES (?,?,?,?,?)",
                         (boe_id, "cm", published, "ley", title))
        self.assertEqual(R.link_laws(conn), 1)
        got = dict(conn.execute("SELECT boe_id, bill_key FROM esr_laws"))
        # the PNL is no bill; the second bill was presented after the law; the third law has no bill
        self.assertEqual(got, {"BOE-A-1": "cm:11/PL-1", "BOE-A-2": None, "BOE-A-3": None})

    def test_subjects_leave_out_numbers_and_the_kind(self):
        self.assertEqual(R.law_subject("Ley Foral 16/2026, de 5 de noviembre, de Juventud y Justicia Intergeneracional."),
                         {"juventud", "justicia", "intergeneracional"})
        self.assertEqual(R.bill_subject("Proyecto de Ley Foral 10L/PL-0003, de Juventud y Justicia Intergeneracional"),
                         {"juventud", "justicia", "intergeneracional"})



class DefaultStoreTests(unittest.TestCase):
    """12 October 2026: the weekly calls es_regions without --db; main() must
    default to the shared store, not pass None to db.connect."""

    def test_db_defaults_to_the_shared_store(self):
        import argparse
        from unittest import mock
        seen = {}

        def fake_connect(path):
            seen["path"] = path
            raise SystemExit(0)

        with mock.patch.object(R.db, "connect", fake_connect):
            with self.assertRaises(SystemExit):
                R.main(["--reclassify"])
        self.assertTrue(seen["path"].endswith(os.path.join("data", "parl-monitor.db")))


class SourceOrder(unittest.TestCase):
    def test_a_site_that_never_answers_goes_last(self):
        # Valencia's timeouts spent the weekly budget before the Basque bills and BOPARL (19 December 2026)
        self.assertEqual(R.SOURCE_ORDER[-1], "vc")
        self.assertLess(R.SOURCE_ORDER.index("pv"), R.SOURCE_ORDER.index("vc"))
        self.assertLess(R.SOURCE_ORDER.index("boparl"), R.SOURCE_ORDER.index("vc"))


if __name__ == "__main__":
    unittest.main()
