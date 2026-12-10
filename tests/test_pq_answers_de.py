"""Germany: the Bundesregierung's answers to Bundestag questions (src/pq_answers_de.py).

Samples abridged from DIP replies read on 19 October 2026: Vorgang 339895
(Kleine Anfrage 21/8323, Antwort 21/8662), Schriftliche Fragen 21/8470
(questions 171, 89/90 answered together) and 21/7837 (Vorgang 339059, one
Vorgang for questions 22 and 23), Fragen 21/8471 with Plenarprotokoll
21/101 (Frage 50, answered in writing; Frage 51, orally). Served by a fake
client keyed on DIP's path and filter. No network.
"""

import os
import sys
import unittest
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, pq_answers, pq_answers_de as de  # noqa: E402

BANNER = "Vorabfassung - w\nird durch die lektorierte Version ersetzt.\n"

SCHRIFTLICHE = (
    "Deutscher Bundestag Drucksache 21/8470\n21. Wahlperiode 09.10.2026\nSchriftliche Fragen\n"
    "Verzeichnis der Fragenden\nAl-Wazir, Tarek\n(BÜNDNIS 90/DIE GRÜNEN) . . . . 89, 90\n"
    "Michaelsen, Swantje Henrike . . . 171\n"
    "Geschäftsbereich des Bundesministeriums für Wirtschaft\nund Energie\n"
    "89. Abgeordneter\nTarek Al-Wazir\n(BÜNDNIS 90/\nDIE GRÜNEN)\n"
    "Wie oft hat der sogenannte Round Table Flugtreibstoffe getagt?\n"
    "90. Abgeordneter\nTarek Al-Wazir\n(BÜNDNIS 90/\nDIE GRÜNEN)\n"
    "Welche Daten liegen der Bundesregierung zur Kerosinversorgung vor?\n"
    "Antwort des Staatssekretärs Frank Wetzel \nvom 6. Oktober 2026\n"
    "Die Fragen 89 und 90 werden gemeinsam beantwortet.\n"
    "Der Roundtable Kerosin hat einmalig am 20. April 2026 stattgefunden.\n"
    "Geschäftsbereich des Bundesministeriums für\nVerkehr\n"
    "171. Abgeordnete\nSwantje Henrike \nMichaelsen\n(BÜNDNIS 90/\nDIE GRÜNEN)\n"
    "Geht die Bundesregierung davon aus, dass es eine Durchsetzungslücke \n"
    "des geltenden Rechtes zur Fahreignung gibt?\n"
    "Antwort des Parlamentarischen Staatssekretärs Christian Hirte \nvom 7. Oktober 2026\n"
    "Der Bundesregierung liegen keine Erkenntnisse vor, dass es \n" + BANNER +
    "ein Vollzugsdefizit der geltenden fahreignungsrechtlichen Regelungen gibt.\n"
    "172. Abgeordneter\nArne Raue\n(AfD)\nWie hoch waren die Kosten der Notrufsäulen?\n"
    "Antwort des Parlamentarischen Staatssekretärs Christian Hirte \nvom 7. Oktober 2026\n"
    "Nach Angaben der Autobahn GmbH des Bundes sind folgende Kosten angefallen.\n")

TWO_QUESTIONS = (
    "Deutscher Bundestag Drucksache 21/7837\nMaack, Sebastian (AfD) . . . . 22, 23\n"
    "22. Abgeordneter\nSebastian Maack\n(AfD)\nWie hoch war der Anteil der männlichen "
    "Tatverdächtigen bei Vergewaltigungen?\n"
    "Antwort des Parlamentarischen Staatssekretärs Christoph de Vries \nvom 2. September 2026\n"
    "Der Anteil lag im Jahr 2024 auf gleichem Niveau wie 2018 (jeweils bei 93,6 Prozent).\n"
    "23. Abgeordneter\nSebastian Maack\n(AfD)\nWird der Anteil der nicht-männlichen "
    "Tatverdächtigen erfasst?\n"
    "Antwort des Parlamentarischen Staatssekretärs Christoph de Vries \nvom 2. September 2026\n"
    "Ja, die Polizeiliche Kriminalstatistik erfasst das Geschlecht der Tatverdächtigen.\n")

