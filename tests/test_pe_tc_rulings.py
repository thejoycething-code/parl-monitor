"""tools/pe_tc_rulings.py: Peru's Constitutional Tribunal judgments."""

import importlib.util
import json
import os
import sqlite3
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("pe_tc_rulings",
                                              os.path.join(ROOT, "tools", "pe_tc_rulings.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

from src import courts, db  # noqa: E402


def fixture():
    with open(os.path.join(ROOT, "tests", "fixtures", "courts", "pe_tc_busqueda.json"),
              encoding="utf-8") as fh:
        return json.load(fh)


class FakeClient:
    def __init__(self, pages):
        self.pages = pages
        self.urls = []

    def get_json(self, url, feed, slug, timeout=None, archive=True):
        self.urls.append(url)
        return self.pages.get(url, {"data": [], "pagination": {"num_pages": 0}})


class TermTests(unittest.TestCase):
    def test_terms_for_peru(self):
        terms = mod.search_terms()
        self.assertIn("aborto", terms)
        self.assertIn("eutanasia", terms)
        self.assertNotIn("Ley Orgánica 2/2010", terms)      # Spain only
        self.assertTrue(all("*" not in t and len(t) >= mod.MIN_TERM for t in terms))


class RowTests(unittest.TestCase):
    def test_row(self):
        row = mod.row_from(fixture()["data"][2])
        self.assertEqual(row["ruling_key"], "pe-tc:01739-2018-aa-676-2020")
        self.assertEqual(row["case_no"], "01739-2018-AA")
        self.assertEqual(row["date"], "2020-11-11")
        self.assertTrue(row["title"].startswith("Expediente 01739-2018-AA (676/2020)"))
        self.assertTrue(row["url"].startswith("https://tc.gob.pe/jurisprudencia/"))
        self.assertNotIn("demandante", json.dumps(row))


class PullTests(unittest.TestCase):
    def test_same_sex_marriage_rulings_on_ground_and_paging_stops(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        tax = courts.load_taxonomy("pe")
        client = FakeClient({mod.url_for("matrimonio igualitario", 1): fixture()})
        seen, new, ours, gaps = mod.pull(conn, client, "2026-12-22", tax,
                                         ["matrimonio igualitario"], log=lambda *a: None)
        self.assertEqual((seen, new, gaps), (3, 3, 0))
        self.assertEqual(ours, 3)
        self.assertEqual(len(client.urls), 1)


    def test_budget_stops_before_next_term(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        tax = courts.load_taxonomy("pe")
        ticks = iter([0, 0, 1000])
        client = FakeClient({mod.url_for("matrimonio igualitario", 1): fixture()})
        seen, new, ours, gaps = mod.pull(conn, client, "2026-12-22", tax,
                                         ["matrimonio igualitario", "aborto"], log=lambda *a: None,
                                         budget=600, clock=lambda: next(ticks))
        self.assertEqual((seen, gaps), (3, 1))
        self.assertEqual(len(client.urls), 1)

    def test_weekly_step_wired(self):
        with open(os.path.join(ROOT, "jobs", "pe-weekly.sh"), encoding="utf-8") as fh:
            self.assertIn("tools/pe_tc_rulings.py --weekly --budget-seconds", fh.read())


if __name__ == "__main__":
    unittest.main()
