"""What a vote was ON, for the vote-verdict judge (src/vote_context.py;
23 October 2026: Chris, "Build 2 now"). Small in-memory stores; no network,
no AI."""

import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import vote_context as vc  # noqa: E402
from src import vote_verdicts as vv  # noqa: E402


def store():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript("""
      CREATE TABLE amendment_text (cc TEXT, division_key TEXT, texts TEXT, PRIMARY KEY (cc, division_key));
      CREATE TABLE nl_zaken (zaak_nummer TEXT PRIMARY KEY, soort TEXT, titel TEXT, onderwerp TEXT,
                             kabinetsappreciatie TEXT);
      CREATE TABLE us_bills (bill_key TEXT PRIMARY KEY, title TEXT, policy_area TEXT, summary TEXT);
      CREATE TABLE us_divisions (division_key TEXT PRIMARY KEY, amendment_num TEXT, amendment_author TEXT,
                                 legis_num TEXT);
      CREATE TABLE gt_initiatives (numero TEXT PRIMARY KEY, resumen TEXT);
      CREATE TABLE au_bills (bill_id TEXT PRIMARY KEY, title TEXT, last_stage TEXT);
      CREATE TABLE es_initiatives (initiative_key TEXT PRIMARY KEY, tipo TEXT, objeto TEXT, autor TEXT);
    """)
    conn.execute("INSERT INTO amendment_text VALUES ('nl', '2024Z01234', ?)", (json.dumps(
        [{"label": "motie 2024D05678", "purpose": "verzoekt de regering, de abortusgrens niet te verruimen"}]),))
    conn.execute("INSERT INTO nl_zaken VALUES ('2024Z01234', 'Motie', 'Abortuswet', "
                 "'Motie van het lid Bikker over de abortusgrens', 'Ontraden')")
    conn.execute("INSERT INTO us_bills VALUES ('119/hr/7', 'No Taxpayer Funding for Abortion Act', "
                 "'Health', 'This bill prohibits the use of federal funds for abortion.')")
    conn.execute("INSERT INTO us_divisions VALUES ('house-119-1-30', NULL, 'Rep. Smith', 'H R 7')")
    conn.execute("INSERT INTO gt_initiatives VALUES ('4712', 'Ley de donación y trasplante de órganos.')")
    conn.execute("INSERT INTO au_bills VALUES ('r7000', 'Online Safety Bill 2021', 'passed')")
    conn.execute("INSERT INTO es_initiatives VALUES ('162/000123', 'Proposición no de Ley', "
                 "'Relativa a la protección de los menores en el entorno digital.', 'Grupo Popular')")
    return conn


NL = {"key": "b-1", "zaak_nummer": "2024Z01234", "question": "Motie: Motie van het lid Bikker over de abortusgrens",
      "subject": '["Abortuswet"]', "areas": "[1]"}
US = {"key": "house-119-1-30", "bill_key": "119/hr/7", "question": "On Passage: H R 7", "subject": "H R 7",
      "areas": "[1]"}
GT = {"key": "gt-1", "iniciativa": "4712",
      "question": "APROBACIÓN DEL PREÁMBULO DEL PROYECTO DE DECRETO QUE DISPONE APROBAR LA INICIATIVA DE LEY 4712",
      "subject": None, "areas": "[1]"}


class TextKeyTests(unittest.TestCase):
    def test_the_dutch_text_is_found_by_its_zaak_not_its_besluit(self):
        conn = store()
        self.assertEqual(vc.text_key("nl", NL), "2024Z01234")
        self.assertEqual(vc.text_key("pl", {"key": "pl-1", "zaak_nummer": "x"}), "pl-1")
        got = vv.amendment_texts(conn, "nl", NL)
        self.assertIn("de abortusgrens niet te verruimen", got)
        self.assertTrue(vv.inputs_hash(conn, "nl", NL, {}, None).startswith("t"))


class ContextTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()

    def test_the_us_bill_summary_and_the_amendment_sponsor(self):
        ctx = vc.context(self.conn, "us", US)
        labels = [a for a, _ in ctx["lines"]]
        self.assertIn("the bill's summary (Congressional Research Service)", labels)
        self.assertEqual(ctx["mover"], "Rep. Smith")
        self.assertIn("No Taxpayer Funding for Abortion Act", ctx["lines"][0][1])

    def test_the_dutch_appraisal_and_mover(self):
        ctx = vc.context(self.conn, "nl", NL)
        self.assertEqual(dict(ctx["lines"])["the cabinet's appraisal (kabinetsappreciatie)"], "Ontraden")
        self.assertEqual(ctx["mover"], "Bikker")
        self.assertNotIn("title", dict(ctx["lines"]))         # 'Abortuswet' is already the subject

    def test_guatemala_and_australia_and_spain(self):
        self.assertIn("donación y trasplante", vc.context(self.conn, "gt", GT)["lines"][0][1])
        au = {"key": "senate-1", "bill_ids": '["r7000"]', "question": "The question is that ...",
              "subject": "BILLS"}
        self.assertEqual(vc.context(self.conn, "au", au)["lines"], [("bill r7000", "Online Safety Bill 2021")])
        es = {"key": "es-1", "initiative_key": "162/000123", "subject": "Proposiciones no de Ley.",
              "question": "Proposición no de Ley del Grupo Parlamentario Popular. Punto 14."}
        ctx = vc.context(self.conn, "es", es)
        self.assertIn("entorno digital", ctx["lines"][0][1])
        self.assertEqual(ctx["mover"], "Grupo Popular")

    def test_nothing_new_or_no_table_is_none(self):
        self.assertIsNone(vc.context(self.conn, "eu", {"key": "x", "question": "q"}))
        self.assertIsNone(vc.context(self.conn, "pl", {"key": "x", "process_keys": '["10/1"]'}))
        self.assertIsNone(vc.context(self.conn, "gt", dict(GT, iniciativa="9999")))
        self.assertIsNone(vc.context(None, "us", US))

    def test_the_hash_moves_only_when_there_is_context(self):
        bare = dict(GT, iniciativa=None)
        h1 = vv.inputs_hash(self.conn, "gt", bare, {}, None)
        h2 = vv.inputs_hash(self.conn, "gt", GT, {}, None)
        self.assertNotEqual(h1, h2)
        self.assertTrue(h2.startswith("n"))                   # a summary is not amendment text


class EffectTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        self.src = vv.source("us")

    def test_each_kind_says_what_the_lobbies_do(self):
        ctx = vc.context(self.conn, "us", US)
        final = vc.effect(self.src, US, "final", ctx)
        self.assertTrue(final.startswith("A YES (Yea) vote passes or adopts"))
        self.assertIn("No Taxpayer Funding for Abortion Act", final)
        self.assertIn("a NO (Nay) vote rejects it", final)
        self.assertIn("REJECTS", vc.effect(self.src, US, "reject", ctx))
        amend = vc.effect(self.src, dict(US, question="On Agreeing to the Amendment 12"), "amendment", ctx)
        self.assertIn("adopts amendment 12 (moved by Rep. Smith)", amend)
        self.assertIn("leaves the text as it stood", amend)
        self.assertIn("does not name the kind of vote", vc.effect(self.src, US, "other", None))

    def test_point_and_article_labels(self):
        self.assertEqual(vc._part({"question": "Votación separada por puntos. Punto 14."}), "point 14")
        self.assertEqual(vc._part({"question": "Articolo 9 - Votazione Articolo 9"}), "article 9")
        self.assertEqual(vc._part({"question": "poprawka 23"}), "amendment 23")
        self.assertIsNone(vc._part({"question": "Rückweisungsantrag"}))


if __name__ == "__main__":
    unittest.main()