FRAGEN = (
    "Deutscher Bundestag Drucksache 21/8471\nFragen\nfür die Fragestunde der 101. Sitzung\n"
    "50. Abgeordnete\nAyse Asar\n(BÜNDNIS 90/\nDIE GRÜNEN)\n"
    "Welche konkreten Bestimmungen des Gesellschaftsvertrags des CISPA (siehe Antwort der "
    "Bundesregierung \nauf meine Mündliche Frage 43) waren zur Abwehr dieser Gefahren erforderlich?\n"
    "51. Abgeordneter\nKnuth Meyer-\nSoltau\n(AfD)\n"
    "Hält die Bundesregierung strafrechtliche Anpassungen für erforderlich?\n"
    "Geschäftsbereich des Bundesministeriums für\nVerkehr\n")

PROTOKOLL = (
    "Plenarprotokoll 21/101\n...\nAnlage 2\nSchriftliche Antworten auf Fragen der Fragestunde\n"
    "Frage 49\nFrage der Abgeordneten Ayse Asar (BÜNDNIS 90/DIE GRÜNEN):\nKyoto Vision?\n"
    "Antwort der Parl. Staatssekretärin Dr. Silke Launert:\nDie Erklärung ist veröffentlicht.\n"
    "Frage 50\nFrage der Abgeordneten Ayse Asar (BÜNDNIS 90/DIE GRÜNEN):\n"
    "Welche konkreten Bestimmungen des Gesellschaftsvertrags waren erforderlich?\n"
    "Antwort des Parl. Staatssekretärs Matthias Hauer:\n"
    "Grundsätzlich waren alle geänderten Bestimmungen geeignet, die Handlungsfähigkeit zu beeinträchtigen.\n"
    "Frage 51\nFrage des Abgeordneten Knuth Meyer-Soltau (AfD):\nHält die Bundesregierung ...?\n"
    "Antwort des Parl. Staatssekretärs Frank Schwabe:\nNein.\n"
    "Anlage 3\nZu Protokoll gegebene Rede\n")

KLEINE = ("Deutscher Bundestag Drucksache 21/8323\n21. Wahlperiode 02.10.2026\nKleine Anfrage\n"
          "der Abgeordneten Lars Haise, Wolfgang Wiehle und der Fraktion der AfD\n"
          "Unidentifizierte Luftraumphänomene (UAP)\nWir fragen die Bundesregierung:\n"
          "1. Welche Stellen der Bundeswehr erfassen Sichtungen unidentifizierter Luftraumphänomene?\n")

ANTWORT = ("Deutscher Bundestag Drucksache 21/8662\n21. Wahlperiode 16.10.2026\nAntwort \n"
           "der Bundesregierung \nauf die Kleine Anfrage der Abgeordneten Lars Haise, Wolfgang Wiehle "
           "und der Fraktion der AfD \n– Drucksache 21/8323 –\nUnidentifizierte Luftraumphänomene (UAP)\n"
           "V o r b e m e r k u n g  d e r  F r a g e s t e l l e r\n"
           "Seit Jahren berichten Piloten über Sichtungen.\n"
           "V o r b e m e r k u n g  d e r  B u n d e s r e g i e r u n g\n"
           "Die Bundesregierung nimmt Meldungen über Luftraumphänomene ernst.\n"
           "1. Welche Stellen der Bundeswehr erfassen Sichtungen?\n"
           "Meldungen werden vom Zentrum Luftoperationen erfasst.\n")


def pos(vid, vp, dokart, fundstelle, **extra):
    d = {"id": "p" + vp, "vorgangsposition": vp, "dokumentart": dokart, "fundstelle": fundstelle,
         "vorgang_id": vid}
    d.update(extra)
    return d


def act(kind, titel):
    return {"aktivitaetsart": kind, "titel": titel}


