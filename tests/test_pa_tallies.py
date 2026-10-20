"""Panama's plenary tallies from Legispan's actas (tools/pa_tallies.py,
20 October 2026). Fixture: one record of Legispan's plenary search as
answered live, the acta of 19 August 2026 with its transcript cut to three
tallies (tests/fixtures/pa_tallies/plenary-p1.json). No network."""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, latam, pa_store  # noqa: E402
import pa_tallies as pt  # noqa: E402

with open(os.path.join(ROOT, "tests", "fixtures", "pa_tallies", "plenary-p1.json"), encoding="utf-8") as fh:
    PAGE = json.load(fh)


class Client:
    def __init__(self):
        self.asked = []

    def get_json(self, url, feed, slug, **kw):
        self.asked.append(url)
        return PAGE if "page=1&" in url else {"data": []}


class ParseTests(unittest.TestCase):
    def test_tallies(self):
        got = pt.tallies(PAGE["data"][0]["original"]["content"])
        self.assertEqual([(t["favor"], t["contra"], t["proyecto"], t["stage"]) for t in got],
                         [(37, 0, 553, "tercer"), (40, 0, 561, "tercer"), (41, 0, 373, "tercer")])

    def test_records(self):
        (rid, title, date, pdf, content), = pt.records(PAGE)
        self.assertEqual((title, date), ("2026_8_19_A_PLENO", "2026-08-19"))
        self.assertTrue(pdf.endswith("2026_8_19_A_PLENO.pdf"))


class PullTests(unittest.TestCase):
    def test_pull_store_and_edition(self):
        conn = db.init_db(db.connect(":memory:"))
        pa_store.ensure_schema(conn)
        conn.execute("INSERT INTO pa_bills (ficha, term, proyecto, title, areas, tier) VALUES "
                     "(9001, '2024-2029', 553, 'Que protege a la familia', '[7]', 1)")
        conn.commit()
        read, stored, gaps = pt.pull(conn, Client(), "2026-10-20", log=lambda *a: None)
        self.assertEqual((read, stored, gaps), (1, 3, 0))
        row = conn.execute("SELECT favor, contra, proyecto, ficha FROM pa_tallies WHERE seq=1").fetchone()
        self.assertEqual(tuple(row), (37, 0, 553, 9001))
        items = [i for i in latam.items_pa_tallies(conn, "2026-08-01", "2026-08-31", set())]
        self.assertEqual(len(items), 1)
        self.assertTrue(items[0]["title"].startswith("Proyecto de Ley 553 (tercer debate)"))
        # A second run re-reads the month under the newest acta, idempotently.
        pt.pull(conn, Client(), "2026-10-27", log=lambda *a: None)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM pa_tallies").fetchone()[0], 3)


if __name__ == "__main__":
    unittest.main()
