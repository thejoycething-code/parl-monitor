"""Spain's regional deputies and parties (src/esr_members.py, tools/esr_members.py): the sources'
parsers, the short party names, the confident match, and the clip requests that use it."""

import datetime
import sqlite3
import unittest
import unittest.mock

from src import es_regions_store, esr_members as esm
from src import file_clips as fc

CANARIAS = """
<div aria-label="Grupo Parlamentario GP Popular" class="panel-heading" style="font-size: 16px">GP Popular</div>
<li class="list-group-item"><a href="/composicion/diputados/diputado/11077/">
    Curbelo Trujillo, Jennifer María
</a></li>
<div class="panel-heading">GP Agrupación Socialista Gomera (ASG)</div>
<li class="list-group-item"><a href="/composicion/diputados/diputado/11061/">
    Curbelo Curbelo, Casimiro
</a></li>
<div class="panel-heading">GP Mixto</div>
<li class="list-group-item"><a href="/composicion/diputados/diputado/11090/">Pérez, Ana</a></li>
"""

CATALUNYA = """
<h2 class="titol_caixa"><span>Circumscripció electoral de Barcelona</span></h2>
<dl class="llista_composicio"><dt><span>Grup Parlamentari de VOX en Cataluña</span></dt>
<dd><ul><li><p><strong>
<a title="x" href="/web/composicio/diputats-fitxa/index.html?p_codi=2501&amp;p_legislatura=">I. Sr. Ignacio Garriga Vaz de Concicao</a>
</strong></p></li></ul></dd>
<dt><span>Grup Parlamentari de Junts</span></dt>
<dd><ul><li><p><strong>
<a title="x" href="/web/composicio/diputats-fitxa/index.html?p_codi=117&amp;p_legislatura=">M. H. Sr. Josep Rull i Andreu</a>
</strong></p></li></ul></dd>
"""

MADRID = """== Pleno ==
<center>
{| class = "wikitable sortable"
|+Integrantes del Pleno de la Asamblea
! Nombre
! colspan="2" |Grupo Parlamentario
! colspan="2" | Partido
|-
| {{co|Acin Carrera, Maria}}[[María Acín Carrera]]
|bgcolor="{{Color político|Más Madrid}}" |
  |[[Más Madrid]]|| bgcolor="{{Color político|Más Madrid}}" | || align = "center " |[[Más Madrid|{{co|4}}Más Madrid]]
|-
| {{co|Arias Moreno, Jose Ignacio}}[[José Ignacio Arias Moreno]]
|bgcolor="{{Color político|Vox}}" |
  |[[Vox (partido político)|Vox en Madrid]]|| bgcolor="{{Color político|Vox}}" | || align = "center " |[[Vox (partido político)|{{co|5}}Vox]]
|-
| {{co|Álvarez León, Esteban}}[[Esteban Álvarez León]]
|bgcolor="{{Color político|PSOE}}" |
  |[[Partido Socialista Obrero Español|Socialista]]
| bgcolor="{{Color político|PSOE}}" |  || align = "center " |{{co|1}}[[Partido Socialista Obrero Español de la Comunidad de Madrid|PSOE-M]]
|}
== Referencias ==
"""

WIKIDATA = {"results": {"bindings": [
    {"p": {"value": "http://www.wikidata.org/entity/Q1"}, "pLabel": {"value": "Rubén Martínez Alpañez"},
     "gLabel": {"value": "Grupo Parlamentario Vox"}},
    {"p": {"value": "http://www.wikidata.org/entity/Q2"}, "pLabel": {"value": "Javier Ollo"},
     "ptyLabel": {"value": "Partido Nacionalista Vasco"}},
    {"p": {"value": "http://www.wikidata.org/entity/Q2"}, "pLabel": {"value": "Javier Ollo"},
     "ptyLabel": {"value": "Geroa Bai"}},
    {"p": {"value": "http://www.wikidata.org/entity/Q3"}, "pLabel": {"value": "Q3"}},
]}}


