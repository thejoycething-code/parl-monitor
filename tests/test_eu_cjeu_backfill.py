"""EU Court of Justice judgments from CELLAR (16 December 2026). No network."""

import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import eu_cjeu_backfill as cj  # noqa: E402
from src import db  # noqa: E402

COMAN = ("Judgment of the Court (Grand Chamber) of 5 June 2018.#Relu Adrian Coman and Others v "
         "Inspectoratul General pentru Imigrări.#Request for a preliminary ruling from the "
         "Curtea Constituţională.#Reference for a preliminary ruling — Citizenship of the "
         "Union — Directive 2004/38/EC — Same-sex marriage — Concept of ‘spouse’.#Case C-673/16.")
TACHO = ("Judgment of the Court (Eighth Chamber) of 7 February 2019.#NK.#Request for a preliminary "
         "ruling.#Reference for a preliminary ruling — Transport — Tachograph.#Case C-231/18.")
REPLY = {"results": {"bindings": [
    {"celex": {"value": "62016CJ0673"}, "date": {"value": "2018-06-05"}, "title": {"value": COMAN}},
    {"celex": {"value": "62018CJ0231"}, "date": {"value": "2019-02-07"}, "title": {"value": TACHO}}]}}


class Client:
    def __init__(self):
        self.urls = []

    def get_bytes(self, url, feed, slug, archive=True):
        self.urls.append(url)
        return json.dumps(REPLY).encode()


class CjeuTests(unittest.TestCase):
    def test_parts_give_parties_case_and_keyword_chain(self):
        name, kw = cj.parts(COMAN)
        self.assertEqual(name, "Relu Adrian Coman and Others v Inspectoratul General pentru "
                               "Imigrări (Case C-673/16)")
        self.assertTrue(kw.startswith("Reference for a preliminary ruling"))
        self.assertIn("Same-sex marriage", kw)

    def test_only_judgments_on_our_ground_are_stored_once(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        read, stored, gaps = cj.run(conn, Client(), [2018], "2026-12-16", log=lambda *a: None)
        self.assertEqual((read, stored, gaps), (2, 1, []))
        row = conn.execute("SELECT item_id, doc_type, date, url FROM eu_judgments").fetchone()
        self.assertEqual(tuple(row), ("CJEU:62016CJ0673", "CJEU judgment", "2018-06-05",
                                      "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:62016CJ0673"))
        cj.run(conn, Client(), [2018], "2026-12-17", log=lambda *a: None)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM eu_judgments").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
