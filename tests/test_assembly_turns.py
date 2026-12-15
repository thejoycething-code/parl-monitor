"""PACE's and the OSCE PA's chairs (src/assembly_turns.py), from their channels' captions of 2 October and 8 July 2026."""

import datetime
import unittest

from src import assembly_turns as at
from src import es_youtube as yt
from src import file_clips as fc


def words(text, start=0.0, step=0.5):
    return [(start + i * step, w) for i, w in enumerate(text.split())]


FILL = " ".join(["the", "rule", "of", "law"] * 30)


class Turns(unittest.TestCase):
    def test_named_then_given_the_floor_until_the_next_name(self):
        w = words(">> Thank you. I call now Mr. Adam Bodnar from Poland. The floor is yours. >> Uh " + FILL +
                  " Thank you. >> Thank you. I call now Mr. Narek Galstyan from Armenia. The floor is yours. >> " + FILL)
        (lo, hi, heard), = at.turns(w, "Adam Bodnar")
        self.assertEqual(heard, "adam bodnar")
        self.assertTrue(6 < lo < 9 and 65 < hi < 72, (lo, hi))
        self.assertEqual(at.turns(w, "Adam Smith"), [])

    def test_the_osces_followed_by_is_not_a_handover(self):
        w = words("I would like to give the floor to Mr. Fogil and then he will be followed by Miss Eka Seagilli from "
                  "Georgia. Mr. Fogle, you have the floor. >> Thank you, " + FILL + " Thank you very much. >> And now I "
                  "would like to give the floor to Easy Pashilli from Georgia. " + FILL)
        (lo, hi, _heard), = at.turns(w, "Radosław Fogiel")
        self.assertGreater(hi - lo, 55)

    def test_thanks_by_first_name_end_a_report(self):
        w = words("I will give the floor first to Miss Farah Karimi and " + FILL + " Thank you very much Farah and to "
                  "the whole team. " + FILL)
        (lo, hi, _heard), = at.turns(w, "Farah Karimi")
        self.assertLess(hi - lo, 70)

    def test_i_call_on_the_member_states_is_not_a_name(self):
        self.assertEqual(at.handovers(words("This is why I call on the Venice Commission to act. I call on Turkish "
                                            "authorities to stop.")), [])


class Days(unittest.TestCase):
    def test_an_english_day_with_its_year_elsewhere(self):
        listed = [("a", "PACE autumn 2026 – 36th sitting – 2 October"), ("b", "PACE winter session 2025 – 2 October"),
                  ("c", "PACE autumn 2026 – 34th sitting – 12 October")]
        self.assertEqual([i for i, _t in yt.on_day(listed, datetime.date(2026, 10, 2), "pace")], ["a"])
        listed = [("y", "Standing Committee Meeting, Andorra, 7 Oct. 2026")]
        self.assertTrue(yt.on_day(listed, datetime.date(2026, 10, 7), "oscepa"))

    def test_the_assemblies_are_named_and_the_word_pace_is_not(self):
        for said, cc in (("at PACE on 2 October", "pace"), ("at the Council of Europe", "pace"),
                         ("at the OSCE Parliamentary Assembly", "oscepa"), ("in Strasbourg, European Parliament", "eu"),
                         ("at a good pace", None)):
            self.assertEqual(fc.named_country("clip Adam Bodnar " + said), cc)


if __name__ == "__main__":
    unittest.main()
