"""Netherlands: the government's answer to a Kamervraag (src/pq_answers_nl.py).

Inline samples abridged from the Tweede Kamer's documents read live on 19
October 2026: the questions of zaak 2026Z16633 (Ceuta, a PDF), its answer as
printed in the Aanhangsel (ah-tk-20252026-2638, a PDF), and the ministry's
Word answer to 2026Z19366 (lhbtiq+ asylum seekers, "AH 388"). No network.
"""

import time
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, pq_answers, pq_answers_nl as nl  # noqa: E402

QUESTION_PDF = """Tweede Kamer der Staten-Generaal
2
Vergaderjaar 2025–2026 Vragen gesteld door de leden der Kamer

026Z16633
Vragen van de leden Russcher en Dekker (beiden FVD) aan de Ministers van
Asiel en Migratie en van Buitenlandse Zaken over de massale bestorming van
de Spaanse exclaves Ceuta en Melilla (ingezonden 3 augustus 2026).
Vraag 1
Bent u bekend met de berichtgeving dat in 24 uur tijd circa 49.000 migranten
vanuit Marokko de Spaanse exclave Ceuta zijn binnengedrongen?
1 2
Vraag 2
Deelt u de opvatting dat de grens van Ceuta geen louter Spaanse aange-
legenheid is, maar een gemeenschappelijke buitengrens van de Europese Unie?
1 Reuters, 31 juli 2026, «Spain estimates 49,000 migrants crossed into Ceuta»,
https://www.reuters.com/world/africa/spain-estimates
kv-tk-2026Z16633
’s-Gravenhage 2026 Tweede Kamer, vergaderjaar 2025–2026, Vragen 1
=====PAGE
Vraag 3
Kunt u deze vragen afzonderlijk beantwoorden?
"""

ANSWER_PDF = """Tweede Kamer der Staten-Generaal
2
Vergaderjaar 2025–2026 Aanhangsel van de Handelingen
Vragen gesteld door de leden der Kamer, met de daarop door de
regering gegeven antwoorden
2638
Vragen van de leden Russcher en Dekker (beiden FVD) aan de Ministers van
Asiel en Migratie en van Buitenlandse Zaken over de massale bestorming van
de Spaanse exclaves Ceuta en Melilla (ingezonden 3 augustus 2026).
Antwoord van Minister Van den Brink (Asiel en Migratie) (ontvangen
7 augustus 2026).
Vraag 1
Bent u bekend met de berichtgeving dat in 24 uur tijd circa 49.000 migranten
vanuit Marokko de Spaanse exclave Ceuta zijn binnengedrongen?
1 2
Antwoord 1
Ja.
Vraag 2
Deelt u de opvatting dat de grens van Ceuta geen louter Spaanse aange-
legenheid is, maar een gemeenschappelijke buitengrens van de Europese Unie?
Antwoord 2
Met de eerder toegelichte inzet lijkt het Schengengebied niet geschonden en
zijn er dus geen directe gevolgen voor Nederland geconstateerd.
1 Reuters, 31 juli 2026, «Spain estimates 49,000 migrants crossed into Ceuta»,
https://www.reuters.com/world/africa/spain-estimates
ah-tk-20252026-2638
ISSN 0921 - 7398
’s-Gravenhage 2026
Tweede Kamer, vergaderjaar 2025–2026, Aanhangsel 1
=====PAGE
Vraag 3
Kunt u deze vragen afzonderlijk beantwoorden?
Antwoord 3
Enkel waar dit de beantwoording ten goede kwam, zijn vragen samengenomen.
"""

ANSWER_DOCX = "\n".join([
    "AH 388",
    "2026Z19366",
    "Antwoord van minister Van den Brink (Asiel en Migratie) (ontvangen 16 oktober 2026)",
    "Zie ook Aanhangsel Handelingen, vergaderjaar 2026-2027, nr. 352",
    "Vraag 1 Bent u bekend met het artikel uit de Volkskrant over lhbti-vluchtelingen in Ter Apel? [1]",
    "Antwoord vraag 1",
    "Ja. Vraag 2 Wat heeft u recent gedaan om de veiligheid van lhbtiq+ asielzoekers te verbeteren?",
    "Het uitgangspunt is dat iedere asielzoeker zich (sociaal) veilig moet weten op de COA-locatie.",
    "Vraag 5 Op hoeveel locaties is er geen contactpersoon? Zo ja, wat gaat u daaraan doen? Antwoord vraag 5",
    "Er zijn momenteel circa 275 lhbtiq+ contactpersonen binnen het COA.",
    "[1] De Volkskrant, 16 september 2026, https://www.volkskrant.nl/binnenland",
])
QUESTION_DOCX_TEXT = ("Vraag 1 Bent u bekend met het artikel uit de Volkskrant over lhbti-vluchtelingen "
                      "in Ter Apel? Vraag 2 Wat heeft u recent gedaan om de veiligheid van lhbtiq+ "
                      "asielzoekers te verbeteren? Vraag 5 Op hoeveel locaties is er geen "
                      "contactpersoon? Zo ja, wat gaat u daaraan doen?")


