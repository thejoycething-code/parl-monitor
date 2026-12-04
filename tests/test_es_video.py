"""Spain's clips fetched by name (4 December 2026): the Congreso's per-intervention MP4s from its
open data, and the Parlamento de Cantabria's videoteca marks (src/es_video.py). Shapes as read
live that day; no network."""

import datetime
import json
import os
import tempfile
import unittest

from src import es_video as ev
from src import file_clips as fc

ROWS = [
    {"LEGISLATURA": "Leg.15", "OBJETOINICIATIVA": "Proposición no de Ley para la garantía efectiva del derecho a la\n"
     "educación sexual integral", "SESION": "24/02/2026", "ORGANO": "Pleno", "ORADOR": "Armario González, Blanca (GVOX)",
     "CARGOORADOR": "Diputada", "INICIOINTERVENCION": "18:23", "FININTERVENCION": "18:29",
     "ENLACEDIFERIDO": "https://app.congreso.es/v1/15768229I",
     "ENLACEDESCARGADIRECTA": "https://www.congreso.es/audiovisual/video/leg15/400/15_000400_162/cortes/"
                              "15_000400_162_1_27026_768229.mp4"},
    {"SESION": "24/02/2026", "ORGANO": "Pleno", "ORADOR": "Armario González, Blanca (GVOX)",
     "INICIOINTERVENCION": "19:01", "FININTERVENCION": "19:03", "ENLACEDESCARGADIRECTA": "https://x/short.mp4"},
    {"SESION": "24/02/2026", "ORGANO": "Pleno", "ORADOR": "Velasco Morillo, Elvira (GP)",
     "INICIOINTERVENCION": "18:31", "FININTERVENCION": "18:36", "ENLACEDESCARGADIRECTA": "https://x/v.mp4"},
]
INDEX = '<a href="/webpublica/opendata/intervenciones/IntervencionesCronologicamente__20261204050116.json">json</a>'

SITTING = '''
<div class="videoteca-sesion-marcas-container-grabacion" data-grabacionid="1966312">
  <button data-marca-id="1966313" data-marca-time="455"></button>
  <img src="/sites/default/files/Natividad%20P%C3%A9rez%20Salazar%20-%20VOX_0.jpg" alt="Pérez Salazar, Natividad" />
  <button data-marca-id="1966314" data-marca-time="805"></button>
  <img src="/sites/default/files/Leticia%20D%C3%ADaz%20Rodr%C3%ADguez%20-%20VOX_0.jpg" alt="Díaz Rodríguez, Leticia" />
  <button data-marca-id="1966326" data-marca-time="5427"></button>
  <button data-marca-id="1966330" data-marca-time="6108"></button>
  <img src="/sites/default/files/Leticia%20D%C3%ADaz%20Rodr%C3%ADguez%20-%20VOX_0.jpg" alt="Díaz Rodríguez, Leticia" />
  <button data-marca-id="1966340" data-marca-time="7226"></button>
  <button type="button" data-grabacion-id="1966312"
    data-ficheros='&#x5B;&#x7B;&quot;url&quot;&#x3A;&quot;2026&#x5C;&#x2F;12&#x5C;&#x2F;1&#x5C;&#x2F;8224.mp4&quot;,&quot;src&quot;&#x3A;&quot;https&#x3A;&#x5C;&#x2F;&#x5C;&#x2F;videoteca.parlamento-cantabria.es&#x5C;&#x2F;videosdownload&#x5C;&#x2F;2026&#x5C;&#x2F;12&#x5C;&#x2F;1&#x5C;&#x2F;8224.mp4&quot;&#x7D;&#x5D;'>
  </button>
</div>
<div class="by-person">
  <img src="/sites/default/files/Leticia%20D%C3%ADaz%20Rodr%C3%ADguez%20-%20VOX_0.jpg" alt="Díaz Rodríguez, Leticia" />
  <button data-marca-id="1966326" data-marca-time="5427"></button>
  <img src="/sites/default/files/Leticia%20D%C3%ADaz%20Rodr%C3%ADguez%20-%20VOX_0.jpg" alt="Díaz Rodríguez, Leticia" />
  <button data-marca-id="1966340" data-marca-time="7226"></button>
</div>'''
LIST = '''
<a href="/videoteca/sesion/rueda-de-prensa-del-grupo-parlamentario-popular-134">x</a>
<time datetime="2026-12-01T10:00:00Z" class="datetime">x</time>
<a href="/videoteca/sesion/sesion-plenaria-ordinaria-374" hreflang="es">Sesión Plenaria Ordinaria</a>
<div><time datetime="2026-12-01T08:30:00Z" class="datetime">Lunes, 01, Diciembre, 2026 - 09:30</time></div>
<a href="/videoteca/sesion/sesion-plenaria-ordinaria-373" hreflang="es">Sesión Plenaria Ordinaria</a>
<div><time datetime="2026-11-24T08:30:00Z" class="datetime">x</time></div>'''


