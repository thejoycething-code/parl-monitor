"""Colombia's committee actas in the Gaceta del Congreso: the cases a reader must
meet (18 December 2026, sampled from 2025 issues). The reader is not built yet:
these are skipped until tools/co_gaceta.classify knows a committee acta and
tools/co_chamber reads one.

WHAT WAS SEEN. Of 14 random 2025 issues the ledger files as 'other', one was a
committee acta (2025/764, Cámara, 37 pages); five more name a committee on page 1
but are reports on bills (ponencias), not minutes. Page 1 of an acta:
    'C Á M A R A D E R E P R E S E N T A N T E S ... ACTAS DE COMISIÓN
     COMISIÓN PRIMERA CONSTITUCIONAL PERMANENTE ACTA NÚMERO 44 DE 2025 (mayo 6)
     Legislatura 2024-2025'
Inside, a speaker's heading is a line of its own ending in a colon:
    'Representante Ana Paola García Soto:'  (a name may wrap: '... Montes de Oca:')
    'Presidente:' / 'Presidenta:'          the chair, never stored
    'Secretaria:'                           never stored
and lists such as 'Votaron los honorables Representantes:' are not headings.
One issue in 14 suggests some 150 committee actas a year among 2,300 issues;
finding them means page 1 of every 'other' issue (two Range requests each)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import co_gaceta  # noqa: E402

PAGE1 = ("SENADO Y CÁMARA AÑO XXXIV - Nº 764 Bogotá, D. C., jueves, 22 de mayo de 2025 "
         "C Á M A R A D E R E P R E S E N T A N T E S G a c e t a d e l c o n G r e s o "
         "ACTAS DE COMISIÓN COMISIÓN PRIMERA CONSTITUCIONAL PERMANENTE ACTA NÚMERO 44 DE 2025 "
         "(mayo 6) Legislatura 2024-2025 En Bogotá, D. C., el martes, 6 de mayo de 2025")
PONENCIA = ("SENADO Y CÁMARA ... INFORME DE PONENCIA PARA PRIMER DEBATE ... Comisión Sexta "
            "Constitucional Permanente")
BODY = ("Presidenta:\nGracias. Tiene el uso de la palabra.\n"
        "Representante Ana Paola García Soto:\nGracias, Presidenta. El proyecto de ley...\n"
        "Votaron los honorables Representantes:\nAlbán, Cadavid\n"
        "Representante Astrid Sánchez\nMontes de Oca:\nUna constancia.\n"
        "Secretaria:\nSe registra.\n")

BUILT = hasattr(co_gaceta, "committee_heads")


class ClassifyTests(unittest.TestCase):
    @unittest.skipUnless(BUILT, "the committee reader is not built yet")
    def test_page1_of_a_committee_acta(self):
        self.assertEqual(co_gaceta.classify(PAGE1), "comision_acta")
        self.assertEqual(co_gaceta.classify(PONENCIA), "other")

    @unittest.skipUnless(BUILT, "the committee reader is not built yet")
    def test_speaker_headings(self):
        self.assertEqual(co_gaceta.committee_heads(BODY), [
            ("chair", None), ("member", "Ana Paola García Soto"),
            ("member", "Astrid Sánchez Montes de Oca"), ("secretary", None)])


if __name__ == "__main__":
    unittest.main()
