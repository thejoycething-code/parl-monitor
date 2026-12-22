"""Amendment and motion texts for the vote judge where it still had none
(23 October 2026: Chris, 'Do whatever else is possible for parity').

  it  the Camera's short titles ("EM 3.8 - Votazione", "ODG 9/2528/21 - ...",
      "ART AGG 8.03", "DDL 2423-A E ABB - EM 1.144") read as the long ones
  fr  an amendment vote whose text the exact title index missed, linked by the
      title's words as a set when exactly one dossier carries them
  ch  a vote on a Vorstoss or a Federal Council bill: the business's own text
      from Curia Vista (fixture: the Business records of 22.420, 24.026 and
      25.3430, as ws.parlament.ch answered on 23 October 2026, long fields cut)
  es  a vote on a whole initiative: its first BOCG publication
and the judge's re-offer: an UNCLEAR vote that gains a text is offered again.
"""

import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import amendtext, db  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "parity_texts")


def store():
    return db.init_db(sqlite3.connect(":memory:"))


class ItalyShortTitles(unittest.TestCase):
    def test_short_titles_read_as_the_long_ones(self):
        from src import amendtext_it as it
        key = "camera-vs19_571_011"
        cases = [
            ("EM 3.8 - Votazione", "19/C.2528", ["seduta 571", "eme 3.8 ac 2528"]),
            ("EM 2.19, 2.20 - Votazione", "19/C.3118", ["seduta 571", "eme 2.19 ac 3118"]),
            ("SUBEM 0.1.600.5 - Votazione", "19/C.1660", ["seduta 571", "eme 0.1.600.5 ac 1660"]),
            ("ART AGG 2-BIS.01001 - Votazione", "19/C.3045", ["seduta 571", "eme 2-bis.01001 ac 3045"]),
            ("ODG 9/2528/21 - Votazione Ordine del giorno 9/2528/21", None, ["seduta 571", "odg 9/2528/21"]),
            ("DDL 2423-A E ABB - EM 1.144 - Votazione", None, ["seduta 571", "eme 1.144 ac 2423"]),
            ("DDL 2673-A - ART AGG 7.06, 7.01005 - Votazione", "19/C.9", ["seduta 571", "eme 7.06 ac 2673"]),
            ("PDL 1693-A - ODG 9/1693-A/1 - Votazione", None, ["seduta 571", "odg 9/1693/1"]),
        ]
        for title, bill, want in cases:
            self.assertEqual(it.refs_of(title, key, bill), want, title)
        self.assertEqual(it.refs_of("EM 3.8 - Votazione", key, None), [])   # no act: never guessed
        self.assertEqual(it.refs_of("ARTICOLO 11 - Votazione Articolo 11", key, "19/C.2528"), [])

    def test_the_short_titles_are_candidates(self):
        from src import amendtext_it as it
        conn = store()
        conn.executemany("INSERT INTO it_divisions (division_key, chamber, legislature, date, title, bill_key) "
                         "VALUES (?, 'camera', 19, '2026-01-20', ?, ?)",
                         [("camera-vs19_571_011", "EM 3.8 - Votazione", "19/C.2528"),
                          ("camera-vs19_571_040", "ODG 9/2528/21 - Votazione Ordine del giorno 9/2528/21",
                           "19/C.2528"),
                          ("camera-vs19_571_027", "ARTICOLO 11 - Votazione Articolo 11", "19/C.2528")])
        r = it.make_reader(None)
        got = {c["key"]: r.refs(c) for c in r.candidates(conn)}
        self.assertEqual(got["camera-vs19_571_011"], ["seduta 571", "eme 3.8 ac 2528"])
        self.assertEqual(got["camera-vs19_571_040"], ["seduta 571", "odg 9/2528/21"])
        self.assertNotIn("camera-vs19_571_027", got)