def get(url, timeout=60):
    if url == ev.INDEX_PAGE:
        return INDEX.encode()
    if url.endswith("IntervencionesCronologicamente__20261204050116.json"):
        return ("﻿" + json.dumps(ROWS)).encode("utf-8")
    if "/videoteca/sesiones?page=0" in url:
        return LIST.encode()
    if "/videoteca/sesiones?page=" in url:
        return b""
    if url.endswith("/videoteca/sesion/sesion-plenaria-ordinaria-374"):
        return SITTING.encode()
    raise AssertionError(url)


class Congreso(unittest.TestCase):
    def test_names_and_groups(self):
        self.assertEqual(ev.speaker("Armario González, Blanca (GVOX)"), ("Blanca Armario González", "Vox"))
        self.assertEqual(ev.speaker("Aagesen Muñoz, Sara"), ("Sara Aagesen Muñoz", ""))
        self.assertTrue(ev.same_person("Blanca Armario", "Armario González, Blanca (GVOX)"))
        self.assertFalse(ev.same_person("Blanca Armario", "Velasco Morillo, Elvira (GP)"))

    def test_the_index_is_read_once_a_day(self):
        calls = []
        with tempfile.TemporaryDirectory() as tmp:
            for _ in range(2):
                rows = ev.congreso_index(tmp, get=lambda u: calls.append(u) or get(u), today=datetime.date(2026, 12, 4))
            self.assertEqual(len(rows), 3)
            self.assertEqual(len(calls), 2)                      # the page and the file, once
            self.assertEqual(os.listdir(tmp), ["es-congreso-intervenciones-2026-12-04.json"])

    def test_a_deputy_by_name_and_day(self):
        with tempfile.TemporaryDirectory() as tmp:
            req = fc.es_floor({"text": "<@U0> clip Blanca Armario on 24 February, Congreso"}, None,
                              today=datetime.date(2026, 12, 4), get=get, cache_dir=tmp,
                              src={"es": {"edits": "trim-only", "logo": False, "language": "es",
                                          "credit": "Fuente: Congreso de los Diputados, {date}"}})
        self.assertEqual(req["kind"], "es-congreso")
        self.assertTrue(req["mp4"].endswith("_768229.mp4"))      # the longer of her two that day
        self.assertEqual((req["member"]["name"], req["member"]["party"]), ("Blanca Armario González", "Vox"))
        self.assertEqual(req["settings"]["edits"], "trim-only")
        self.assertIn("18:23 to 18:29", req["found"])
        self.assertIn("educación sexual integral", req["found"])
        self.assertEqual(req["settings"]["credit"], "Fuente: Congreso de los Diputados, 24 de febrero de 2026")
        self.assertEqual(req["settings"]["post_credit"], "Fuente: Congreso de los Diputados, 24 de febrero de 2026")

    def test_only_the_floor_sound_is_kept(self):
        import subprocess
        seen = []
        real = subprocess.run
        subprocess.run = lambda cmd, **kw: seen.append(cmd)
        try:
            ev.fetch_floor("https://x/a.mp4", "/tmp/out.mp4", "ffmpeg")
        finally:
            subprocess.run = real
        cmd = seen[0]
        self.assertEqual(cmd[cmd.index("-map") + 1], "0:v:0")
        self.assertIn("0:a:0", cmd)
        self.assertNotIn("0:a:1", cmd)                            # the interpretation track, never

    def test_mexico_is_not_spain(self):
        self.assertEqual(fc.named_country("clip Laura Hernández García, Canal del Congreso"), "mx")
        self.assertEqual(fc.named_country("clip her in the Congreso de la Unión, Mexico"), "mx")
        self.assertEqual(fc.named_country("clip Blanca Armario, Congreso"), "es")
        self.assertEqual(fc.named_country("clip Leticia Díaz, Cantabria"), "es-cb")


