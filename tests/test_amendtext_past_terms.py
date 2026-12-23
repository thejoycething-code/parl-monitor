"""Amendment texts of past terms: Hungary's letters, Poland's print titles
(11 December 2026)."""
import json
import os
import sys
import unittest
from unittest import mock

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


class PolandPastWording(unittest.TestCase):
    """The 6th-8th terms' votes say it in a sentence; their prints come from
    the bill's process record (20 December 2026)."""

    def test_the_sentence_names_its_numbers(self):
        f = pl.old_form
        self.assertEqual(f("głosowanie nad przyjęciem 112. poprawki")[:2], ("poprawka", [112]))
        self.assertEqual(f("głosowanie nad przyjęciem poprawek 19. i 20.")[:2], ("poprawka", [19, 20]))
        self.assertEqual(f("głosowanie nad przyjęciem poprawek: 1., 4. i 12.")[:2], ("poprawka", [1, 4, 12]))
        self.assertEqual(f("głosowanie nad przyjęciem poprawki 9. wraz z konsekwencją")[:2], ("poprawka", [9]))
        self.assertEqual(f("głosowanie nad przyjęciem wniosków mniejszości od 3. do 5.")[:2], ("mniejszosc", [3, 4, 5]))
        self.assertEqual(f("głosowanie nad odrzuceniem 22. poprawki Senatu"), ("poprawka", [22], True, "odrzuceniem"))
        self.assertEqual(f("głosowanie nad przyjęciem poprawki")[:2], ("poprawka", []))
        # two lists or a lettered part: never read
        self.assertIsNone(f("głosowanie nad przyjęciem 1. wniosku mniejszości oraz 2. poprawki"))
        self.assertIsNone(f("głosowanie nad przyjęciem poprawek: 1. lit. c, 4. lit. b, 12."))
        self.assertIsNone(f("głosowanie nad przyjęciem w całości projektu ustawy w brzmieniu z druku nr 3786, "
                            "wraz z przyjętymi poprawkami"))

    def test_kinds(self):
        senate = "Pkt 9. porz. dzien. Sprawozdanie Komisji o stanowisku Senatu w sprawie ustawy o radiofonii"
        self.assertEqual(pl.kind_of({"topic": "głosowanie nad odrzuceniem 2. poprawki", "title": senate}), "senat")
        self.assertIsNone(pl.kind_of({"topic": "głosowanie nad odrzuceniem 2. poprawki", "title": "Pkt 3. inne"}))
        self.assertEqual(pl.kind_of({"topic": "głosowanie nad przyjęciem 1. wniosku mniejszości", "title": "x"}),
                         "mniejszosc")
        self.assertEqual(pl.kind_of({"topic": "wnioski mniejszości nr 2-15", "title": "x"}), "mniejszosc")
        self.assertEqual(pl.vote_numbers({"topic": "wnioski mniejszości nr 2-4"}), [2, 3, 4])

    INDEX = {"8": {"processes": [
        {"n": "2861", "votes": [[71, "Pkt 7. porz. dzien. Sprawozdanie Komisji o projekcie ustawy - Prawo oświatowe"]],
         "reports": ["2951", "2951-A"], "senate": ["3031"], "senate_sittings": [72],
         "senate_title": "Uchwała Senatu RP w sprawie ustawy - Prawo oświatowe."},
        {"n": "2900", "votes": [[71, "Pkt 8. porz. dzien. Sprawozdanie Komisji o innym projekcie"]],
         "reports": ["3000"], "senate": ["3040"], "senate_sittings": [72],
         "senate_title": "Uchwała Senatu RP w sprawie ustawy o czymś innym."}]}}

    def test_a_past_vote_links_by_its_bills_recorded_vote(self):
        got = pl.index_prints(self.INDEX, 8, 71, "Pkt 7. porz. dzien. Sprawozdanie Komisji o projekcie "
                              "ustawy  - Prawo oświatowe", "poprawka")
        self.assertEqual(got, [["2951", "Sprawozdanie Komisji"], ["2951-A", "Dodatkowe sprawozdanie Komisji"]])
        self.assertEqual(pl.index_prints(self.INDEX, 8, 70, "Pkt 7. porz. dzien. Sprawozdanie Komisji o projekcie "
                                         "ustawy - Prawo oświatowe", "poprawka"), [])          # another sitting

    def test_a_senate_vote_links_by_the_act_its_resolution_names(self):
        title = "Pkt 9. porz. dzien. Sprawozdanie Komisji o uchwale Senatu w sprawie ustawy – Prawo oświatowe"
        self.assertEqual(pl.index_prints(self.INDEX, 8, 72, title, "senat"), [["3031", "Uchwała Senatu"]])
        self.assertEqual(pl.index_prints(self.INDEX, 8, 72, "Pkt 9. o uchwale Senatu w sprawie ustawy o x", "senat"),
                         [])                                                     # two at the sitting, neither named
        one = {"8": {"processes": self.INDEX["8"]["processes"][:1]}}
        self.assertEqual(pl.index_prints(one, 8, 72, "Pkt 9. o uchwale Senatu w sprawie ustawy o x", "senat"),
                         [])                                       # the only one at the sitting, but another act
        joint = {"8": {"processes": [dict(self.INDEX["8"]["processes"][0], n=x) for x in ("2861", "2862")]}}
        self.assertEqual(pl.index_prints(joint, 8, 72, title, "senat"), [["3031", "Uchwała Senatu"]])  # joined bills

    def test_the_reader_reads_a_past_vote_through_the_index(self):
        r = pl.PolandReader(None)
        r._index = self.INDEX
        seen = []
        r._read = lambda term, num, how: (seen.append((term, num, how)) or ({4: "skreślić art. 2"}, num, "u"))
        pairs = r.past_prints(8, 71, "Pkt 7. porz. dzien. Sprawozdanie Komisji o projekcie ustawy - Prawo oświatowe",
                              "poprawka")
        r._past.update({(8, n): t for n, t in pairs})
        row = {"key": "pl-8-71-12", "term": 8, "topic": "głosowanie nad przyjęciem 4. poprawki", "title": "x",
               "prints": [n for n, _ in pairs]}
        out = r.fetch(row, r.refs(row))
        self.assertEqual((out.status, seen), ("ok", [(8, "2951-A", "list")]))

    def test_an_unnumbered_poprawka_is_the_lists_only_item(self):
        r = pl.PolandReader(None)
        r._titles = {"500": "Sprawozdanie Komisji"}
        r._read = lambda term, num, how: ({1: "skreślić art. 2"}, num, "u")
        row = {"key": "k", "term": 10, "topic": "poprawka", "title": "x", "prints": ["500", "500-A"]}
        out = r.fetch(row, r.refs(row))
        self.assertEqual((out.status, out.texts[0]["text"]), ("ok", "skreślić art. 2"))
        r._items.clear()
        r._read = lambda term, num, how: ({1: "a", 2: "b"}, num, "u")
        self.assertEqual(r.fetch(row, r.refs(row)).status, "unreadable")          # two items: not said which

    def test_a_scanned_cover_is_read_by_ocr_before_the_typed_bill(self):
        from unittest import mock
        from src import ocr
        r = pl.PolandReader(None)
        r._pdf_text = lambda raw: "\n=====PAGE\n\n=====PAGE\n" + "Projekt USTAWA art. 1 " * 20
        cover = "Komisja wnosi:\nnastępujące wnioski mniejszości:\n1) w art. 1 skreślić pkt 2;\n– poseł X\n"
        with mock.patch.object(ocr, "available", return_value=True), \
                mock.patch.object(ocr, "rendered_pdf_text", return_value=[(1, cover), (2, "")]) as ren:
            text, scan = r._text(b"%PDF-", 10, "2175", pl._MINORITY_START)
        self.assertEqual(ren.call_args.kwargs.get("max_pages"), 2)
        self.assertTrue(scan)
        self.assertEqual(pl.items(text, pl._MINORITY_START, scan=True), {1: "w art. 1 skreślić pkt 2;"})

    def test_a_senate_resolution_with_no_word_file_is_read_from_its_pdf(self):
        r = pl.PolandReader(None)
        r._prints = {(9, "3224"): {"attachments": ["3224.pdf"]}}
        r._attachment = lambda term, num, rec, ext: (None, None) if ext == ".docx" else ("u", b"%PDF-")
        r._pdf_text = lambda raw: ("Senat wprowadza do jej tekstu następujące poprawki:\n"
                                   "1) w art. 1 skreśla się pkt 2;\n2) w art. 3 dodaje się ust. 4;\n"
                                   "MARSZAŁEK SENATU\n")
        found, src, url = r._read(9, "3224", "senat")
        self.assertEqual(found, {1: "w art. 1 skreśla się pkt 2;", 2: "w art. 3 dodaje się ust. 4;"})


class PolandSingleChange(unittest.TestCase):
    def test_a_report_with_one_unnumbered_poprawka(self):
        text = ("Komisja wnosi:\nW y s o k i S e j m raczy następującą poprawkę:\n"
                "w art. 1 w pkt 2 ust. 3 nadać brzmienie: „3. Zakaz obowiązuje.”.\n"
                "– KP Polska 2050\n– przyjąć\nWarszawa, dnia 28 listopada 2023 r.\n")
        self.assertEqual(pl.items(text, pl._POPR_START),
                         {1: "w art. 1 w pkt 2 ust. 3 nadać brzmienie: „3. Zakaz obowiązuje.”."})
        self.assertEqual(pl.items(text.replace("w art. 1 w pkt 2", "Komisja dziękuje; art. 1"), pl._POPR_START), {})

    def test_an_ocr_item_on_the_bill_as_a_whole_opens(self):
        text = ("raczy następujące poprawki:\nl) w art. l skreślić pkt 2;\n-KPKO\n-przyjąć\n"
                "2) w projekcie ustawy: a) w art. 3 skreślić ust. 1;\n-KPKO\n-odrzucić\n")
        self.assertEqual(sorted(pl.items(text, pl._POPR_START)), [1, 2])

    def test_a_word_like_the_signature_inside_an_item_does_not_end_the_list(self):
        text = ("raczy następujące poprawki:\n1) w art. 2 nadać brzmienie: „Art. 2. Organ składa\n"
                "sprawozdawczym okresie raport.”;\n– KP PiS\n– przyjąć\n2) w art. 3 skreślić ust. 1;\n– KP PiS\n– odrzucić\n"
                "Sprawozdawca\n")
        self.assertEqual(sorted(pl.items(text, pl._POPR_START)), [1, 2])

    def test_an_opening_broken_over_two_lines(self):
        text = ("przedstawiają na żądanie wnioskodawcy, następujące wnioski\nmniejszości:\n"
                "1) skreślić art. 142;\n– posłowie A. Gomoła\n2) w art. 146 skreślić pkt 4;\n– posłowie A. Gomoła\n")
        self.assertEqual(sorted(pl.items(text, pl._MINORITY_START)), [1, 2])

    def test_a_single_second_reading_poprawka_print_is_found(self):
        r = pl.PolandReader(None)
        r._prints = {(9, "1215"): {"additionalPrints": [
            {"number": "1215-001", "title": "Do druku nr 1215 - poprawka zgłoszona w drugim czytaniu",
             "attachments": ["1215-001.pdf"]}]}}
        r._attachment = lambda term, num, rec, ext: ("u", b"%PDF-")
        r._pdf_text = lambda raw: "1) w art. 2 skreślić ust. 3;\n– KP X\n"
        found, src, url = r._read(9, "1215", "second-reading")
        self.assertEqual((src, sorted(found)), ("1215-001", [1]))


