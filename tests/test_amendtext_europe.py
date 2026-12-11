"""Poland, Slovakia, Belgium, Austria and Switzerland: the amendment, minority
proposal or motion a vote names (src/amendtext_pl.py, _sk, _be, _at, _ch;
19 October 2026).

The texts below are short extracts in the sources' own layout (the Sejm's
report PDFs, the Senate's Word template, a Slovak joint report, a Belgian
bilingual amendment document, an Austrian Entschließungsantrag, the Swiss
Amtliches Bulletin), cut to what each parser reads; the live counts are in
the PR. A vote is linked only by the source's own identifiers, so the
link rules are tested on the stored titles' own wording."""

import io
import json
import os
import sys
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import amendtext  # noqa: E402
from src import amendtext_at as at  # noqa: E402
from src import amendtext_be as be  # noqa: E402
from src import amendtext_ch as ch  # noqa: E402
from src import amendtext_pl as pl  # noqa: E402
from src import amendtext_sk as sk  # noqa: E402


def docx(paragraphs):
    """A minimal Word file: [(style, text)] paragraphs."""
    body = "".join('<w:p><w:pPr><w:pStyle w:val="{0}"/></w:pPr><w:r><w:t>{1}</w:t></w:r></w:p>'.format(s, t)
                   if s else "<w:p><w:r><w:t>{0}</w:t></w:r></w:p>".format(t) for s, t in paragraphs)
    xml = ('<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="http://schemas.openxmlformats.org/'
           'wordprocessingml/2006/main"><w:body>{0}</w:body></w:document>').format(body)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", xml)
    return buf.getvalue()