class FranceLooseTitle(unittest.TestCase):
    def test_word_sets(self):
        from src import amendtext_fr as fr
        self.assertEqual(
            fr.word_set("proposition de loi relative à l'accompagnement et aux soins palliatifs"),
            fr.word_set("Proposition de loi relative aux soins palliatifs et d’accompagnement"))
        self.assertEqual(
            fr.word_set("proposition de loi visant à renforcer les prérogatives des officiers de l'état-civil"),
            fr.word_set("proposition de loi visant à renforcer les prérogatives des officiers de l’état civil"))
        self.assertNotEqual(fr.word_set("proposition de loi relative à la fin de vie"),
                            fr.word_set("proposition de loi relative à l'aide à mourir"))

    def test_shared_word_sets_are_never_chosen(self):
        from src import amendtext_fr as fr
        loose = fr.loose_index({"proposition de loi relative aux soins palliatifs": {"A"},
                                "proposition de loi relative aux palliatifs soins": {"B"},
                                "proposition de loi visant à garantir l'égal accès": {"C"}})
        self.assertNotIn(fr.word_set("relative aux soins palliatifs"), loose)
        self.assertEqual(loose[fr.word_set("visant à garantir l'égal accès")], {"C"})

    def test_candidates_find_the_dossier(self):
        from src import amendtext_fr as fr
        conn = store()
        conn.execute("INSERT INTO fr_dossiers (dossier_ref, title, doc_titles) VALUES (?, ?, ?)",
                     ("DLR5L17N51672", "Soins palliatifs et d’accompagnement",
                      json.dumps(["proposition de loi relative aux soins palliatifs et d’accompagnement"])))
        conn.execute("INSERT INTO fr_divisions (division_key, chamber, legislature, number, date, title) "
                     "VALUES ('an-17-1736', 'an', 17, 1736, '2025-05-23', ?)",
                     ("l'amendement n° 65 de Mme Dombre Coste à l'article 10 de la proposition de loi "
                      "relative à l'accompagnement et aux soins palliatifs (première lecture).",))
        r = fr.FranceReader(None)
        row = [c for c in r.candidates(conn) if c["key"] == "an-17-1736"][0]
        self.assertEqual(row["dossier_refs"], ["DLR5L17N51672"])
        self.assertEqual(r.refs(row), ["amendement 65"])


class SwitzerlandBusiness(unittest.TestCase):
    class Client:
        def __init__(self):
            with open(os.path.join(FIX, "ch-business-3.json"), encoding="utf-8") as fh:
                self.reply = json.load(fh)
            self.asked = []

        def get_json(self, url, *a, **k):
            self.asked.append(url)
            return self.reply

    def rows(self):
        conn = store()
        conn.executemany("INSERT INTO ch_businesses (business_id, short_number, business_type) VALUES (?, ?, ?)",
                         [(20253430, "25.3430", "Mo."), (20240026, "24.026", "BRG"),
                          (20220420, "22.420", "Pa. Iv.")])
        conn.executemany("INSERT INTO ch_divisions (division_key, council, vote_id, date, business_id, subject, "
                         "meaning_yes, meaning_no) VALUES (?, 'NR', 0, ?, ?, ?, ?, ?)",
                         [("nr-34788", "2026-03-10", 20253430, "25.3430", "Antrag der Kommission (Annahme der Motion)",
                           "Antrag des Bundesrates (Ablehnung der Motion)"),
                          ("nr-32540", "2025-06-10", 20220420, "", "Antrag der Mehrheit (Folge geben)",
                           "Antrag der Minderheit de Courten (keine Folge geben)"),
                          ("sr-7757", "2026-03-20", 20240026, "Schlussabstimmung", "Annahme des Bundesgesetzes",
                           "Ablehnung")])
        return conn

    def test_vorstoss_and_bill_votes_read_the_business(self):
        from src import amendtext_ch as ch
        conn = self.rows()
        client = self.Client()
        r = ch.SwitzerlandReader(client)
        rows = {c["key"]: c for c in r.candidates(conn)}
        self.assertEqual(r.refs(rows["nr-34788"]), ["business 20253430", "the business itself"])
        self.assertEqual(r.refs(rows["nr-32540"])[1], "the business itself")   # a 'Folge geben' vote
        lk = r.fetch(rows["nr-34788"], r.refs(rows["nr-34788"]))
        self.assertEqual(lk.status, "ok")
        self.assertTrue(lk.texts[0]["purpose"].startswith("Der Bundesrat wird beauftragt"))
        self.assertIn("Mo. 25.3430", lk.texts[0]["label"])
        brg = r.fetch(rows["sr-7757"], r.refs(rows["sr-7757"]))
        self.assertTrue(brg.texts[0]["purpose"].startswith("Botschaft vom 21. Februar 2024"))
        pa = r.fetch(rows["nr-32540"], r.refs(rows["nr-32540"]))
        self.assertIn("Begründung: Die Patientenverfügung", pa.texts[0]["text"])
        self.assertEqual(len(client.asked), 1)                     # one request for the three
        self.assertIn("ID%20eq%2020253430", client.asked[0])