DIP = {
    ("vorgang", "339895"): [{"id": "339895", "beratungsstand": "Beantwortet"}],
    ("vorgangsposition", "339895"): [
        pos("339895", "Kleine Anfrage", "Drucksache",
            {"id": "291312", "dokumentnummer": "21/8323", "datum": "2026-10-02",
             "pdf_url": "https://dserver.bundestag.de/btd/21/083/2108323.pdf", "urheber": ["Fraktion der AfD"]},
            urheber=[{"titel": "Fraktion der AfD"}],
            aktivitaet_anzeige=[act("Kleine Anfrage", "Lars Haise, MdB, AfD")]),
        pos("339895", "Antwort", "Drucksache",
            {"id": "291721", "dokumentnummer": "21/8662", "datum": "2026-10-16",
             "pdf_url": "https://dserver.bundestag.de/btd/21/086/2108662.pdf"},
            ressort=[{"federfuehrend": True, "titel": "Bundesministerium der Verteidigung"}]),
        # a reply for another Vorgang is never taken
        pos("999", "Antwort", "Drucksache", {"id": "1", "dokumentnummer": "21/1"})],
    ("vorgang", "340654"): [{"id": "340654", "beratungsstand": "Noch nicht beantwortet"}],
    ("vorgangsposition", "340654"): [
        pos("340654", "Kleine Anfrage", "Drucksache", {"id": "291312", "dokumentnummer": "21/8323"},
            urheber=[{"titel": "Fraktion BÜNDNIS 90/DIE GRÜNEN"}])],
    ("vorgang", "340626"): [{"id": "340626", "beratungsstand": "Beantwortet"}],
    ("vorgangsposition", "340626"): [
        pos("340626", "Schriftliche Frage/Schriftliche Antwort", "Drucksache",
            {"id": "291492", "dokumentnummer": "21/8470", "datum": "2026-10-09", "frage_nummer": "171",
             "dokumentart": "Drucksache", "pdf_url": "https://dserver.bundestag.de/btd/21/084/2108470.pdf"},
            aktivitaet_anzeige=[act("Frage", "Swantje Henrike Michaelsen, MdB, BÜNDNIS 90/DIE GRÜNEN"),
                                act("Antwort", "Christian Hirte, Parl. Staatssekr., Bundesministerium für Verkehr")])],
    ("vorgang", "340500"): [{"id": "340500", "beratungsstand": "Beantwortet"}],
    ("vorgangsposition", "340500"): [
        pos("340500", "Schriftliche Frage/Schriftliche Antwort", "Drucksache",
            {"id": "291492", "dokumentnummer": "21/8470", "datum": "2026-10-09", "frage_nummer": "89",
             "dokumentart": "Drucksache"},
            aktivitaet_anzeige=[act("Frage", "Tarek Al-Wazir, MdB, BÜNDNIS 90/DIE GRÜNEN"),
                                act("Antwort", "Frank Wetzel, Staatssekr., Bundesministerium für Wirtschaft und Energie")])],
    ("vorgang", "339059"): [{"id": "339059", "beratungsstand": "Beantwortet"}],
    ("vorgangsposition", "339059"): [
        pos("339059", "Schriftliche Frage/Schriftliche Antwort", "Drucksache",
            {"id": "290487", "dokumentnummer": "21/7837", "datum": "2026-09-04", "frage_nummer": "22, 23",
             "dokumentart": "Drucksache"},
            aktivitaet_anzeige=[act("Frage", "Sebastian Maack, MdB, AfD"),
                                act("Antwort", "Christoph de Vries, Parl. Staatssekr., Bundesministerium des Innern")])],
    ("vorgang", "340289"): [{"id": "340289", "beratungsstand": "Beantwortet"}],
    ("vorgangsposition", "340289"): [
        pos("340289", "Mündliche Frage", "Drucksache",
            {"id": "291493", "dokumentnummer": "21/8471", "datum": "2026-10-09", "frage_nummer": "50",
             "dokumentart": "Drucksache"}),
        pos("340289", "Mündliche Frage/Schriftliche Antwort", "Plenarprotokoll",
            {"id": "5819", "dokumentnummer": "21/101", "datum": "2026-10-14", "dokumentart": "Plenarprotokoll",
             "pdf_url": "https://dserver.bundestag.de/btp/21/21101.pdf#P.12764", "anfangsseite": 12764,
             "anfangsquadrant": "A"},
            aktivitaet_anzeige=[act("Frage", "Ayse Asar, MdB, BÜNDNIS 90/DIE GRÜNEN"),
                                act("Antwort", "Matthias Hauer, Parl. Staatssekr., Bundesministerium für "
                                               "Forschung, Technologie und Raumfahrt")])],
    ("vorgang", "340290"): [{"id": "340290", "beratungsstand": "Beantwortet"}],
    ("vorgangsposition", "340290"): [
        pos("340290", "Mündliche Frage", "Drucksache",
            {"id": "291493", "dokumentnummer": "21/8471", "frage_nummer": "51", "dokumentart": "Drucksache"}),
        pos("340290", "Mündliche Frage/Mündliche Antwort", "Plenarprotokoll",
            {"id": "5819", "dokumentnummer": "21/101", "datum": "2026-10-14", "dokumentart": "Plenarprotokoll",
             "anfangsseite": 12700, "anfangsquadrant": "B"},
            aktivitaet_anzeige=[act("Frage", "Knuth Meyer-Soltau, MdB, AfD"),
                                act("Antwort", "Frank Schwabe, Parl. Staatssekr., Bundesministerium der Justiz")])],
    ("drucksache-text", "291312"): [{"text": KLEINE}],
    ("drucksache-text", "291721"): [{"text": ANTWORT}],
    ("drucksache-text", "291492"): [{"text": SCHRIFTLICHE}],
    ("drucksache-text", "290487"): [{"text": TWO_QUESTIONS}],
    ("drucksache-text", "291493"): [{"text": FRAGEN}],
    ("plenarprotokoll-text", "5819"): [{"text": PROTOKOLL}],
}


