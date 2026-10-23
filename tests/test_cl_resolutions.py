"""The Cámara's proyectos de resolución from its Open Data (tools/cl_resolutions.py)
and their link to the Cámara's votes for the vote-verdict judge
(src/vote_context.py) (23 October 2026: RIS-IT Support / Cámara Unidad de Informática
replies). Fixtures are live replies of 23 October 2026
(tests/fixtures/cl_resolutions/): the 2026 list cut to eight resolutions,
and resolution Id 8875 (N° 76, 2026-2030) in full."""

import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import cl_store, db, robots_guard, vote_context as vc  # noqa: E402
from src.http import FetchError, RobotsRefused  # noqa: E402
from tools import cl_resolutions as clr  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "cl_resolutions")
TODAY = "2026-10-24"


def raw(name):
    with open(os.path.join(FIX, name), "rb") as h:
        return h.read()


class Client:
    def __init__(self, routes):
        self.routes = routes
        self.asked = []

    def get_text(self, url, feed, slug, **kw):
        self.asked.append(url)
        for part, reply in self.routes:
            if part in url:
                return reply
        raise FetchError(url, feed, slug, 1, "no fixture")


def fresh():
    return db.init_db(db.connect(":memory:"))


class PeriodTests(unittest.TestCase):
    def test_period_for(self):
        self.assertEqual(cl_store.period_for("2026-03-11"), "2026-2030")
        self.assertEqual(cl_store.period_for("2026-03-10"), "2022-2026")
        self.assertEqual(cl_store.period_for("2023-07-01 10:00"), "2022-2026")
        self.assertEqual(cl_store.period_for("2019-01-01"), "2018-2022")
        self.assertIsNone(cl_store.period_for(None))

    def test_resolution_key(self):
        self.assertEqual(cl_store.resolution_key("2026-05-05", "Proyecto de Resolución N° 76"), "2026-2030:76")
        self.assertEqual(cl_store.resolution_key("2025-05-12", "Proyecto de Resolución N° 1.690 "),
                         "2022-2026:1690")
        self.assertIsNone(cl_store.resolution_key("2026-05-05", "Proyecto de Acuerdo N° 20"))
        self.assertIsNone(cl_store.resolution_key("2026-05-05", "Boletín N° 15805-07"))


class ParseTests(unittest.TestCase):
    def test_year(self):
        rows = clr.parse_year(raw("year-2026.xml"))
        self.assertEqual(len(rows), 8)
        r = [x for x in rows if x["source_id"] == 8875][0]
        self.assertEqual((r["res_key"], r["number"], r["period_id"], r["date"], r["status"]),
                         ("2026-2030:76", 76, 11, "2026-04-13", "En trámite"))
        self.assertIn("trastorno del espectro autista", r["materia"])
        self.assertIn("2022-2026:1690", [x["res_key"] for x in rows])

    def test_detail(self):
        d = clr.parse_detail(raw("detail-8875.xml"))
        self.assertEqual(d["res_key"], "2026-2030:76")
        self.assertEqual([a["key"] for a in d["authors"]], ["D-1114", "D-1127", "D-1177", "D-1087"])
        self.assertEqual(d["authors"][0]["name"], "Félix Bugueño Sotelo")
        self.assertEqual(d["replies"][0]["from"], "SEÑORA MINISTRA DE RELACIONES EXTERIORES")

    def test_not_xml(self):
        self.assertIsNone(clr.parse_year(b"<html>maintenance"))