BORM = """NÚMERO DE VOTOS OBTENIDO POR CADA CANDIDATURA
13 VOX Ciento veintiun mil trescientos veintiuno  121.321 9
De acuerdo con los resultados r eflejados en el presente cuadro,  se proclama electos a los siguientes
candidatos:
 (1) FERNANDO LOPEZ MIRAS (PP)
 (2) MARIA DE LA CONCEPCION RUIZ CABALLERO (PP)
   (3) MARIA MARIN MARTINEZ (PODEMOS +IU-VERDES + AV)
   (4) JOSE ANGEL ANTELO PAREDES (VOX)
   (5) RUBEN MARTINEZ ALPAÑEZ (VOX)
   (6) VIRGINIA MARTINEZ GARCIA (VOX)
NPE: A-140623-3692
Página 18542Número 135 Miércoles, 14 de junio de 2023
Residentes Ausentes en el Extranjero
 (1) CONSULADO (X)
"""


def store_with(rows_by_region):
    conn = sqlite3.connect(":memory:")
    es_regions_store.ensure_schema(conn)
    for region, rows in rows_by_region.items():
        esm.store(conn, region, rows, "own", "https://x", "2026-12-04")
    return conn


class Parsers(unittest.TestCase):
    def test_canarias_by_group(self):
        rows = esm.parse_canarias(CANARIAS)
        self.assertEqual([(r["key"], r["name"], r["party"]) for r in rows], [
            ("parcan:11077", "Jennifer María Curbelo Trujillo", "PP"),
            ("parcan:11061", "Casimiro Curbelo Curbelo", "ASG"),       # not PSOE: the Gomera group first
            ("parcan:11090", "Ana Pérez", None)])                       # the mixed group: no party

    def test_catalunya_honorifics_off(self):
        rows = esm.parse_catalunya(CATALUNYA)
        self.assertEqual([(r["key"], r["name"], r["party"]) for r in rows], [
            ("parlament:2501", "Ignacio Garriga Vaz de Concicao", "VOX"),
            ("parlament:117", "Josep Rull i Andreu", "Junts")])

    def test_madrid_pleno_table(self):
        rows = esm.parse_wiki_pleno(MADRID)
        self.assertEqual([(r["name"], r["party"]) for r in rows], [
            ("María Acín Carrera", "Más Madrid"), ("José Ignacio Arias Moreno", "VOX"),
            ("Esteban Álvarez León", "PSOE")])

    def test_wikidata_one_party_or_none(self):
        rows = {r["key"]: r for r in esm.parse_wikidata(WIKIDATA)}
        self.assertEqual(rows["wikidata:Q1"]["party"], "VOX")
        self.assertIsNone(rows["wikidata:Q2"]["party"])                 # two parties: not confident
        self.assertNotIn("wikidata:Q3", rows)                           # no label: no row

    def test_short_party(self):
        for text, short in (("Grup Parlamentari Socialistes i Units per Avançar", "PSC"),
                            ("Grup Parlamentari de la Candidatura d'Unitat Popular -Defensem la Terra", "CUP"),
                            ("Grup Parlamentari del Partit Popular de Catalunya", "PP"),
                            ("GP Nueva Canarias-Bloque Canarista (NC-bc)", "NC-BC"),
                            ("Grup Mixt", None), ("Diputada no adscrita", None), ("", None)):
            self.assertEqual(esm.short_party(text), short, text)


DOCM = """La Presidenta de la Junta Electoral
LUISA MARÍA GÓMEZ GARRIDO
Relación de diputados que han obtenido escaño y formación política y circunscripción a que pertenecen
Albacete
D.ª Josefa Navarrete Pérez (PSOE)
D. Francisco José Cobo Navarro (VOX)
AÑO XLII  Núm. 114 16 de junio de 2023 21577
Toledo
D. Emiliano García-Page Sánchez (PSOE)
D. Francisco Javier Núñez Núñez (PP)
Resumen de los resultados de las elecciones a Cortes de Castilla-La Mancha celebradas el día 28 de mayo de
D. Nadie Después (PP)
"""


