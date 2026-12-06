"""The Senado, the Câmara dos Deputados and the Sénat by name from their own YouTube channels (6 December 2026).
The caption lines are those heard on the Mini that day in each chamber's sitting."""

import datetime
import re
import unittest

from src import es_youtube as yt
from src import file_clips as fc


def heard(text, start=0.0, step=0.4):
    return [(round(start + k * step, 2), w) for k, w in enumerate(text.split())]


class Routing(unittest.TestCase):
    def test_named(self):
        self.assertEqual("es-senado", fc.named_country("clip Hernando García in the Spanish Senate on 30 September"))
        self.assertEqual("fr-senat", fc.named_country("clip Xavier Iacovelli in the French Senate on 2 December"))
        self.assertEqual("fr-senat", fc.named_country("clip Xavier Iacovelli au Sénat le 2 décembre"))
        self.assertEqual("br", fc.named_country("clip Soraia Santos in Brazil's Câmara dos Deputados on 3 December"))
        self.assertEqual("br-senado", fc.named_country("clip Paulo Paim in the Senado Federal on 3 December"))
        self.assertEqual("es", fc.named_country("clip Pedro Sánchez in the Congreso on 3 December"))
        self.assertEqual("it", fc.named_country("clip Matteo Renzi in the Italian Senate on 3 December"))

    def test_sittings_only(self):
        keep = lambda cc, t: bool(re.search(yt.SITTING[cc], t, re.I))
        self.assertTrue(keep("es-senado", "Sesión Plenaria - 30/09/2026 - 9 h - castellano"))
        self.assertFalse(keep("es-senado", "Sesión Plenaria - 30/09/2026 - 9 h - sonido sala"))
        self.assertTrue(keep("fr-senat", "Projet de loi de finances pour 2027 : discussion générale"))
        self.assertTrue(keep("fr-senat", "Questions au Gouvernement"))
        self.assertFalse(keep("fr-senat", "Budget 2027 : audition de Philippe Baptiste"))
        self.assertFalse(keep("fr-senat", "2027 Budget: Press Conference"))
        self.assertTrue(keep("br", "Plenário - 3/12/26"))
        self.assertTrue(keep("br", "Big Techs: aprovada regulamentação da concorrência em mercados digitais"))

    def test_the_camaras_dates(self):
        got = yt.on_day([("a", "Plenário - 3/12/26"), ("b", "Plenário - 13/12/26")], datetime.date(2026, 12, 3), "br")
        self.assertEqual(["a"], [i for i, _t in got])


class Handovers(unittest.TestCase):
    def test_senado_name_after(self):
        ws = heard("por favor para esta proposición de ley del grupo popular y tiene la palabra para ello el senador "
                   "Hernando García . Señorías , hoy traemos a esta cámara una ley que " + "habla " * 40 +
                   "muchas gracias . tiene la palabra el senador Martínez")
        got = sorted(set(yt.turns(ws, "Hernando García", after=True)) | set(yt.turns(ws, "Hernando García")))
        self.assertEqual(1, len(got))
        self.assertLess(got[0][0], 10.0)

    def test_senado_name_before(self):
        ws = heard("de Izquierda por la Independencia , senador Gaseni Blanch . Tiene la palabra . Gracias , "
                   "president . Buenas tardes , señorías " + "habla " * 40 + "Gracias . senador Pérez tiene la palabra")
        got = sorted(set(yt.turns(ws, "Josep Gaseni Blanch", after=True)) | set(yt.turns(ws, "Josep Gaseni Blanch")))
        self.assertEqual(1, len(got))
        self.assertIn("es-senado", yt.BOTH_WAYS)

    def test_camara(self):
        ws = heard("e constituição e justiça e de cidadania concedo a palavra à eminente deputada Soraia Santos . "
                   "Antes da deputada , obrigado presidente " + "fala " * 40 + "concedo a palavra ao deputado Silva")
        got = yt.turns_en(ws, "Soraia Santos", marker=yt.MARKERS["br"])
        self.assertEqual(1, len(got))

    def test_senat(self):
        ws = heard("et le temps de parole . Je donne immédiatement la parole au président Xavier Iacovelli pour le "
                   "groupe du RDPI . Merci " + "parle " * 40 + "la parole est à monsieur le Premier ministre")
        got = yt.turns_en(ws, "Xavier Iacovelli", marker=yt.MARKERS["fr-senat"])
        self.assertEqual(1, len(got))
        self.assertEqual([], yt.turns_en(ws, "Gérard Larcher", marker=yt.MARKERS["fr-senat"]))


if __name__ == "__main__":
    unittest.main()
