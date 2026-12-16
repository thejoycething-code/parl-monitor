"""The Dominican Cámara's older Actas (tools/do_wayback.py): page samples of Actas 8 and 1 of 2012."""
import os
import sys
import unittest
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import do_chamber as do  # noqa: E402
import do_wayback as dw  # noqa: E402

HEAD = """                                     CÁMARA DE DIPUTADOS
ACTA          NÚMERO OCHO (08) DE LA PRIMERA LEGISLATURA ORDINARIA DE 2012
SESIÓN ORDINARIA DEL DÍA MARTES DIECISIETE (17) DE ABRIL DE                            2012
"""
BODY = """El diputado presidente expresó: “Vamos a darle la palabra”. Le concedió la palabra al diputado
Elpidio Infante Galán, quien expresó: “Gracias, honorable presidente”. Acto seguido, la diputada Guadalupe Valdez
San Pedro manifestó: “Muchas gracias, presidente”. El diputado José Altagracia González Sánchez agotó un turno en
el que expresó: “Yo quiero apoyar”.
"""


class CopiesTests(unittest.TestCase):
    def test_the_day_is_the_first_pages(self):
        self.assertEqual(dw.printed_day(HEAD), "2012-04-17")
        self.assertEqual(dw.printed_day("SESIÓN DEL DÍA LUNES VEINTISIETE (27) DE FEBRERO DEL 2012"), "2012-02-27")
        self.assertIsNone(dw.printed_day("ORDEN DEL DÍA"))

    def test_who_spoke(self):
        self.assertEqual([t["name"] for t in dw.turns(BODY)],
                         ["Elpidio Infante Galán", "Guadalupe Valdez San Pedro", "José Altagracia González Sánchez"])
        # Today's reader is not changed by the added way of introducing a speaker.
        self.assertNotIn("Elpidio Infante Galán", [t["name"] for t in do.acta_turns(BODY)])

    def test_the_list(self):
        rows = dw.copies()
        self.assertEqual(len(rows), len({r[1] for r in rows}))
        self.assertTrue(all("2012-02-27" <= r[0] <= "2016-12-31" and len(r[2]) == 14 for r in rows))

    def test_an_acta_of_another_day_is_not_stored(self):
        gaps, read = [], []
        run = SimpleNamespace(since="2012-04-17", until="2012-04-17", today="2026-12-16", dry_run=True, log=lambda s: None,
                              out_of_time=lambda *a: False, gap=gaps.append, conn=None,
                              client=SimpleNamespace(get_bytes=lambda *a, **k: b""))
        was = do.due, do.pdf_text, do.process
        do.due, do.process = lambda *a: True, lambda *a: read.append(a[2])
        try:
            do.pdf_text = lambda raw: HEAD.replace("(17)", "(18)")
            dw.speeches(run)
            self.assertEqual((len(read), len(gaps)), (0, 2))
            do.pdf_text = lambda raw: HEAD + BODY
            dw.speeches(run)
            self.assertEqual((read, len(gaps)), (["2012-04-17"] * 2, 2))
        finally:
            do.due, do.pdf_text, do.process = was


if __name__ == "__main__":
    unittest.main()
