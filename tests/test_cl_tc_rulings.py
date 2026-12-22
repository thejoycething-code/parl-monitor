"""tools/cl_tc_rulings.py: Chile's Tribunal Constitucional judgment search."""

import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import cl_tc_rulings as t  # noqa: E402
from src import courts, db  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "courts", "cl_tc_bandeja.json")


class FakeClient:
    def __init__(self):
        self.posts = []

    def get_text(self, url, feed, slug, **kw):
        return "<html></html>"

    def post_json(self, url, body, feed, slug, headers=None, **kw):
        self.posts.append(json.loads(body))
        with open(FIX, encoding="utf-8") as fh:
            return json.load(fh)


class Tests(unittest.TestCase):
    def test_party_name_is_taken_out(self):
        got = t.no_party("Requerimiento de inaplicabilidad presentado por Ana Ejemplo Prueba, "
                         "respecto del artículo 12")
        self.assertEqual(got, "Requerimiento de inaplicabilidad respecto del artículo 12")

    def test_row(self):
        with open(FIX, encoding="utf-8") as fh:
            hit = json.load(fh)["results"][-1]
        row = t.row_from(hit)
        self.assertEqual(row["ruling_key"], "cl-tc:15664-24-INA")
        self.assertEqual(row["date"], "2025-04-24")
        self.assertNotIn("Ejemplo Prueba", row["title"] + row["summary"])
        self.assertTrue(row["url"].endswith("/tc/download/4?inlineifpossible=true"))
        self.assertEqual(row["formation"], "inaplicabilidad")

    def test_pull_stores_and_classifies(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        client = FakeClient()
        listed, new, ours, gaps = t.pull(conn, client, "2026-12-22", courts.load_taxonomy("cl"),
                                         log=lambda *a: None)
        self.assertEqual((listed, new, gaps), (2, 2, 0))
        self.assertEqual(len(client.posts), 1)          # fewer than a page: stops
        self.assertGreaterEqual(ours, 1)                # the gender identity law
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM cl_rulings").fetchone()[0], 2)


if __name__ == "__main__":
    unittest.main()
