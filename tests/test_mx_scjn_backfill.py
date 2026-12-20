"""tools/mx_scjn_backfill.py: the Supreme Court's press releases, all years."""

import importlib.util
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("mx_scjn_backfill",
                                              os.path.join(ROOT, "tools", "mx_scjn_backfill.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def fixture():
    with open(os.path.join(ROOT, "tests", "fixtures", "courts", "mx_comunicados_all_350.html"),
              encoding="utf-8") as fh:
        return fh.read()


class ParseTests(unittest.TestCase):
    def test_capitals_era_page(self):
        got = mod.parse(fixture())
        self.assertEqual(len(got), 10)
        self.assertEqual(got[0][:2], (25, "3026"))
        self.assertTrue(got[0][3].startswith("REASUME CORTE COMPETENCIA"))

    def test_kinds(self):
        k = mod.kind_of
        self.assertEqual(k("INVALIDA SCJN ARTÍCULO 373 DEL CÓDIGO PENAL DEL ESTADO DE VERACRUZ"), "ruling")
        self.assertEqual(k("RESUELVE PRIMERA SALA JUICIOS DE AMPARO SOBRE CONEXIDAD DE DELITOS"), "ruling")
        self.assertEqual(k("Las investigaciones por feminicidio deben realizarse con perspectiva "
                           "de género: SCJN"), "ruling")
        self.assertEqual(k("La Corte protege el derecho a la educación laica."), "ruling")
        self.assertEqual(k("ENTREGA SCJN PREMIOS DE CONCURSO GÉNERO Y JUSTICIA 2012"), "press")
        self.assertEqual(k("Suspende La Corte sesión del Pleno."), "press")

    def test_headline_drops_zero_width_space(self):
        self.assertEqual(mod.headline_of("<br /> \u200bACCIÓN DE INCONSTITUCIONALIDAD 14/2011"),
                         "ACCIÓN DE INCONSTITUCIONALIDAD 14/2011")

    def test_year_walk(self):
        w = mod.YearWalk(2026)
        self.assertEqual([w.year_of(n) for n in (175, 174, 2, 1, 410, 409, 3, 290)],
                         [2026, 2026, 2026, 2026, 2025, 2025, 2025, 2024])

    def test_row(self):
        r = mod.row_of(131, "2643", "u", "INVALIDA SCJN ARTÍCULO 373", 2015)
        self.assertEqual((r["ruling_key"], r["case_no"], r["date"], r["kind"]),
                         ("mx:2643", "Comunicado 131/2015", None, "ruling"))
        # Before 2014 the walk's year is not trusted: none is printed.
        self.assertEqual(mod.row_of(131, "2643", "u", "x", 2013)["case_no"], "Comunicado 131")


if __name__ == "__main__":
    unittest.main()