def zaak(docs, actors=None):
    return {"Nummer": "2026Z16633", "Document": docs, "ZaakActor": actors or [
        {"ActorNaam": "T.K. Russcher", "Relatie": "Indiener", "Persoon_Id": "p-russcher",
         "Functie": "Tweede Kamerlid"},
        {"ActorNaam": "R.J. Dekker", "Relatie": "Medeindiener", "Persoon_Id": "p-dekker"},
        {"ActorNaam": "G. van den Brink", "Relatie": "Gericht aan",
         "Functie": "minister van Asiel en Migratie"},
        {"ActorNaam": "TK", "Relatie": "Voortouwcommissie"}]}


def doc(soort, nummer, datum, ident):
    return {"Id": ident, "Soort": soort, "DocumentNummer": nummer, "Datum": datum + "T00:00:00+02:00",
            "ContentType": "application/pdf", "Verwijderd": False}


class TextTests(unittest.TestCase):
    def test_clean_question_pdf(self):
        q = nl.clean(QUESTION_PDF, "pdf")
        self.assertTrue(q.startswith("Vragen van de leden Russcher en Dekker"))
        self.assertIn("aangelegenheid", q)                   # hyphenation undone
        for gone in ("Reuters", "kv-tk-", "Gravenhage", "Vergaderjaar", "026Z16633", "1 2"):
            self.assertNotIn(gone, q)
        self.assertIn("\nVraag 3\nKunt u deze vragen", q)

    def test_header_and_answer_only_pdf(self):
        q = nl.clean(QUESTION_PDF, "pdf")
        a = nl.clean(ANSWER_PDF, "pdf")
        by, portfolio, also, received, end = nl.header(a)
        self.assertEqual((by, portfolio, received), ("Minister Van den Brink", "Asiel en Migratie",
                                                     "7 augustus 2026"))
        body = nl.answer_only(a[end:], q)
        self.assertTrue(body.startswith("Ja."))
        self.assertIn("Schengengebied niet geschonden", body)
        self.assertIn("vragen samengenomen", body)
        for gone in ("Bent u bekend", "Deelt u de opvatting", "Kunt u deze vragen", "Antwoord 2",
                     "Reuters", "ah-tk-"):
            self.assertNotIn(gone, body)

    def test_a_long_run_of_digits_does_not_hang(self):
        # 2021Z10449: the footnote-marker pattern took exponential time.
        t = time.monotonic()
        body = nl.answer_only("Antwoord 1\nDe cijfers staan hier: " + "1234567890 " * 60 + "eind.\n"
                              "De cijfers waren dit: " + "1234567890" * 60 + "x", "")
        self.assertLess(time.monotonic() - t, 5)
        self.assertIn("De cijfers staan hier", body)
        self.assertEqual(nl.answer_only("Klopt dat bericht? [1] 12\nJa, dat klopt.", ""), "Ja, dat klopt.")

    def test_answer_only_docx(self):
        a = nl.clean(ANSWER_DOCX, "docx")
        h = nl.header(a)
        self.assertEqual(h[0], "minister Van den Brink")
        body = nl.answer_only(a[h[4]:], QUESTION_DOCX_TEXT)
        self.assertEqual(pq_answers.sentences(body), [
            "Ja.", "Het uitgangspunt is dat iedere asielzoeker zich (sociaal) veilig moet weten op "
            "de COA-locatie.", "Er zijn momenteel circa 275 lhbtiq+ contactpersonen binnen het COA."])
        self.assertEqual(pq_answers.key_line(body, ["asielzoeker*"], "nl"),
                         "Het uitgangspunt is dat iedere asielzoeker zich (sociaal) veilig moet "
                         "weten op de COA-locatie.")


