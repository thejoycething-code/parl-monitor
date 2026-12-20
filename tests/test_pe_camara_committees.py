"""Peru: the Cámara de Diputados' committee minutes, from the session viewer
(20 December 2026). No network."""
import base64
import json
import os
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import pe_chamber as pe  # noqa: E402
from src import db, drain  # noqa: E402

CRITERIOS = {"result": {
    "periodosAnuales": [{"perLegId": "2026", "fecIni": "2026-07-27"}, {"perLegId": "2027", "fecIni": "2027-07-27"}],
    "comisiones": [{"comisionId": 84, "codTipoParl": "D", "tipoComisionId": 10, "perParId": 2026, "nombreComision": "Salud"},
                   {"comisionId": 65, "codTipoParl": "S", "tipoComisionId": 10, "perParId": 2026, "nombreComision": "Salud (Senado)"},
                   {"comisionId": 25, "codTipoParl": "C", "nombreComision": "SC Control Político"}]}}
SITTINGS = {"result": [{"idSesion": 3791, "fecha": "01/12/2026", "nombreComision": "Salud"}]}
AGENDA = {"result": {"idSesion": 3791, "agenda": {"actasAnteriores": [{
    "nombreArchivo": "SO-10-ACTA-24-11-2026.pdf",
    "idAlfresco": "https://api.congreso.net/service-alfresco/alfresko/detalle/preview/file?"
                  "idDocument=e4bca239-4374-4292-829e-857a1b97a368&key=47j6sp1KH2elP2IphiOp78e"}]}}}
# As pdftotext gives the minutes (cut short).
ACTA = """La señora presidenta, diputada Liliana Milagros Takayama Jiménez, saludó a los diputados presentes.

La diputada Liliana Milagros Takayama Jiménez, informó que Lambayeque registraba
casos de aborto inseguro en adolescentes.

El diputado Aldo Antonio Bravo Quispe, informó sobre su visita al Hospital Víctor Larco.
"""


class PartsTests(unittest.TestCase):
    def test_a_deputys_turn(self):
        _, _, said = pe.acta_parts(ACTA)
        self.assertEqual([n for n, _p, _t in said], ["Liliana Milagros Takayama Jiménez", "Aldo Antonio Bravo Quispe"])

    def test_a_heading_date(self):
        text = ("COMISIÓN DE CONSTITUCIÓN, REGLAMENTO\nY RELACIONES EXTERIORES\n\nACTA\n"
                "PERIODO ANUAL DE SESIONES 2026-2027\n19 DE AGOSTO DE 2026\nSUMARIO\n")
        self.assertEqual(pe.acta_parts(text)[0], "2026-08-19")

    def test_dates_in_labels(self):
        for label, want in (("ACTA SO-03 (15.09.26).pdf", "2026-09-15"), ("Acta 1a S.O. 04.09.2026.pdf", "2026-09-04"),
                            ("Acta de la Octava Sesión Ordinaria, celebrada el 25 de noviembre de 2026..pdf", "2026-11-25"),
                            ("Acta de la Segunda Sesión Ordinaria, realizada el 9 de setiembres de 2026..pdf", "2026-09-09"),
                            ("SO-10-ACTA-24-11-2026.pdf", "2026-11-24")):
            self.assertEqual(pe.label_date(label), want, label)

    def test_the_name_with_or_without_its_given_names(self):
        rows = [("diputados/takayama-jimenez-liliana-milagros", "Takayama Jimenez", "Liliana Milagros", "fuerza-popular")]
        for name in ("Liliana Milagros Takayama Jiménez", "Takayama Jiménez"):
            self.assertEqual(pe.resolve_name(name, "2026-11-24", rows)[0], rows[0][0])
        self.assertEqual(pe.resolve_name("Takayama Jiménez Liliana Milagros", "2026-11-24", rows)[0], rows[0][0])
        self.assertIsNone(pe.resolve_name("Bravo Quispe", "2026-11-24", rows))

    def test_the_internal_host_is_swapped(self):
        self.assertTrue(pe.public_url(AGENDA["result"]["agenda"]["actasAnteriores"][0]["idAlfresco"])
                        .startswith("https://api.congreso.gob.pe/service-alfresco/"))

    def test_a_scan_is_read_by_ocr(self):
        with mock.patch.object(pe, "pdf_text", return_value="\f\f"), \
                mock.patch("src.ocr.scan_text", return_value="En Lima, el catorce de agosto de 2026, ...") as scan:
            self.assertTrue(pe.acta_text(b"%PDF").startswith("En Lima"))
        scan.assert_called_once_with(b"%PDF", "spa")
        self.assertEqual(pe.acta_parts("En Lima, el catorce de agosto de 2026, siendo las dos")[0], "2026-08-14")
        with mock.patch.object(pe, "pdf_text", return_value=ACTA), mock.patch("src.ocr.scan_text") as scan:
            self.assertEqual(pe.acta_text(b"%PDF"), ACTA)
        scan.assert_not_called()

    def test_the_login_is_the_viewers_own(self):
        self.assertEqual(base64.b64decode(pe.VIEWER_LOGIN.split()[1]), b"userNamePortal:passwordPortal")