class FakeDip:
    def __init__(self):
        self.calls = []

    def get_json(self, url, feed, slug, archive=True):
        u = urllib.parse.urlsplit(url)
        path = u.path.rsplit("/", 1)[-1]
        q = dict(urllib.parse.parse_qsl(u.query))
        self.calls.append((path, q))
        key = q.get("f.vorgang") or q.get("f.id")
        return {"documents": DIP.get((path, key), []), "cursor": None}


def store():
    conn = db.connect(":memory:")
    db.init_db(conn)
    now = "2026-10-19"
    for vid, typ, wp, areas in (("339895", "Kleine Anfrage", "21", "[7]"),
                                ("340626", "Schriftliche Frage", "21", "[13]"),
                                ("111", "Schriftliche Frage", "21", "[11]"),
                                ("222", "Gesetzgebung", "21", "[1]"),
                                ("333", "Kleine Anfrage", "21", "[]")):
        conn.execute("INSERT INTO de_vorgaenge (vorgang_id, wahlperiode, titel, vorgangstyp, datum, areas, "
                     "first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?)",
                     (vid, wp, "Titel " + vid, typ, "2026-10-01", areas, now, now))
    for pid, name, leg in (("68575", "Lars Haise", "161"), ("70001", "Sebastian Maack", "161"),
                           ("68730", "Zoe Mayer", "161"), ("53951", "Zoe Mayer", "132")):
        conn.execute("INSERT INTO de_members (person_id, name, parliament, legislature, first_seen, last_seen) "
                     "VALUES (?,?,?,?,?,?)", (pid, name, "5", leg, now, now))
    conn.commit()
    return conn