class PolandPastWordingMore(unittest.TestCase):
    def test_lists_with_ranges_and_the_senate_named_first(self):
        f = pl.old_form
        self.assertEqual(f("głosowanie nad przyjęciem poprawek: 1., 4. oraz od 13. do 15. i 26.")[1], [1, 4, 13, 14, 15, 26])
        self.assertEqual(f("głosowanie nad odrzuceniem poprawek Senatu 4. i 10."), ("poprawka", [4, 10], True, "odrzuceniem"))

    def test_a_motion_and_its_identical_poprawka_read_as_the_motion(self):
        f = pl.old_form
        self.assertEqual(f("głosowanie nad przyjęciem 9. wniosku mniejszości oraz tożsamej poprawki 24.")[:2],
                         ("mniejszosc", [9]))
        self.assertIsNone(f("głosowanie nad przyjęciem 1. wniosku mniejszości oraz 2. poprawki"))   # not identical


class PolandOldPrintLayouts(unittest.TestCase):
    """Text layers and scans of 2008-2025 prints (21 December 2026)."""

    def test_a_2008_resolution_with_split_words_and_straight_quotes(self):
        text = ("Senat ... państwowe, wprowadza do jej tekstu nast ępujące \npoprawki: \n"
                "1)  tytuł ustawy otrzymuje brzmienie: \n\"o zmianie ustawy\"; \n"
                "2)  po art. 1 dodaje się art. 1a w brzmieniu: \n\"Art. 1a. W ustawie wprowadza się zmiany: \n"
                "1) art. 3 otrzymuje brzmienie: \n\"Art. 3. Treść.\"; \n2) art. 4 skreśla się;\"; \n"
                "3)  skreśla się art. 2. \n MARSZAŁEK SENATU \n")
        found = pl.senate_pdf_items(text)
        self.assertEqual(sorted(found), [1, 2, 3])
        self.assertIn("Art. 3. Treść", found[2])
        self.assertEqual(found[3], "skreśla się art. 2.")

    def test_one_unnumbered_senate_poprawka(self):
        text = ("Polskiej, wprowadza do jej tekstu następującą poprawkę: \n \n"
                "- w art. 2 wyrazy \"23 maja\" zastępuje się wyrazami \n\"17 maja\". \n \n MARSZAŁEK SENATU \n")
        self.assertEqual(pl.senate_pdf_items(text), {1: 'w art. 2 wyrazy "23 maja" zastępuje się wyrazami "17 maja".'})

    def test_a_scanned_resolution_drops_the_item_before_a_misread_number(self):
        text = ("innych ustaw, wprowadza do jej tekstu następujące poprawki:\n"
                "1) w art. 1 pkt 1 otrzymuje brzmienie:\n„„2. Po przeprowadzeniu wywiadu.”,\n"
                "2) w art. 1 w pkt 8 dodaje się dwukropek;\n4 w art. 1 w pkt 17 skreśla się wyrazy;\n"
                "5) wart. 1 w pkt 18 wyraz „wydatki” zastępuje się wyrazem „koszty”;\n"
                "6) dodaje się art. 5a w brzmieniu:\n„Art. 5a. Treść.”;\n")
        found = pl.senate_pdf_items(text, scan=True)
        self.assertEqual(sorted(found), [1, 5, 6])       # 2 held 4's text: left out
        self.assertIn("Po przeprowadzeniu", found[1])

    def test_a_scanned_second_reading_sheet_headed_by_its_date(self):
        text = ("Do druku nr 376\nWarszawa, dnia 15 maja 2024 r.\nPoprawki\nzgłoszone w czasie drugiego czytania\n"
                "1) wart. 27 w ust. 3 wyraz „zeznań” zastąpić wyrazem „oświadczeń”;\n– KPKO\n"
                "2) art. 57 nadać brzmienie:\n„Art. 57. Treść.”;\n– KPKO\n")
        found = pl.items(text, None, scan=True)
        self.assertEqual(sorted(found), [1, 2])

    def test_ocr_spaced_wart_opens_an_item(self):
        text = ("Sejm raczy uchwalić następujące poprawki:\nl) w art. l w pkt l nadać brzmienie: \"x\";\n-KPKO\n-przyjąć\n"
                "2) wa rt. l w pkt 4 skreślić wyrazy \"art. 2l e,\";\n-KPKO\n-przyjąć\n"
                "lO) wa rt. l w pkt 4 wyrazy zastąpić;\n")
        found = pl.items(text, None, scan=True)
        self.assertIn(2, found)


class PolandPrintFiles(unittest.TestCase):
    def test_a_minority_list_under_its_own_heading(self):
        text = ("wnoszą:\nWysoki Sejm uchwalić raczy załączony projekt ustawy.\n=====PAGE\n2156wm\n"
                "Wnioski mniejszości\n1) skreślić art. 2;\n– poseł M. Suchoń\n2) w art. 5 skreślić pkt 1;\n– poseł M. Wójcik\n")
        self.assertEqual(sorted(pl.items(text, pl._MINORITY_START)), [1, 2])

    def test_the_prints_own_file_before_its_annex(self):
        class Client:
            def get_bytes(self, url, feed, slug, archive=False):
                return url
        r = pl.make_reader(Client())
        url, raw = r._attachment(8, "3021", {"attachments": ["3021-zał.pdf", "3021.pdf"]}, ".pdf")
        self.assertTrue(url.endswith("/3021.pdf"))

    def test_the_senate_resolution_before_its_grounds(self):
        class Client:
            def get_bytes(self, url, feed, slug, archive=False):
                return url
        r = pl.make_reader(Client())
        url, raw = r._attachment(9, "2343", {"attachments": ["2343.pdf", "2343-uzas.docx", "2343-uchwała.docx"]}, ".docx")
        self.assertIn("uchwa", url)


class PolandOcrNumbers(unittest.TestCase):
    def test_a_split_ocr_ten_opens_item_ten(self):
        self.assertIsNotNone(pl.item_number("l O) wart. l w pkt 27 lit. a nadać brzmienie:", 10))
        self.assertIsNone(pl.item_number("l O) wart. l w pkt 27", 11))


class PolandRenamedActs(unittest.TestCase):
    PROCS = [{"n": "1", "title": "Rządowy projekt ustawy o udziale społeczeństwa w ochronie środowiska oraz o "
                                 "ocenach oddziaływania na środowisko", "senate_sittings": [23], "senate": ["700"]},
             {"n": "2", "title": "Rządowy projekt ustawy o zmianie ustawy o drogach publicznych",
              "senate_sittings": [23], "senate": ["701"]}]

    def test_a_renamed_act_links_to_its_bill(self):
        index = {"6": {"processes": self.PROCS}}
        title = ("Pkt 26. porz. dzien. Sprawozdanie Komisji o stanowisku Senatu w sprawie ustawy o udostępnianiu "
                 "informacji o środowisku i jego ochronie, udziale społeczeństwa w ochronie środowiska oraz o "
                 "ocenach oddziaływania na środowisko")
        self.assertEqual(pl.index_prints(index, 6, 23, title, "senat"), [["700", "Uchwała Senatu"]])

    def test_an_act_like_none_links_nothing(self):
        index = {"6": {"processes": self.PROCS}}
        title = "Pkt 2. porz. dzien. Sprawozdanie Komisji o uchwale Senatu w sprawie ustawy o Komitecie do Spraw Sportu"
        self.assertEqual(pl.index_prints(index, 6, 23, title, "senat"), [])


class PolandSenateNoOpening(unittest.TestCase):
    def test_the_list_starts_after_the_resolutions_heading(self):
        text = ("Z poważaniem\n=====PAGE\nU C H W A Ł A \nS E N A T U  R Z E C Z Y P O S P O L IT E J  P O L S K I E J \n"
                "w sprawie ustawy o postępowaniu wobec osób z zaburzeniami psychicznymi \n \n"
                "1)  w art. 1 pkt 1 otrzymuje brzmienie: \n„1) treść”;\n2)  w art. 32 w ust. 1 skreśla się zdanie drugie; \n"
                " MARSZAŁEK SENATU \n")
        self.assertEqual(sorted(pl.senate_pdf_items(text)), [1, 2])


class PolandSenate2007(unittest.TestCase):
    PROCS = [{"n": "1568", "title": "Poselski projekt ustawy - Kodeks wyborczy", "senate_sittings": [82], "senate": ["3730"]},
             {"n": "2713", "title": "Obywatelski projekt ustawy o zmianie ustawy - Ordynacja wyborcza do Sejmu "
                                    "Rzeczypospolitej Polskiej i Senatu oraz wprowadzenie parytetu na listach",
              "senate_sittings": [82], "senate": ["3732"]},
             {"n": "3586", "title": "Komisyjny projekt ustawy - Przepisy wprowadzające ustawę - Kodeks wyborczy",
              "senate_sittings": [82], "senate": ["3731"]},
             {"n": "914", "title": "Komisyjny projekt ustawy o zmianie ustawy - Prawo o ruchu drogowym",
              "senate_sittings": [41], "senate": ["1870"]},
             {"n": "1717", "title": "Rządowy projekt ustawy o towarach paczkowanych", "senate_sittings": [41],
              "senate": ["1933"]}]

    def test_the_titles_most_alike(self):
        index = {"6": {"processes": self.PROCS}}
        title = "Pkt 13. porz. dzien. Sprawozdanie Komisji o stanowisku Senatu w sprawie ustawy Przepisy wprowadzające ustawę - Kodeks wyborczy"
        self.assertEqual(pl.index_prints(index, 6, 82, title, "senat"), [["3731", "Uchwała Senatu"]])

    def test_an_act_that_took_in_a_second_law(self):
        index = {"6": {"processes": self.PROCS}}
        title = ("Pkt 21. porz. dzien. Sprawozdanie Komisji o stanowisku Senatu w sprawie ustawy o zmianie ustawy - "
                 "Prawo o ruchu drogowym oraz ustawy o ubezpieczeniach obowiązkowych")
        self.assertEqual(pl.index_prints(index, 6, 41, title, "senat"), [["1870", "Uchwała Senatu"]])

    def test_a_space_inside_a_straight_quotation_still_closes_it(self):
        self.assertEqual(pl.quote_depth('a) w ust. 2 wyraz "wspierającej " zastępuje się wyrazem "wspieranej",'), 0)
        self.assertEqual(pl.quote_depth('"Art. 1a. W ustawie'), 1)

    def test_an_unclosed_straight_quotation_does_not_end_the_list(self):
        text = ("Senat wprowadza do jej tekstu następujące poprawki: \n1)  w art. 10 dodaje się pkt 11a w brzmieniu: \n"
                '"11a) wyrażanie opinii; \n2)  w art. 12 dodaje się ust. 6 w brzmieniu: \n"6. Kadencja wygasa."; \n'
                '3)  w art. 15 skreśla się wyrazy "Programowej"; \n MARSZAŁEK SENATU \n')
        self.assertEqual(sorted(pl.senate_pdf_items(text)), [1, 2, 3])


class PolandPreamble(unittest.TestCase):
    def test_a_motion_on_the_preamble_opens_in_a_scan(self):
        text = ("wnioskodawców, następujące wnioski mniejszości:\n1) preambule nadać brzmienie:\n„Treść.”;\n"
                "– poseł A. B.\n2) wart. 1 skreślić pkt 3;\n– poseł A. B.\n")
        self.assertEqual(sorted(pl.items(text, pl._MINORITY_START, scan=True)), [1, 2])


