"""Spain's regional deputies and parties (src/esr_members.py, tools/esr_members.py): the sources'
parsers, the short party names, the confident match, and the clip requests that use it."""

import datetime
import sqlite3
import unittest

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


if __name__ == "__main__":
    unittest.main()