class ParsingTests(unittest.TestCase):
    def test_numbered_block_split_at_the_answer(self):
        q, a, date, head, why = de.frage_from_collection(SCHRIFTLICHE, 171, "Swantje Henrike Michaelsen")
        self.assertIsNone(why)
        self.assertTrue(q.startswith("Geht die Bundesregierung"))
        self.assertTrue(a.startswith("Der Bundesregierung liegen keine Erkenntnisse"))
        self.assertNotIn("Vorabfassung", a)
        self.assertNotIn("Arne Raue", a)
        self.assertEqual(date, "2026-10-07")
        self.assertIn("Christian Hirte", head)

    def test_answer_heading_over_three_lines(self):
        text = ("92.\u2002Abgeordneter\nMax Muster\n(AfD)\nWarum nicht?\n"
                "Antwort des Parlamentarischen Staatssekretärs \nSebastian Hartmann \nvom 7. Oktober 2025\n"
                "Die Überprüfung unterliegt dem Kernbereich exekutiver Eigenverantwortung.\n")
        q, a, date, head, why = de.frage_from_collection(text, 92, "Max Muster")
        self.assertEqual((q, date, why), ("Warum nicht?", "2025-10-07", None))
        self.assertTrue(a.startswith("Die Überprüfung"))
        self.assertIn("Sebastian Hartmann", head)

    def test_joint_answer_taken_only_when_it_names_the_number(self):
        q, a, date, _h, why = de.frage_from_collection(SCHRIFTLICHE, 89, "Tarek Al-Wazir")
        self.assertIsNone(why)
        self.assertIn("Round Table", q)
        self.assertIn("gemeinsam beantwortet", a)
        self.assertNotIn("Geschäftsbereich", a)
        self.assertEqual(date, "2026-10-06")

    def test_block_not_trusted_without_the_asker(self):
        q, a, _d, _h, why = de.frage_from_collection(SCHRIFTLICHE, 171, "Arne Raue")
        self.assertIsNone(q)
        self.assertIn("not found", why)

    def test_question_without_answer_strips_the_next_heading(self):
        q, a, _d, _h, why = de.frage_from_collection(FRAGEN, 51, "Knuth Meyer-Soltau")
        self.assertIsNone(a)
        self.assertNotIn("Geschäftsbereich", q)
        self.assertIn("strafrechtliche", q)

    def test_protocol_written_answer_by_number(self):
        q, a, head, why = de.frage_from_protocol(PROTOKOLL, 50, "Ayse Asar")
        self.assertIsNone(why)
        self.assertTrue(a.startswith("Grundsätzlich"))
        self.assertNotIn("Frage 51", a)
        self.assertIn("Matthias Hauer", head)

    def test_government_text_drops_cover_and_askers_preface(self):
        g = de.government_text(ANTWORT)
        self.assertTrue(g.startswith("Die Bundesregierung nimmt"))
        self.assertNotIn("Piloten", g)
        self.assertIn("Zentrum Luftoperationen", g)

    def test_person(self):
        self.assertEqual(de.person("Christian Hirte, Parl. Staatssekr., Bundesministerium für Verkehr"),
                         ("Christian Hirte", "Parl. Staatssekr.", "Bundesministerium für Verkehr"))