class PolandAutopoprawka(unittest.TestCase):
    def test_a_lone_autopoprawka_sends_the_vote_to_the_reports_additional_report(self):
        r = pl.PolandReader(None)
        r._prints = {(9, "2697"): {"title": "Rządowy projekt ustawy o środkach nadzwyczajnych"},
                     (9, "2697-A"): {"title": "Autopoprawka do rządowego projektu ustawy"},
                     (9, "2698"): {"title": "Sprawozdanie Komisji o rządowym projekcie ustawy"}}
        seen = []
        r._read = lambda term, num, how: (seen.append((num, how)) or ({9: "skreślić art. 2"}, num + "-A", "u"))
        row = {"key": "k", "term": 9, "topic": "poprawka 9", "title": "poprawka 9", "prints": ["2697", "2697-A", "2698"]}
        out = r.fetch(row, r.refs(row))
        self.assertEqual((out.status, seen), ("ok", [("2698", "second-reading")]))

    def test_an_ocr_wnosi_still_opens_the_list(self):
        text = ("po rozpatrzeniu poprawek\nwnos1: \n1) art. 2 nadać brzmienie: \"x\";\n-KP Lewica\n"
                "2) w art. 4 skreślić ust. 2;\n-KP Lewica\n")
        self.assertEqual(sorted(pl.items(text, pl._POPR_START)), [1, 2])


class PolandSenate2011(unittest.TestCase):
    def test_a_quotation_that_starts_with_a_comma(self):
        self.assertEqual(pl.quote_depth('a) w ust. 4 wyrazy "albo ust. 8" zastępuje się wyrazami ", albo na okres'), 1)
        self.assertEqual(pl.quote_depth('";'), -1)
        self.assertEqual(pl.quote_depth('wyrazy ", art. 27" zastępuje się'), 0)

    def test_a_stray_dot_before_the_number(self):
        text = ("Senat wprowadza do jej tekstu następujące poprawki: \n1) w art. 2 skreśla się pkt 3; \n"
                ". 2) w art. 3 skreśla się pkt 4; \n3) w art. 4 skreśla się pkt 5; \n MARSZAŁEK SENATU \n")
        self.assertEqual(sorted(pl.senate_pdf_items(text)), [1, 2, 3])

    def test_an_inner_quotation_closed_once_does_not_end_the_list(self):
        text = ("Senat wprowadza do jej tekstu następujące poprawki: \n1)  w art. 1 w pkt 9, § 8 otrzymuje brzmienie: \n"
                "„§ 8. Wyborca wrzuca kartę w kopercie, zwanej dalej „kopertą.”, \n"
                "2)  w art. 1 w pkt 10 skreśla się wyrazy „lub karty”; \n"
                "3)  w art. 2 skreśla się pkt 4; \n MARSZAŁEK SENATU \n")
        self.assertEqual(sorted(pl.senate_pdf_items(text)), [1, 2, 3])


class PolandTenthTermSheets(unittest.TestCase):
    def test_a_quoted_article_naming_the_committee_chair_does_not_end_the_list(self):
        text = ("wnosi:\nW y s o k i  S e j m  raczy następujące poprawki:\n1) po art. 63 dodać art. 63a w brzmieniu:\n"
                "„Art. 63a. 1. Jeżeli jest to niezbędne,\nPrzewodniczący Komisji może wystąpić do dostawcy.”;\n"
                "– Prezydent RP\n– odrzucić\n2) art. 64 nadać brzmienie:\n„Art. 64. Treść.”;\n– Prezydent RP\n"
                "Przewodniczący Komisji\n")
        found = pl.items(text, pl._POPR_START)
        self.assertEqual(sorted(found), [1, 2])
        self.assertIn("Przewodniczący Komisji może", found[1])

    def test_one_poprawka_on_the_preamble_paragraph(self):
        text = "wnosi:\nW y s o k i  S e j m  raczy następującą poprawkę:\nakapitowi drugiemu nadać brzmienie:\n„Treść.”;\n– poseł A. B.\n"
        self.assertEqual(sorted(pl.items(text, pl._POPR_START)), [1])

    def test_a_sheet_with_one_unnumbered_poprawka(self):
        text = ("Do druku nr 1571\nWarszawa, dnia 9 września 2025 r.\nPoprawka\nzgłoszona w czasie drugiego czytania\n"
                "do rządowego projektu ustawy\n(druki nr 1431 i 1571)\nw art. 1 w pkt 2 ust. 28 nadać brzmienie:\n"
                "„28. Zakład udostępnia dane.”.\n– KP PiS\nSporządzono w Biurze Legislacyjnym\n")
        self.assertEqual(list(pl.items(text, None, scan=True)), [1])

    def test_a_scanned_sheet_that_opens_on_a_footnote(self):
        text = ("(druki nr 1889 i 3429)\n1) w odnośniku nr 1 do tytułu ustawy dodać wyrazy „x”;\n– KP Rozwój Plus\n"
                "2) wart. 1 skreślić pkt 2;\n– KP Rozwój Plus\n")
        self.assertEqual(sorted(pl.items(text, None, scan=True)), [1, 2])


class PolandMoversByInitial(unittest.TestCase):
    def test_motions_signed_by_initial_and_surname(self):
        text = ("wnioskodawców, następujące wnioski mniejszości: \n1) w art. 1 w pkt 98 skreślić lit. b; \n"
                "– M. Suchoń, W. Wilk, J. Meysztowicz \n2) w art. 1 skreślić pkt 107; \n– M. Suchoń \n")
        self.assertEqual(sorted(pl.items(text, pl._MINORITY_START)), [1, 2])

    def test_a_quoted_dash_line_is_no_mover(self):
        self.assertIsNone(pl._MOVER.match("– w art. 5 skreśla się ust. 2"))


class PolandBudgetMotions(unittest.TestCase):
    def test_numbers_alone_and_movers_with_no_dash(self):
        text = ("na żądanie wnioskodawców, następujące wnioski mniejszości: \ndo części tekstowej: \n1) \n"
                "W art. 9 w ust. 1 pkt 3 nadać brzmienie: \n„3) wskaźnik 115,0%.” \n"
                "Wniosek nr 1 należy głosować łącznie z wnioskiem nr 3. \nPoseł Adrian Zandberg \n"
                "do załącznika nr 1: \n2) \nW części 77 zwiększyć dochody o kwotę 20.000 tys. zł. \nPosłowie \n"
                "-  Edward Siarka \n-  Henryk Kowalczyk \n3) \nW części 13 zmniejszyć wydatki o kwotę 50 tys. zł. \n"
                "Poseł Marcelina Zawisza \n")
        found = pl.items(text, pl._MINORITY_START)
        self.assertEqual(sorted(found), [1, 2, 3])
        self.assertNotIn("Siarka", found[2] + found[3])

    def test_motions_signed_once_for_all(self):
        text = ("na żądanie wnioskodawcy, następujące wnioski mniejszości: \nw projekcie ustawy: \n"
                "1) w art. 1 pkt 4 nadać brzmienie: \n„4) w art. 52jb: \na) ust. 1 otrzymuje brzmienie: \n"
                "„1. Podatnik może odliczyć.”, \nb) uchyla się ust. 5.”; \n2) w art. 2 pkt 2 nadać brzmienie: \n"
                "„2) w art. 38eb uchyla się ust. 5.”; \n3) art. 7 i 8 nadać brzmienie: \n„Art. 7. Treść.”; \n"
                "– poseł J. Kowalski \n")
        self.assertEqual(sorted(pl.items(text, pl._MINORITY_START)), [1, 2, 3])


class PolandBudgetSenate(unittest.TestCase):
    def test_a_scanned_resolution_whose_items_open_with_their_first_letter(self):
        text = ("ustawy budżetowej na rok 2025, wprowadza do jej tekstu następujące poprawki:\n"
                "1) a) wart. 16 w pkt 2 zmniejsza się środki o 393 tys. zł,\nb) w załączniku nr 2: x;\n"
                "2) - w załączniku nr 10 tabela 46 otrzymuje brzmienie określone w załączniku nr 12;\n"
                "3) © wzałączniku nr 12 tabela 9 otrzymuje brzmienie: y;\nMarszałek Senatu\n")
        self.assertEqual(sorted(pl.senate_pdf_items(text, True)), [1, 2, 3])


class PolandPastRecordPrints(unittest.TestCase):
    def test_prints_the_vote_record_names_are_titled_by_their_own_records(self):
        r = pl.PolandReader(None)
        r._prints = {(6, "16"): {"title": "Rządowy projekt ustawy budżetowej na rok 2008."},
                     (6, "53"): {"title": "Sprawozdanie Komisji Finansów Publicznych o rządowym projekcie"},
                     (6, "53-A"): {"title": "Dodatkowe sprawozdanie Komisji Finansów Publicznych"}}
        seen = []
        r._read = lambda term, num, how: (seen.append((num, how)) or ({4: "skreślić art. 2"}, num, "u"))
        row = {"key": "k", "term": 6, "topic": "głosowanie nad przyjęciem 4. wniosku mniejszości",
               "title": "x", "prints": ["16", "53", "53-A"]}
        out = r.fetch(row, r.refs(row))
        self.assertEqual((out.status, seen), ("ok", [("53", "minority")]))


class PolandMinorityLayouts2013(unittest.TestCase):
    def test_motions_headed_wniosek_nr_n(self):
        text = ("wnioskodawców, następujące wnioski mniejszości: \n\nWniosek nr 1 \n1) tytuł ustawy otrzymuje brzmienie: „x”; \n"
                "2) w art. 2 skreślić pkt 1; \n– poseł S. Szwed z grupą posłów \n\nWniosek nr 2 \n1) w art. 3 skreślić ust. 2; \n"
                "– poseł S. Szwed \n")
        found = pl.items(text, pl._MINORITY_START)
        self.assertEqual(sorted(found), [1, 2])
        self.assertIn("w art. 2 skreślić pkt 1", found[1])

    def test_an_opening_with_no_colon_and_an_underscore_mover(self):
        text = ("przedstawiają, na żądanie \nwnioskodawcy, następujące wnioski mniejszości \n"
                "1) w art. 1 skreślić pkt 3; \n_ poseł L. Dorn \n2) w art. 3 skreślić pkt 2. \n- posel L. Dorn \n")
        self.assertEqual(sorted(pl.items(text, pl._MINORITY_START)), [1, 2])

    def test_an_opening_split_by_ocr(self):
        self.assertTrue(pl._MINORITY_START.search("Żqdanie wnio skodawcy' następuj 4ce wnio ski mniej szo ści :"))


class PolandReread(unittest.TestCase):
    def test_a_read_of_a_listed_print_is_done_again_once(self):
        import sqlite3
        from src import amendtext as A
        r = pl.PolandReader(None)
        r._reread = ("r1", {"7/370"})
        url = "https://api.sejm.gov.pl/sejm/term7/prints/370/370.pdf"
        old = A.Lookup("ok", refs=["mniejszosc 1", "druk 370"], texts=[{"url": url}], cached=True, version="1")
        self.assertTrue(r.stale(old))
        self.assertEqual(r.version_for(old), "1.r1")
        redone = A.Lookup("ok", refs=["mniejszosc 1", "druk 370"], texts=[{"url": url}], cached=True, version="1.r1")
        self.assertFalse(r.stale(redone))
        other = A.Lookup("ok", texts=[{"url": url.replace("370", "369")}], cached=True, version="1")
        self.assertFalse(r.stale(other))
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE amendment_text (cc, division_key, refs, texts, fetched_at, reader_version, "
                     "PRIMARY KEY (cc, division_key))")
        A.store(conn, "pl", "k", redone, "2026-12-22", "1.r1")
        self.assertEqual(A.cached(conn, "pl", "k", "1").version, "1.r1")
        self.assertIsNone(A.cached(conn, "pl", "k", "2"))


