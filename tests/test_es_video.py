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


if __name__ == "__main__":
    unittest.main()
