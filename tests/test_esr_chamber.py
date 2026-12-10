"""Spain's regional parliaments: speaker turns from the Diarios (src/esr_diario.py) and the speeches
reader (tools/esr_chamber.py), on the samples scoped on 11 December 2026."""

import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import esr_chamber as ch  # noqa: E402
from src import db, drain, es_regions_store, esr_diario as d  # noqa: E402
from src.http import FetchError  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "es_regions_scope")


def text(name):
    with open(os.path.join(FIX, name), encoding="utf-8", errors="replace") as fh:
        return fh.read()


class Turns(unittest.TestCase):
    def roles(self, turns):
        out = {}
        for t in turns:
            out[t["role"]] = out.get(t["role"], 0) + 1
        return out

    def test_canarias_paragraphs(self):
        doc = json.loads(text("cn-transcripts.json"))[0]
        turns = d.turns([p["texto"] for p in doc["parrafos"]])
        member = [t for t in turns if t["role"] == "member"][0]
        self.assertEqual(member["speaker"], "CURBELO CURBELO")
        self.assertTrue(member["debate"].startswith("11L/PO/P-2717"))
        self.assertTrue(member["text"].startswith("Gracias, presidenta."))
        gov = [t for t in turns if t["role"] == "government"][0]
        self.assertEqual(gov["speaker"], "Machín Tavío")

    def test_andalucia_head_on_its_own_line(self):
        turns = d.turns(text("an-votes.txt").splitlines())
        self.assertEqual(turns[0]["role"], "chair")
        self.assertEqual(turns[1]["speaker"], "EXTREMERA LÓPEZ")
        self.assertTrue(turns[1]["text"].startswith("Sí, las he dicho."))
        self.assertEqual(d.first_date(text("an-votes.txt")), "2026-11-26")

    def test_house_variations(self):
        ar = d.turns(text("ar-votes.txt").splitlines())
        self.assertIn("TABANERA ASENSIO", [t["speaker"] for t in ar])
        ri = d.turns(text("ri-votes.txt").splitlines())
        self.assertIn("COTELO BALMASEDA", [t["speaker"] for t in ri if t["role"] == "member"])
        cb = d.turns(text("cb-speeches.txt").splitlines())
        self.assertEqual(self.roles(cb).get("government"), 3)
        self.assertIn("PÉREZ SALAZAR", [t["speaker"] for t in cb])
        cm = d.turns(text("cm-votes.txt").splitlines())
        self.assertEqual(cm[0]["speaker"], "Pablo Bellido Acevedo")
        self.assertEqual(cm[0]["role"], "chair")

    def test_prose_is_not_a_turn(self):
        self.assertEqual(d.turns(["El señor Moreno Moya ha hablado por usted."]), [])


class Reader(unittest.TestCase):
    def setUp(self):
        self.conn = es_regions_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))

    def ctx(self, client, max_docs=10):
        return ch.Ctx(self.conn, client, ch.taxonomies(), "2026-12-11", drain.Budget(600), max_docs,
                      log=lambda *a: None)

    def test_canarias_stores_on_our_ground_only_and_never_twice(self):
        doc = json.loads(text("cn-transcripts.json"))[0]
        doc["parrafos"].append({"orden": 9, "n_linea": 9999, "texto": "La señora GONZÁLEZ PÉREZ: Pedimos "
                                "que el aborto no se financie con fondos públicos y que se proteja la vida del "
                                "no nacido."})

        class Client:
            asked = 0

            def get_json(self, url, feed, slug, timeout=None):
                Client.asked += 1
                return [doc]
        c = self.ctx(Client())
        ch.canarias(c)
        self.assertEqual(c.docs, 1)
        rows = self.conn.execute("SELECT speaker, chamber, role FROM esr_speeches").fetchall()
        self.assertIn(("GONZÁLEZ PÉREZ", "cn", "member"), rows)
        self.assertNotIn("chair", [r[2] for r in rows])
        again = self.ctx(Client())
        ch.canarias(again)
        self.assertEqual(again.docs, 0)

    def test_lists(self):
        an = ch.parse_an_list(text("an-transcripts.html"))
        self.assertEqual(an[0], ("an:diario-207994", ch.AN_BASE + "pdf.do?tipodoc=diario&id=207994"))
        ar = ch.parse_ar_list(text("ar-transcripts.html"))
        self.assertTrue(ar[0][0].startswith("ar:DSCA_7_Pleno_2026-06-11"))
        self.assertNotIn("\\\\", ar[0][1])
        rows = [("20250101000000", "https://www.parlamentodegalicia.es/sitios/web/BibliotecaDiarioSesions/D120036.pdf"),
                ("20260101000000", "https://www.parlamentodegalicia.es/sitios/web/BibliotecaDiarioSesions/D120036.pdf"),
                ("20260101000000", "https://www.parlamentodegalicia.es/sitios/web/BibliotecaDiarioSesions/D120105.pdf")]
        ga = ch.ga_items(rows)
        self.assertEqual([x[0] for x in ga], ["ga:D120105", "ga:D120036"])
        self.assertTrue(ga[1][1].startswith("https://web.archive.org/web/20260101000000id_/"))

    def test_castilla_la_mancha_stops_after_three_missing(self):
        class Client:
            asked = []

            def get_bytes(self, url, feed, slug):
                Client.asked.append(url)
                raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")
        c = self.ctx(Client())
        ch.castilla_la_mancha(c)
        self.assertEqual(len(Client.asked), 3)
        self.assertEqual(c.gaps, 0)


if __name__ == "__main__":
    unittest.main()