class PolandScannedAdditionalReports2021(unittest.TestCase):
    def test_a_budget_change_opens_in_a_scan(self):
        text = ("wnosi:\nWysoki Sejm raczy następujące poprawki:\nI) W części 16 – Kancelaria Prezesa Rady Ministrów "
                "zmniejszyć wydatki o kwotę 200.000 tys. zł,\nKP KO - odrzucić\n2) W części 29 – Obrona narodowa "
                "zmniejszyć wydatki o kwotę 5.300.000 tys. zł,\nKP Lewica - odrzucić\n")
        self.assertEqual(sorted(pl.items(text, pl._POPR_START, scan=True)), [1, 2])

    def test_a_number_alone_over_lettered_changes(self):
        text = ("wnoszą:\nWysoki Sejm raczy następujące poprawki:\n1)\na) w tytule przedmiotowi ustawy nadać brzmienie:\n"
                "„Ustawa o zmianie ustawy”,\n– przyjąć\n2) w:\na) art. 1 w pkt 1 nadać brzmienie: „x”,\n– przyjąć\n")
        self.assertEqual(sorted(pl.items(text, pl._POPR_START, scan=True)), [1, 2])

    def test_a_bill_with_no_report_reads_its_second_reading_sheet(self):
        r = pl.PolandReader(None)
        r._prints = {(9, "551"): {"title": "Komisyjny projekt ustawy o zmianie niektórych ustaw"}}
        seen = []
        r._read = lambda term, num, how: (seen.append((num, how)) or ({1: "skreślić art. 2"}, num + "-002", "u"))
        row = {"key": "k", "term": 9, "topic": "głosowanie nad przyjęciem 1. poprawki", "title": "x", "prints": ["551"]}
        out = r.fetch(row, r.refs(row))
        self.assertEqual((out.status, seen), ("ok", [("551", "second-reading")]))


class PolandResolutionSheets(unittest.TestCase):
    def test_changes_to_a_resolutions_paragraphs(self):
        text = ("(druki nr 1138, 1165 i 1169)\n1) tytułowi uchwały nadać brzmienie:\n„x”;\n– KP PIS\n"
                "2) przed pierwszym akapitem dodać akapit w brzmieniu:\n„y”;\n– KP PIS\n"
                "3) w pierwszym akapicie wyrazy „4 czerwca” zastąpić wyrazami „4 i 18 czerwca”;\n– KP PIS\n")
        self.assertEqual(sorted(pl.items(text, None, scan=True)), [1, 2, 3])

    def test_one_motion_after_a_paragraph(self):
        text = "następujący wniosek mniejszości: \n\nPo akapicie dziewiątym dodać nowy akapit w brzmieniu: \n„Sejm RP.”. \n– poseł A. B.\n"
        self.assertEqual(sorted(pl.items(text, pl._MINORITY_START)), [1])


class PolandSheets2015(unittest.TestCase):
    def test_sheet_titles(self):
        for t in ("Do druku nr 551 - poprawki zgłoszone w czasie drugiego czytania",
                  "Do druków nr 558 i 693 - zestawienie poprawek zgłoszonych w drugim czytaniu",
                  "Do druku nr 20 - zgłoszone poprawki i wnioski."):
            self.assertTrue(pl._SHEET_TITLE.search(t), t)
        self.assertIsNone(pl._SHEET_TITLE.search("Do druku nr 551 - opinia BAS"))

    def test_a_motion_to_reject_opens_a_sheet(self):
        text = ("(druki nr 12 i 20)\n1) odrzucić projekt ustawy;\n– poseł S. Neumann w imieniu KP PO\n"
                "2) wart. 1 skreślić pkt 1;\n– poseł S. Neumann w imieniu KP PO\n")
        self.assertEqual(sorted(pl.items(text, None, scan=True)), [1, 2])


class PolandOneMotion2008(unittest.TestCase):
    def test_one_unnumbered_motion_whose_article_has_points(self):
        text = ("Komisja przedstawia, na żądanie \nwnioskodawców, następujący wniosek  mniejszości  \n \n"
                "art. 6-9 nadać brzmienie: \n„Art. 6. 1. Opłaty pobiera się do dnia 30 czerwca 2012 r. \n"
                "2. Sprzedaż kart prowadzi się nie dłużej niż: \n1) w przypadku opłaty rocznej – do dnia 30 czerwca 2011 r.; \n"
                "2) w przypadku opłaty półrocznej – do dnia 31 grudnia 2011 r.”; \nWarszawa, dnia 30 września 2008 r. \n"
                "Sprawozdawca \n")
        found = pl.items(text, pl._MINORITY_START)
        self.assertEqual(list(found), [1])
        self.assertIn("półrocznej", found[1])

    def test_a_heading_before_numbered_motions_is_not_one_motion(self):
        text = ("następujące wnioski mniejszości: \nw projekcie ustawy: \n1) w art. 1 skreślić pkt 4; \n"
                "2) w art. 2 skreślić pkt 2; \n– poseł J. Kowalski \n")
        self.assertEqual(sorted(pl.items(text, pl._MINORITY_START)), [1, 2])


class PolandOcrSheets2022(unittest.TestCase):
    def test_glued_po_art_and_added_articles_open_in_a_scan(self):
        text = ("(druki nr 2697 i 2698)\n1) skreślić rozdział 4;\n– KP Lewica\n2) poart. 31 dodać art. 31a w brzmieniu:\n"
                "„Art. 31a. x.”;\n– KP Lewica\n3) po dodawanym art. 31a dodać art. 31b w brzmieniu:\n„Art. 31b. y.”;\n"
                "– KP Lewica\n")
        self.assertEqual(sorted(pl.items(text, None, scan=True)), [1, 2, 3])


class PolandNoReportBills2020(unittest.TestCase):
    def test_a_bill_passed_with_no_report_links_to_its_own_print(self):
        index = {"9": {"processes": [{"n": "301", "title": "Rządowy projekt ustawy o zmianie niektórych ustaw",
                                      "votes": [[8, "Pkt 3. porz. dzien. Pierwsze czytanie projektu"]]}]}}
        self.assertEqual(pl.index_prints(index, 9, 8, "Pkt 3. porz. dzien. Pierwsze czytanie projektu", "poprawka"),
                         [["301", "Rządowy projekt ustawy o zmianie niektórych ustaw"]])

    def test_a_chair_placement_with_no_prints_is_not_checked_as_the_chairs(self):
        r = pl.PolandReader(None)
        r._chair = {"pl-9-8-20": {"prints": [], "q": "przyjęciem 3. poprawki"}}
        r._index = {"9": {"processes": []}}

        class Conn:
            def execute(self, sql, *a):
                if "pl_prints" in sql:
                    return []
                return [("pl-9-8-20", "2020-03-27", "Pkt 3. x", "głosowanie nad przyjęciem poprawki 3.", "[]", "[]", 9, 8)]
        rows = r.candidates(Conn())
        self.assertEqual(rows[0]["prints"], [])
        self.assertNotIn("pl-9-8-20", r._said)


class PolandShortSheetTitles2019(unittest.TestCase):
    def test_a_sheet_titled_only_poprawki_after_its_prints(self):
        for t in ("Do druku nr 3013 - poprawki", "Do druków 3622 i 3701 - poprawki do projektu ustawy.",
                  "Do druku nr 2731 - 2781 - Wnioski i poprawki"):
            self.assertTrue(pl._SHEET_TITLE_SHORT.search(t), t)
        for t in ("Do druku nr 3013 - opinia BAS", "Do druku nr 1 - autopoprawka", "Do druku nr 2 - poprawki Senatu"):
            self.assertFalse(pl._SHEET_TITLE_SHORT.search(t), t)


class PolandBadTextLayers2008(unittest.TestCase):
    def test_a_misread_first_number_is_item_one(self):
        text = ("wnoszą:\nW y s o k i S e j m raczy nastQpuj4ce poprawki:\nI ) tytułowi ustawy nadać brzmienie:\n"
                "„o Komitecie”;\n- poseł S. Rybicki w imieniu KP PO\n- przyjąć\n2) w art. 1 skreślić ust. 2;\n"
                "- poseł S. Rybicki w imieniu KP PO\n- przyjąć\n")
        self.assertEqual(sorted(pl.items(text, pl._POPR_START)), [1, 2])

    def test_one_scanned_poprawka_after_a_misread_raczy_and_a_speck(self):
        text = ("wnosi: a z : me | | aa\nRE Wysoki Se jm raczy następującą poprawkę: | | a\n"
                "; w art. ] w pkt 2 dotyczącym art. 10 ust. 5 nadać brzmienie:\n„5. Wniosek podlega opłacie.”\n"
                "- poseł W. Olejniczak w imieniu Klubu Poselskiego Lewica |\n")
        got = pl.items(text, pl._POPR_START, scan=True)
        self.assertEqual(list(got), [1])
        self.assertTrue(got[1].startswith("w art. ] w pkt 2"))
        text = ("wrtosi:\nWysoki Sejm rączy następująca poprawkę:\nart. 10 nadać brzmienie:\n„Art. 10. Ustawa wchodzi "
                "w życie z dniem 1 stycznia 2010 r., z wyjątkiem:\n1) art. 126, które wchodzą w życie z dniem ogłoszenia;\n"
                "2) art. 2.”;\n- poseł G. Dolniak w imieniu KP PO\n")
        self.assertEqual(list(pl.items(text, pl._POPR_START, scan=True)), [1])


class PolandCovidSheets2020(unittest.TestCase):
    def test_clubs_named_with_no_dash_close_an_item(self):
        text = ("(druk nr 302)\n1) w art. 1 pkt 3 nadać brzmienie:\n„3) obejmowaniu;”;\nKP Konfederacja\n"
                "2) w art. 1 dodać pkt 5 w brzmieniu:\n„„5) nabywaniu.”.\nKP KO\n"
                "3) w art. 2 skreślić ust. 1;\nKP PSL- Kukiz15\n")
        self.assertEqual(sorted(pl.items(text, None, scan=True)), [1, 2, 3])

    def test_sheet_titles_and_a_corrected_report(self):
        for t in ("Do druku nr 625 - poprawki po drugim czytaniu ustawy.",
                  "Do druku nr 1424 - poprawki do projektu ustawy zgłoszone w czasie drugiego czytania."):
            self.assertTrue(pl._SHEET_TITLE.search(t), t)


class PolandChairPrintsTitled2019(unittest.TestCase):
    def test_a_stand_in_title_is_replaced_by_the_prints_own(self):
        r = pl.PolandReader(None)
        r._said = {"pl-9-2-112"}
        r._past[(9, "107")] = "Sprawozdanie Komisji"
        own = "Sprawozdanie Komisji Sprawiedliwości o poselskim projekcie ustawy - Prawo o ustroju sądów powszechnych"
        row = {"key": "pl-9-2-112", "term": 9, "prints": ["107"], "topic": "głosowanie nad przyjęciem 7. poprawki",
               "vote_title": "Pkt 24. porz. dzien. Sprawozdanie Komisji o poselskim projekcie ustawy - Prawo o "
                             "ustroju sądów powszechnych", "title": "x"}
        with mock.patch.object(r, "_record", return_value={"title": own}), \
                mock.patch.object(r, "_read", side_effect=ValueError("stop")):
            out = r.fetch(row, ["poprawka 7", "druk 107"])
        self.assertEqual(r._past[(9, "107")], own)
        self.assertNotIn("not this vote's act", out.reason or "")