class Bulletin(unittest.TestCase):
    def test_the_docm_list_of_the_elected(self):
        rows = esm.parse_docm_elected(DOCM, "docm:2023-5411")
        self.assertEqual([(r["key"], r["name"], r["party"]) for r in rows], [
            ("docm:2023-5411:1", "Josefa Navarrete Pérez", "PSOE"),
            ("docm:2023-5411:2", "Francisco José Cobo Navarro", "VOX"),
            ("docm:2023-5411:3", "Emiliano García-Page Sánchez", "PSOE"),
            ("docm:2023-5411:4", "Francisco Javier Núñez Núñez", "PP")])        # the summary ends the list
        conn = store_with({"es-cm": rows})
        self.assertEqual(esm.party_of(conn, "es-cm", "Emiliano García-Page"), "PSOE")
        self.assertEqual(esm.party_of(conn, "es-cm", "Paco Núñez"), None)         # one word only

    def test_the_robots_override_is_the_docm_notice_alone_and_monthly(self):
        import importlib.util
        import os
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        spec = importlib.util.spec_from_file_location("esr_tool", os.path.join(root, "tools", "esr_members.py"))
        tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tool)
        overridden = {r: b["url"] for r, b in tool.BULLETIN.items() if b.get("robots", True) is False}
        self.assertEqual(list(overridden), ["es-cm"])
        self.assertIn("2023_5411.pdf", overridden["es-cm"])
        self.assertEqual(tool.BULLETIN["es-cm"]["every_days"], 28)
        conn = store_with({})
        self.assertFalse(tool.not_due(conn, "es-cm", "2026-12-04"))           # never read: due
        conn.execute("INSERT INTO esr_reads (source, last_seen, items, status) VALUES (?,?,?,?)",
                     ("members-es-cm", "2026-12-04", 0, "ok"))                    # an earlier Wikidata read
        self.assertFalse(tool.not_due(conn, "es-cm", "2026-12-05"))
        esm.store(conn, "es-cm", esm.parse_docm_elected(DOCM, "d"), "bulletin", "https://x", "2026-12-04")
        self.assertTrue(tool.not_due(conn, "es-cm", "2026-12-31"))
        self.assertFalse(tool.not_due(conn, "es-cm", "2027-01-01"))
        self.assertFalse(tool.not_due(conn, "es-mu", "2026-12-05"))           # weekly: always read
        from src.http import FetchError

        class Refusing:
            def get_text(self, url, feed, slug, **kw):
                raise FetchError(url, feed, slug, 1, "403")
        with self.assertRaises(ValueError):
            tool.read(Refusing(), "es-cm", None)        # own list refused: the notice, never through the guard

    def test_the_proclamation_list(self):
        rows = esm.parse_proclamation(BORM, "borm:2023-3692")
        self.assertEqual([(r["key"], r["name"], r["party"]) for r in rows], [
            ("borm:2023-3692:1", "Fernando Lopez Miras", "PP"),
            ("borm:2023-3692:2", "Maria de la Concepcion Ruiz Caballero", "PP"),
            ("borm:2023-3692:3", "Maria Marin Martinez", "Podemos"),
            ("borm:2023-3692:4", "Jose Angel Antelo Paredes", "VOX"),
            ("borm:2023-3692:5", "Ruben Martinez Alpañez", "VOX"),
            ("borm:2023-3692:6", "Virginia Martinez Garcia", "VOX")])   # the numbering restarting ends it
        self.assertEqual(esm.parse_proclamation("no proclamation here (1) A B (PP)", "x"), [])

    def test_a_deputy_who_left_shows_no_party(self):
        import os
        import yaml
        rows = esm.parse_proclamation(BORM, "borm:2023-3692")
        changes = yaml.safe_load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                                   "config", "esr-member-changes.yaml"), encoding="utf-8"))
        self.assertEqual(esm.apply_changes(rows, changes["es-mu"]), [])
        conn = sqlite3.connect(":memory:")
        es_regions_store.ensure_schema(conn)
        esm.store(conn, "es-mu", rows, "bulletin", "https://x", "2026-12-04")
        self.assertEqual(esm.party_of(conn, "es-mu", "Rubén Martínez Alpañez"), "VOX")      # accents folded
        self.assertIsNone(esm.party_of(conn, "es-mu", "José Ángel Antelo Paredes"))         # Grupo Mixto now
        self.assertIsNone(esm.party_of(conn, "es-mu", "Virginia Martínez"))
        self.assertEqual(esm.party_of(conn, "es-mu", "María Marín"), "Podemos")

    def test_a_change_fitting_no_one_is_handed_back(self):
        rows = esm.parse_proclamation(BORM, "p")
        left = esm.apply_changes(rows, [{"name": "Nadie Nunca", "party": None}, {"name": "Martinez", "party": None}])
        self.assertEqual(len(left), 2)
        self.assertEqual(sum(1 for r in rows if r["party"]), 6)