class Cantabria(unittest.TestCase):
    def test_marks_run_to_the_next_mark(self):
        # the page lists the marks again by person further down: each is kept once, where it first appears
        got = ev.cantabria_marks(SITTING)
        self.assertEqual([(k["name"], k["party"], k["at"], k["end"]) for k in got], [
            ("Natividad Pérez Salazar", "VOX", 805.0, 5427.0),
            ("Leticia Díaz Rodríguez", "VOX", 5427.0, 6108.0),
            ("Leticia Díaz Rodríguez", "VOX", 7226.0, None)])
        self.assertEqual(got[0]["mp4"], "https://videoteca.parlamento-cantabria.es/videosdownload/2026/12/1/8224.mp4")

    def test_the_days_plenary_only(self):
        self.assertEqual(ev.cantabria_sittings(datetime.date(2026, 12, 1), get),
                         [ev.CANTABRIA + "/videoteca/sesion/sesion-plenaria-ordinaria-374"])

    def test_a_deputy_by_name_and_day(self):
        req = fc.es_cb_floor({"text": "clip Leticia Díaz on 1 December, Cantabria"}, None,
                             today=datetime.date(2026, 12, 4), get=get,
                             src={"es-cb": {"credit": "Fuente: Parlamento de Cantabria", "language": "es"}})
        self.assertEqual(req["kind"], "es-cantabria")
        self.assertEqual((req["from_s"], req["to_s"]), (5422.0, 6111.0))  # the longer turn, a few seconds either side
        self.assertEqual(req["member"]["house"], "Parlamento de Cantabria")
        self.assertIn("2 turns that day", req["found"])
        with self.assertRaises(ValueError):
            fc.es_cb_floor({"text": "clip Leticia Díaz lately, Cantabria"}, None, today=datetime.date(2026, 12, 4),
                           get=get)


# -- Regions under Chris's override (shapes as served 4 December 2026) ----------------------

PEOPLE = {"data": {"list": {"people": [
    {"id": 2311, "givenname": "Víctor David ", "surname": "Alonso Monge", "displayname": "Alonso Monge, Víctor David"},
    {"id": 99, "givenname": "Ana", "surname": "Monge Ruiz", "displayname": "Monge Ruiz, Ana"}]}}}
PERSON = """
<a class="gallery_item" href="https://mediateca.ccyl.es:443/watch?id=MzA0NDNm"><img/></a>
<a href="https://mediateca.ccyl.es:443/watch?id=MzA0NDNm" class="h2"><span>Comisión de Economía y Hacienda - 082M</span></a>
<div style="margin-top:10px; font-size:12px">
            27/11/2026 09:53
<a href="#" ng-click="open_graphic(9989, $event)">2 Intervenciones, 15m. 24s.</a>
<a class="gallery_item" href="https://mediateca.ccyl.es:443/watch?id=MTg2NGEz"><img/></a>
<a href="https://mediateca.ccyl.es:443/watch?id=MTg2NGEz" class="h2"><span>Comisión de Agricultura - 077M</span></a>
            19/11/2026 10:25
<a href="#" ng-click="open_graphic(9983, $event)">1 Intervenciones</a>
"""
SPEAKER = {"id": 2311, "surname": "Alonso Monge", "givenname": "Víctor David", "politics": "Popular"}
MARKERS = {"data": {"list": {"markers": [
    {"markeable_type": "annotation", "tm_start": 633.1, "text": "Comienza la sesión"},
    {"markeable_type": "speech", "tm_start": 670.104, "tm_end": 1296.49, "duration": 626,
     "speaker": {"id": 674, "surname": "Vallejo Quevedo", "givenname": "María Paloma", "politics": "Popular"},
     "href": "https://mediateca.ccyl.es:443/watch?id=MzA0NDNm&start=670"},
    {"markeable_type": "speech", "tm_start": 1387.484, "tm_end": 1974.726, "duration": 587, "speaker": SPEAKER,
     "href": "https://mediateca.ccyl.es:443/watch?id=MzA0NDNm&start=1387"},
    {"markeable_type": "speech", "tm_start": 3000.0, "tm_end": 3100.0, "duration": 100, "speaker": SPEAKER,
     "href": "https://mediateca.ccyl.es:443/watch?id=MzA0NDNm&start=3000"}]}}}
WATCH = ('<source src="https://mediateca.ccyl.es:1943/vod/_definst/ccyl/archive/default/'
         'mp4:I09989PX-30443f9b-mp4_h264_720p_aac_stereo.mp4/playlist.m3u8">')

