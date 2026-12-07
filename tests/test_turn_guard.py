"""A clip found by name keeps to the member's own turn, and a wrong name stays off the plate (src/turn_guard.py,
the mock-up review of 7 December 2026: Cantabria's consejero and the Câmara's President named as the member)."""

import unittest

from src import es_youtube as yt
from src import socialcut as sc
from src import turn_guard as tg


def said(text, at=0.0, step=0.5):
    return [(w, at + n * step, at + n * step + 0.4) for n, w in enumerate(text.split())]


# Cantabria, 1 December: her question, then the presidenta gives the consejero the floor (no mark of his own)
CANTABRIA = said("gracias presidenta " + "la educación pública necesita respuestas señor consejero " * 12
                 + "gracias señora díaz tiene la palabra el señor consejero de educación "
                 + "no sé si usted lo sabe pero es la página web de información " * 20)
# the Câmara, 3 December: the President's own words, then the floor to her at the stretch's end
CAMARA = said("solicitam as lideranças partidárias que convoquem os líderes ao plenário " * 8
              + "deliberarmos as matérias que estão na ordem do dia deputado soraya com a palavra")


class BoundTests(unittest.TestCase):

    def test_ends_where_the_floor_goes_to_someone_else(self):
        a, b = tg.bound(CANTABRIA, 0.0, CANTABRIA[-1][2], "Leticia Díaz Rodríguez")
        self.assertEqual(0.0, a)
        handover = next(w[1] for w in CANTABRIA[80:] if w[0] == "palabra")
        self.assertLessEqual(b, handover)
        self.assertGreater(b, 40)

    def test_nothing_theirs_when_the_floor_comes_at_the_end(self):
        self.assertIsNone(tg.bound(CAMARA, 0.0, CAMARA[-1][2], "Soraia Santos"))

    def test_untouched_without_handovers(self):
        words = said("nós defendemos a família brasileira " * 30)
        self.assertEqual((0.0, 50.0), tg.bound(words, 0.0, 50.0, "Soraia Santos"))

    def test_asking_for_the_floor_is_no_handover(self):
        words = said("presidente " + "o tema é grave " * 20 + "eu pedi a palavra senhor presidente " + "sim " * 40)
        self.assertEqual((0.0, words[-1][2]), tg.bound(words, 0.0, words[-1][2], "Soraia Santos"))


class PlateTests(unittest.TestCase):

    def test_no_plate_when_the_floor_comes_to_them_inside_the_clip(self):
        self.assertFalse(tg.plate_ok(CAMARA, 0.0, CAMARA[-1][2], "Soraia Santos"))

    def test_plate_when_the_clip_starts_with_their_handover(self):
        words = said("deputada soraia santos com a palavra " + "nós defendemos a família " * 20)
        self.assertTrue(tg.plate_ok(words, 0.0, words[-1][2], "Soraia Santos"))

    def test_an_unnamed_item_draws_no_plate(self):
        item = {"name": "", "party": "", "duration": 10.0, "cards": []}
        ass = sc.ass_document([item], sc.FONT, (1080, 1350), 1200, 60, 900, 40)
        self.assertNotIn("Shape", ass.split("[Events]")[-1])


class FullNameHandoverTests(unittest.TestCase):

    def test_a_common_surname_alone_is_not_her(self):
        words = [(n * 0.5, w) for n, w in enumerate(
            "concedo a palavra ao deputado pedro dos santos para falar".split() + ["obrigado"] * 30
            + "deputada soraya santos com a palavra".split() + ["família"] * 40
            + "concedo a palavra ao deputado pedro".split())]
        got = yt.turns_en(words, "Soraia Santos", marker=yt.mark_palavra)
        self.assertEqual(1, len(got))
        self.assertGreater(got[0][0], 20)


class TwiceGivenTests(unittest.TestCase):

    def test_the_floor_given_twice_starts_after_the_second(self):
        # the Câmara, 3 December 2026 (YouTube's captions): the clip was the President's words between the two
        text = ("concedo a palavra à eminente deputada Soraia Santos. Antes da deputada Soraia Santos proferir seu "
                "parecer solicito às lideranças partidárias que convoquem os líderes ao plenário. Teremos uma pauta "
                "extensa no dia de hoje. Deputada Soraia com a palavra. >> Gente, se me permite, eu vou fazer um "
                "resumo muito rápido " + "dada a importância da matéria " * 20
                + "concedo a palavra ao deputado Pedro Lupion")
        words = [(n * 0.5, w) for n, w in enumerate(text.split())]
        got = yt.turns_en(words, "Soraia Santos", marker=yt.mark_palavra)
        second = next(t for t, w in words if w == "Soraia" and t > 10)
        self.assertEqual(1, len(got))
        self.assertGreater(got[0][0], second)


if __name__ == "__main__":
    unittest.main()