class PolandTests(unittest.TestCase):
    MINORITY = (
        "S P R A W O Z D A N I E\nKOMISJI\nwnosi:\nW y s o k i S e j m uchwalić raczy załączony projekt ustawy.\n"
        "Komisja, zgodnie z art.43 ust. 3 regulaminu Sejmu przedstawia na żądanie wnioskodawców\n"
        "następujące wnioski mniejszości:\n"
        "1) art. 1 nadać brzmienie:\n„Traci moc ustawa z dnia 12 marca 2022 r.”;\n \n– poseł W. Skalik\n \n"
        "Uwaga: wniosek mniejszości nr 1 należy głosować łącznie z wnioskiem nr 2\n"
        "2) po art. 3 dodać nowy art. … w brzmieniu:\n„Art. … W ustawie ... wprowadza się następujące zmiany:\n"
        "1) w art. 1 w pkt 1 lit. a otrzymuje brzmienie:\n„a) popełnionych na osobach”;\n"
        "2) art. 2a otrzymuje brzmienie: „Art. 2a. ...”.”;\n– posłowie P. Hreniak, K. Bosak\n"
        "3) skreślić art. 29:\n– poseł W. Skalik\n"
        "Warszawa, dnia 11 września 2025 r.\nSprawozdawca\n"
        "4) this is the bill as reported, after the signature\n")

    def test_minority_items_skip_numbers_inside_quoted_wording(self):
        items = pl.items(self.MINORITY, pl._MINORITY_START)
        self.assertEqual(sorted(items), [1, 2, 3])
        self.assertIn("Traci moc", items[1])
        self.assertNotIn("poseł", items[1])
        self.assertIn("art. 2a otrzymuje brzmienie", items[2])     # the inner "1)" and "2)" stay in item 2
        self.assertEqual(items[3], "skreślić art. 29:")

    def test_additional_report_items_end_at_the_recommendation(self):
        text = ("D O D A T K O W E S P R A W O Z D A N I E\nwnosi:\nW y s o k i S e j m raczy następujące poprawki:\n"
                "1) art. 1 w pkt 2 nadać brzmienie:\n„5) numer telefonu, o ile taki numer posiada;”;\n– KP KO\n– przyjąć\n"
                "2) w art. 1 w pkt 3 wyraz „wymogami” zastąpić wyrazem „wymaganiami”.\n– KP KO\n– odrzucić\n"
                "Warszawa, dnia 8 października 2026 r.\n")
        items = pl.items(text, pl._POPR_START)
        self.assertEqual(sorted(items), [1, 2])
        self.assertTrue(items[1].endswith("posiada;”;"))

    def test_senate_resolution_points_are_the_template_markers(self):
        raw = docx([("TYTUAKTU", "w sprawie ustawy o zmianie ustawy"),
                    ("NIEARTTEKST", "Senat ... wprowadza do jej tekstu następujące poprawki:"),
                    ("OZNACZENIEPUNKTUWUCHWALESENACKIEJ", ""),
                    ("TREPUNKTUWUCHWALESENACKIEJ", "w art. 1 w pkt 5 dodaje się wyrazy „we wniosku”;"),
                    ("OZNACZENIEPUNKTUWUCHWALESENACKIEJ", ""),
                    ("TREPUNKTUWUCHWALESENACKIEJ", "w art. 1 w pkt 20:"),
                    ("LITERAWUCHWALESENACKIEJ", "a) w lit. a, ust. 10c otrzymuje brzmienie:"),
                    ("", "MARSZAŁEK SENATU"),
                    ("", "uzasadnienie"), ("", "Senat uchwalił dwie poprawki ...")])
        items = pl.senate_items(pl.docx_styled(raw))
        self.assertEqual(sorted(items), [1, 2])
        self.assertIn("ust. 10c", items[2])
        self.assertNotIn("uchwalił", items[2])

    def test_topic_numbers(self):
        self.assertEqual(pl.numbers("poprawki nr 1, 30 oraz 63-65"), [1, 30, 63, 64, 65])
        self.assertEqual(pl.numbers("wniosek mniejszości 7"), [7])
        self.assertEqual(pl.numbers("wnioski mniejszości nr 10 i 24"), [10, 24])
        self.assertEqual(pl.numbers("poprawka nr 1, wniosek mniejszości nr 1"), [])    # mixed: never guessed

    def test_link_chooses_the_print_by_its_own_title(self):
        r = pl.PolandReader(None)
        r._titles = {"3030": "Rządowy projekt ustawy", "3080": "Sprawozdanie Komisji ...",
                     "3080-A": "Dodatkowe sprawozdanie Komisji ...", "2990": "Uchwała Senatu w sprawie ustawy",
                     "3045": "Sprawozdanie Komisji Finansów Publicznych o uchwale Senatu"}
        row = {"topic": "poprawka 2", "title": "Pkt. 2 Sprawozdanie Komisji (druki nr 3030, 3080 i 3080-A)",
               "prints": ["3030", "3080", "3080-A"]}
        self.assertEqual(r.refs(row), ["poprawka 2", "druk 3080-A"])
        row["topic"] = "wnioski mniejszości nr 4-6"
        self.assertEqual(r.refs(row), ["mniejszosc 4,5,6", "druk 3080"])
        row = {"topic": "poprawki nr 1-2", "title": "Pkt. 23 Sprawozdanie Komisji o uchwale Senatu (druki nr 2990 i 3045)",
               "prints": ["2990", "3045"]}
        self.assertEqual(r.refs(row), ["senat 1,2", "druk 2990"])


