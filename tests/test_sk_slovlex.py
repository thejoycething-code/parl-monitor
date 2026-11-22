"""Slovakia's bills at the Národná rada from Slov-Lex (tools/sk_slovlex.py,
21 October 2026, parity package 17). Fixtures: Slov-Lex's newest-materials
listing (four items) and the detail of LP/2026/326 as served that day.
No network; nothing here asks nrsr.sk."""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import sk_slovlex as sl  # noqa: E402
from src import db  # noqa: E402
from src import filter as filt  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "sk")
NEWEST = json.load(open(os.path.join(FIX, "slovlex-newest.json"), encoding="utf-8"))
DETAIL = json.load(open(os.path.join(FIX, "slovlex-LP-2026-326.json"), encoding="utf-8"))
IN_NRSR = {"legMaterialList": [{"cisloLegislativnehoMaterialu": "LP/2026/326", "typNazov": "Zákon",
                                "nazov": DETAIL["nazov"], "stadium": DETAIL["stadium"],
                                "zaciatokStadia": "2026-10-06"}]}


class FakeClient:
    def __init__(self, fail=False):
        self.asked, self.fail = [], fail

    def post_json(self, url, body, feed, slug, **kw):
        self.asked.append((url, body))
        if self.fail:
            raise sl.FetchError(url, feed, slug, 1, "refused")
        stage = json.loads(body).get("stadium")
        if stage == "ROKOVANIE_NRSR":
            return IN_NRSR
        if stage:
            return {"legMaterialList": []}
        return NEWEST

    def get_json(self, url, feed, slug, **kw):
        self.asked.append((url, None))
        return dict(DETAIL, vysledokNrSr={"hodnota": "SCHVALENY", "nazov": "schválený"},
                    vyhlasenyPodCislomList=[{"cislo": "312/2026 Z. z."}],
                    stadium={"hodnota": "VYHLASENE_V_ZBIERKE", "nazov": "Vyhlásené v Zbierke zákonov"})


def store():
    return db.init_db(db.connect(":memory:"))


def no_tax():
    return filt.Taxonomy(version="none", terms={}, exclusions=set())


class Records(unittest.TestCase):
    def test_an_mp_bill_carries_its_print(self):
        rec = sl.record(NEWEST["legMaterialList"][0])
        self.assertEqual((rec["lp"], rec["tlac"], rec["bill_key"]), ("LP/2026/545", "1262", "9/1262"))
        self.assertTrue(sl.wanted(rec))
        self.assertFalse(sl.wanted(sl.record(NEWEST["legMaterialList"][2])))      # an EU act in comments
        self.assertEqual(rec["url"], "https://www.slov-lex.sk/elegislativa/legislativne-procesy/SK/LP/2026/545")

    def test_a_government_bill_at_the_narodna_rada(self):
        rec = sl.record(DETAIL)
        self.assertEqual((rec["stage"], rec["stage_since"], rec["tlac"]), ("ROKOVANIE_NRSR", "2026-10-06", None))
        self.assertIsNone(rec["nrsr_result"])
        self.assertEqual(rec["promulgated"], "[]")


class Run(unittest.TestCase):
    def test_one_run_lists_the_stages_then_reads_the_unfinished(self):
        conn, client = store(), FakeClient()
        listed, details, gaps = sl.run(conn, client, "2026-10-21", no_tax(), log=lambda *a: None)
        self.assertEqual(gaps, 0)
        self.assertEqual(listed, 3)                       # 326 in the Národná rada, two MP bills
        self.assertTrue(all("slov-lex" in u for u, _b in client.asked))
        self.assertFalse(any("nrsr.sk" in u for u, _b in client.asked))
        row = conn.execute("SELECT stage, nrsr_result, promulgated FROM sk_slovlex WHERE lp='LP/2026/326'").fetchone()
        self.assertEqual(tuple(row), ("VYHLASENE_V_ZBIERKE", "schválený", '["312/2026 Z. z."]'))
        # Finished now: not read again.
        self.assertNotIn("LP/2026/326", sl.unfinished(conn))

    def test_a_refusal_is_one_gap(self):
        conn = store()
        listed, details, gaps = sl.run(conn, FakeClient(fail=True), "2026-10-21", no_tax(), log=lambda *a: None)
        self.assertEqual((listed, details, gaps), (0, 0, 1))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM gaps WHERE feed='sk-slovlex'").fetchone()[0], 1)

    def test_the_table_is_declared(self):
        self.assertIn("sk_slovlex", db.TABLES)


if __name__ == "__main__":
    unittest.main()
