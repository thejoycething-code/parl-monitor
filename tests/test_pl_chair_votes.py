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
        self.assertEqual(evs[0][1:], (449, [3, 8, 438], ["1108", "1110"]))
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
