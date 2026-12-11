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

    def test_a_one_read_as_a_letter_and_a_page_run_into_one_line(self):
        ocr = ("Wysoki Sejm raczy następujące poprawki :\nl) wart. l w pkt 12:\n\"4. W planie:\nl) strefy;\n"
               "2) gminne.\";\n-KPKO\n-odrzucić\n2) w art. 2 skreślić ust. 1;\n-KPKO\n-odrzucić\n")
        got = pl.items(ocr, pl._POPR_START)
        self.assertEqual(sorted(got), [1, 2])
        self.assertIn("gminne", got[1])
        self.assertEqual(got[2], "w art. 2 skreślić ust. 1;")
        self.assertEqual(sorted(pl.items(ocr.replace("2) w art. 2 skreślić", "2) zawiera umowę"),
                                         pl._POPR_START)), [1])          # out of place: never an item
        run = ("Druk nr 1022-A  " + "słowo " * 80 + " wnosi:  Wysoki Sejm raczy wniosek i następujące poprawki:   "
               "odrzucić projekt ustawy;  – KP PiS – odrzucić 1) w art. 3 skreślić ust. 6 i 7;  – KP Konfederacja – "
               "odrzucić 2) w art. 3 w ust. 8 skreślić pkt 1;  – KP Konfederacja – odrzucić ")
        self.assertEqual(pl.items(run, pl._POPR_START),
                         {1: "w art. 3 skreślić ust. 6 i 7;", 2: "w art. 3 w ust. 8 skreślić pkt 1;"})


if __name__ == "__main__":
    unittest.main()