class PolandResolutionPoprawka2012(unittest.TestCase):
    def test_a_lone_poprawka_adding_a_sentence_at_a_paragraphs_start(self):
        text = ("wnosi:\n\nWysoki Sejm raczy poprawk ę:\n\nna początku trzeciego akapitu dodać zdanie:\n\n"
                "„Sejm uznaje działania Rządu za niewystarczające”;\n- poseł A. Mularczyk w imieniu KP Solidarna Polska\n"
                "- odrzucić\nWarszawa, dnia 24 kwietnia 2012 r.\n")
        got = pl.items(text, pl._POPR_START)
        self.assertEqual(list(got), [1])
        self.assertTrue(got[1].startswith("na początku trzeciego akapitu"))


class PolandResolutionIndex(unittest.TestCase):
    def test_the_index_holds_resolutions_beside_bills(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "pl_past_processes_for_test", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                                       "tools", "pl_past_processes.py"))
        tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tool)
        listing = [{"number": "2427", "documentTypeEnum": "DRAFT_RESOLUTION"}, {"number": "9", "documentTypeEnum": None}]
        rec = {"number": "2427", "stages": [{"stageName": "Głosowanie", "sittingNum": 63, "votings": [
            {"sitting": 63, "title": "Pkt 52. porz. dzien. Sprawozdanie Komisji o projekcie uchwały - głosowania"}]}]}
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "p8"))
            with open(os.path.join(d, "list8.json"), "w") as fh:
                json.dump(listing, fh)
            with open(os.path.join(d, "p8", "2427.json"), "w") as fh:
                json.dump(rec, fh)
            out = os.path.join(d, "out.json")
            with mock.patch.object(tool, "summary", return_value={"n": "2427", "votes": [[63, "x"]], "reports": ["2484"]}):
                tool.main(["--terms", "8", "--cache", d, "--cache-only", "--no-senate-titles", "--out", out])
            with open(out) as fh:
                got = json.load(fh)
        self.assertEqual([p["n"] for p in got["8"]["processes"]], ["2427"])


class PolandMoreSheetTitles(unittest.TestCase):
    def test_more_titles_of_a_poprawki_sheet(self):
        for t in ("Do druków nr 69 i 107 - zestawienie poprawek", "Do druku nr 3351 - poprawki w drugim czytaniu.",
                  "Do druków nr 1726 i 1774 - poprawki do ustawy o Krajowym Zasobie Nieruchomości",
                  "Do druków 2507, 2755 - wnioski i poprawki do Regulaminu Sejmu", "Do druku nr 3331 - poprawka",
                  "Do druku nr 2023 - poprawka do projektu uchwały.", "Do druku nr 755 - poprawki do uchwały.",
                  "Poprawka zgłoszona podczas II czytania poselskiego projektu uchwały."):
            self.assertTrue(pl._SHEET_TITLE_SHORT.search(t), t)
        for t in ("Do druku nr 2663 - poprawka PO", "Do druku nr 1 - zestawienie poprawek Senatu",
                  "Do druku nr 2 - poprawki Senatu", "Do druku nr 3 - opinia BAS"):
            self.assertFalse(pl._SHEET_TITLE_SHORT.search(t), t)


class PolandLostNumbersReadByOcr(unittest.TestCase):
    def test_a_print_missing_the_vote_s_item_is_read_again_by_ocr_once(self):
        r = pl.PolandReader(None)
        calls = []

        def read(term, num, how):
            calls.append(r._force_ocr)
            if r._force_ocr:
                return {n: "w art. %d skreśla się ust. 2;" % n for n in range(1, 31)}, num, "u"
            return {1: "w art. 1 skreśla się ust. 1;", 2: "x", 3: "y"}, num, "u"
        r._read = read
        r._choose = lambda row, kind: ("768", "senat")
        row = {"key": "pl-7-23-55", "term": 7, "prints": ["768"], "topic": "głosowanie nad odrzuceniem 13. poprawki",
               "title": "Sprawozdanie Komisji o uchwale Senatu"}
        r._past[(7, "768")] = "Uchwała Senatu"
        from unittest import mock
        mock.patch.object(pl.shutil, "which", return_value=None).start()   # no Poppler re-read here
        self.addCleanup(mock.patch.stopall)
        out = r.fetch(row, ["senat 13", "druk 768"])
        self.assertEqual(out.status, "ok")
        self.assertEqual(calls, [False, True])
        row2 = dict(row, key="pl-7-23-99", topic="głosowanie nad odrzuceniem 40. poprawki")
        self.assertEqual(r.fetch(row2, ["senat 40", "druk 768"]).status, "unreadable")
        self.assertEqual(calls, [False, True])            # once per print


class PolandTwoActsOfOneName2008(unittest.TestCase):
    def test_the_bill_whose_record_lists_the_vote_is_the_one(self):
        t22 = "Pkt 22. porz. dzien. Sprawozdanie Komisji o stanowisku Senatu w sprawie ustawy o zmianie ustawy - Prawo o ruchu drogowym "
        t23 = t22.replace("Pkt 22.", "Pkt 23.")
        index = {"6": {"processes": [
            {"n": "917", "title": "Komisyjny projekt ustawy o zmianie ustawy - Prawo o ruchu drogowym", "senate": ["1322"],
             "senate_sittings": [29], "senate_title": "Uchwała Senatu RP w sprawie ustawy o zmianie ustawy - Prawo o ruchu drogowym.",
             "votes": [[29, t23]]},
            {"n": "919", "title": "Komisyjny projekt ustawy o zmianie ustawy - Prawo o ruchu drogowym", "senate": ["1321"],
             "senate_sittings": [29], "senate_title": "Uchwała Senatu RP w sprawie ustawy o zmianie ustawy - Prawo o ruchu drogowym.",
             "votes": [[29, t22]]}]}}
        self.assertEqual(pl.index_prints(index, 6, 29, t22, "senat"), [["1321", "Uchwała Senatu"]])
        self.assertEqual(pl.index_prints(index, 6, 29, t23, "senat"), [["1322", "Uchwała Senatu"]])

    def test_senatu_w_ustawy_names_the_act(self):
        self.assertEqual(pl.act_name("Sprawozdanie Komisji o stanowisku Senatu w ustawy o swobodzie działalności"),
                         pl.act_name("Uchwała Senatu w sprawie ustawy o swobodzie działalności"))


class PolandProcessBuiltFromPrints(unittest.TestCase):
    def test_a_process_the_api_will_not_serve_is_built_from_its_prints_and_votes(self):
        import importlib.util
        import sqlite3
        spec = importlib.util.spec_from_file_location(
            "pl_past_processes_for_prints", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                                         "tools", "pl_past_processes.py"))
        tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tool)
        prints = [{"number": "963", "processPrint": ["963"], "title": "Poselski projekt ustawy o organizacji TK."},
                  {"number": "1052", "processPrint": ["963"], "title": "Sprawozdanie Komisji o poselskim projekcie ustawy o organizacji TK"},
                  {"number": "1052-A", "processPrint": ["963"], "title": "Dodatkowe sprawozdanie Komisji o projekcie ustawy o organizacji TK"},
                  {"number": "1115", "processPrint": ["1059"], "title": "Sprawozdanie Komisji o projekcie ustawy - Przepisy"}]
        client = mock.Mock()
        client.get_json.return_value = prints
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE pl_divisions (term, sitting, title)")
        conn.executemany("INSERT INTO pl_divisions VALUES (8, ?, ?)", [
            (31, "Pkt 7. porz. dzien. Sprawozdanie Komisji o poselskim projekcie ustawy o organizacji TK"),
            (32, "Pkt 2. porz. dzien. Sprawozdanie Komisji o poselskim projekcie ustawy o organizacji TK - trzecie czytanie"),
            (33, "Pkt 3. porz. dzien. Sprawozdanie Komisji o uchwale Senatu w sprawie ustawy o organizacji TK"),
            (31, "Pkt 8. porz. dzien. Sprawozdanie Komisji o projekcie ustawy o czymś innym")])
        tool._PRINTS.clear()
        got = tool.from_prints(client, "https://x/term8", 8, {"number": "963",
                               "title": "Poselski projekt ustawy o organizacji TK"}, conn)
        self.assertEqual(got["reports"], ["1052", "1052-A"])
        self.assertEqual([v[0] for v in got["votes"]], [31, 32])


class PolandWynikiTitles2008(unittest.TestCase):
    def test_a_vote_record_naming_the_bill_links_to_its_reports(self):
        index = {"6": {"processes": [
            {"n": "207", "reports": ["236", "236-A"],
             "votes": [[9, "Wyniki głosowania nad całością pilnego projektu ustawy o zmianie ustawy Służbie Celnej."]]},
            {"n": "222", "reports": ["229", "229-A"],
             "votes": [[9, "Wyniki głosowania nad całością pilnego projektu ustawy o zmianie ustawy o lekarzu sądowym."]]}]}}
        title = "Wyniki głosowania nad poprawką nr 4. do pilnego projektu ustawy o zmianie ustawy o Służbie Celnej."
        self.assertEqual([n for n, _ in pl.index_prints(index, 6, 9, title, "poprawka")], ["236", "236-A"])
        self.assertEqual(pl.index_prints(index, 6, 10, title, "poprawka"), [])


class PolandGarbledItemsFilledByOcr(unittest.TestCase):
    def test_ocr_fills_a_gap_and_the_text_layer_s_items_stand(self):
        r = pl.PolandReader(None)

        def read(term, num, how):
            if r._force_ocr:
                return {n: "ocr %d" % n for n in range(1, 13)}, num, "u"
            return {n: "layer %d" % n for n in (1, 2, 5, 6, 7, 10, 11, 12)}, num, "u"
        r._read = read
        r._choose = lambda row, kind: ("3321-A", "list")
        r._past[(6, "3321-A")] = "Dodatkowe sprawozdanie Komisji"
        row = {"key": "pl-6-72-123", "term": 6, "prints": ["3321-A"], "topic": "głosowanie nad przyjęciem poprawki 3.",
               "title": "Sprawozdanie Komisji"}
        out = r.fetch(row, ["poprawka 3", "druk 3321-A"])
        self.assertEqual(out.status, "ok")
        self.assertEqual(out.texts[0]["text"], "ocr 3")
        self.assertEqual(r._items[(6, "3321-A", "list")][0][1], "layer 1")


class PolandTenthTermSheets2025(unittest.TestCase):
    def test_a_dot_numbered_sheet(self):
        text = ("Do druku nr 1973\nPoprawki\nzgłoszone w czasie drugiego czytania\n(druki nr 1856 i 1973)\n"
                "1. Wart. 1 wpkt 9:\nl) wart. 85f skreślić ust. 5;\n2) w art. 85g skreślić ust. 1.\n– KP PiS\n"
                "2. W art. 3 skreślić pkt 2.\n– KP PiS\nIl. W art. 21 po wyrazach „lekarza” dodać wyrazy „i komisji”.\n"
                "– KP PiS\n")
        got = pl.items(text, None, scan=True)
        self.assertEqual(sorted(got), [1, 2, 11])
        self.assertIn("85g", got[1])
        self.assertEqual(pl._dot_items(["1. W art. 1 skreślić ust. 2.", "2. W art. 2 skreślić ust. 3."]), {})  # two: not a list

    def test_a_clubs_lone_poprawka_after_its_covering_letter(self):
        text = ("Do druku nr 2830\nW imieniu Klubu zgłaszam poprawkę\ndo projektu uchwały:\n(druk nr 2830)\n"
                "Do przedstawienia poprawki upoważniam Panią Poseł.\nPoprawka do projektu uchwały\n(druk nr 2830)\n"
                "Treść projektu uchwały otrzymuje brzmienie:\n„Sejm odrzuca Informację.”\nUZASADNIENIE\nCelem poprawki jest ...\n")
        self.assertEqual(pl.items(text, None, scan=True),
                         {1: "Treść projektu uchwały otrzymuje brzmienie: „Sejm odrzuca Informację.”"})
        self.assertTrue(pl._SHEET_TITLE_SHORT.search("Do druku nr 2830 - poprawka do projektu"))


