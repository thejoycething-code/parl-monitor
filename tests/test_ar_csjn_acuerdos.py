"""tools/ar_csjn_acuerdos.py: the Argentine Supreme Court's sitting days."""

import importlib.util
import json
import os
import sqlite3
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("ar_csjn_acuerdos",
                                              os.path.join(ROOT, "tools", "ar_csjn_acuerdos.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
FIX = os.path.join(ROOT, "tests", "fixtures", "courts")


def load(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as fh:
        return json.load(fh)


class Fake:
    """A client answering from fixtures; records what it was asked."""

    def __init__(self, sumarios=None):
        self.asked = []
        self.page = load("ar_acuerdo_2015-03-10_page0.json")
        self.sumarios = sumarios or []

    def get_text(self, url, *a, **kw):
        self.asked.append(url)
        return "<html></html>"

    def get_json(self, url, *a, **kw):
        self.asked.append(url)
        if "paginarFallos" in url:
            doc = dict(self.page)
            doc["TotalRecordCount"] = len(self.page["Records"])
            return doc if url.endswith("=0") else {"Result": "OK", "Records": [], "TotalRecordCount": 10}
        if "getSumariosAnalisis" in url:
            return self.sumarios
        raise AssertionError(url)


class Tests(unittest.TestCase):
    def test_days_newest_first_inside_the_window(self):
        days = load("ar_acuerdo_days.json")
        self.assertEqual(mod.days_between(days, "2015-02-05", "2026-12-10"),
                         ["10/12/2026", "03/12/2026", "19/02/2015", "10/02/2015"])

    def test_rows_keep_the_weekly_key_and_subject(self):
        rows = mod.rows_of(load("ar_acuerdo_2015-03-10_page0.json"))
        self.assertEqual(len(rows), 10)
        r = rows[0]
        self.assertEqual(r["ruling_key"], "ar:7198381")
        self.assertEqual((r["id_analisis"], r["date"], r["formation"]), ("719838", "2015-03-10", "Penal"))
        self.assertEqual(r["source"], mod.SOURCE)
        self.assertIn("MINISTERIO DE RELACIONES EXTERIORES", r["title"])

    def test_read_day_sets_the_session_first(self):
        c = Fake()
        rows, total = mod.read_day(c, "10/03/2015")
        self.assertTrue(c.asked[0].endswith("consultaAcuerdo.html?fecha=10/03/2015"))
        self.assertEqual((len(rows), total), (10, 10))

    def test_summary_of_the_sumarios(self):
        s = mod.summary_of(load("ar_sumarios_837841.json"))
        self.assertTrue(s.startswith("COMPETENCIA - ACCIONES COLECTIVAS"))
        self.assertNotIn("<p>", s)
        self.assertEqual(s.count(" | "), 2)
        self.assertIsNone(mod.summary_of([]))

    def test_routine_rulings_are_never_looked_at(self):
        tax = mod.courts.load_taxonomy("ar")
        rows = mod.rows_of(load("ar_acuerdo_2015-03-10_page0.json"))
        self.assertFalse(any(mod.maybe_ours(tax, r) for r in rows))

    def test_a_ruling_on_our_ground_is_stored_with_its_summary(self):
        tax = mod.courts.load_taxonomy("ar")
        row = mod.rows_of(load("ar_acuerdo_2015-03-10_page0.json"))[0]
        row["title"] = "F., A. L. s/ medida autosatisfactiva (aborto no punible)"
        self.assertTrue(mod.maybe_ours(tax, row))

    def test_procedural_subjects_need_a_strong_match(self):
        row = {"formation": "Penal"}
        self.assertFalse(mod.keep(row, [12], 2))
        self.assertTrue(mod.keep(row, [12], 1))
        self.assertFalse(mod.keep({"formation": "Competencia"}, [5], 2))
        self.assertTrue(mod.keep({"formation": "Civil - Comercial"}, [7], 2))
        self.assertFalse(mod.keep({"formation": "Civil - Comercial"}, [11], 1))

    def test_a_failed_day_is_tried_once_more(self):
        c = Fake()
        calls = {"n": 0}
        real = c.get_json

        def flaky(url, *a, **kw):
            if "paginarFallos" in url and calls["n"] == 0:
                calls["n"] += 1
                raise mod.FetchError(url, "ar-courts", "p", 3, "timed out")
            return real(url, *a, **kw)
        c.get_json = flaky
        slept = []
        rows, total = mod.read_day_twice(c, "10/03/2015", sleep=slept.append)
        self.assertEqual((len(rows), slept), (10, [mod.RETRY_PAUSE]))

    def test_budget(self):
        t = [0.0]
        b = mod.Budget(10, clock=lambda: t[0])
        self.assertFalse(b.spent())
        t[0] = 11
        self.assertTrue(b.spent())
        self.assertFalse(mod.Budget(0).spent())


if __name__ == "__main__":
    unittest.main()
