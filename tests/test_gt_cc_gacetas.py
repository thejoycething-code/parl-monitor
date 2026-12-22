"""tools/gt_cc_gacetas.py: Guatemala's Constitutional Court gazette summaries."""

import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import gt_cc_gacetas as g  # noqa: E402
from src import courts, db  # noqa: E402

# The layout pdftotext -layout gives an issue (Gaceta 160 and Sumario 148,
# 22 December 2026); party names here are made up.
TEXT = """\
                                   160                                           Abril - Junio 2026
                                    Amparo en Única Instancia
                                        EXPEDIENTE 9618-2025
                                      Sentencia 07 de abril de 2026
                                                 SIN LUGAR
Acción constitucional de amparo en única instancia promovida por Ana Ejemplo Prueba, contra la
Corte Suprema de Justicia, Cámara Penal. Acto reclamado: auto que rechazó el recurso de casación contra el fallo
de la Sala Primera del ramo Penal de Delitos de Femicidio y Otras Formas de Violencia contra la Mujer y Violencia
Sexual, que no acogió el recurso.
                                                                                                      pàg. 5
                                   160                                            Abril - Junio 2026
                             Inconstitucionalidad de Carácter General
                                       EXPEDIENTES 1236-2022 y 1816-2022
                                     Sentencia 22 de junio de 2026
                                           CON LUGAR
Acción de inconstitucionalidad general total promovida por Juan Ejemplo contra el Decreto 18-2022 del Congreso
de la República, Ley para la Protección de la Vida y la Familia, que regula el aborto y el matrimonio.
"""

PAGE = ('<a href=" https://cc.gob.gt/wp-content/uploads/2026/09/GACETA-160.pdf">x</a>'
        '<a href="https://cc.gob.gt//wp-content/uploads/2023/08/SUMARIO-148.pdf">y</a>'
        '<a href="https://cc.gob.gt/wp-content/uploads/2026/09/GACETA-160.pdf">dup</a>')


class FakeClient:
    def get_text(self, url, feed, slug, **kw):
        return PAGE

    def get_bytes(self, url, feed, slug, **kw):
        return b"%PDF"


class Tests(unittest.TestCase):
    def test_issues_one_per_number_newest_first(self):
        got = g.issues(PAGE)
        self.assertEqual([n for n, _u in got], [160, 148])
        self.assertNotIn("//wp-content", got[1][1])

    def test_cases(self):
        got = g.cases(TEXT)
        self.assertEqual(len(got), 2)
        a, b = got
        self.assertEqual((a["expediente"], a["date"], a["outcome"], a["section"]),
                         ("9618-2025", "2026-04-07", "SIN LUGAR", "Amparo en Única Instancia"))
        self.assertNotIn("Ejemplo", a["summary"])
        self.assertNotIn("pàg", a["summary"])
        self.assertEqual(b["section"], "Inconstitucionalidad de Carácter General")
        self.assertEqual(b["expediente"], "1236-2022 y 1816-2022")

    def test_court_names_are_masked_but_the_law_is_not(self):
        orig = g.pdf_text
        g.pdf_text = lambda raw: TEXT
        try:
            conn = db.init_db(sqlite3.connect(":memory:"))
            read, rows, new, ours, gaps = g.pull(conn, FakeClient(), "2026-12-22",
                                                 courts.load_taxonomy("gt"), log=lambda *a: None)
        finally:
            g.pdf_text = orig
        self.assertEqual((read, gaps), (2, 0))
        got = dict(conn.execute("SELECT ruling_key, areas FROM gt_rulings").fetchall())
        self.assertEqual(set(got), {"gt-cc:9618-2025:2026-04-07", "gt-cc:1236-2022:2026-06-22"})
        self.assertIn(got["gt-cc:9618-2025:2026-04-07"], (None, "[]"))
        self.assertNotIn(got["gt-cc:1236-2022:2026-06-22"], (None, "[]"))


    def test_older_layout_underscored_date_and_indented_summary(self):
        text = (
            "    INCONSTITUCIONALIDADES DE LEYES, REGLAMENTOS Y\n"
            "            EXPEDIENTE 5953-2018\n"
            "            Sentencia de 1 de octubre de 2019____________________________\n"
            "            Inconstitucionalidad general parcial promovida por la Cámara de\n"
            "            Industria, objetando los artículos 3 y 6 del Plan de Tasas.\n"
            "            EXPEDIENTE 1-2027\n"
            "            Sentencia de 1 de octubre de 2027\n"
            "            Texto.\n")
        got = g.cases(text)
        self.assertEqual(got[0]["date"], "2019-10-01")
        self.assertEqual(got[0]["section"], "Inconstitucionalidades de leyes, reglamentos y")
        self.assertIn("objetando", got[0]["summary"])
        self.assertFalse(g.plausible(got[1], "2026-12-22"))

    def test_day_in_words(self):
        self.assertEqual(g._date("veintiséis", "octubre", "2020"), "2020-10-26")
        self.assertEqual(g._date("treinta y uno", "agosto", "2020"), "2020-08-31")
        self.assertIsNone(g._date("pronto", "agosto", "2020"))


if __name__ == "__main__":
    unittest.main()
