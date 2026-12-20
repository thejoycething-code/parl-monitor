"""tools/br_stf_backfill.py: the STF's acórdãos from its open search."""

import importlib.util
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("br_stf_backfill",
                                              os.path.join(ROOT, "tools", "br_stf_backfill.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

from src import courts  # noqa: E402


def hit(_id, titulo, orgao, ementa, tese=None):
    return {"_id": _id, "_source": {
        "titulo": titulo, "julgamento_data": "2016-08-09", "orgao_julgador": orgao,
        "ementa_texto": ementa, "documental_tese_texto": tese,
        "inteiro_teor_url": "https://portal.stf.jus.br/x", "acordao_ata": "A Turma ...",
        "processo_classe_processual_unificada_extenso": "HABEAS CORPUS"}}


class StfTests(unittest.TestCase):
    def setUp(self):
        self.tax = courts.load_taxonomy("br")

    def judged(self, h):
        row = mod.row_of(h)
        areas, _t, tier = mod.classify(self.tax, row)
        return row, mod.keep(row, areas, tier)

    def test_abortion_habeas_corpus_from_a_turma_is_kept(self):
        row, kept = self.judged(hit("sjur364766", "HC 124306", "Primeira Turma",
                                    "Ementa: DIREITO PROCESSUAL PENAL. HABEAS CORPUS. "
                                    "INTERRUPÇÃO DA GESTAÇÃO NO PRIMEIRO TRIMESTRE. aborto"))
        self.assertTrue(kept)
        self.assertEqual((row["ruling_key"], row["case_no"], row["date"], row["formation"]),
                         ("br:stf:sjur364766", "HC 124306", "2016-08-09", "Primeira Turma"))

    def test_a_turmas_drug_law_habeas_corpus_is_not(self):
        _row, kept = self.judged(hit("s1", "HC 138138", "Primeira Turma",
                                     "Ementa: HABEAS CORPUS. TRÁFICO DE DROGAS. LEI 11.343/2006."))
        self.assertFalse(kept)

    def test_plenary_on_our_ground_is_kept(self):
        _row, kept = self.judged(hit("s2", "ADI 5487", "Tribunal Pleno",
                                     "Ementa: AÇÃO DIRETA. liberdade de expressão."))
        self.assertTrue(kept)

    def test_tese_goes_first_in_the_summary(self):
        row = mod.row_of(hit("s3", "RE 1", "Tribunal Pleno", "Ementa: x", tese=["É constitucional"]))
        self.assertEqual(row["summary"], "Tese: É constitucional | Ementa: x")

    def test_months(self):
        got = list(mod.months("2023-11", "2024-02"))
        self.assertEqual(got[0], ("2023-11-01", "2023-11-30"))
        self.assertEqual(got[-1], ("2024-02-01", "2024-02-29"))
        self.assertEqual(len(got), 4)


if __name__ == "__main__":
    unittest.main()
