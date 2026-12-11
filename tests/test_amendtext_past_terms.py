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

    def test_the_additional_report_not_the_bills_own_autopoprawka(self):
        r = pl.PolandReader(None)
        r._titles = {"2865": "Rządowy projekt ustawy", "3119": "Sprawozdanie Komisji o rządowym projekcie"}
        row = {"term": 10, "prints": ["2865", "2865-A", "3119", "3119-A"]}
        self.assertEqual(r._choose(row, "poprawka"), ("3119-A", "list"))
        r._titles["2865"] = "Sprawozdanie Komisji o czym innym"      # two reports: still not said
        self.assertIsNone(r._choose(row, "poprawka")[0])

    def test_a_scanned_report_is_read_by_ocr_and_says_so(self):
        from unittest import mock
        from src import ocr
        text = ("Wysoki Sejm raczy następujące poprawki:\n1) w art. 1 skreślić pkt 2;\n- KP KO\n- przyjąć\n"
                "2) odręczne pismo;\n- KP KO\n- odrzucić\n")
        r = pl.PolandReader(None)
        r._titles = {"3043": "Sprawozdanie Komisji"}
        r._prints = {(10, "3043-A"): {"attachments": ["3043-A.pdf"]}}
        r._attachment = lambda *a: ("u", b"%PDF-")
        r._pdf_text = mock.Mock(side_effect=pl.Scanned("scanned, no text layer"))
        def row(n):
            return {"key": "k", "term": 10, "topic": "poprawka {0}".format(n), "title": "x",
                    "prints": ["3043", "3043-A"]}
        with mock.patch.object(ocr, "available", return_value=True), \
                mock.patch.object(ocr, "rendered_pdf_text", return_value=[(1, text.replace("- ", "\u2014 "))]):
            one, two = (r.fetch(row(n), r.refs(row(n))) for n in (1, 2))
        self.assertEqual(one.texts[0]["text"], "w art. 1 skreślić pkt 2;")
        self.assertIn("ocr:tesseract", one.refs)
        self.assertEqual(two.status, "unreadable")       # not a change to a text: never guessed
        r._items.clear()
        with mock.patch.object(ocr, "available", return_value=False), \
                mock.patch.object(ocr, "why_not", return_value="no OCR here"):
            self.assertIn("no OCR here", r.fetch(row(1), r.refs(row(1))).reason)

    def test_a_scans_misread_number_costs_its_own_item_only(self):
        text = ("Wysoki Sejm raczy następujące poprawki:\n1) skreślić art. 1;\n– KP KO\n– odrzucić\n"
                "Z) skreślić art. 2;\n1) asystentka;\n2) dietetyk;\n– KP KO\n– odrzucić\n"
                "3) w art. 3 skreślić ust. 1;\n– KP KO\n– przyjąć\n")
        got = pl.items(text, pl._POPR_START, scan=True)
        self.assertEqual(got, {1: "skreślić art. 1;", 3: "w art. 3 skreślić ust. 1;"})
        far = text.replace("3) w art. 3", "9) w art. 3")           # too far on: not this list
        self.assertEqual(sorted(pl.items(far, pl._POPR_START, scan=True)), [1])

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