class GluedTests(unittest.TestCase):
    """The 18th Wahlperiode's texts, Drucksache 18/2568 as DIP gives it."""

    TEXT = ("Bundesministeriums für Wirtschaft und Energie43. Abgeordnete\nPetra\nPau\n(DIE LINKE.)Wie viele?"
            "Antwort des Staatssekretärs Rainer Baake\nvom 12. September 2014Deutscher Bundestag – 18. "
            "WahlperiodeDrucksache 18/2568 – 34 –Keine.Geschäftsbereich des "
            "Bundesministeriums für Familie,\nSenioren, Frauen und Jugend44. Abgeordneter\nHubert\nHüppe\n"
            "(CDU/CSU)Ist es nach Kenntnis der Bundesregierung bei\nGegendemonstrationen zu Gewalt gekommen?"
            "Antwort der Parlamentarischen Staatssekretärin Elke Ferner\nvom 16. September 2014Die "
            "Bundesregierung hat keine Erkenntnisse aus 201445. Abgeordneter\nOmid\nNouripour\n"
            "(BÜNDNIS 90/\nDIE GRÜNEN)Wann?")

    def test_headings_without_their_line_breaks(self):
        q, a, date, head, why = de.frage_from_collection(self.TEXT, 44, "Hubert Hüppe")
        self.assertIsNone(why)
        self.assertTrue(q.startswith("Ist es nach Kenntnis"), q)
        self.assertTrue(q.endswith("gekommen?"), q)
        self.assertEqual(date, "2014-09-16")
        self.assertIn("Elke Ferner", head)
        self.assertEqual(a, "Die Bundesregierung hat keine Erkenntnisse aus 2014")
        self.assertEqual(de.frage_from_collection(self.TEXT, 43, "Petra Pau")[1], "Keine.")
        self.assertEqual(de.frage_from_collection(self.TEXT, 45, "Omid Nouripour")[0], "Wann?")

    def test_text_with_its_breaks_is_untouched(self):
        t = "\n44. Abgeordneter\nHubert Hüppe\n(CDU/CSU)\nWas?\nAntwort des Staatssekretärs X\nvom 1. Mai 2020\nJa."
        self.assertEqual(de.unglue(t), t)

    def test_dip_number_wrong_one_block_of_asker_and_answerer(self):
        got = de.frage_from_collection(self.TEXT, 43, "Hubert Hüppe", "Elke Ferner")
        self.assertTrue(got[0].startswith("Ist es nach Kenntnis"))
        # nobody to check it by, another answerer, or two such blocks: not found
        self.assertIsNone(de.frage_from_collection(self.TEXT, 43, "Hubert Hüppe")[0])
        self.assertIsNone(de.frage_from_collection(self.TEXT, 43, "Hubert Hüppe", "Rainer Baake")[0])
        twice = self.TEXT + self.TEXT[self.TEXT.index("44. Abg"):].replace("44. Abg", "\n46. Abg")
        self.assertIsNone(de.frage_from_collection(twice, 43, "Hubert Hüppe", "Elke Ferner")[0])


class AnlageTests(unittest.TestCase):
    """The older Plenarprotokoll's written answers (10 December 2026), from 17/218 and 17/230."""
    Q = {57: "Welche verfassungsrechtlichen Vorgaben sind der Bundesregierung bekannt, und welche Fehlanreize "
             "sieht sie im Ehegattensplitting?"}
    TEXT = ("\nAnlage 41\nAntwort\ndes Parl. Staatssekretärs Hartmut Koschyk auf die Frage \nder Abgeordneten "
            "Dr. Barbara Höll (DIE LINKE) \n(Drucksache 17/12763, Frage 57):\nWelche verfassungsrechtlichen "
            "Vorgaben sind der\nBundesregierung bekannt, und welche Fehlanreize sieht sie im \n"
            "Ehegattensplitting?\nNach der Rechtsprechung entspricht es der Verfassung. Was\nfolgt daraus?\n"
            "Nichts Neues.\nAnlage 42\nAntwort\n")

    def test_question_and_answer(self):
        q, a, head, why = de.frage_from_anlage(self.TEXT, 57, "Dr. Barbara Höll", self.Q)
        self.assertIsNone(why)
        self.assertTrue(q.endswith("Ehegattensplitting?"), q)
        self.assertTrue(a.startswith("Nach der Rechtsprechung") and a.endswith("Nichts Neues."), a)
        self.assertIn("Hartmut Koschyk", head)

    def test_not_cut_when_no_question_of_that_length_ends(self):
        got = de.frage_from_anlage(self.TEXT, 57, "Dr. Barbara Höll", {57: "Kurz?"})
        self.assertIsNone(got[1])
        self.assertIn("not clear", got[3])

    def test_not_another_members_nor_anothers_joint_answer(self):
        self.assertIsNone(de.frage_from_anlage(self.TEXT, 57, "Caren Marks", self.Q)[1])
        joint = self.TEXT.replace("Frage 57)", "Fragen 57 und 58)")
        self.assertIn("another record", de.frage_from_anlage(joint, 57, "Dr. Barbara Höll", self.Q)[3])


class ReaderTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        self.reader = de.GermanyPQReader(FakeDip(), key="test-key")
        self.rows = {r["key"]: r for r in self.reader.candidates(self.conn)}

    def row(self, key, typ, wp="21"):
        return {"key": key, "vorgangstyp": typ, "wahlperiode": wp, "date": "2026-10-01", "title": "t"}

    def test_candidates_on_ground_questions_only(self):
        self.assertEqual(sorted(self.rows), ["339895", "340626"])

    def test_kleine_anfrage_answered(self):
        a = self.reader.fetch(self.rows["339895"])
        self.assertEqual(a.status, "answered")
        self.assertEqual(a.ministry, "Bundesministerium der Verteidigung")
        self.assertEqual(a.answered, "2026-10-16")
        self.assertEqual(a.asker, "Fraktion der AfD")
        self.assertIsNone(a.asker_id)
        self.assertIn("Wir fragen die Bundesregierung", a.question_text)
        self.assertTrue(a.answer_text.startswith("Die Bundesregierung nimmt"))
        self.assertEqual(a.refs, ["339895", "21/8323", "21/8662"])
        self.assertTrue(a.url.endswith("2108662.pdf"))

    def test_kleine_anfrage_unanswered(self):
        a = self.reader.fetch(self.row("340654", "Kleine Anfrage"))
        self.assertEqual(a.status, "unanswered")
        self.assertIsNone(a.due)
        self.assertEqual(a.asker, "Fraktion BÜNDNIS 90/DIE GRÜNEN")

    def test_schriftliche_frage_answered_and_asker_joined_by_name(self):
        a = self.reader.fetch(self.rows["340626"])
        self.assertEqual(a.status, "answered")
        self.assertEqual(a.ministry, "Bundesministerium für Verkehr")
        self.assertEqual(a.answered_by, "Christian Hirte, Parl. Staatssekr.")
        self.assertEqual(a.answered, "2026-10-07")
        self.assertIsNone(a.asker_id)         # not in de_members in this store
        self.assertIn("21/8470 Frage 171", a.refs)

    def test_one_vorgang_two_questions(self):
        a = self.reader.fetch(self.row("339059", "Schriftliche Frage"))
        self.assertEqual(a.status, "answered")
        self.assertIn("nicht-männlichen", a.question_text)
        self.assertIn("93,6 Prozent", a.answer_text)
        self.assertIn("Kriminalstatistik", a.answer_text)
        self.assertEqual(a.asker, "Sebastian Maack (AfD)")
        self.assertEqual(a.asker_id, "70001")

    def test_asker_ambiguous_or_other_legislature_is_not_joined(self):
        self.assertIsNone(self.reader._asker_id("Dr. Zoe Mayer", "19"))
        self.assertEqual(self.reader._asker_id("Dr. Zoe Mayer", "21"), "68730")

    def test_muendliche_frage_written_answer_in_protocol(self):
        a = self.reader.fetch(self.row("340289", "Mündliche Frage"))
        self.assertEqual(a.status, "answered")
        self.assertIn("Gesellschaftsvertrags", a.question_text)
        self.assertTrue(a.answer_text.startswith("Grundsätzlich"))
        self.assertEqual(a.answered, "2026-10-14")
        self.assertIn("Plenarprotokoll 21/101, S. 12764A", a.refs)

    def test_muendliche_frage_oral_answer_not_isolated(self):
        a = self.reader.fetch(self.row("340290", "Mündliche Frage"))
        self.assertEqual(a.status, "answered")
        self.assertIsNone(a.answer_text)
        self.assertTrue(any(r.startswith("answer not isolated") for r in a.refs))
        self.assertEqual(a.ministry, "Bundesministerium der Justiz")

    def test_no_positions_is_unreadable(self):
        a = self.reader.fetch(self.row("404", "Kleine Anfrage"))
        self.assertEqual(a.status, "unreadable")
        self.assertIn("no positions", a.gap)

    def test_run_stores_and_annotates(self):
        out = pq_answers.run(self.conn, self.reader, log=lambda *a: None, today="2026-10-19")
        self.assertEqual({o.key: o.status for o in out}, {"339895": "answered", "340626": "answered"})
        items = [{"kind": "question", "key": "339895", "lines": []}]
        pq_answers.annotate(self.conn, "de", items)
        self.assertTrue(items[0]["lines"][0].startswith("Answered on"))
        self.assertIn("Bundesministerium der Verteidigung", items[0]["lines"][0])


if __name__ == "__main__":
    unittest.main()