class Match(unittest.TestCase):
    def setUp(self):
        self.conn = store_with({
            "es-mu": [{"key": "a", "name": "Rubén Martínez Alpañez", "party": "VOX"},
                      {"key": "b", "name": "Juan Martínez Nieto", "party": "PP"},
                      {"key": "c", "name": "Ana Martínez Nieto", "party": "PSOE"}],
            "es-ct": [{"key": "d", "name": "Josep Rull i Andreu", "party": "Junts"}]})

    def test_one_fit(self):
        self.assertEqual(esm.party_of(self.conn, "es-mu", "Rubén Martínez Alpañez"), "VOX")
        self.assertEqual(esm.party_of(self.conn, "es-mu", "rubén martinez alpañez"), "VOX")
        self.assertEqual(esm.party_of(self.conn, "es-ct", "Josep Rull"), "Junts")    # fewer words, all there

    def test_two_fit_or_one_word_is_none(self):
        self.assertIsNone(esm.party_of(self.conn, "es-mu", "Martínez Nieto"))      # two people
        self.assertIsNone(esm.party_of(self.conn, "es-mu", "Martínez"))            # one word only
        self.assertIsNone(esm.party_of(self.conn, "es-mu", "Josep Rull"))          # another parliament
        self.assertIsNone(esm.party_of(None, "es-mu", "Rubén Martínez Alpañez"))
        self.assertIsNone(esm.party_of(sqlite3.connect(":memory:"), "es-mu", "Rubén Martínez Alpañez"))

    def test_a_deputy_gone_is_not_matched(self):
        esm.store(self.conn, "es-mu", [{"key": "b", "name": "Juan Martínez Nieto", "party": "PP"}], "own",
                  "https://x", "2026-12-11")
        self.assertIsNone(esm.party_of(self.conn, "es-mu", "Rubén Martínez Alpañez"))


class Requests(unittest.TestCase):
    def test_a_youtube_request_takes_the_party(self):
        conn = store_with({"es-mu": [{"key": "a", "name": "Rubén Martínez Alpañez", "party": "VOX"}]})
        turn = {"video": "TbilEaNcwTk", "at": 1005.0, "end": 1121.0, "title": "20261111 SESIÓN PLENARIA"}
        req = fc.es_yt_floor({"text": "clip Rubén Martínez Alpañez on 11 November, Murcia"}, conn,
                             today=datetime.date(2026, 12, 4), src={}, speeches=lambda *a: [turn])
        self.assertEqual(req["member"]["party"], "VOX")
        req = fc.es_yt_floor({"text": "clip Rubén Martínez Alpañez on 11 November, Murcia"}, None,
                             today=datetime.date(2026, 12, 4), src={}, speeches=lambda *a: [turn])
        self.assertEqual(req["member"]["party"], "")                    # no roster: the name alone