class OcrPageTimeoutRetried(unittest.TestCase):
    def test_a_page_past_its_time_is_read_once_more(self):
        import subprocess
        from src import ocr
        calls = []

        def run(cmd, capture_output, timeout):
            calls.append(timeout)
            if len(calls) == 1:
                raise subprocess.TimeoutExpired(cmd, timeout)
            return mock.Mock(stdout="1) w art. 1 skreśla się ust. 2;".encode())
        with mock.patch.object(ocr, "command", return_value="tesseract"):
            got = ocr.image_text(b"x", "p.pgm", "pol", run=run)
        self.assertEqual(got, "1) w art. 1 skreśla się ust. 2;")
        self.assertEqual(calls, [ocr.PAGE_TIMEOUT_S, ocr.PAGE_TIMEOUT_S * 3])


class PolandSenateScanLostNumbers2024(unittest.TestCase):
    HEAD = "Senat wprowadza do jej tekstu następujące poprawki:\n"

    def test_a_bracket_left_without_its_number(self):
        text = self.HEAD + ("5) w art. 28 dodaje się pkt 51;\n6) art. 39 otrzymuje brzmienie:\n"
                            "„Art. 39. Ustawa wchodzi w życie z dniem ogłoszenia.”;\n"
                            ") w załączniku nr 1 w części 77 skreśla się dział 600;\n"
                            "8) w załączniku nr 2 w części 04 zwiększa się wydatki;\nMarszałek Senatu\n")
        text = text.replace("5)", "1)").replace("6)", "2)").replace("8)", "4)")
        got = pl.senate_pdf_items(text, scan=True)
        self.assertEqual(sorted(got), [1, 2, 3, 4])
        self.assertTrue(got[3].startswith("w załączniku nr 1"))

    def test_a_number_left_without_its_bracket(self):
        text = self.HEAD + ("1) w art. 11 w pkt 2 skreśla się wyraz „użyty”;\n2) w art. 28 dodaje się przecinek;\n"
                            "3 w art. 37 wyrazy „w ust. 1” zastępuje się wyrazami „w ust. 3”;\n"
                            "4) w art. 43 skreśla się pkt 2;\nMarszałek Senatu\n")
        got = pl.senate_pdf_items(text, scan=True)
        self.assertEqual(sorted(got), [1, 2, 3, 4])
        self.assertTrue(got[3].startswith("w art. 37"))
        self.assertEqual(sorted(pl.senate_pdf_items(text.replace("3 w art. 37", "7 w art. 37"), scan=True)), [1, 4])


class PolandBillTitlesAcrossSittings2017(unittest.TestCase):
    INDEX = {"8": {"processes": [
        {"n": "932", "reports": ["1084", "1084-A"], "votes": [[33, "Pkt 9. Sprawozdanie Komisji o rządowym projekcie ustawy o zmianie ustawy -Kodeks postępowania cywilnego - trzecie czytanie"]]},
        {"n": "1509", "reports": ["1646", "1646-A"], "votes": [[57, "Pkt 20. porz. dzien. Sprawozdanie Komisji o rządowym projekcie ustawy o zmianie ustawy o ochronie zwierząt oraz ustawy - Kodeks karny - trzecie czytanie - kontynuacja"]]},
        {"n": "897", "reports": ["986"], "votes": [[30, "Pkt 8. porz. dzien. Sprawozdanie Komisji o poselskim projekcie ustawy o zmianie ustawy o ochronie zwierząt "]]},
        {"n": "1189", "reports": ["1189"], "votes": [[38, "Pkt 24. porz. dzien. Sprawozdanie Komisji o uchwale Senatu w sprawie ustawy o zmianie ustawy - Kodeks karny"]]}]}}

    def test_a_dash_spaced_one_way_in_the_vote_and_another_in_the_bill(self):
        self.assertEqual(pl.index_prints(self.INDEX, 8, 33, "Pkt 9. Sprawozdanie Komisji o rządowym projekcie ustawy o zmianie "
                                         "ustawy - Kodeks postępowania cywilnego - trzecie czytanie", "poprawka")[1][0], "1084-A")

    def test_poprawki_voted_a_sitting_before_the_bills_record_lists_it(self):
        got = pl.index_prints(self.INDEX, 8, 44, "Pkt 15. porz. dzien. Sprawozdanie Komisji o rządowym projekcie ustawy o "
                              "zmianie ustawy o ochronie zwierząt oraz ustawy - Kodeks karny", "poprawka")
        self.assertEqual([n for n, _ in got], ["1646", "1646-A"])
        # never a Senate stage: one act's name serves many resolutions
        self.assertEqual(pl.index_prints(self.INDEX, 8, 82, "Pkt 31. porz. dzien. Sprawozdanie Komisji o uchwale Senatu w "
                                         "sprawie ustawy o zmianie ustawy - Kodeks karny", "poprawka"), [])


class PolandChairNamedOnlyTheBill2020(unittest.TestCase):
    def test_the_bills_own_record_gives_its_committee_report(self):
        r = pl.make_reader(mock.Mock())
        r._index = {"9": {"processes": [
            {"n": "822", "reports": ["837"], "votes": [[23, "Pkt 15. porz. dzien. Sprawozdanie Komisji o rządowym projekcie ustawy o zmianie zakresu obowiązywania Konwencji"]]},
            {"n": "117", "reports": ["149"], "votes": [[3, "Pkt 11. porz. dzien. Sprawozdanie Komisji o rządowym projekcie ustawy o emeryturach"]]}]}}
        self.assertEqual(r._bill_reports(9, 23, ["822"]), ["837"])
        self.assertEqual(r._bill_reports(9, 3, ["117", "117-A"]), ["149"])      # the bill's autopoprawka beside it
        self.assertEqual(r._bill_reports(9, 24, ["822"]), [])                    # the bill's record lists no vote then
        self.assertEqual(r._bill_reports(9, 23, ["822", "900"]), [])             # the chair named a report too


class PolandVoteRecordedBeforeItsAdditionalReport2026(unittest.TestCase):
    def test_the_reports_a_printed_since_is_read(self):
        r = pl.make_reader(mock.Mock())
        r._titles = {"2697": "Rządowy projekt ustawy o ochronie małoletnich", "3440": "Sprawozdanie Komisji Cyfryzacji"}
        r._record = mock.Mock(return_value={"title": "Dodatkowe sprawozdanie Komisji Cyfryzacji"})
        seen = []

        def fake(row, refs):
            seen.append(list(row["prints"]))
            return mock.Mock(status="ok" if "3440-A" in row["prints"] else "unreadable")
        r._fetch = fake
        row = {"key": "pl-10-72-75", "term": 10, "topic": "poprawka 1", "prints": ["2697", "3440"],
               "title": "poprawka 1 | Pkt. 8 Sprawozdanie Komisji", "vote_title":
               "Pkt. 8 Sprawozdanie Komisji o rządowym projekcie ustawy (druki nr 2697, 3440 i )"}
        self.assertEqual(r.fetch(row, ["poprawka 1", "druk 3440"]).status, "ok")
        self.assertEqual(seen, [["2697", "3440"], ["2697", "3440", "3440-A"]])
        # only the -A asked for (refs may ask again; the real _record keeps it)
        self.assertTrue(r._record.call_args_list)
        self.assertTrue(all(c == mock.call(10, "3440-A") for c in r._record.call_args_list))
        seen.clear()
        row["vote_title"] = "Pkt. 8 Sprawozdanie Komisji o rządowym projekcie ustawy (druki nr 2697 i 3440)"
        self.assertEqual(r.fetch(row, ["poprawka 1", "druk 3440"]).status, "unreadable")    # no blank print number
        self.assertEqual(len(seen), 1)


class PolandScannedSheetQuotesUnreliable2024(unittest.TestCase):
    def test_items_after_a_misread_quotation_and_a_page_number(self):
        text = ("Do druku nr 762\nPoprawki\nzgłoszone w czasie drugiego czytania\n(druk nr 762)\n"
                "1) w art. 1 w pkt 2, w art. 180” w $ 7 wyraz „Przepisy” zastąpić wyrazami „Do\n"
                "uzupełniającego urlopu przepisy”;\n"
                "2) w art. 1 w pkt 3, wart. 183 w $ 3 wyrazy „$ 1 albo w $ 17” zastąpić wyrazami „S$ 1\nalbo $ 1*;\n"
                "3) w art. 5 skreślić ust. 2;\n\n3\n"
                "4) w art. 29 w ust. 1 wyrazy „którym dysponuje” zastąpić wyrazami „którego dysponentem jest”.\n"
                "Sporządzono w Biurze Legislacyjnym\n")
        got = pl.items(text, None, scan=True)
        self.assertEqual(sorted(got), [1, 2, 3, 4])
        self.assertEqual(got[3], "w art. 5 skreślić ust. 2;")
        self.assertTrue(got[4].endswith("dysponentem jest”."))
        # A typed text layer keeps its quotations as the guide
        self.assertEqual(sorted(pl.items(text, None, scan=False)), [1])


class PolandSenateScanSpecks2013(unittest.TestCase):
    def test_specks_before_a_number_and_after_its_bracket(self):
        text = ("Senat wprowadza do jej tekstu następujące poprawki:\n"
                "1) w art. 45 skreśla się ust. 3;\n"
                "2) _ wart. 66 w ust. 6 skreśla się wyraz „stałego”;\n"
                ". 3)  wart. 471 skreśla się ust. 2;\n"
                "Ż 4) _ w art. 485 skreśla się pkt 20;\n"
                "| 5) wart. 494 ust. 2 otrzymuje brzmienie:\n"
                "„2) Decyzja podlega natychmiastowemu wykonaniu. ”;\n"
                "Marszałek Senatu\n")
        got = pl.senate_pdf_items(text, scan=True)
        self.assertEqual(sorted(got), [1, 2, 3, 4, 5])
        self.assertEqual(got[2], "wart. 66 w ust. 6 skreśla się wyraz „stałego”;")
        self.assertTrue(got[5].endswith("„2) Decyzja podlega natychmiastowemu wykonaniu. ”;"))


class PolandSheetErratum2018(unittest.TestCase):
    def test_an_erratum_quoting_the_sheets_title_is_not_a_second_sheet(self):
        title = "Errata do dokumentu „Poprawki zgłoszone w czasie drugiego czytania w dniu 4 lipca 2018 r. ...\""
        self.assertTrue(pl._SHEET_TITLE.search(title))
        src = open(pl.__file__, encoding="utf-8").read()
        self.assertIn('not re.match(r"\\s*Errat"', src)


class PolandLoneSheetsAndDashedPoprawka(unittest.TestCase):
    def test_a_lone_poprawka_opening_with_a_dash(self):
        text = ("wnosi:\nWysoki Sejm r a c z y n a s tępującą poprawkę:\n- art. 4 nadać brzmienie:\n"
                "„Art. 4. Ustawa wchodzi w życie z dniem ogłoszenia.”;\n- KP PSL\n- przyjąć\n")
        self.assertEqual(pl.items(text, pl._POPR_START),
                         {1: "art. 4 nadać brzmienie: „Art. 4. Ustawa wchodzi w życie z dniem ogłoszenia.”;"})


class PolandChangeNumberedPoprawka2012(unittest.TestCase):
    def test_w_zmianie_opens_a_change(self):
        self.assertTrue(pl._INSTRUCTS.match("W zmianie 4 w lit. a, w art. 50 w ust. 2 pkt 1 nadać brzmienie:"))


