"""Brazil: the emenda a nominal vote puts (src/amendtext_br.py).

Fixtures (tests/fixtures/amendtext/br), captured live on 19 October 2026
through the guarded client: the Câmara's votação and proposição records and
the Senate's emenda lists, trimmed to the fields the reader uses, and each
emenda's paper as the text pypdf reads from its PDF (the reader reads a
non-PDF reply as text, so the fixtures carry no PDFs). index.json lists the
stored vote rows and the outcome measured live:
  camara-2613731-47   "Rejeitada a Emenda de Plenário nº 2" -> EMP 2 read
  camara-2351506-108  "Mantido o texto." -> destaque of the Emenda Aglutinativa
                      nº 3 (PEC 5/2023): the chair's words and EMA 3 read
  camara-2447259-99   "Mantido o texto." -> destaque of a bare provision:
                      the chair's words only, no purpose
  camara-2610975-23   "Rejeitada a Emenda n° 102" on MPV 1343/2026: not among
                      the Câmara's objects; the Congress's emenda 102, from the
                      Senate's record of the MPV
                      (the Senate's list of the MPV's emendas is trimmed to
                      numbers 1, 2 and 101-103 of its 428)
  senado-7099         "Emenda nº 2 ao PLP 18/2021, destacada" -> read
  camara-2357053-119  "Rejeitada a Emenda nº 5 do Senado Federal": the Senate's
                      amendments are not among the Câmara's objects; read since
                      13 November 2026 from the bill's one EMS proposição
                      (2371217, among PLP 93/2023's relacionadas), whose paper
                      holds every amendment under "Emenda nº N" (captured from
                      the Mini that day, branch claude/br-senado-probe)
"""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from src import amendtext_br as br  # noqa: E402
from amendtext_fake import FixtureClient  # noqa: E402


class BrazilRefsTests(unittest.TestCase):
    def test_camara_emenda(self):
        row = {"chamber": "camara", "source_id": "2357053-70",
               "description": "Rejeitada a Emenda de Plenário nº 85. Sim: 126; não: 335; total: 461."}
        self.assertEqual(br.refs_of(row), ["camara", "2357053-70", "emenda", "plenario", "85"])
        row["description"] = "Aprovada a Emenda do Senado Federal nº 1. Sim: 242; Não: 117"
        self.assertEqual(br.refs_of(row)[3:], ["senado", "1"])
        row["description"] = "Rejeitada a Emenda nº 3 do Senado Federal. Sim: 1"
        self.assertEqual(br.refs_of(row)[3:], ["senado", "3"])
        row["description"] = "Aprovada a Emenda Aglutinativa nº 1. Sim: 379"
        self.assertEqual(br.refs_of(row)[3:], ["aglutinativa", "1"])
        row["description"] = "Rejeitada a Emenda n° 1.102. Sim: 22"
        self.assertEqual(br.refs_of(row)[3:], ["", "1102"])

    def test_camara_destaque_and_not_ours(self):
        row = {"chamber": "camara", "source_id": "1-2", "description": "Mantido o texto. Sim: 317; Não: 156."}
        self.assertEqual(br.refs_of(row), ["camara", "1-2", "destaque"])
        for desc in ("Aprovada, em segundo turno, a Proposta de Emenda à Constituição nº 16, de 2021.",
                     "Aprovada a Subemenda Substitutiva Global ao Projeto de Lei nº 4.149, de 2004",
                     "Rejeitadas as Emendas de Plenário. Sim: 108",
                     "Aprovado o Requerimento de Urgência (Art. 154 do RICD)."):
            self.assertEqual(br.refs_of(dict(row, description=desc)), [], desc)

    def test_senado(self):
        row = {"chamber": "senado", "senado_codigo": 166095,
               "description": "Votação nominal da Emenda nº 587 ao Projeto de Lei Complementar nº 108, de 2024, destacada."}
        self.assertEqual(br.refs_of(row), ["senado", "166095", "587"])
        row["description"] = "Votação nominal da Emenda nº 3 à Proposta de Emenda à Constituição nº 37, de 2022, destacada."
        self.assertEqual(br.refs_of(row), ["senado", "166095", "3"])
        for desc in ("Votação nominal da Proposta de Emenda à Constituição nº 45, de 2023 (2º Turno).",
                     "Votação nominal da Emenda nº 721 (Substitutivo) ao PLP nº 108/2024, nos termos do parecer.",
                     "Votação nominal do Requerimento nº 369, de 2024, que pede destaque da Emenda nº 23."):
            self.assertEqual(br.refs_of(dict(row, description=desc)), [], desc)

    def test_purpose_starts_at_the_emenda_not_the_bill(self):
        text = ("PROJETO DE LEI COMPLEMENTAR Nº 93, DE 2023\nInstitui regime fiscal sustentável\nEMENDA Nº\n"
                "Art. 1º Inclua-se onde couber:\n“Art. Havendo aumento da carga tributária ...”\nJUSTIFICAÇÃO\n"
                "O Projeto de Lei Complementar nº 93/2023 estabelece novo arcabouço fiscal")
        p = br.purpose_of(text)
        self.assertTrue(p.startswith("Art. 1º Inclua-se"), p)
        self.assertIn("estabelece novo arcabouço", p)
        self.assertNotIn("Institui regime", p)
        self.assertEqual(br.purpose_of("no heading here"), "")
        p = br.purpose_of("PROPOSTA DE EMENDA À CONSTITUIÇÃO Nº 5, DE 2023 Acrescenta ... EMENDA AGLUTINATIVA DE "
                          "PLENÁRIO À PROPOSTA DE EMENDA CONSTITUCIONAL Nº 5, DE 2023 Acrescenta o §4º-A ao Art. "
                          "150 da Constituição Federal, com a seguinte redação. JUSTIFICAÇÃO Imunidade.")
        self.assertTrue(p.startswith("Acrescenta o §4º-A"), p)

    def test_https(self):
        self.assertEqual(br.https("ht" "tp://legis.senado.leg.br/sdleg-getter/dadosabertos/documento/x"),
                         "https://legis.senado.leg.br/sdleg-getter/dadosabertos/documento/x")


class BrazilReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = FixtureClient("br")
        cls.reader = br.BrazilReader(cls.client)
        cls.rows = cls.client.rows()

    def test_outcomes_match_the_live_measurement(self):
        for key, want in self.client.expected().items():
            row = self.rows[key]
            lk = self.reader.fetch(row, self.reader.refs(row))
            self.assertEqual(lk.status, want["status"], key)
            self.assertEqual([t["label"] for t in lk.texts], want["labels"], key)
            self.assertEqual(lk.gap, want["gap"], key)

    def test_emenda_texts_carry_a_purpose(self):
        row = self.rows["senado-7099"]
        lk = self.reader.fetch(row, self.reader.refs(row))
        self.assertIn("bombeiros", lk.texts[0]["purpose"].lower())
        self.assertTrue(lk.texts[0]["url"].startswith("https://"))
        row = self.rows["camara-2447259-99"]
        lk = self.reader.fetch(row, self.reader.refs(row))
        self.assertEqual([t["purpose"] for t in lk.texts], [""])

    def test_a_senate_amendment_comes_from_the_bills_ems_paper(self):
        row = self.rows["camara-2357053-119"]
        lk = self.reader.fetch(row, self.reader.refs(row))
        text = lk.texts[0]
        self.assertTrue(text["purpose"].startswith("(Corresponde"))
        self.assertNotIn("Emenda nº 6", text["text"])
        self.assertTrue(text["url"].endswith("codteor=2292726"))


class EmsSectionTests(unittest.TestCase):
    PAPER = ("Emendas do Senado ao PL\n   Emenda nº 1\nDê-se ao art. 1º ...\n"
             "      EMENDA Nº 2   \n(Corresponde à Emenda nº 9 – CAE)\nSuprima-se o art. 3º.\n"
             "Senado Federal, em 22 de junho de 2023.\nSenador Rodrigo Pacheco\n")

    def test_headings_in_either_case_and_the_closing_line(self):
        self.assertEqual(br.ems_section(self.PAPER, 1), "Emenda nº 1\nDê-se ao art. 1º ...")
        self.assertEqual(br.ems_section(self.PAPER, 2),
                         "EMENDA Nº 2   \n(Corresponde à Emenda nº 9 – CAE)\nSuprima-se o art. 3º.")
        self.assertIsNone(br.ems_section(self.PAPER, 3))
        # "Emenda nº 9" inside a line is a cross-reference, never a heading.
        self.assertIsNone(br.ems_section(self.PAPER, 9))


if __name__ == "__main__":
    unittest.main()