class ReadZaakTests(unittest.TestCase):
    def setUp(self):
        self.reader = nl.NetherlandsReader(client=None)
        self.files = {"q": (QUESTION_PDF, "pdf"), "a": (ANSWER_PDF, "pdf"),
                      "m": ("Mededeling van minister Van den Brink", "docx")}
        self.got = []

    def get(self, d, nummer):
        self.got.append(d["Id"])
        return self.files[d["Id"]]

    def test_answered(self):
        z = zaak([doc("Antwoord schriftelijke vragen", "2026D38057", "2026-08-07", "a"),
                  doc("Schriftelijke vragen", "2026D37799", "2026-08-03", "q"),
                  doc("Mededeling (uitstel antwoord)", "2026D37900", "2026-08-05", "m")])
        a = self.reader.read_zaak(z, "2026Z16633", get=self.get)
        self.assertEqual(a.status, "answered")
        self.assertEqual(a.answered, "2026-08-07")
        self.assertEqual(a.ministry, "minister van Asiel en Migratie")   # the Gericht-aan Functie
        self.assertEqual(a.answered_by, "Minister Van den Brink")
        self.assertEqual((a.asker, a.asker_id), ("T.K. Russcher; R.J. Dekker", "p-russcher"))
        self.assertEqual(a.refs, ["2026Z16633", "2026D37799", "2026D38057", "2026D37900"])
        self.assertTrue(a.url.endswith("id=2026Z16633&did=2026D38057"))
        self.assertTrue(a.question_text.startswith("Vragen van de leden"))
        self.assertTrue(a.answer_text.startswith("Ja."))
        self.assertNotIn("m", self.got)                       # a delay notice is never read

    def test_unanswered_with_delay_notice(self):
        z = zaak([doc("Schriftelijke vragen", "2026D37799", "2026-08-03", "q"),
                  doc("Mededeling (uitstel antwoord)", "2026D37900", "2026-08-05", "m")])
        a = self.reader.read_zaak(z, "2026Z16633", get=self.get)
        self.assertEqual(a.status, "unanswered")
        self.assertIsNone(a.due)                              # the portal publishes none
        self.assertIn("2026D37900", a.refs)
        self.assertIsNone(a.answer_text)

    def test_unreadable_document_fails_loud(self):
        def broken(d, nummer):
            if d["Id"] == "a":
                raise ValueError("not a Word file or a PDF")
            return self.files[d["Id"]]
        z = zaak([doc("Schriftelijke vragen", "2026D37799", "2026-08-03", "q"),
                  doc("Antwoord schriftelijke vragen", "2026D38057", "2026-08-07", "a")])
        a = self.reader.read_zaak(z, "2026Z16633", get=broken)
        self.assertEqual(a.status, "unreadable")
        self.assertIn("2026D38057", a.gap)


class FakeClient:
    def __init__(self, replies):
        self.replies = replies

    def get_json(self, url, feed, slug, archive=True):
        return self.replies


class FetchTests(unittest.TestCase):
    def test_two_zaken_is_unreadable(self):
        r = nl.NetherlandsReader(FakeClient({"value": [{}, {}]}))
        a = r.fetch({"key": "2026Z16633"})
        self.assertEqual(a.status, "unreadable")
        self.assertIn("2 zaken", a.reason)


class CandidateTests(unittest.TestCase):
    def test_on_ground_only_written_and_oral(self):
        conn = db.init_db(db.connect(":memory:"))
        rows = [("2026Z1", "written", "2026-10-01", "Abortus", json.dumps([1])),
                ("2026Z2", "written", "2026-10-02", "Wegen", "[]"),
                ("2026Z3", "oral", "2026-10-03", "Abortus", json.dumps([1]))]
        for qid, kind, date, title, areas in rows:
            conn.execute("INSERT INTO nl_questions (question_id, kind, date, title, areas) "
                         "VALUES (?,?,?,?,?)", (qid, kind, date, title, areas))
        got = nl.NetherlandsReader(None).candidates(conn)
        # oral questions too since 20 October 2026 (the vragenuur's verslag)
        self.assertEqual([r["key"] for r in got], ["2026Z1", "2026Z3"])
        self.assertEqual(got[0]["title"], "Abortus")


if __name__ == "__main__":
    unittest.main()