class PolandLonePoprawki2025(unittest.TestCase):
    def test_a_poprawka_quoting_the_bills_points(self):
        text = ("wnosi:\nW y s o k i  S ej m raczy następującą poprawkę:\n"
                "„2) w art. 32 po ust. 6 dodaje się ust. 6a w brzmieniu:\n„6a. Zezwolenie sądu opiekuńczego.”;\n"
                "– KP KO\n– przyjąć\n")
        got = pl.items(text, pl._POPR_START)
        self.assertTrue(got[1].startswith("„2) w art. 32 po ust. 6"))

    def test_a_heading_broken_after_poprawka(self):
        text = ("Do druku nr 1195\nPoprawka\nzgłoszona w czasie drugiego czytania do rządowego projektu\n"
                "ustawy o zmianie ustawy o emeryturach\n(druk nr 1195)\n"
                "do projektu ustawy o zmianie ustawy o emeryturach (druk nr 1172i 1195)\n"
                "Art. 14 otrzymuje brzmienie:\n„Art. 14. Ustawa wchodzi w życie z dniem 1 stycznia 2026 r.”.\n"
                "Uzasadnienie\nSkrócenie vacatio legis.\n")
        self.assertEqual(pl.items(text, None, scan=True),
                         {1: "Art. 14 otrzymuje brzmienie: „Art. 14. Ustawa wchodzi w życie z dniem 1 stycznia 2026 r.”."})


class PolandOcrFirstItemAndRenumbering2026(unittest.TestCase):
    def test_one_read_as_fifteen_and_a_renumbered_article(self):
        text = ("wnosi:\nWysoki Sejm raczy następujące poprawki:\n"
                "15 wart. I w pkt 22 skreślić pkt 2;\n– KP Konfederacja Korony Polskiej\n– odrzucić\n"
                "2) wart. 1 w pkt 22 skreślić wyrazy „lub usług”;\n– KP Konfederacja Korony Polskiej\n– odrzucić\n"
                "3) dotychczasowy art. 2 oznaczyć jako art. 4 i nadać mu brzmienie:\n„Art. 4. Ustawa wchodzi w życie.”.\n"
                "– KP KO\n– przyjąć\n")
        got = pl.items(text, pl._POPR_START, scan=True)
        self.assertEqual(sorted(got), [1, 2, 3])
        self.assertTrue(got[1].startswith("wart. I w pkt 22"))


class PolandOgolneOkreslenie2022(unittest.TestCase):
    def test_the_acts_general_description_opens_a_change(self):
        self.assertTrue(pl._INSTRUCTS.match("ogólnemu określeniu przedmiotu ustawy nadać brzmienie:"))


class PolandFirstNumberLost2022(unittest.TestCase):
    def test_w_art_over_its_letters_then_two(self):
        text = ("wnosi:\nWysoki Sejm raczy następujące poprawki:\nwart. 1:\na) skreślić art. 35c;\n– KP PiS\n– przyjąć\n"
                "2) wart. 1, w art. 35b wyrazy „75%” zastąpić wyrazami „80%”.\n– KP PiS\n– przyjąć\n")
        got = pl.items(text, pl._POPR_START, scan=True)
        self.assertEqual(sorted(got), [1, 2])
        self.assertEqual(got[1], "wart. 1: a) skreślić art. 35c;")


class PolandResolutionGivenNewWording2016(unittest.TestCase):
    def test_uchwale_nadac_brzmienie_opens_a_scanned_item(self):
        text = ("Poprawki zgłoszone w czasie drugiego czytania\n(druki nr 923 i 942)\n"
                "1) uchwale nadać brzmienie:\n„UCHWAŁA\nSejm ustanawia dzień 22 października Dniem Praw Rodziny. ”;\n- KP PO\n"
                "2) akapitowi pierwszemu nadać brzmienie:\n„Sejm ustanawia dzień. ”.\n— KP Nowoczesna\n"
                "Sporządzono w Biurze Legislacyjnym\n")
        got = pl.items(text, None, scan=True)
        self.assertEqual(sorted(got), [1, 2])
        self.assertTrue(got[1].startswith("uchwale nadać brzmienie"))


class PolandLoneSheetTitledPoprawka2026(unittest.TestCase):
    def test_do_druku_poprawka_do_projektu_is_the_sheet(self):
        r = pl.PolandReader(None)
        rec = {"additionalPrints": [{"number": "2829-001", "title": "Do druku nr 2829 - poprawka do projektu"}]}
        r._record = lambda term, num: rec if num == "2829" else {}
        seen = []
        r._attachment = lambda term, num, rec, ext: (seen.append(num), ("u", b"%PDF-"))[1]
        r._text = lambda raw, term, num, start: ("Treść projektu uchwały otrzymuje brzmienie:\n„Sejm przyjmuje.”\n- KP PiS\n", False)
        found, src, url = r._read(10, "2829", "second-reading")
        self.assertEqual(src, "2829-001")
        self.assertEqual(seen, ["2829-001"])


class PolandSenateOneUnmarkedPoprawka2012(unittest.TestCase):
    def test_the_paragraphs_after_the_preamble(self):
        paras = [("OZNRODZAKTU", "UCHWAŁA"),
                 ("NIEARTTEKST", "Senat, po rozpatrzeniu uchwalonej przez Sejm ustawy o zmianie ustawy o "
                                 "świadczeniach rodzinnych, wprowadza do jej tekstu następującą poprawkę:"),
                 ("", "–"), ("", "w art. 1 skreśla się pkt 1."), ("", "MARSZAŁEK SENATU"), ("", "Uzasadnienie"),
                 ("NIEARTTEKST", "Przyjęta przez Senat poprawka przywraca ...")]
        self.assertEqual(pl.senate_items(paras), {1: "w art. 1 skreśla się pkt 1."})

    def test_marked_poprawki_are_unchanged(self):
        paras = [("", "wprowadza do jej tekstu następujące poprawki:"), (pl._MARK, "1)"), ("", "w art. 1 a;"),
                 (pl._MARK, "2)"), ("", "w art. 2 b."), ("", "MARSZAŁEK SENATU")]
        self.assertEqual(pl.senate_items(paras), {1: "1) w art. 1 a;", 2: "2) w art. 2 b."})


class PolandOlderPypdfLayout2026(unittest.TestCase):
    """The Mini's pypdf 6.14 lays some prints out differently from 6.17."""

    def test_a_movers_dash_alone_on_its_line(self):
        text = ("Wnioski mniejszości:\n1) w art. 1 skreślić pkt 2;\n– poseł A. Nowak\n"
                "2) w art. 1 skreślić pkt 3;\n–\nposeł A. Dziambor\n\n"
                "3) w art. 1 skreślić pkt 4;\n– poseł K. Lubnauer\n")
        self.assertEqual(sorted(pl.items(text, pl._MINORITY_START)), [1, 2, 3])

    def test_a_lone_dash_before_the_next_item_is_not_joined(self):
        text = ("wnosi:\nWysoki Sejm raczy następujące poprawki:\n1) w art. 2 skreślić pkt 2;\n– KP PO KO\n–\n"
                "2) w art. 2 skreślić pkt 3;\n– KP PO KO\n–\n")
        self.assertEqual(sorted(pl.items(text, pl._POPR_START)), [1, 2])

    def test_raczy_and_poprawke_on_two_lines(self):
        text = ("wnosi:\n \nW y s o k i  S e j m  raczy następującą\npoprawkę:\n \n"
                "w art. 1 w pkt 2 ust. 3 nadać brzmienie:\n„3. Zakaz obowiązuje.”.\n\n"
                "– KP Polska 2050 - Trzecia Droga\n– przyjąć\n")
        self.assertEqual(pl.items(text, pl._POPR_START),
                         {1: "w art. 1 w pkt 2 ust. 3 nadać brzmienie: „3. Zakaz obowiązuje.”."})


class PolandPopplerReread2026(unittest.TestCase):
    """pypdf 6.14.2 (the Mini's) runs some reports' lines together; Poppler reads them again."""

    def _reader(self, first, poppler):
        from unittest import mock
        r = pl.PolandReader(None)
        r._read = lambda term, num, how: (poppler if r._poppler else first, num, "u")
        r._choose = lambda row, kind: ("2113", "minority")
        r._past[(8, "2113")] = "Sprawozdanie Komisji"
        return r, mock.patch.object(pl.shutil, "which", return_value="/usr/bin/pdftotext")

    def test_missing_items_filled_from_poppler(self):
        r, which = self._reader({1: "tytułowi nadać brzmienie"}, {1: "x", 2: "w art. 1 skreślić pkt 7;"})
        row = {"key": "k", "term": 8, "topic": "wniosek mniejszości 2", "title": "x", "prints": ["2113"]}
        with which:
            lk = r._fetch(row, ["mniejszosc 2", "druk 2113"])
        self.assertEqual(lk.status, "ok")
        self.assertEqual(lk.texts[0]["text"], "w art. 1 skreślić pkt 7;")

    def test_no_poppler_no_change(self):
        from unittest import mock
        r, _ = self._reader({1: "a"}, {1: "a", 2: "b"})
        row = {"key": "k", "term": 8, "topic": "wniosek mniejszości 2", "title": "x", "prints": ["2113"]}
        with mock.patch.object(pl.shutil, "which", return_value=None):
            lk = r._fetch(row, ["mniejszosc 2", "druk 2113"])
        self.assertEqual(lk.status, "unreadable")

    def test_poppler_text_joins_pages_as_pdf_text_does(self):
        from unittest import mock
        done = mock.Mock(stdout="one\ftwo\f".encode())
        with mock.patch.object(pl.subprocess, "run", return_value=done):
            self.assertEqual(pl.poppler_text(b"%PDF-"), "one\n=====PAGE\ntwo")


class PolandSenateDocBesideALetter2024(unittest.TestCase):
    def test_the_resolutions_doc_before_the_prints_own(self):
        r = pl.PolandReader(None)
        asked = []
        r.client = type("C", (), {"get_bytes": lambda self, url, feed, slug, archive=False: asked.append(url) or b"x"})()
        rec = {"attachments": ["416.pdf", "416.doc", "416-uchwała.doc"]}
        url, _ = r._attachment(10, "416", rec, ".doc", prefer="uchwa")
        self.assertTrue(url.endswith("/416-uchwa%C5%82a.doc"))
        url, _ = r._attachment(10, "416", rec, ".doc")
        self.assertTrue(url.endswith("/416.doc"))


class PolandMoverAfterAStrayDash2025(unittest.TestCase):
    def test_dash_dash_posel_closes_the_motion(self):
        text = ("Wnioski mniejszości:\n5) w art. 1 dodać pkt 8a w brzmieniu:\n„8a) uchyla się art. 33dk;”;\n"
                "- – poseł K. Wnuk\n6) w art. 1 w pkt 10 skreślić wyrazy „oraz”;\n– poseł K. Wnuk\n")
        self.assertTrue(pl._MOVER.match("- – poseł K. Wnuk"))
        self.assertFalse(pl._MOVER.match("-–poseł"))


class PolandRejectionHeadsTheList2016(unittest.TestCase):
    def test_a_motion_to_reject_then_numbered_poprawki(self):
        text = ("wnosi:\n\nodrzucić projekt ustawy\n– KP PO\n– odrzucić\n"
                "1 ) w art. 1 w § 2 skreślić zdanie drugie;\n– KP PO\n– odrzucić\n"
                "2) w art. 3 w § 1 skreślić pkt 5;\n– KP PSL\n– odrzucić\n")
        got = pl.items(text, pl._POPR_START)
        self.assertEqual(sorted(got), [1, 2])
        self.assertEqual(got[2], "w art. 3 w § 1 skreślić pkt 5;")

    def test_a_lone_motion_to_reject_stays_one_item(self):
        text = "wnosi:\n\nodrzucić projekt ustawy\n– KP PO\n– odrzucić\n"
        self.assertEqual(pl.items(text, pl._POPR_START), {1: "odrzucić projekt ustawy"})