class SpainWholeInitiative(unittest.TestCase):
    def test_the_initiatives_first_publication(self):
        from src import amendtext_es as es
        conn = store()
        conn.execute("INSERT INTO es_initiatives (initiative_key, legislature, expediente, bocg) "
                     "VALUES (?, 15, '122/000009', ?)",
                     ("15/122/000009", "https://www.congreso.es/public_oficiales/L15/CONG/BOCG/B/"
                                       "BOCG-15-B-22-1.PDF#page=1"))
        conn.executemany("INSERT INTO es_divisions (division_key, chamber, legislature, session, vote_number, "
                         "initiative_key, subgroup, title, date) VALUES (?, 'congreso', 15, 11, 2, '15/122/000009', "
                         "?, 'Proposición de Ley Orgánica ...', '2023-11-21')",
                         [("congreso-15-11-2", ""), ("congreso-15-11-3", "Enmiendas presentadas por el Grupo "
                                                                         "Parlamentario VOX Resto de las enmiendas.")])

        class Client:
            asked = []

            def get_bytes(self, url, *a, **k):
                Client.asked.append(url)
                return b"%PDF-1.4"
        r = es.SpainReader(Client())
        rows = {c["key"]: c for c in r.candidates(conn)}
        self.assertEqual(r.refs(rows["congreso-15-11-2"]), ["15/122/000009", "the initiative's text"])
        self.assertEqual(r.refs(rows["congreso-15-11-3"]), [])        # "Resto": no numbers, not read
        import src.prov_fetch as pf
        real = pf.pdf_text
        pf.pdf_text = lambda raw, **_k: ("Proposición de Ley Orgánica de modificación del Código Penal.\n"
                                   "Exposición de motivos\nI El derecho de todos a la vida y a la integridad "
                                   "física y moral ...\nArtículo único.")
        try:
            lk = r.fetch(rows["congreso-15-11-2"], r.refs(rows["congreso-15-11-2"]))
        finally:
            pf.pdf_text = real
        self.assertEqual(lk.status, "ok")
        self.assertTrue(lk.texts[0]["purpose"].startswith("I El derecho de todos a la vida"))
        self.assertTrue(Client.asked[0].endswith("/BOCG-15-B-22-1.PDF"))


class ReofferWhenTextArrives(unittest.TestCase):
    def test_an_unclear_vote_that_gains_text_is_offered_again(self):
        from src import vote_verdicts as vv
        conn = store()
        vv.ensure_table(conn)
        row = {"key": "an-17-1736", "question": "l'amendement n° 65 de Mme Dombre Coste à l'article 10 ...",
               "subject": "soins palliatifs", "areas": "[]"}
        old = vv.inputs_hash(conn, "fr", row, {}, None)
        self.assertTrue(old.startswith("n"))
        amendtext.store(conn, "fr", "an-17-1736", amendtext.Lookup("ok", refs=["amendement 65"], texts=[
            amendtext.entry("amendement n° 65", "amendement", "AMANR5L17PO838901BTC1281P0D1N000065", "u",
                            "Cet amendement vise à rétablir une maison d'accompagnement par département.",
                            "...")]), "2026-10-23", "1")
        new = vv.inputs_hash(conn, "fr", row, {}, None)
        self.assertTrue(new.startswith("t"))
        self.assertEqual(vv.reoffer({"with_us_side": None}, old, new), "inputs")
        self.assertIsNone(vv.reoffer({"with_us_side": "yes"}, new, new))


if __name__ == "__main__":
    unittest.main()