class OwnLists(unittest.TestCase):
    """The parliaments' own lists scoped on 11 December 2026 (tests/fixtures/es_regions_scope)."""

    @staticmethod
    def page(name, enc="utf-8"):
        import os
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "tests", "fixtures", "es_regions_scope", name), encoding=enc,
                  errors="replace") as fh:
            return fh.read()

    def parties(self, rows):
        out = {}
        for r in rows:
            out[r["party"]] = out.get(r["party"], 0) + 1
        return out

    def test_canarias_api_sitting_only(self):
        import json
        rows = esm.parse_canarias_api(json.loads(self.page("cn-roster.json")))
        self.assertEqual(len(rows), 70)
        self.assertEqual(rows[0]["name"], "Manuel Jesús Abrante Brito")
        self.assertEqual(rows[0]["party"], "PSOE")

    def test_andalucia_without_resignations(self):
        rows = esm.parse_andalucia(self.page("an-roster.html", "latin-1"))
        self.assertEqual(len(rows), 108)
        self.assertEqual(rows[0]["name"], "José Aurelio Aguilar Román")
        self.assertNotIn(None, self.parties(rows))

    def test_aragon_current_with_groups(self):
        rows = esm.parse_aragon(self.page("ar-roster.html"))
        self.assertEqual(len(rows), 67)
        self.assertEqual(self.parties(rows), {"PP": 26, "PSOE": 18, "VOX": 14, "CHA": 6, None: 3})
        # an earlier legislature's list: every card closed, so all are kept
        past = esm.parse_aragon(self.page("ar-roster.html"), past=True)
        self.assertGreater(len(past), len(rows))
        self.assertTrue({r["key"] for r in rows} <= {r["key"] for r in past})

    def test_cantabria_castilla_leon_extremadura_la_rioja_clm(self):
        self.assertEqual(len(esm.parse_cantabria(self.page("cb-roster.html"))), 12)
        cl = esm.parse_castilla_leon(self.page("cl-roster.html"))
        self.assertEqual((len(cl), cl[0]["party"]), (14, "VOX"))
        ex = esm.parse_extremadura(self.page("ex-roster.html", "latin-1"))
        self.assertEqual(len(ex), 20)
        self.assertNotIn(None, self.parties(ex))
        ri = esm.parse_la_rioja(self.page("ri-roster.html"))
        self.assertEqual(self.parties(ri), {"PP": 17, "PSOE": 12, "VOX": 2, "Podemos": 2})
        cm = esm.parse_castilla_la_mancha(self.page("cm-roster.html", "latin-1"))
        self.assertEqual(self.parties(cm), {"PSOE": 17, "PP": 12, "VOX": 4})

    def test_own_list_retires_the_fallbacks_rows(self):
        conn = store_with({})
        esm.store(conn, "es-ri", [{"key": "wikidata:Q1", "name": "Ana Pérez López", "party": "PP"}],
                  "wikidata", "https://w", "2026-12-01")
        esm.store(conn, "es-ri", [{"key": "own:1", "name": "Ana Pérez López", "party": "PP"}], "own", "https://o",
                  "2026-12-11", exclusive=True)
        self.assertEqual(conn.execute("SELECT member_key FROM esr_members WHERE current=1").fetchall(),
                         [("own:1",)])


if __name__ == "__main__":
    unittest.main()


class WikiRosters(unittest.TestCase):
    """11 December 2026: the regions Wikidata left thin, from their Wikipedia articles (fixtures as fetched)."""

    @staticmethod
    def text(region):
        import os
        with open(os.path.join(os.path.dirname(__file__), "fixtures", "es_regions_wiki",
                               region + ".wikitext"), encoding="utf-8") as fh:
            return fh.read()

    def test_asturias_drops_those_who_left(self):
        rows = esm.parse_wiki_asturias(self.text("as"))
        self.assertEqual(len(rows), 42)
        names = {r["name"] for r in rows}
        self.assertIn("Adrián Barbón", names)
        self.assertNotIn("Concepción Saavedra", names)      # left 9 August 2023
        self.assertEqual({r["party"] for r in rows if r["name"] == "Ovidio Zapico González"}, {"IU"})

    def test_pais_vasco_active_table_given_name_first(self):
        rows = esm.parse_wiki_pais_vasco(self.text("pv"))
        self.assertEqual(len(rows), 75)
        self.assertTrue(all(r["party"] for r in rows))
        self.assertIn("Aritz Abaroa Cantuariense", {r["name"] for r in rows})

    def test_galicia_and_navarra_elected_lists(self):
        ga = esm.parse_wiki_galicia(self.text("ga"))
        nc = esm.parse_wiki_navarra(self.text("nc"))
        self.assertEqual((len(ga), len(nc)), (75, 50))
        self.assertEqual(sum(1 for r in ga if r["party"] == "PP"), 40)
        self.assertEqual(sum(1 for r in nc if r["party"] == "UPN"), 15)
        self.assertIn("Marta Álvarez Alonso", {r["name"] for r in nc})

    def test_short_article_falls_back_to_wikidata(self):
        import tools.esr_members as tem

        class Client:
            def __init__(self):
                self.asked = []

            def get_json(self, url, feed, slug):
                self.asked.append(slug)
                if "wikidata" in slug:
                    return {"results": {"bindings": []}}
                return {"parse": {"wikitext": "== Diputados ==\n"}}

        c = Client()
        rows, source, _url, _floor = tem.read(c, "es-as")
        self.assertEqual(source, "wikidata")
        self.assertEqual(c.asked, ["es-as-eswiki", "es-as-wikidata"])