class PolandMotionsEndingInCommas2008(unittest.TestCase):
    def test_comma_ended_motions_signed_once(self):
        text = ("następujące wnioski mniejszości:\n\n"
                "1) w art. 3 w ust. 5 dodać wyrazy „Bankowego Funduszu Gwarancyjnego”,\n"
                "2) w art. 4 w ust. 1 dodać pkt 4 w brzmieniu:\n„4) Prezes Funduszu.”;\n=====PAGE\n 2\n"
                "3) w art. 8 w ust. 1 dodać wyrazy „Funduszu”.\n- poseł S. Stec\n")
        got = pl.items(text, pl._MINORITY_START)
        self.assertEqual(sorted(got), [1, 2, 3])
        self.assertEqual(got[3], "w art. 8 w ust. 1 dodać wyrazy „Funduszu”.")

    def test_a_comma_inside_a_quotation_opens_nothing(self):
        text = ("następujące wnioski mniejszości:\n1) art. 5 nadać brzmienie:\n„Art. 5. Minister określi:\n"
                "1) wzór wniosku,\n2) tryb.”;\n- poseł A. B.\n")
        self.assertEqual(sorted(pl.items(text, pl._MINORITY_START)), [1])


class PolandDotForTheMoversDash2010(unittest.TestCase):
    def test_dot_poslowie_closes_the_motion(self):
        text = ("następujące wnioski mniejszości:\n4) w art. 11 w pkt 2 nadać brzmienie:\n„1. Sponsor dostarcza.”;\n"
                ". posłowie: B. Piecha, Cz. Hoc\n5) w art. 11 w pkt 53 nadać brzmienie:\n„1. Kto nie powiadomi.”;\n"
                "- posłowie: B. Piecha\n")
        got = pl.items(text.replace("4)", "1)").replace("5)", "2)"), pl._MINORITY_START)
        self.assertEqual(sorted(got), [1, 2])
        self.assertFalse(pl._MOVER.match(". przyjąć"))


class PolandScanTiretItemsAndSpecks2021(unittest.TestCase):
    def test_a_tiret_led_item_and_a_speck_before_a_number(self):
        text = ("wnosi:\nWysoki Sejm raczy następujące poprawki:\n1) w art. 6 w ust. 4 skreślić pkt 1;\n– KP Polska 2050\n– odrzucić\n"
                "2)\n– w art. 6 w ust. 4 skreślić pkt 7,\n– w art. 10 ust. 5 nadać brzmienie:\n„5. Podmiot udostępnia.”;\n– KP Lewica\n– odrzucić\n"
                "i 3) w art. 1 skreślić pkt 12;\n– KP Konfederacja\n– odrzucić\n")
        got = pl.items(text, pl._POPR_START, scan=True)
        self.assertEqual(sorted(got), [1, 2, 3])
        self.assertTrue(got[2].startswith("– w art. 6"))
        self.assertEqual(got[3], "w art. 1 skreślić pkt 12;")


class PolandMinorityHeadingOverAnEmptyLine2021(unittest.TestCase):
    def test_wnioski_blank_mniejszosci(self):
        text = ("przedstawia na żądanie wnioskodawcy, następujące wnioski\n\nmniejszości:\n"
                "1) w art. 1 w pkt 1, w art. 117a ust. 2 nadać brzmienie:\n„2. Rozporządzenie.”;\n\n– poseł W. Maksymowicz\n"
                "2) w art. 1 skreślić pkt 2;\n– poseł W. Maksymowicz\n")
        self.assertEqual(sorted(pl.items(text, pl._MINORITY_START, scan=True)), [1, 2])


class PolandScanMisreadNumberBetweenNeighbours2022(unittest.TestCase):
    def test_six_between_seven_and_nine_is_eight(self):
        text = ("wnosi:\nWysoki Sejm raczy następujące poprawki:\n"
                "7) w art. 1 skreślić pkt 65;\n– KP Lewica\n– odrzucić\n"
                "6) w art. 1 skreślić pkt 107;\n– KP Lewica\n– odrzucić\n"
                "9) w art. 19 w ust. 2 skreślić pkt 1;\n– KP Lewica\n– odrzucić\n")
        text = text.replace("7)", "1) w art. 1 skreślić pkt 1;\n– KP Lewica\n2) w art. 1 skreślić pkt 2;\n– KP Lewica\n"
                            "3) w art. 1 skreślić pkt 3;\n– KP Lewica\n4) w art. 1 skreślić pkt 4;\n– KP Lewica\n"
                            "5) w art. 1 skreślić pkt 5;\n– KP Lewica\n6) w art. 1 skreślić pkt 6;\n– KP Lewica\n7)", 1)
        got = pl.items(text, pl._POPR_START, scan=True)
        self.assertEqual(sorted(got), list(range(1, 10)))
        self.assertEqual(got[8], "w art. 1 skreślić pkt 107;")
        self.assertEqual(got[6], "w art. 1 skreślić pkt 6;")


class PolandClubSheetWithNoMovers2024(unittest.TestCase):
    def test_a_closed_quotation_ends_an_item(self):
        text = ("Poprawki Koalicyjnego Klubu Parlamentarnego Lewicy do uchwały Sejmu (druk nr 354)\n\n"
                "1) Tytuł uchwały otrzymuje brzmienie: „w sprawie ustanowienia roku 2025 Rokiem\n\n"
                "Milenium Koronacji Dwóch Pierwszych Królów w Gnieźnie”.\n\n"
                "2) Treść uchwały otrzymuje brzmienie: „W 2025 roku przypada wyjątkowa 1000. rocznica\n"
                "koronacji.”.\n")
        got = pl.items(text, None, scan=True)
        self.assertEqual(sorted(got), [1, 2])
        self.assertTrue(got[2].startswith("Treść uchwały"))


class PolandUnnumberedVoteLeftOverBySiblings(unittest.TestCase):
    def test_the_one_item_the_other_votes_leave(self):
        r = pl.PolandReader(None)
        title = "Sprawozdanie Komisji o uchwale Senatu"
        r._siblings[(8, 33, title, "senat")] = [[1, 2, 3, 4, 6, 7], []]
        row = {"term": 8, "sitting": 33, "vote_title": title}
        found = {n: "x" for n in range(1, 8)}
        self.assertEqual(r._left_over(row, "senat", found), [5])

    def test_ambiguous_when_two_are_left_or_two_votes_unnumbered(self):
        r = pl.PolandReader(None)
        row = {"term": 8, "sitting": 33, "vote_title": "t"}
        r._siblings[(8, 33, "t", "senat")] = [[1], []]
        self.assertEqual(r._left_over(row, "senat", {1: "a", 2: "b", 3: "c"}), [])
        r._siblings[(8, 33, "t", "senat")] = [[1], [], []]
        self.assertEqual(r._left_over(row, "senat", {1: "a", 2: "b"}), [])
        r._siblings[(8, 33, "t", "senat")] = [[]]
        self.assertEqual(r._left_over(row, "senat", {1: "a", 2: "b"}), [])


class PolandTwoAdditionalReportsLatestByTheVote2009(unittest.TestCase):
    def test_the_latest_report_printed_by_the_vote(self):
        r = pl.PolandReader(None)
        r._prints[(6, "1330-A")] = {"deliveryDate": "2008-12-05"}
        r._prints[(6, "1553-A")] = {"deliveryDate": "2009-02-12"}
        self.assertEqual(r._latest_by(6, ["1330-A", "1553-A"], "2009-02-12"), "1553-A")
        self.assertIsNone(r._latest_by(6, ["1330-A", "1553-A"], "2009-01-10"))   # one is later than the vote
        r._prints[(6, "1553-A")] = {"deliveryDate": "2008-12-05"}
        self.assertIsNone(r._latest_by(6, ["1330-A", "1553-A"], "2009-02-12"))   # same day: no choice


class PolandReportOnPoprawkiUnderItsOwnNumber2013(unittest.TestCase):
    def test_a_report_on_the_poprawki_is_the_list(self):
        r = pl.PolandReader(None)
        r._past[(7, "1652")] = "Sprawozdanie Komisji do Spraw Unii Europejskiej w sprawie Informacji dla Sejmu i Senatu RP"
        r._past[(7, "1737")] = ("Sprawozdanie Komisji do Spraw Unii Europejskiej o zgłoszonej poprawce do komisyjnego "
                                "projektu uchwały w sprawie udziału Rzeczypospolitej Polskiej w pracach Unii Europejskiej")
        row = {"term": 7, "prints": ["1652", "1737"], "date": "2013-09-27"}
        self.assertEqual(r._choose(row, "poprawka"), ("1737", "list"))


class PolandAdditionalReportNeverPrinted2021(unittest.TestCase):
    def test_a_404_additional_report_falls_back_to_the_reports_sheet(self):
        r = pl.PolandReader(None)

        def record(term, num):
            if num == "1774-A":
                raise RuntimeError("fetch failed after 1 attempt(s): HTTP Error 404: Not Found")
            return {"title": "Sprawozdanie Komisji Kultury i Środków Przekazu o poselskim projekcie uchwały"}
        r._record = record
        r._past[(9, "1774")] = "Sprawozdanie Komisji Kultury i Środków Przekazu o poselskim projekcie uchwały"
        r._past[(9, "1774-A")] = ""
        row = {"term": 9, "prints": ["1758", "1759", "1774", "1774-A"], "date": "2021-11-17"}
        self.assertEqual(r._choose(row, "poprawka"), ("1774", "second-reading"))

    def test_a_server_error_is_not_absence(self):
        r = pl.PolandReader(None)

        def record(term, num):
            raise RuntimeError("HTTP Error 503: Service Unavailable")
        r._record = record
        self.assertTrue(r._exists(9, "1774-A"))


class PolandSenateWordListNumbersLost2010(unittest.TestCase):
    TEXT = ("U C H W A Ł A\nSENATU RZECZYPOSPOLITEJ POLSKIEJ\n\nSenat, po rozpatrzeniu ustawy, wprowadza do jej "
            "tekstu następujące poprawki:\n\n\n"
            "w art. 1 w pkt 3 w lit. j, w pkt 17 skreśla się wyrazy \"w szczególności\";\n\n\n\n"
            "w art. 1 w pkt 6:\na) w zdaniu wstępnym wyrazy \"ust. 1 i 2\" zastępuje się wyrazami \"ust. 1 - 3\",\n"
            "b) po ust. 2 dodaje się ust. 3 w brzmieniu:\n\"3. Uprawnienie.\";\n\n\n\n"
            "w art. 3 w pkt 5 wyrazy \"14-16\" zastępuje się wyrazami \"14, 15\".\n\n\n\n"
            "\tMARSZAŁEK SENATU\n\nBogdan BORUSEWICZ\nUzasadnienie\n\nPoprawka nr 2 zmienia sposób.\n")

    def test_blocks_after_blank_lines_are_the_poprawki(self):
        got = pl.senate_doc_blocks(self.TEXT)
        self.assertEqual(sorted(got), [1, 2, 3])
        self.assertTrue(got[2].startswith("w art. 1 w pkt 6: a) w zdaniu"))
        self.assertTrue(got[3].endswith("\"14, 15\"."))

    def test_a_block_that_is_no_change_reads_nothing(self):
        self.assertEqual(pl.senate_doc_blocks(self.TEXT.replace("w art. 3 w pkt 5", "Ponadto Senat")), {})
