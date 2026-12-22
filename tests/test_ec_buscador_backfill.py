"""tools/ec_buscador_backfill.py: Ecuador's Constitutional Court register."""

import importlib.util
import json
import os
import sqlite3
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("ec_buscador_backfill",
                                              os.path.join(ROOT, "tools", "ec_buscador_backfill.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

from src import courts, db  # noqa: E402


def fixture():
    with open(os.path.join(ROOT, "tests", "fixtures", "courts", "ec_buscador_aborto.json"),
              encoding="utf-8") as fh:
        return json.load(fh)


class FakeClient:
    def __init__(self, pages):
        self.pages = pages
        self.calls = []

    def post_json(self, url, body, feed, slug, headers=None, timeout=None, archive=True):
        self.calls.append(slug)
        return self.pages.get(slug, {"totalFilas": 0, "dato": []})


class RowTests(unittest.TestCase):
    def test_rows(self):
        rows = [mod.row_from(x) for x in fixture()["dato"]]
        first = rows[0]
        self.assertEqual(first["ruling_key"], "ec:34-19-IN/21")
        self.assertEqual(first["date"], "2021-04-28")
        self.assertTrue(first["url"].startswith(mod.PDF))
        old = rows[-1]
        self.assertEqual(old["ruling_key"], "ec:001-12-SIN-CC")
        self.assertTrue(old["date"].startswith("2012-"))

    def test_body_is_packed_params(self):
        import base64
        import urllib.parse
        packed = json.loads(mod.body_for("la", 3))["dato"]
        params = json.loads(urllib.parse.unquote(base64.b64decode(packed).decode()))
        self.assertEqual(params["textoSentencia"], "la")
        self.assertEqual(params["paginacion"]["page"], 3)


class PullTests(unittest.TestCase):
    def test_held_rows_left_alone_and_abortion_ruling_on_ground(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        tax = courts.load_taxonomy("ec")
        held = {"ruling_key": "ec:4-19-OP/19", "court": mod.COURT, "kind": "ruling",
                "case_no": "4-19-OP/19", "date": "2019-07-01", "title": "WordPress summary",
                "summary": "keep me", "decision": None, "formation": None, "url": "u",
                "source": "corteconstitucional.gob.ec wp/v2 posts"}
        courts.upsert(conn, "ec", held, tax, "2026-12-21")
        page = fixture()
        page["totalFilas"] = len(page["dato"])
        client = FakeClient({"la-p1": page, "de-p1": page})
        seen, new, ours, gaps = mod.pull(conn, client, "2026-12-22", tax, log=lambda *a: None)
        self.assertEqual((seen, new, gaps), (5, 4, 0))
        self.assertGreaterEqual(ours, 1)
        self.assertEqual(conn.execute("SELECT summary FROM ec_rulings WHERE ruling_key="
                                      "'ec:4-19-OP/19'").fetchone()[0], "keep me")
        areas = conn.execute("SELECT areas FROM ec_rulings WHERE ruling_key='ec:34-19-IN/21'"
                             ).fetchone()[0]
        self.assertIn(1, json.loads(areas))
        self.assertEqual(client.calls, ["la-p1", "de-p1"])


if __name__ == "__main__":
    unittest.main()
