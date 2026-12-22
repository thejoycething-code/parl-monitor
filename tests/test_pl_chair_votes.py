"""The chair's words place the 9th term's amendment votes (22 December 2026)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import pl_chair_votes as cv  # noqa: E402
from src import amendtext_pl as pl  # noqa: E402

DAY = ("Przystępujemy do rozpatrzenia punktu 30. porządku dziennego: Sprawozdanie Komisji o uchwale Senatu "
       "w sprawie ustawy o zmianie ustawy o pomocy społecznej (druki nr 1108 i 1110). Głosujemy. Kto z pań i "
       "panów posłów jest za odrzuceniem poprawek 1., 5. i 8., zechce nacisnąć przycisk. Kto jest przeciw? Kto "
       "się wstrzymał? Głosowało 449 posłów. Za - 3, 438 - przeciw, 8 się wstrzymało. Wyniki głosowania Sejm "
       "poprawki przyjął. W 2. poprawce Senat proponuje. Kto z pań i panów posłów jest za odrzuceniem 2. "
       "poprawki, zechce nacisnąć przycisk. Kto jest przeciw? Kto się wstrzymał? Głosowało 446 posłów. "
       "Większość bezwzględna - 224. Za - 1, przeciw - 443, wstrzymało się 2. Wyniki głosowania Sejm poprawkę "
       "przyjął. Rozpatrujemy 75. wniosek mniejszości. Głosujemy. Kto jest za? Kto jest przeciw? Kto się "
       "wstrzymał? Głosowało 450. 209 - za, 234 - przeciw, 7 się wstrzymało. Wyniki głosowania Wniosek "
       "przepadł. 76. wniosek mniejszości. Głosujemy. Kto jest za? Kto jest przeciw? Kto się wstrzymał? "
       "Głosowało 450. 209 - za, 234 - przeciw, 7 się wstrzymało. Wyniki głosowania Wniosek przepadł. Kto z "
       "pań i panów posłów jest za przyjęciem 9. poprawki, zechce nacisnąć przycisk. Kto jest przeciw? Kto się "
       "wstrzymał? Głosowało 444 posłów. Nikt nie był za, 440 - przeciw, 4 się wstrzymało. Wyniki")


class ChairEvents(unittest.TestCase):
    def test_each_vote_its_question_counts_and_prints(self):
        evs = cv.events(DAY)
        self.assertEqual([e[0] for e in evs], ["odrzuceniem poprawek 1., 5. i 8.", "odrzuceniem 2. poprawki",
                                               "przyjęciem 75. wniosku mniejszości",
                                               "przyjęciem 76. wniosku mniejszości", "przyjęciem 9. poprawki"])
        self.assertEqual(evs[0][1:4], (449, [3, 8, 438], ["1108", "1110"]))
        self.assertEqual(evs[0][4], 30)
        self.assertEqual(evs[1][2], [1, 2, 443])            # the majority read out is not a count
        self.assertEqual(evs[4][2], [0, 4, 440])            # "Nikt nie był za"

    def test_votes_with_the_same_counts_go_in_order(self):
        votes = [("k1", 1, 3, 438, 8, 449, "x"), ("k2", 2, 443, 1, 2, 446, "x"),
                 ("k4", 4, 209, 234, 7, 450, "x"), ("k3", 3, 209, 234, 7, 450, "x"),
                 ("k5", 5, 0, 440, 4, 444, "x")]
        got = cv.match_day(votes, cv.events(DAY))
        self.assertEqual(got["k3"][0], "przyjęciem 75. wniosku mniejszości")
        self.assertEqual(got["k4"][0], "przyjęciem 76. wniosku mniejszości")
        self.assertEqual(got["k1"], ("odrzuceniem poprawek 1., 5. i 8.", ["1108", "1110"]))

    def test_a_vote_whose_own_topic_names_the_numbers_wins_a_tie(self):
        votes = [("k3", 3, 209, 234, 7, 450, "głosowanie nad przyjęciem 76. wniosku mniejszości"),
                 ("k4", 4, 209, 234, 7, 450, "głosowanie nad przyjęciem 75. wniosku mniejszości")]
        got = cv.match_day(votes, cv.events(DAY))
        self.assertEqual(got["k4"][0], "przyjęciem 75. wniosku mniejszości")

    def test_the_reader_takes_the_chairs_words(self):
        q = "głosowanie nad odrzuceniem poprawek 1., 5. i 8."
        row = {"topic": q, "title": "Sprawozdanie Komisji o uchwale Senatu w sprawie ustawy"}
        self.assertEqual(pl.kind_of(row), "senat")
        self.assertEqual(pl.vote_numbers(row), [1, 5, 8])


if __name__ == "__main__":
    unittest.main()


class ChairPrintsOfThePoint(unittest.TestCase):
    """A vote takes the prints named under its own point, never an earlier
    point's (22 December 2026: 1,126 had the point before's)."""

    TEXT = ("Przystępujemy do rozpatrzenia punktu 6. porządku dziennego: Sprawozdanie (druki nr 400 i 406). "
            "Kto z pań i panów posłów jest za przyjęciem 1. poprawki, zechce nacisnąć przycisk. Głosowało 400 "
            "posłów. 100 - za, 290 - przeciw, 10 się wstrzymało. Wyniki głosowania. Powracamy do rozpatrzenia "
            "punktu 7. porządku dziennego: Sprawozdanie Komisji. Dodatkowe sprawozdanie komisji to druk nr 390-A. "
            "Komisja wnosi o uchwalenie projektu ustawy z druku nr 390. Kto z pań i panów posłów jest za "
            "przyjęciem 2. poprawki, zechce nacisnąć przycisk. Głosowało 401 posłów. 101 - za, 290 - przeciw, "
            "10 się wstrzymało. Wyniki głosowania. Przystępujemy do rozpatrzenia punktu 8. porządku dziennego: "
            "Sprawozdanie. Kto z pań i panów posłów jest za przyjęciem 3. poprawki, zechce nacisnąć przycisk. "
            "Głosowało 402 posłów. 102 - za, 290 - przeciw, 10 się wstrzymało. Wyniki")

    def test_prints_named_under_the_point_only(self):
        evs = cv.events(self.TEXT)
        self.assertEqual([(e[3], e[4]) for e in evs], [(["400", "406"], 6), (["390-A", "390"], 7), ([], 8)])


class ChairPrintsChecked(unittest.TestCase):
    def test_the_print_must_be_about_the_votes_bill(self):
        self.assertTrue(pl.same_act(
            "Pkt 28. porz. dzien. Sprawozdanie Komisji o poselskich projektach ustaw: o zmianie ustawy o ochronie "
            "zwierząt oraz niektórych innych ustaw, o zmianie ustawy o ochronie zwierząt",
            "Sprawozdanie Komisji Rolnictwa i Rozwoju Wsi o poselskim projekcie ustawy o zmianie ustawy o ochronie "
            "zwierząt oraz o poselskim projekcie ustawy"))
        self.assertFalse(pl.same_act(
            "Pkt 15. porz. dzien. Sprawozdanie Komisji o poselskim projekcie ustawy o zmianie ustawy o "
            "Solidarnościowym Funduszu Wsparcia Osób Niepełnosprawnych oraz niektórych innych ustaw",
            "Sprawozdanie Komisji Finansów Publicznych o rządowym projekcie ustawy o zmianie ustawy o podatku "
            "akcyzowym"))


class Budget2020(unittest.TestCase):
    def test_the_reading_named_on_the_agenda_is_not_the_bill(self):
        self.assertTrue(pl.same_act(
            "Pkt 1. porz. dzien. Sprawozdanie Komisji o rządowym projekcie ustawy budżetowej na rok 2020 - trzecie "
            "czytanie", "Sprawozdanie Komisji Finansów Publicznych o rządowym projekcie ustawy budżetowej na rok 2020."))

    def test_a_number_the_print_leaves_out_does_not_end_the_list(self):
        text = ("Komisja przedstawia następujące wnioski mniejszości:\n"
                "187) W części 13 zmniejszyć wydatki o kwotę 10.000 tys. zł\n– poseł Z. Czernow\n\n"
                "189) W części 13 zmniejszyć wydatki o kwotę 20.000 tys. zł\n– poseł Z. Czernow\n")
        found = pl.items(text.replace("187)", "1)").replace("189)", "3)"), pl._MINORITY_START)
        self.assertEqual(sorted(found), [1, 3])
