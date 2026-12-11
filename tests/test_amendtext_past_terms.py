"""Amendment texts of past terms: Hungary's letters, Poland's print titles
(11 December 2026)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src import amendtext_hu as hu  # noqa: E402
from src import amendtext_pl as pl  # noqa: E402

LETTER = ("t#remánlszárn. I\n/114'1L(\nBizottsági módosító iavaslat\nTisztelt Alelnök Úr!\n"
          "az Országgy űlésről szóló T/6391. számú\ntörvényjavaslathoz az alábbi\nmódosító javaslato t\n"
          "terjeszti elő:\nA bizottság a 64. § módosítását javasolja.\nI N D O K O L Ás\nMert kell.")


class Hungary(unittest.TestCase):
    def test_the_letter_names_its_bill(self):
        self.assertTrue(hu.names_paper(LETTER, "6391"))
        self.assertFalse(hu.names_paper(LETTER, "639"))
        self.assertFalse(hu.names_paper(LETTER, "391"))

    def test_the_purpose_is_the_change_alone(self):
        self.assertEqual(hu.letter_purpose(LETTER), "A bizottság a 64. § módosítását javasolja.")
        self.assertEqual(hu.letter_purpose("nothing here"), "")


class Poland(unittest.TestCase):
    def test_a_past_terms_print_is_titled_by_its_own_record(self):
        r = pl.PolandReader(None)
        r._titles = {"2528": "Sprawozdanie Komisji o czym innym"}     # the 10th term's 2528
        r._prints = {(9, "2528"): {"title": "Rządowy projekt ustawy"},
                     (9, "2732"): {"title": "Uchwała Senatu w sprawie ustawy"}}
        seen = []
        r._read = lambda term, num, how: (seen.append((term, num, how)) or ({1: "skreślić art. 2"}, num, "u"))
        row = {"key": "k", "term": 9, "topic": "poprawka 1", "title": "poprawka 1 | o uchwale Senatu",
               "prints": ["2528", "2732"]}
        out = r.fetch(row, r.refs(row))
        self.assertEqual((out.status, seen), ("ok", [(9, "2732", "senat")]))
        self.assertIn("druk 2732", out.refs)


if __name__ == "__main__":
    unittest.main()
