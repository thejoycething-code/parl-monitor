"""Chile: what members said in committee, from the committees' reports on bills
in the BCN's linked data (19 December 2026). No network; the XML is cut down
from two real reports (Senate Hacienda, August 2026; Cámara Hacienda, June 2025)."""
import os
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import cl_chamber as cl  # noqa: E402
from src import db, drain  # noqa: E402

REPORT = """<akomaNtoso xmlns="http://www.akomantoso.org/2.0"><debateReport name="InformeDeComision">
<debateBody><debateSection><heading>DISCUSIÓN EN GENERAL</heading>
<p>Las asesoras de la Honorable Senadora Gatica, señoras Arlette Bravo y Yoselin Gallardo.</p>
<p>El Honorable Senador señor Macaya remarcó el alto consenso que la iniciativa legal tuvo en primer trámite.</p>
<p>Agregó que el aborto no puede ser una prestación de salud.</p>
<p>El señor Portales explicó el subsidio.</p>
<p>Agregó que el Banco Estado concentra el producto.</p>
<p>La Honorable Senadora señora Gatica felicitó la iniciativa del Ejecutivo.</p>
<p>La Diputada Bello realizó algunas apreciaciones sobre la ley SBAP.</p>
</debateSection></debateBody></debateReport></akomaNtoso>""".encode("utf-8")


class TurnTests(unittest.TestCase):
    def test_turns(self):
        said = cl.report_turns(REPORT)
        self.assertEqual([(t["house"], t["woman"], t["name"]) for t in said],
                         [("senado", False, "Macaya"), ("senado", True, "Gatica"), ("camara", True, "Bello")])
        # the same voice goes on; a guest's turn and an adviser are never a member's
        self.assertEqual(said[0]["text"], "El Honorable Senador señor Macaya remarcó el alto consenso que la "
                                          "iniciativa legal tuvo en primer trámite.\\nAgregó que el aborto no puede "
                                          "ser una prestación de salud.".replace("\\n", "\n"))

    def test_committee_name(self):
        self.assertEqual(cl.committee_name("comision-de-hacienda-de-la-camara-de-diputados"),
                         "Comisión de Hacienda de la Camara de Diputados")


class StepTests(unittest.TestCase):
    def test_a_report_is_read_once(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        cl.cs.ensure_schema(conn, "cl")
        client = mock.Mock()
        client.get_json.return_value = {"results": {"bindings": [{
            "d": {"value": "http://datos.bcn.cl/recurso/cl/documento/710716"}, "date": {"value": "2026-08-10"},
            "who": {"value": "http://datos.bcn.cl/recurso/cl/organismo/senado"},
            "com": {"value": "http://datos.bcn.cl/recurso/cl/organismo/comision-de-hacienda-del-senado"},
            "bill": {"value": "http://datos.bcn.cl/recurso/cl/proyecto-de-ley/18524-05"},
            "xml": {"value": "http://datos.bcn.cl/recurso/cl/documento/710716.xml"}}, {
            "d": {"value": "http://datos.bcn.cl/recurso/cl/documento/710830"}, "date": {"value": "2026-07-14"},
            "who": {"value": "http://datos.bcn.cl/recurso/cl/organismo/camara-de-diputados"}}]}}
        client.get_bytes.return_value = REPORT

        def run_it():
            run = cl.cs.Run("cl", conn, client, "2026-12-19", "2026-01-01", drain.Budget(600),
                            cl.cs.load_taxonomies("cl"), log=lambda *a: None)
            run.until = "2026-12-12"
            cl.committees(run)
        run_it()
        run_it()
        self.assertEqual(client.get_bytes.call_count, 1)          # 710830 has no file: never asked, marked once
        self.assertEqual(cl.cs.read_state(conn, "cl", "bcn-informe/710830"), ("cl-k1/none", "read"))
        rows = conn.execute("SELECT speech_id, date, chamber, debate, speaker, role FROM cl_speeches").fetchall()
        self.assertEqual(rows, [("bcn-informe/710716#1", "2026-08-10", "Senado",
                                 "Comisión de Hacienda del Senado, informe, boletín 18524-05", "Macaya", "member")])


    def test_the_listing_selects_the_file(self):
        # 19 December 2026: ?xml was matched but not selected, so every report read as having no file
        head = cl.REPORTS.split("WHERE")[0]
        self.assertIn("?xml", head)

    def test_given_names_printed_first(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        cl.cs.ensure_schema(conn, "cl")
        roll = cl.Roll(conn)
        roll.cache[("camara", "2026-07")] = [("D-1", "Sebastián Cristoffanini Medina", "Masculino", "IND")]
        client = mock.Mock()
        client.get_json.return_value = {"results": {"bindings": [{
            "d": {"value": "x/710720"}, "date": {"value": "2026-07-20"},
            "who": {"value": "x/camara-de-diputados"}, "com": {"value": "x/comision-de-familia"},
            "xml": {"value": "x/710720.xml"}}]}}
        client.get_bytes.return_value = REPORT.replace(
            "La Diputada Bello realizó algunas apreciaciones sobre la ley SBAP.".encode("utf-8"),
            "El diputado Sebastián Cristoffanini señaló que el aborto no es salud.".encode("utf-8"))
        run = cl.cs.Run("cl", conn, client, "2026-12-19", "2026-01-01", drain.Budget(600),
                        cl.cs.load_taxonomies("cl"), log=lambda *a: None)
        run.until = "2026-12-12"
        with mock.patch.object(cl, "Roll", return_value=roll):
            cl.committees(run)
        self.assertIn(("Sebastián Cristoffanini Medina", "D-1", "IND"), conn.execute(
            "SELECT speaker, person_id, party FROM cl_speeches").fetchall())


if __name__ == "__main__":
    unittest.main()