DAY = """<a href="/video/jornada/65364/">10:30 Pleno del Parlamento</a>
<a href="/video/jornada/65364/11397/"><img alt="Grabación 10:33"></a>
<a href="/video/jornada/65364/11398/"><img alt="Grabación 16:00"></a>"""
ACTIVIDAD = [{"hora": "10:33:07", "texto": "La señora presidenta"},
             {"hora": "10:40:11", "texto": "Ramírez Cubas, José Bruno"},
             {"hora": "10:41:00", "texto": "La señora presidenta"},
             {"hora": "10:41:38", "texto": "1.8 - 11L/PO/P-3202 si se adecúa la nueva oferta de FP, dirigida al Sr. consejero."},
             {"hora": "10:41:51", "texto": "Curbelo Curbelo, Casimiro"},
             {"hora": "10:44:29", "texto": "La señora presidenta"}]
RECORDING = """<script>var START_TIME = 37980;</script>
<a href="https://www.parcan.es/static/grabaciones_v2/I05428PX-2f46b024-mp4_h264_720p_aac_stereo.mp4">MP4</a>"""


def regional_get(url):
    pages = {
        "https://mediateca.ccyl.es/api/people.json?name=Monge&all=true&snapshoot=false": json.dumps(PEOPLE),
        "https://mediateca.ccyl.es/library/people/2311": PERSON,
        "https://mediateca.ccyl.es/library/people/99": "",
        "https://mediateca.ccyl.es/api/items/9989/markers.json": json.dumps(MARKERS),
        "https://mediateca.ccyl.es:443/watch?id=MzA0NDNm": WATCH,
        "https://www.parcan.es/video/archivo/2026/11/10/": DAY,
        "https://www.parcan.es/api2/grabaciones/actividad/11397/": json.dumps(ACTIVIDAD),
        "https://www.parcan.es/api2/grabaciones/actividad/11398/": "[]",
        "https://www.parcan.es/video/jornada/65364/11397/": RECORDING,
    }
    if url not in pages:
        raise AssertionError("not expected: " + url)
    return pages[url].encode("utf-8")


class Mediateca(unittest.TestCase):
    def test_the_persons_sittings_with_their_days(self):
        self.assertEqual(ev.mediateca_items(PERSON), [
            (9989, datetime.date(2026, 11, 27), "https://mediateca.ccyl.es:443/watch?id=MzA0NDNm"),
            (9983, datetime.date(2026, 11, 19), "https://mediateca.ccyl.es:443/watch?id=MTg2NGEz")])

    def test_only_the_persons_speeches(self):
        got = ev.mediateca_turns(MARKERS, 2311)
        self.assertEqual([(t["name"], t["party"], t["at"], t["end"]) for t in got],
                         [("Víctor David Alonso Monge", "Popular", 1387.484, 1974.726),
                          ("Víctor David Alonso Monge", "Popular", 3000.0, 3100.0)])
        self.assertEqual(got[0]["watch"], "https://mediateca.ccyl.es:443/watch?id=MzA0NDNm")

    def test_a_deputy_by_name_and_day(self):
        req = fc.es_reg_floor({"text": "clip Víctor Alonso Monge on 27 November, Castilla y León"}, None,
                              today=datetime.date(2026, 12, 4), get=regional_get, src={})
        self.assertEqual((req["kind"], req["country"]), ("es-regional", "es-cl"))
        self.assertAlmostEqual(req["from_s"], 1382.484)
        self.assertAlmostEqual(req["to_s"], 1977.726)
        self.assertTrue(req["mp4"].endswith("/playlist.m3u8"))
        self.assertEqual(req["member"]["house"], "Cortes de Castilla y León")
        self.assertIn("2 turns that day", req["found"])

    def test_regions_are_named_before_spain(self):
        self.assertEqual(fc.named_country("clip X on 2 December, Aragón"), "es-ar")
        self.assertEqual(fc.named_country("clip X on 2 December, La Rioja"), "es-ri")
        self.assertEqual(fc.named_country("clip X on 2 December, Andalucía"), "es-an")
        self.assertEqual(fc.named_country("clip X on 2 December, Canarias"), "es-cn")
        self.assertEqual(fc.named_country("clip X on 2 December, Castilla y León"), "es-cl")
        self.assertEqual(fc.named_country("clip X on 10 November, Asturias"), "es-as")
        self.assertEqual(fc.named_country("clip X on 10 November, Corts Valencianes"), "es-vc")

    def test_a_site_that_does_not_answer_is_left_alone(self):
        def refuse(url):
            raise OSError("timed out")
        with self.assertRaises(ValueError) as e:
            fc.es_reg_floor({"text": "clip Ana Pérez on 2 December, Andalucía"}, None,
                            today=datetime.date(2026, 12, 4), get=refuse, src={})
        self.assertIn("left it alone", str(e.exception))


