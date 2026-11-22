"""The Dominican Republic's Cámara de Diputados speeches (tools/do_chamber.py).
No network: tests/fixtures/do/debates/ holds the SIL's session listings and
page samples of two Debates transcripts and two Actas, read on 13 November
2026 (README.txt there)."""

import importlib.util
import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs, db  # noqa: E402
from src import drain  # noqa: E402
from src.http import FetchError  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "do", "debates")


def _load():
    spec = importlib.util.spec_from_file_location(
        "do_chamber", os.path.join(ROOT, "tools", "do_chamber.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


dc = _load()


def text(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as handle:
        return handle.read()


def text_more(name):
    with open(os.path.join(ROOT, "tests", "fixtures", "do", "debates-more", name), encoding="utf-8") as handle:
        return handle.read()


def listing(sid):
    with open(os.path.join(FIX, "documentos-{0}.json".format(sid)), encoding="utf-8") as handle:
        return json.load(handle)


DEBATES = """CÁMARA DE DIPUTADOS DE LA REPÚBLICA DOMINICANA
DEPARTAMENTO DE ELABORACIÓN DE ACTAS DE SESIONES
UNIDAD DE TRANSCRIPCIONES DE SESIONES DEL PLENO
DEBATES DE LA SESIÓN 17 DEL MIËRCOLES 28 DE OCTUBRE DE 2026

Página 9 de 94

Diputado presidente Alfredo Pacheco Os oria:  “Tiene la palabra la diputada.”.

Diputada Ydenia Doñé Tiburcio:  “Este Código Penal protege la vida desde la concepción y
rechazamos el aborto en todas sus formas”.

A viva voz…

Diputado vicepresidente Pedro Botello Solimán:
“Hablo como diputado sobre el presupuesto de obras públicas”.
"""

ACTA = """CÁMARA DE DIPUTADOS

ACTA NO. 43 DEL MIÉRCOLES NUEVE (09) DE JULIO DE 2025, PÁGINA NO. 131 DE 192

Votación 001
Sometida a votación la propuesta de modificación presentada por
el diputado Mateo Evangelista Espaillat T avárez, que dice:  “1.
Modificar el numeral 2)”, resultó:  APROBADA.

Mientras se votaba, el diputado presidente Alfredo Pacheco Osoria  dijo:  “Todas estas
modificaciones refuerzan el proyecto”.

En uso de su turno, el d iputado Miguel Ángel de los Santos Figueroa expres ó:  “Defendemos
el derecho a la vida desde la concepción, y no al aborto”.
"""


class PickTests(unittest.TestCase):
    def test_debates_are_preferred(self):
        self.assertEqual(dc.pick_document(listing(134550))[:2], ("debates", 266073))

    def test_acta_when_no_debates(self):
        self.assertEqual(dc.pick_document(listing(133427))[:2], ("acta", 233710))
        self.assertEqual(dc.pick_document(listing(131173))[:2], ("acta", 162418))

    def test_nothing_posted(self):
        self.assertIsNone(dc.pick_document({"results": [{"id": 1, "documento": "Sesión 3 del ..."}]}))


class SpeakerTests(unittest.TestCase):
    def test_split_label(self):
        self.assertEqual(dc.split_label("presidente Alfredo Pacheco Osoria"),
                         ("presidente", "Alfredo Pacheco Osoria"))
        self.assertEqual(dc.split_label("vicepresidenta en funciones de presidenta Dharuelly Leany "
                                        "D’Aza Caraballo")[1], "Dharuelly Leany D’Aza Caraballo")
        self.assertEqual(dc.split_label("Amado Antonio Díaz Jiménez"), ("", "Amado Antonio Díaz Jiménez"))

    def test_chair(self):
        self.assertTrue(dc.is_chair("presidente"))
        self.assertTrue(dc.is_chair("vicepresidenta en funciones de presidenta"))
        self.assertTrue(dc.is_chair("secretaria ad hoc"))
        self.assertFalse(dc.is_chair("vicepresidente"))
        self.assertFalse(dc.is_chair(""))

    def test_resolve_through_broken_spaces(self):
        members = [("cd/1", "Alfredo Pacheco Osoria", "PRM"),
                   ("cd/2", "Miguel Ángel de los Santos Figueroa", "FP")]
        self.assertEqual(dc.resolve("Alfredo Pacheco Os oria", members)[0], "cd/1")
        # A verb split by pypdf ('indi có') leaves a fragment on the name.
        self.assertEqual(dc.resolve("Miguel Angel de los Santos Figueroa indi", members)[0], "cd/2")
        self.assertIsNone(dc.resolve("Nadie Conocido", members))


class DebatesTests(unittest.TestCase):
    def test_fixture_session_17(self):
        turns = dc.debates_turns(text("debates-134550-266073.txt"))
        members = [t for t in turns if not dc.is_chair(t["office"])]
        self.assertEqual([t["name"] for t in members],
                         ["Sonia Núñez Espino", "Johanny Margarita Martínez Gómez"])
        self.assertTrue(members[0]["text"].startswith("En el día de hoy quiero agradecer"))
        self.assertFalse(any("Página" in t["text"] or "DEPARTAMENTO" in t["text"] for t in turns))

    def test_heading_on_its_own_line_and_viva_voz(self):
        turns = dc.debates_turns(DEBATES)
        self.assertEqual([t["name"] for t in turns],
                         ["Alfredo Pacheco Os oria", "Ydenia Doñé Tiburcio", "Pedro Botello Solimán"])
        self.assertIn("aborto en todas sus formas", turns[1]["text"])
        self.assertNotIn("viva voz", turns[1]["text"])
        self.assertEqual(turns[2]["text"], "Hablo como diputado sobre el presupuesto de obras públicas")


class ActaTests(unittest.TestCase):
    def test_fixtures(self):
        turns = dc.acta_turns(text("acta-133427-233710.txt"))
        self.assertEqual(len(turns), 2)
        self.assertTrue(all(dc.is_chair(t["office"]) for t in turns))
        self.assertTrue(turns[0]["text"].startswith("Todas es tas modificaciones"))
        self.assertEqual(len(dc.acta_turns(text("acta-131173-162418.txt"))), 1)

    def test_a_vote_quoting_a_modification_is_not_speech(self):
        turns = dc.acta_turns(ACTA)
        self.assertEqual([t["name"] for t in turns],
                         ["Alfredo Pacheco Osoria", "Miguel Ángel de los Santos Figueroa expres"])
        self.assertEqual(turns[1]["text"], "Defendemos el derecho a la vida desde la concepción, y no al aborto")

    def test_intros_without_article_or_with_a_phrase(self):
        # 17 November 2026: actas yielded ~9 contributions a sitting against
        # ~25 from Debates (tests/fixtures/do/debates-more/README.txt).
        turns = dc.acta_turns(text_more("acta-133427-233710.txt"))
        names = [t["name"] for t in turns if not dc.is_chair(t["office"])]
        for who in ("Gregorio Domínguez Domínguez", "Franklin Ramírez de los Santos",
                    "Charles Noel Mariotti Paz", "Rafael A ugusto Castillo Casado"):
            self.assertIn(who, names)
        self.assertTrue(len(names) >= 14)
        more = [t["name"] for t in dc.acta_turns(text_more("acta-133491-247434.txt")) if not dc.is_chair(t["office"])]
        self.assertEqual(more, ["Carmen Ligia Barceló González", "Liz Adriana Mieses Díaz", "Nelsa Shoraya Suárez Ariza"])

    def test_inline_forms(self):
        sample = ("PÁGINA 3 diputado Gregorio Domínguez Domínguez quien expuso lo tr anscrito a continuación : "
                  "“Hablo del aborto”. Luego la diputada Ana Pérez se manifestó como sigue: “Sí”. "
                  "FIRMANTES: Diputado Juan Uno Diputada Ana Dos: “firmado”.")
        got = [(t["name"], t["text"]) for t in dc.acta_turns(sample)]
        self.assertEqual(got, [("Gregorio Domínguez Domínguez", "Hablo del aborto"), ("Ana Pérez", "Sí")])


class FakeClient:
    def __init__(self, routes):
        self.routes, self.asked = routes, []

    def get_json(self, url, feed, slug, **kw):
        self.asked.append(url)
        for prefix, payload in self.routes.items():
            if url.startswith(prefix):
                return payload
        raise FetchError(url, "t", "t", 1, Exception("HTTP Error 404: Not Found"))

    def get_bytes(self, url, feed, slug, **kw):
        self.asked.append(url)
        self.archive = kw.get("archive")
        return b"%PDF-1.6 fake " + url.encode()


class RunTests(unittest.TestCase):
    def setUp(self):
        self._pdf = dc.pdf_text
        dc.pdf_text = lambda raw: DEBATES if b"266073" in raw else ACTA
        self.conn = db.init_db(sqlite3.connect(":memory:"))
        ins = "INSERT INTO do_sessions (session_id, number, date, period) VALUES (?,?,?,?)"
        self.conn.execute(ins, (134550, "00017-2026-SLO", "2026-10-28", "2024-2028"))
        self.conn.execute(ins, (131173, "00014-2022-SLO", "2022-10-11", "2020-2024"))
        self.conn.execute(ins, (134549, "00016-2026-SLO", "2026-10-21", "2024-2028"))
        self.conn.execute("INSERT INTO do_members (member_key, legislador_id, name, party) "
                          "VALUES ('cd/9', 9, 'Ydenia Doñé Tiburcio', 'PRM')")
        self.conn.execute("INSERT INTO do_members (member_key, legislador_id, name, party) "
                          "VALUES ('cd/7', 7, 'Miguel Ángel de los Santos Figueroa', 'FP')")
        api = "https://www.diputadosrd.gob.do/sil/api/sesion/documentos?page=1&id="
        self.client = FakeClient({api + "134550&": listing(134550), api + "131173&": listing(131173),
                                  api + "134549&": {"results": []}})

    def tearDown(self):
        dc.pdf_text = self._pdf

    def run_once(self, since="2026-10-23", until=None):
        run = cs.Run("do", self.conn, self.client, "2026-11-13", since, drain.Budget(600),
                     cs.load_taxonomies("do"), log=lambda *_a: None)
        run.until = until
        dc.speeches(run)
        return run

    def test_weekly_reads_and_stores_member_speech_on_our_ground(self):
        run = self.run_once()
        rows = self.conn.execute("SELECT speaker, party, person_id, doc_id, chamber, url, areas "
                                 "FROM do_speeches ORDER BY speech_id").fetchall()
        speakers = [r[0] for r in rows]
        self.assertIn("Ydenia Doñé Tiburcio", speakers)
        self.assertNotIn("Alfredo Pacheco Os oria", speakers)          # the chair
        self.assertNotIn("Pedro Botello Solimán", speakers)            # not on our ground
        row = [r for r in rows if r[0] == "Ydenia Doñé Tiburcio"][0]
        self.assertEqual(row[1:5], ("PRM", "cd/9", "cd/sesion/134550", "Cámara de Diputados"))
        self.assertTrue(row[5].endswith("documentoId=266073"))
        self.assertIn(1, json.loads(row[6]))
        self.assertFalse(self.client.archive)
        self.assertEqual(run.gaps, 0)

    def test_past_period_session_asks_its_period(self):
        self.run_once(since="2020-08-16", until="2024-08-15")
        asked = [u for u in self.client.asked if "id=131173" in u]
        self.assertTrue(asked[0].endswith("periodoId=2760"))
        self.assertFalse([u for u in self.client.asked if "134550" in u])
        rows = self.conn.execute("SELECT speaker, person_id FROM do_speeches").fetchall()
        self.assertEqual(rows, [("Miguel Ángel de los Santos Figueroa", "cd/7")])

    def test_a_read_sitting_is_not_fetched_again(self):
        self.run_once()
        n = len(self.client.asked)
        self.run_once()
        self.assertEqual([u for u in self.client.asked[n:] if "VerDocumento" in u], [])

    def test_a_sitting_with_no_transcript_is_not_a_gap(self):
        run = self.run_once()
        self.assertEqual(run.gaps, 0)
        self.assertIsNone(cs.read_state(self.conn, "do", "cd/sesion/134549")[1])

    def test_a_past_period_with_no_sittings_stored_is_a_gap(self):
        self.conn.execute("DELETE FROM do_sessions WHERE period='2020-2024'")
        run = self.run_once(since="2020-08-16", until="2024-08-15")
        self.assertEqual(run.gaps, 1)

    def test_a_reread_keeps_stored_speech_ids(self):
        # A newer reader finds a turn before one already stored: the stored
        # speech keeps its id, the new one gets another.
        self.run_once()
        before = dict(self.conn.execute("SELECT text, speech_id FROM do_speeches").fetchall())
        extra = DEBATES.replace("Diputada Ydenia", "Diputado Miguel Ángel de los Santos Figueroa:  "
                                "“Rechazamos el aborto siempre”.\n\nDiputada Ydenia", 1)
        reader, dc.READER = dc.READER, "do-test"
        dc.pdf_text = lambda raw: extra if b"266073" in raw else ACTA
        try:
            self.run_once()
        finally:
            dc.READER = reader
        after = dict(self.conn.execute("SELECT text, speech_id FROM do_speeches").fetchall())
        for text, sid in before.items():
            self.assertEqual(after[text], sid)
        self.assertEqual(len(set(after.values())), len(after))
        self.assertIn("Rechazamos el aborto siempre", after)


if __name__ == "__main__":
    unittest.main()