class StepTests(unittest.TestCase):
    def test_minutes_are_read_once_and_the_chair_is_never_stored(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        pe.cs.ensure_schema(conn, "pe")
        pe.pe_store.ensure_schema(conn)
        conn.execute("INSERT INTO pe_members (member_key, name, chamber, period, bancada) VALUES (?,?,?,?,?)",
                     ("diputados/takayama-jimenez-liliana-milagros", "Takayama Jimenez, Liliana Milagros",
                      "diputados", "2026-2031", "fuerza-popular"))
        asked = []

        def get_bytes(url, feed, slug, **kw):
            asked.append((url, kw.get("headers")))
            if "/criterios" in url:
                return json.dumps(CRITERIOS).encode()
            if "/busqueda?" in url:
                return json.dumps(SITTINGS if "periodoLegislativo=2026" in url and "comision=84" in url
                                  else {"result": []}).encode()
            if url.endswith("/sesiones/3791"):
                return json.dumps(AGENDA).encode()
            return b"%PDF"

        client = mock.Mock()
        client.get_bytes.side_effect = get_bytes
        run = pe.cs.Run("pe", conn, client, "2026-12-30", "2026-07-26", drain.Budget(600),
                        pe.cs.load_taxonomies("pe"), log=lambda *a: None)
        with mock.patch.object(pe, "pdf_text", return_value=ACTA) as text:
            pe.camara_committees(run)
            pe.camara_committees(run)
        self.assertEqual(text.call_count, 1)
        # only the Cámara's committee, only the periods begun; the viewer's own login on its calls
        lists = [u for u, _h in asked if "/busqueda?" in u]
        self.assertEqual(len(lists), 2)                              # once a run, to find new sittings
        self.assertTrue(all("comision=84" in u and "periodoLegislativo=2026" in u for u in lists))
        self.assertEqual(sum(u.endswith("/sesiones/3791") for u, _h in asked), 1)   # a sitting past is read once
        self.assertTrue(all(h and h["Authorization"] == pe.VIEWER_LOGIN for u, h in asked if "service-portal-publico" in u))
        rows = conn.execute("SELECT speech_id, date, chamber, speaker, party, person_id FROM pe_speeches").fetchall()
        self.assertEqual(rows, [("diputados/comision/e4bca239-4374-4292-829e-857a1b97a368#1", "2026-11-24",
                                 "Cámara de Diputados", "Liliana Milagros Takayama Jimenez", "fuerza-popular",
                                 "diputados/takayama-jimenez-liliana-milagros")])


if __name__ == "__main__":
    unittest.main()