class SlovakiaTests(unittest.TestCase):
    PARAS = ["S p o l o č n á s p r á v a", "IV.",
             "Z uznesení výborov ... vyplývajú tieto pozmeňujúce a doplňujúce návrhy:",
             "V čl. I, 9. bode sa slová „Čl. 4“ nahrádzajú slovami „Čl. 2“.",
             "Legislatívno-technická úprava.", "Ústavnoprávny výbor NR SR", "Gestorský výbor odporúča schváliť",
             "V čl. I sa za bod 18 vkladá nový bod 19, ktorý znie:",
             "„19. V § 13 ods. 3 sa na konci pripájajú tieto vety: „...“.“.",
             "Nasledujúce body sa primerane prečíslujú.",
             "Navrhuje sa doplniť, že výrobcom zaslané údaje ... (the justification).",
             "Výbor NR SR pre hospodárske záležitosti", "Gestorský výbor odporúča neschváliť",
             "V.", "Gestorský výbor odporúča hlasovať o bodoch 1 a 2 spoločne."]

    def test_points_are_blocks_ending_in_the_recommendation(self):
        pts = sk.report_points(self.PARAS)
        self.assertEqual(sorted(pts), [1, 2])
        op = sk.operative(pts[2])
        self.assertIn("vkladá nový bod 19", op)
        self.assertIn("primerane prečíslujú", op)
        self.assertNotIn("Navrhuje sa", op)              # the justification is body only

    def test_points_when_the_sections_are_auto_numbered(self):
        # "I." and "IV." are Word's numbering, so the section after the list prints as "IV."
        paras = [p for p in self.PARAS if p not in ("IV.", "V.")] + ["IV.", "Gestorský výbor odporúča hlasovať."]
        paras = ["II.", "III."] + paras
        pts = sk.report_points(paras)
        self.assertEqual(sorted(pts), [1, 2])
        self.assertIn("9. bode", sk.operative(pts[1]))

    def test_labels(self):
        self.assertEqual(sk.points_named("... (tlač 1326) - druhé čítanie. Hlasovanie o pozmeňujúcich návrhoch zo "
                                         "spoločnej správy výborov - body 1 až 4."), [1, 2, 3, 4])
        self.assertEqual(sk.points_named("Hlasovanie o pozmeňujúcich návrhoch zo spoločnej správy výborov - "
                                         "body 1, 3 až 5 a 7 spoločne."), [1, 3, 4, 5, 7])
        self.assertEqual(sk.points_named("Hlasovanie o pozmeňujúcom návrhu zo spoločnej správy výborov ."), [0])
        self.assertEqual(sk.points_named("Hlasovanie o pozmeňujúcich návrhoch z rozpravy - posl. Galko."), [])

    def test_report_document_from_the_process_page(self):
        page = ('<a href=\'/web/Dynamic/Download.aspx?DocID=597355\' target="_blank"><img src="/img/doc.gif" '
                'alt="Spoločná správa VHZ tlač 1326 (Spoločná správa)"/></a>'
                '<a href=\'/web/Dynamic/Download.aspx?DocID=1\'><img src="/img/pdf.gif" alt="Návrh (Návrh zákona)"/></a>')
        self.assertEqual(sk.report_documents(page), [(597355, "Spoločná správa VHZ tlač 1326")])


class BelgiumTests(unittest.TestCase):
    DOC = ("1338/009DOC 56\n2\nKAMER • 3 e ZITTING\nN° 20 de Mme Désir\nArt. 2\nCompléter l’article 2 par le 4°:\n"
           "“lorsque le décès résulte d’une euthanasie programmée”\nJUSTIFICATION\nLa proposition de loi ...\n"
           "Nr. 20 van mevrouw Désir\nArt. 2\nArtikel 2 aanvullen:\n“wanneer het overlijden het gevolg is van een "
           "geplande euthanasie”\nVERANTWOORDING\nHet wetsvoorstel ...\nN° 21 de M. Daerden\nArt. 6 (nouveau)\n"
           "Insérer un article 6.\nFrédéric Daerden (PS)\n")

    def test_blocks_and_their_change(self):
        b = be.amendment_blocks(self.DOC)
        self.assertEqual(sorted(b), [("fr", 20), ("fr", 21), ("nl", 20)])
        self.assertIn("euthanasie programmée", be.operative(b[("fr", 20)]))
        self.assertNotIn("La proposition", be.operative(b[("fr", 20)]))
        self.assertEqual(be.operative(b[("fr", 21)]).splitlines()[-1], "Insérer un article 6.")   # "Art. 6 (nouveau)" kept

    def test_amendment_papers_from_a_cover(self):
        cover = ("Voir:\nDoc 56 1378/ (2025/2026) :\n016: Rapport.\n017 à 019: Amendements.\n029: Amendements.\n"
                 "Zie:\n029: Amendementen.\n030: Advies CRB en NAR.\n")
        self.assertEqual(be.amendment_documents(cover), [17, 18, 19, 29])

    def test_questions_from_the_record(self):
        subjects = json.dumps([["Stemming over amendement nr. 20 ...", "Vote sur l'amendement n° 20 de Caroline "
                                "Désir à l'article 2. (1338/9)"],
                               ["...", "Vote sur l'amendement n° 12 de Frédéric Daerden cs. (1 518/5)"]])
        self.assertEqual(be.questions(subjects), [(20, 1338, 9), (12, 1518, 5)])

    def test_merged_taxonomy_reads_both_languages(self):
        r = be.BelgiumReader(None)
        tax, wl, mask = r.taxonomy()
        lk = amendtext.Lookup("ok", texts=[amendtext.entry("amendement n° 20 (1338/9)", "amendment", "x", None,
                                                           be.operative(be.amendment_blocks(self.DOC)[("nl", 20)]),
                                                           "")])
        result, labels = amendtext.match(lk, tax, wl, mask)
        self.assertTrue(labels)
        self.assertIn(2, result.issue_areas)          # assisted dying, from the Dutch half alone


