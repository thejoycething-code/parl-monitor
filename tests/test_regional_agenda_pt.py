"""Portugal's autonomous regions' forward agendas (src/regional_agendas/pt.py)
on a trimmed live capture of 21 October 2026 (tests/fixtures/regional_agenda/
pt/: agenda.alra.pt, the Azores Assembly's plenary agenda). No network."""
import datetime
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import regional_agenda as ra  # noqa: E402
from src.regional_agendas import pt  # noqa: E402
from tests.test_regional_agenda import FakeClient, load_fixture, store  # noqa: E402


def fx():
    return load_fixture("pt", "acores-agenda.html.gz")


def ctx(today, days=56):
    until = (datetime.date.fromisoformat(today) + datetime.timedelta(days=days)).isoformat()
    return ra.Ctx(today, until, log=lambda *a: None)


class ParsersTest(unittest.TestCase):
    def test_period_dates(self):
        self.assertEqual(pt.period_dates("20 a 23/10/2026"), ("2026-10-20", "2026-10-23"))
        self.assertEqual(pt.period_dates("28/10 a 2/11/2026"), ("2026-10-28", "2026-11-02"))
        self.assertEqual(pt.period_dates("30/12 a 2/1/2027"), ("2026-12-30", "2027-01-02"))
        self.assertEqual(pt.period_dates("5/11/2026"), ("2026-11-05", "2026-11-05"))
        self.assertEqual(pt.period_dates("sem data"), (None, None))

    def test_parse_the_october_period(self):
        p = pt.parse_azores(fx())
        self.assertEqual((p["start"], p["end"]), ("2026-10-20", "2026-10-23"))
        self.assertIn("Período Legislativo de Outubro de 2026", p["period"])
        self.assertEqual(len(p["lines"]), 25)
        first = p["lines"][3]
        self.assertEqual(first["n"], 4)
        self.assertTrue(first["business"].startswith("Projeto de Decreto Legislativo Regional n.º 53/XIII"))
        self.assertEqual((first["outcome"], first["outcome_date"]), ("Aprovado", "2026-10-20"))
        self.assertTrue(first["url"].startswith("http://base.alra.pt:82/4DACTION/"))
        moved = p["lines"][1]
        self.assertEqual(moved["outcome_date"], "2026-10-21")
        self.assertIn("Transitou", moved["outcome"])
        self.assertIsNone(p["lines"][6]["outcome"])

    def test_items_dated(self):
        items = pt.azores_items(pt.parse_azores(fx()), ctx("2026-10-21"))
        # Lines decided on the 20th are past; the moved and pending ones stay.
        self.assertEqual(len(items), 14)
        by_n = {i["item_order"]: i for i in items}
        self.assertEqual(by_n[2]["dated"], "2026-10-21")            # moved to the 21st
        self.assertEqual(by_n[3]["dated"], "2026-10-22")            # moved to the 22nd
        self.assertEqual(by_n[7]["dated"], "2026-10-21")            # pending: the period's next day
        self.assertIn("not fixed", by_n[7]["detail"])
        self.assertEqual(by_n[7]["item_type"], "bill stage")
        self.assertEqual(by_n[7]["reference"], "Projeto de Decreto Legislativo Regional n.º 69/XIII")
        self.assertEqual(by_n[9]["item_type"], "motion")
        self.assertEqual(by_n[11]["item_type"], "petition")
        self.assertEqual({i["meeting_id"] for i in items}, {"acores:pl:2026-10-20"})

    def test_before_and_after_the_period(self):
        before = pt.azores_items(pt.parse_azores(fx()), ctx("2026-10-15"))
        pending = [i for i in before if "not fixed" in (i["detail"] or "")]
        self.assertTrue(pending)
        self.assertEqual({i["dated"] for i in pending}, {"2026-10-20"})
        self.assertEqual(pt.azores_items(pt.parse_azores(fx()), ctx("2026-10-24")), [])

    def test_kinds(self):
        self.assertEqual(pt.kind_of("Anteproposta de Lei n.º 20/XIII – x"), "bill stage")
        self.assertEqual(pt.kind_of("Pedido de urgência e dispensa de exame em comissão do Projeto"),
                         "procedural")
        self.assertEqual(pt.kind_of("Interpelação ao Governo Regional sobre x"), "questions")
        self.assertIsNone(pt.kind_of("Eleição de um vogal"))


class CollectTest(unittest.TestCase):
    def test_end_to_end(self):
        conn = store()
        s = ra.collect(conn, "pt", FakeClient({pt.AZORES_AGENDA: fx()}), "2026-10-21",
                       log=lambda *a: None)
        self.assertEqual(s["read"], ["acores"])
        self.assertEqual(s["blocked"], ["madeira"])
        self.assertEqual(s["rows"], 14)
        rows = conn.execute("SELECT region, body, dated, item_type, areas, lang FROM regional_agenda "
                            "ORDER BY item_order").fetchall()
        self.assertEqual({r["region"] for r in rows}, {"acores"})
        self.assertEqual({r["lang"] for r in rows}, {"taxonomy-pt.yaml"})
        self.assertTrue(all(isinstance(json.loads(r["areas"]), list) for r in rows))
        runs = dict(conn.execute("SELECT region, status FROM regional_agenda_runs").fetchall())
        self.assertEqual(runs, {"acores": "read", "madeira": "blocked"})
        # A dead host the next day: a gap, the rows kept.
        s2 = ra.collect(conn, "pt", FakeClient({}), "2026-10-22", log=lambda *a: None)
        self.assertEqual(s2["gap"], ["acores"])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM regional_agenda").fetchone()[0], 14)

    def test_keys_survive_the_pending_date_moving(self):
        conn = store()
        ra.collect(conn, "pt", FakeClient({pt.AZORES_AGENDA: fx()}), "2026-10-20",
                   log=lambda *a: None)
        first = {r[0] for r in conn.execute("SELECT key FROM regional_agenda")}
        ra.collect(conn, "pt", FakeClient({pt.AZORES_AGENDA: fx()}), "2026-10-21",
                   log=lambda *a: None)
        second = {r[0] for r in conn.execute("SELECT key FROM regional_agenda")}
        self.assertTrue(second <= first)

    def test_regions_declared(self):
        self.assertEqual(set(pt.REGIONS), {"acores", "madeira"})
        self.assertIsNotNone(pt.REGIONS["acores"].reader)
        self.assertEqual(pt.REGIONS["madeira"].status, "blocked")
        self.assertIn("robots.txt", pt.REGIONS["madeira"].note)


if __name__ == "__main__":
    unittest.main()