class RunTests(unittest.TestCase):
    def setUp(self):
        self.conn = fresh()
        # A Cámara vote on N° 76 (2026-2030), the kind the judge called UNCLEAR.
        self.conn.execute("INSERT INTO cl_divisions (division_key, chamber, date, kind, description) VALUES "
                          "('camara-99001', 'camara', '2026-05-05', 'Proyecto de Resolución', "
                          "'Proyecto de Resolución N° 76')")
        self.client = Client([("prmAnno=2026", raw("year-2026.xml")),
                              ("prmProyectoResolucionId=8875", raw("detail-8875.xml"))])
        self.listed, self.details, self.gaps = clr.run(self.conn, self.client, [2026], TODAY,
                                                       max_details=1, log=lambda *a: None)

    def test_stored_and_the_voted_one_detailed_first(self):
        self.assertEqual((self.listed, self.details, self.gaps), (8, 1, []))
        self.assertEqual(self.client.asked[1], clr.DETAIL.format(8875))
        r = self.conn.execute("SELECT authors, detail_read, areas FROM cl_resolutions WHERE res_key='2026-2030:76'"
                              ).fetchone()
        self.assertEqual(json.loads(r[0])[0]["key"], "D-1114")
        self.assertEqual(r[1], TODAY)

    def test_status_change_rereads_the_detail(self):
        rows = clr.parse_year(raw("year-2026.xml"))
        for r in rows:
            if r["res_key"] == "2026-2030:76":
                r["status"] = "Aprobado"
        changed, new = clr.store_list(self.conn, rows, clr.load_tax(), "2026-10-31")
        self.assertEqual((changed, new), (["2026-2030:76"], 0))
        self.assertIsNone(self.conn.execute("SELECT detail_read FROM cl_resolutions WHERE "
                                            "res_key='2026-2030:76'").fetchone()[0])

    def test_backlog_years_for_votes_not_found(self):
        self.conn.execute("INSERT INTO cl_divisions (division_key, chamber, date, kind, description) VALUES "
                          "('camara-52745', 'camara', '2025-03-04', 'Proyecto de Resolución', "
                          "'Proyecto de Resolución N° 1363')")
        self.assertEqual(clr.backlog_years(self.conn, [2026]), [2025, 2024])
        self.assertEqual(clr.backlog_years(self.conn, [2026, 2025]), [2024])

    def test_unreadable_year_is_a_gap(self):
        listed, details, gaps = clr.run(fresh(), Client([]), [2025], TODAY, log=lambda *a: None)
        self.assertEqual(listed, 0)
        self.assertIn("resolutions of 2025 unreadable", gaps[0])


class VoteContextTests(unittest.TestCase):
    def setUp(self):
        self.conn = fresh()
        clr.store_list(self.conn, clr.parse_year(raw("year-2026.xml")), clr.load_tax(), TODAY)
        clr.store_detail(self.conn, clr.parse_detail(raw("detail-8875.xml")), TODAY)

    def row(self, date, question="Proyecto de Resolución N° 76"):
        return {"key": "camara-99001", "chamber": "camara", "date": date, "question": question,
                "subject": None, "boletin": None}

    def test_the_judge_gets_materia_and_authors(self):
        ctx = vc.context(self.conn, "cl", self.row("2026-05-05"))
        self.assertEqual(ctx["lines"][0][0], "resolución N° 76 (2026-2030)")
        self.assertIn("trastorno del espectro autista", ctx["lines"][0][1])
        self.assertTrue(ctx["hash"])                    # a core line: the vote is offered again
        self.assertEqual(ctx["mover"], "Félix Bugueño Sotelo, Lorena Fries Monleón, Carolina Tello Rojas, "
                                       "Gael Yeomans Araya")
        self.assertIn("cl_resolutions", ctx["source"])

    def test_period_aware(self):
        # N° 76 of the 2022-2026 period is another resolution: not in the store.
        self.assertIsNone(vc.context(self.conn, "cl", self.row("2025-05-05")))

    def test_senate_and_bill_votes_untouched(self):
        r = self.row("2026-05-05")
        r["chamber"] = "senado"
        self.assertIsNone(vc.context(self.conn, "cl", r))

    def test_reoffer_for_an_unclear(self):
        from src import vote_verdicts as vv
        before = vv.inputs_hash(fresh(), "cl", self.row("2026-05-05"), {}, None)
        after = vv.inputs_hash(self.conn, "cl", self.row("2026-05-05"), {}, None)
        self.assertNotEqual(before, after)
        self.assertEqual(vv.reoffer({"with_us_side": None}, before, after), "inputs")

    def test_effect_names_the_resolution(self):
        from src import country5ca
        ctx = vc.context(self.conn, "cl", self.row("2026-05-05"))
        sentence = vc.effect(country5ca.SPECS["cl"], self.row("2026-05-05"), "final", ctx)
        self.assertIn("adopts “Solicita a S. E. el Presidente de la República adoptar medidas", sentence)
        self.assertIn("moved by Félix Bugueño Sotelo", sentence)


class CamaraScopeTests(unittest.TestCase):
    def test_www_camara_cl_is_never_asked(self):
        why = robots_guard.scope_refusal("https://www.camara.cl/legislacion/sala_sesiones/votacion_detalle.aspx")
        self.assertIn("lets programs read nothing", why)
        self.assertIsNone(robots_guard.scope_refusal(clr.YEAR.format(2026)))

        class Never:
            def get_text(self, *a, **k):
                raise AssertionError("asked")
        g = robots_guard.GuardedClient(Never(), "t", log=lambda *a: None, exempt=robots_guard.DOCUMENTED_APIS)
        with self.assertRaises(RobotsRefused):
            g.get_text("https://camara.cl/", "t", "s")


if __name__ == "__main__":
    unittest.main()