class Canarias(unittest.TestCase):
    def test_turns_run_to_the_next_entry(self):
        self.assertEqual(ev.canarias_turns(ACTIVIDAD, "José Bruno Ramírez"),
                         [("José Bruno Ramírez Cubas", 38411, 38460)])
        self.assertEqual(ev.canarias_turns(ACTIVIDAD, "Casimiro Curbelo"),
                         [("Casimiro Curbelo Curbelo", 38511, 38669)])

    def test_a_deputy_by_name_and_day(self):
        req = fc.es_reg_floor({"text": "clip Casimiro Curbelo on 10 November, Canarias"}, None,
                              today=datetime.date(2026, 12, 4), get=regional_get, src={})
        self.assertEqual(req["country"], "es-cn")
        self.assertEqual((req["from_s"], req["to_s"]), (526.0, 692.0))   # 10:41:51 - 10:33:00, less 5; 10:44:29 plus 3
        self.assertTrue(req["mp4"].startswith("https://www.parcan.es/static/grabaciones_v2/"))


class Linked(unittest.TestCase):
    """Chambers cut from a link with the times (Chris, 4 December 2026: "Find alternatives for all the blocks")."""
    MADRID = "https://mediateca.asambleamadrid.es/watch?id=Y2FjM2Fk"
    IREKIA = "https://www.irekia.euskadi.eus/es/web_tv/27998-pleno-ordinario-2026"

    def get(self, url):
        pages = {self.MADRID: '<source src="https://streaming.asambleamadrid.es:443/vod/_definst/amadrid/archive/'
                              'legs013/mp4:I03920PX-6c73e3c1-mp4_h264_360p_aac_stereo.mp4/playlist.m3u8">',
                 self.IREKIA: '<video src="https://bideoak2.euskadi.eus/2026/12/03/news_114691/html5/SAR13_SDP.mp4">'}
        return pages[url].encode("utf-8")

    def test_two_times_into_the_recording(self):
        self.assertEqual(ev.linked("clip %s from 1:15:30 to 1:18:00" % self.IREKIA),
                         ("www.irekia.euskadi.eus", self.IREKIA, 4530.0, 4680.0))

    def test_a_player_link_carries_its_start(self):
        # Slack wraps links in <...> and escapes the ampersand
        got = ev.linked("<@U0CLE85KQEQ> clip <%s&amp;start=600> to 12:30" % self.MADRID)
        self.assertEqual(got, ("mediateca.asambleamadrid.es", self.MADRID, 600.0, 750.0))

    def test_other_links_are_not_ours(self):
        self.assertIsNone(ev.linked("clip https://www.youtube.com/watch?v=abc from 1:00 to 2:00"))
        with self.assertRaises(ValueError):
            ev.linked("clip %s please" % self.IREKIA)

    def test_madrid_and_the_basque_parliament(self):
        req = fc.es_link_floor({"text": "clip Rocío Monasterio %s from 10:00 to 12:30" % self.MADRID}, None,
                               get=self.get, src={})
        self.assertEqual((req["country"], req["member"]["house"], req["name"]),
                         ("es-md", "Asamblea de Madrid", "Rocío Monasterio"))
        self.assertTrue(req["mp4"].endswith("playlist.m3u8"))
        req = fc.es_link_floor({"text": "clip %s from 1:00:00 to 1:02:00" % self.IREKIA}, None, get=self.get, src={})
        self.assertEqual((req["country"], req["from_s"], req["to_s"]), ("es-pv", 3600.0, 3720.0))
        self.assertTrue(req["mp4"].endswith("SAR13_SDP.mp4"))

    def test_regional_members_are_deputies(self):
        from src import livewatch as lw
        self.assertEqual(lw.who_of({"name": "Álvaro Queipo", "party": "Popular",
                                    "house": "Junta General del Principado de Asturias"}), "Popular deputy Álvaro Queipo")
        self.assertEqual(ev.mediateca_turns({"data": {"list": {"markers": [
            {"markeable_type": "speech", "tm_start": 1.0, "tm_end": 2.0, "href": "",
             "speaker": {"id": 1, "givenname": "A", "surname": "B", "politics": "Grupo Parlamentario Popular"}}]}}},
            1)[0]["party"], "Popular")


if __name__ == "__main__":
    unittest.main()