class AustriaTests(unittest.TestCase):
    def test_a_scanned_motion_is_read_by_ocr_and_says_so(self):
        from unittest import mock
        from src import ocr, prov_fetch
        class Client:
            def get_json(self, *a, **k):
                return {"content": {"description": "Entschließungsantrag betreffend X", "documents": [
                    {"documents": [{"type": "PDF", "link": "/d.pdf"}]}]}}
            def get_bytes(self, *a, **k):
                return b"%PDF-1"
        words = "Der Nationalrat wolle beschließen: Die Bundesregierung wird aufgefordert. " + "Wort " * 60
        row = {"key": "k", "text": "", "ityp": "UEA", "item_key": "XXV/UEA/321"}
        with mock.patch.object(prov_fetch, "pdf_text", return_value="=====PAGE 1"):
            with mock.patch.object(ocr, "scan_text", return_value=words):
                r = at.AustriaReader(Client())
                got = r.fetch(row, r.refs(row))
            self.assertEqual((got.status, got.refs), ("ok", ["XXV/UEA/321", "ocr:tesseract"]))
            with mock.patch.object(ocr, "scan_text", return_value=""):
                r = at.AustriaReader(Client())
                self.assertIn("scanned", r.fetch(row, r.refs(row)).reason)

    UEA = ("BEGRÜNDUNG Täglich hören wir ... Abtreibung ... \n Die unterfertigten Abgeordneten stellen daher folgenden "
           "ENTSCHL/ESSUNGSANTRAG Der Nationalrat wolle beschließen : \n„Die Bundesregierung wird aufgefordert , "
           "das Maßnahmenpaket umzusetzen.\"\n128/UEA XXVIII. GP - Entschließungsantrag (gescanntes Original)2 von 2 "
           "www.parlament.gv.at")

    def test_operative_after_the_last_formula(self):
        op = at.operative(self.UEA)
        self.assertTrue(op.startswith("Der Nationalrat wolle beschließen"))
        self.assertIn("Maßnahmenpaket", op)
        self.assertNotIn("Abtreibung", op)                # the Begründung, printed first, is body only
        self.assertNotIn("gescanntes", op)

    def test_amendment_ends_at_its_begruendung(self):
        text = ("Der Justizausschuss wolle beschließen: Die Regierungsvorlage (525 d.B.) wird wie folgt geändert: "
                "1. § 6 Abs. 4 lautet ... Begründung Zu Z 1: ...")
        self.assertTrue(at.operative(text).endswith("lautet ..."))

    def test_citation(self):
        self.assertEqual(at.citation("Unselbständiger Entschließungsantrag ... (128/UEA) abgelehnt"), "128/UEA")
        self.assertEqual(at.citation("Abänderungsantrag der Abgeordneten ... (AA-84) angenommen"), "AA-84")
        self.assertEqual(at.citation("Entschließungsantrag ... (17/EAA) angenommen (22/AEA)"), "17/EAA")
        self.assertEqual(at.citation("991. Sitzung: ... (808/UEA-BR/2026) abgelehnt"), "808/UEA-BR/2026")
        self.assertIsNone(at.citation("Ausschuss für Familie und Jugend: Abänderungsantrag angenommen"))