class BalearsWayback(unittest.TestCase):
    """11 December 2026: the Balearic Parlament's list by group, from its newest Wayback capture."""

    PAGE = ("<ul><li><h2>GRUP PARLAMENTARI POPULAR</h2></li><li><a href=\"javascript: showDiputado('600','Sra.',"
            "'Teresa','SUÁREZ I GENOVARD')\">x</a></li><li><h2>GRUP PARLAMENTARI VOX</h2></li><li><a href=\""
            "javascript: showDiputado('532','Sra.','Patricia','DE LAS HERAS FERNÁNDEZ')\">x</a></li>"
            "<li><h2>GRUP PARLAMENTARI MIXT</h2></li><li><a href=\"javascript: showDiputado('9','Sr.','Josep',"
            "'CASTELLS BARÓ')\">x</a></li></ul>")

    def test_groups_and_names(self):
        rows = esm.parse_balears(self.PAGE)
        self.assertEqual([(r["name"], r["party"]) for r in rows],
                         [("Teresa Suárez i Genovard", "PP"), ("Patricia de las Heras Fernández", "VOX"),
                          ("Josep Castells Baró", None)])
        self.assertEqual(rows[0]["key"], "parlamentib:600")

    def test_the_fixture_has_all_59(self):
        import os
        path = os.path.join(os.path.dirname(__file__), "fixtures", "es_regions_wiki", "ib-diputats.html")
        with open(path, encoding="utf-8", errors="replace") as fh:
            self.assertEqual(len(esm.parse_balears(fh.read())), 59)

    def test_newest_criteria_2_capture_is_read(self):
        import tools.esr_members as tem
        page = self.PAGE

        class Client:
            def __init__(self):
                self.urls = []

            def get_text(self, url, feed, slug, timeout=None, **kw):
                self.urls.append(url)
                if "cdx" in url:
                    return ("20260101000000 https://parlamentib.es/Representants/Diputats.aspx?criteria=2\n"
                            "20260712154234 https://parlamentib.es/Representants/Diputats.aspx?criteria=0\n"
                            "20260608080634 https://parlamentib.es/Representants/Diputats.aspx?criteria=2\n")
                return page * 20

        c = Client()
        with unittest.mock.patch.dict(tem.WAYBACK, {"es-ib": tem.WAYBACK["es-ib"][:3] + (1,)}):
            rows, source, url, _ = tem.read(c, "es-ib", c)
        self.assertEqual(source, "own")
        self.assertIn("20260608080634id_/", url)
        self.assertEqual(len(rows), 3)


class Encoding(unittest.TestCase):
    def test_an_own_list_is_read_with_the_windows_1252_fallback(self):
        import tools.esr_members as tem
        asked = {}

        class Client:
            def get_text(self, url, feed, slug, **kw):
                asked.update(kw)
                raise tem.FetchError(url, feed, slug, 1, "down")
        with self.assertRaises(Exception):
            tem.read(Client(), "es-an")
        self.assertEqual(asked.get("fallback_encoding"), "cp1252")
