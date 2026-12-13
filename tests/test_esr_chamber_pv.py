"""The Parlamento Vasco's and the Corts Valencianes' plenary transcripts (13 December 2026)."""
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]

from src import db, drain, es_regions_store, esr_diario  # noqa: E402
import esr_chamber as ch  # noqa: E402

with open(os.path.join(ROOT, "tests", "fixtures", "es_regions_q5", "pv-plenos.html"), encoding="utf-8") as fh:
    LIST = fh.read()

PV = """Bilkuraren hitzez hitzeko transkripzioaren behin-behineko argitalpena.
LEGEBILTZARBURUA (Bakartxo Tejeria Otermin): Egun on guztioi.
Gai-zerrendako lehenengo puntua: "Mistoa-Vox talde parlamentarioak egindako legez besteko
proposamena, emakumeen genitalen mutilazioa desagerrarazteari buruz".
AMAIA MARTÍNEZ GRISAL EÑA: Gracias. Hablamos de inmigración: la mutila-
ción genital es intolerable.
- 2 -
Publicación provisional de la transcripción literal de la sesión.
Y tenemos un dato: crece.
OSASUNEKO SAILBURUAK (Alberto Martínez Ruiz): Eskerrik asko.
LEGEBILTZARBURUA: Amaitu, mesedez.
JON HERNÁNDEZ HIDALGO : Egun on.""".splitlines()

VC = """SUMARI
La senyora presidenta de Les Corts Valencianes:
Té la paraula.
El senyor Muñoz Lladró:
Gracias, presidenta.
Número 114 \u00a6 26-11-2026
El senyor president del Consell ha dit una cosa.
La senyora vicepresidenta primera i consellera de Vivenda,\u0020
Ocupació, Joventut i Igualtat:
Señora Peris, menos hipocresía.""".splitlines()


class Turns(unittest.TestCase):
    def test_basque(self):
        turns = esr_diario.basque_turns(PV)
        self.assertEqual([(t["role"], t["speaker"]) for t in turns], [
            ("chair", "Bakartxo Tejeria Otermin"), ("member", "AMAIA MARTÍNEZ GRISAL EÑA"),
            ("government", "Alberto Martínez Ruiz"), ("chair", "LEGEBILTZARBURUA"),
            ("member", "JON HERNÁNDEZ HIDALGO")])
        self.assertIn("la mutilación genital", turns[1]["text"])
        self.assertTrue(turns[1]["text"].endswith("Y tenemos un dato: crece."))
        self.assertTrue(turns[1]["debate"].startswith("Mistoa-Vox talde"))

    def test_valencian_heads_in_ordinary_case(self):
        turns = esr_diario.valencian_turns(VC)
        self.assertEqual([(t["role"], t["speaker"]) for t in turns], [
            ("chair", "presidenta de Les Corts Valencianes"), ("member", "Muñoz Lladró"),
            ("government", "vicepresidenta primera i consellera de Vivenda, Ocupació, Joventut i Igualtat")])
        self.assertIn("ha dit una cosa", turns[1]["text"])


class Reader(unittest.TestCase):
    def run_reader(self, client, today="2026-12-13"):
        conn = es_regions_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))
        conn.execute("INSERT INTO esr_members (member_key, region, name, source, current) VALUES "
                     "('x', 'es-pv', 'Amaia Martínez Grisaleña', 'own', 1)")
        ctx = ch.Ctx(conn, client, ch.taxonomies(), today, drain.Budget(600), 9, log=lambda *_: None)
        ch.pais_vasco(ctx, sleep=lambda s: None)
        return conn, ctx

    def test_list(self):
        rows, complete = ch.parse_pv_list(LIST)
        self.assertEqual((len(rows), complete), (4, True))
        self.assertEqual(rows[0], ("pv:13-118", "2026-12-04", "https://www.legebiltzarra.eus/dok/restAPI/"
                                   "pvgune_descargar/default/5f2513fe-929c-43a6-8092-2b27c308a46e"))
        self.assertFalse(ch.parse_pv_list(LIST.replace("1 - 4 de 4", "1 - 4 de 60"))[1])

    def test_reads_each_transcript_once_and_asks_again_for_one_cut_short(self):
        asked = []

        class Client:
            def get_text(self, url, feed, slug, **kw):
                return LIST if "01.07.2026" in url else "<input id='P7_LEGISLATURA'>"

            def get_bytes(self, url, feed, slug, **kw):
                asked.append(slug)
                return b"%PDF-1.7 half" if len(asked) == 1 else b"%PDF-1.7 whole %%EOF"
        real, ch._pdf_lines = ch._pdf_lines, lambda raw: PV
        try:
            conn, ctx = self.run_reader(Client())
        finally:
            ch._pdf_lines = real
        self.assertEqual((ctx.docs, ctx.gaps, ctx.left), (4, 0, 0))
        self.assertEqual(asked[:2], ["pv-13-118"] * 2)
        self.assertEqual(len(asked), 5)
        rows = conn.execute("SELECT DISTINCT speaker, chamber FROM esr_speeches").fetchall()
        self.assertEqual(rows, [("Amaia Martínez Grisaleña", "pv")])      # the roster's spelling


if __name__ == "__main__":
    unittest.main()