class SwitzerlandTests(unittest.TestCase):
    BULLETIN = ("Art. 16 Abs. 5 [GZ] Antrag der Mehrheit [GZ] Gemäss geltendem Recht [VS] Antrag der Minderheit [GZ] "
                "(Zybach, Andrey, Chollet)[GZ] Zustimmung zum Entwurf des Bundesrates [VS] Art. 16 al. 5 [GZ] "
                "Proposition de la majorité [GZ] Selon droit en vigueur [VS] Proposition de la minorité [GZ] "
                "(Zybach, Andrey, Chollet)[GZ] Adhérer au projet du Conseil fédéral [VS] Präsidentin: ... [VS] "
                "Art. 21 [GZ] Antrag der Mehrheit [GZ] Abs. 2 [GZ] Die Erhebung von Beiträgen ist nicht zulässig. [VS] "
                "Antrag der Minderheit [GZ] (Zybach, Andrey)[GZ] Abs. 2 [GZ] Zustimmung zum Entwurf des Bundesrates")

    def test_proposals_and_their_headings(self):
        ps = ch.proposals(self.BULLETIN)
        de = [(p["heading"], p["kind"], p["first"]) for p in ps if p["lang"] == "de"]
        self.assertEqual(de, [("Art. 16 Abs. 5", "majority", None), ("Art. 16 Abs. 5", "minority", "Zybach"),
                              ("Art. 21", "majority", None), ("Art. 21", "minority", "Zybach")])
        self.assertIn("nicht zulässig", ps[-2]["text"])

    def test_options(self):
        self.assertEqual(ch.option("Antrag der Minderheit Zybach (gemäss Bundesrat)"), ("de", "minority", None, "Zybach"))
        self.assertEqual(ch.option("Antrag der Minderheit II Fridez"), ("de", "minority", "II", "Fridez"))
        self.assertEqual(ch.option("Proposition de la minorité Zybach"), ("fr", "minority", None, "Zybach"))
        self.assertEqual(ch.option("Antrag Glarner"), ("de", "member", None, "Glarner"))
        self.assertEqual(ch.option("Antrag der Mehrheit (gemäss geltendem Recht)")[1], "majority")
        self.assertIsNone(ch.option("Annahme der Motion"))

    def test_the_vote_is_linked_to_its_article(self):
        class Client:
            def get_json(self, url, *a, **k):
                if "SubjectBusiness" in url:
                    return {"d": [{"IdSubject": "71038"}]}
                return {"d": [{"SortOrder": 1, "MeetingDate": "20260319", "CouncilId": 1,
                               "Text": "<p>" + SwitzerlandTests.BULLETIN + "</p>"}]}
        r = ch.SwitzerlandReader(Client())
        row = {"key": "nr-35895", "date": "2026-03-19", "council": "NR", "business": 20250085,
               "subject": "Art. 21 Abs. 2 - Abstimmung über die Minderheit Zybach",
               "yes": "Antrag der Mehrheit", "no": "Antrag der Minderheit Zybach (gemäss Bundesrat)"}
        lk = r.fetch(row, r.refs(row))
        self.assertEqual(lk.status, "ok")
        self.assertEqual(len(lk.texts), 2)
        self.assertIn("nicht zulässig", lk.texts[1]["purpose"])          # the majority under the same heading
        row["subject"] = "Art. 99 - Abstimmung über die Minderheit Zybach"  # two Zybach minorities, no heading fits
        self.assertEqual(r.fetch(row, r.refs(row)).status, "unreadable")


class RegistrationTests(unittest.TestCase):
    def test_runner_and_weeklies(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("amendment_text_tool", os.path.join(ROOT, "tools", "amendment_text.py"))
        tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tool)
        for cc in ("pl", "be", "at", "ch", "sk"):
            self.assertIn(cc, tool.COUNTRIES)
            job = open(os.path.join(ROOT, "jobs", "{0}-weekly.sh".format(cc)), encoding="utf-8").read()
            self.assertRegex(job, r"tools/amendment_text\.py --cc {0} (?:--limit \d+ )?--budget-seconds".format(cc))


if __name__ == "__main__":
    unittest.main()


class SwissProposalMatchTests(unittest.TestCase):
    """13 November 2026: votes of the Herbstsession 2026 the reader could not
    tie to their proposal, on the Bulletin text saved that day
    (tests/fixtures/ch/amendtext)."""

    def reader(self):
        import gzip
        import json
        import re
        from src import amendtext_ch as A
        fix = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "ch", "amendtext")

        class Client:
            def get_json(self, url, feed, slug, archive=True, **kw):
                m = re.search(r"BusinessNumber%20eq%20(\d+)", url)
                if m:
                    return json.load(gzip.open(os.path.join(fix, "subjects_{0}.json.gz".format(m.group(1)))))
                m = re.search(r"IdSubject%20eq%20(\d+)L", url)
                path = os.path.join(fix, "transcript_{0}.json.gz".format(m.group(1)))
                return json.load(gzip.open(path)) if os.path.exists(path) else {"d": []}
        return A.make_reader(Client())

    def read(self, business, council, date, subject, yes, no):
        r = self.reader()
        row = {"key": "x", "business": business, "council": council, "date": date, "subject": subject,
               "yes": yes, "no": no}
        return r.fetch(row, r.refs(row))

    def test_a_double_surname_and_an_annexed_law(self):
        got = self.read(20260029, "NR", "2026-09-21",
                        "Annexe, 2 loi fédérale sur l'assurance-invalidité, art. 42sexies, al. 4, let. a ",
                        "Proposition de la majorité", "Proposition de la minorité II Riem (biffer = selon droit en vigueur)")
        self.assertEqual(got.status, "ok")
        self.assertIn("Stettler-Riem Katja", got.texts[0]["label"])
        got = self.read(20260029, "NR", "2026-09-21",
                        "Annexe, 3 Loi fédérale sur l’élimination des inégalités frappant les personnes "
                        "handicapées, art. 3, let. c\r\n",
                        "Proposition de la majorité", "Proposition de la minorité I Brizzi")
        self.assertEqual(got.status, "ok")
        self.assertIn("aux habitations collectives", got.texts[0]["text"])

    def test_what_a_vote_also_counts_for_is_not_its_place(self):
        got = self.read(20260040, "NR", "2026-09-30",
                        "Art. 1, let. i (vaut également pour l'art. 4, al.1,let. f et al. 2 et sur le projet II)",
                        "Proposition de la majorité", "Proposition de la minorité II Götte")
        self.assertEqual(got.status, "ok")
        self.assertIn("Art. 1", got.texts[0]["label"])

    def test_one_vote_on_two_articles_reads_both_proposals(self):
        got = self.read(20260027, "SR", "2026-09-23", "Art. 11 Abs. 5 und 6 und Art. 11a",
                        "Antrag der Mehrheit", "Antrag der Minderheit Bischof (streichen)")
        self.assertEqual(got.status, "ok")
        labels = [t["label"] for t in got.texts]
        self.assertTrue(any(lb.endswith("Art. 11") for lb in labels))
        self.assertTrue(any(lb.endswith("Art. 11a") for lb in labels))
        got = self.read(20260023, "SR", "2026-09-29", "Anhang 4\nAusländer- und Integrationsgesetz\nArt. 41 d Abs. 1 und 2",
                        "Antrag der Mehrheit der SPK und Antrag der APK (gem. BR)", "Antrag der Minderheit Friedli")
        self.assertEqual(got.status, "ok")
        self.assertIn("Art. 41d", got.texts[0]["label"])

    def test_the_same_proposal_on_several_drafts_is_one_proposal(self):
        # 30 September 2026: 'Art. 1 und 2 ... streichen' printed for each of
        # three decrees, word for word the same.
        got = self.read(20260023, "SR", "2026-09-30", "Art. 1 und 2",
                        "Antrag der Mehrheit", "Antrag der Minderheit Friedli (streichen)")
        self.assertEqual(got.status, "ok")
        self.assertIn("Friedli Esther", got.texts[0]["label"])

