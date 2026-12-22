"""France: the government's answers to the Assemblée's questions (src/pq_answers_fr.py).

Samples abridged from the Assemblée's Questions_ecrites.json.zip and
Questions_gouvernement.json.zip as published on 19 October 2026 (QE 10944,
QE 2497, QE 17675, QG 827), served from an in-memory zip by a fake client
that counts its downloads. No network.
"""

import io
import json
import os
import sys
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, pq_answers, pq_answers_fr as fr  # noqa: E402


def jo(date, page=None, num=None, kind="JO_QUESTION"):
    return {"typeJO": kind, "dateJO": date, "pageJO": page, "numJO": num, "urlLegifrance": None,
            "referenceNOR": None}


def attrib(date, ref, dev):
    return {"infoJO": jo(date), "denomination": {"organeRef": ref, "abrege": dev, "developpe": dev}}


QE_ANSWERED = {
    "uid": "QANR5L17QE10944", "identifiant": {"numero": "10944", "legislature": "17"}, "type": "QE",
    "indexationAN": {"rubrique": "travailleurs indépendants et autoentrepreneurs",
                     "analyses": {"analyse": "Procédures d'enregistrement plus sûrs"}},
    "auteur": {"identite": {"acteurRef": "PA719404", "mandatRef": "PM842648"},
               "groupe": {"abrege": "EPR"}},
    "minInt": {"developpe": "Ministère de l’économie, des finances et de la souveraineté industrielle"},
    "minAttribs": {"minAttrib": [
        attrib("2025-11-11", "PO873685", "Ministère de l’économie, des finances et de la souveraineté industrielle"),
        attrib("2025-12-23", "PO873640", "Ministère des petites et moyennes entreprises, du commerce, "
                                         "de l’artisanat, du tourisme et du pouvoir d’achat")]},
    "textesQuestion": {"texteQuestion": {"infoJO": jo("2025-11-11", "9049", "20250045"),
                                         "texte": "M. Didier Le Gac attire l'attention de M. le ministre de "
                                                  "l'économie sur la fiabilité des procédures "
                                                  "d'enregistrement des travailleurs indépendants <em>via</em> "
                                                  "le Guichet unique."}},
    "textesReponse": {"texteReponse": {"infoJO": jo("2026-03-31", "2751", "20260013"),
                                       "texte": "Le guichet unique électronique des formalités "
                                                "d'entreprises a permis, depuis le 1er janvier 2023, le "
                                                "dépôt de près de 9 millions de formalités. La prévention "
                                                "de la fraude constitue une préoccupation centrale."}},
    "cloture": {"codeCloture": "REP_PUB", "libelleCloture": "Réponse publiée", "dateCloture": "2026-03-31"},
    "signalement": None, "renouvellements": None,
}

QE_WITHDRAWN = {
    "uid": "QANR5L17QE2497", "identifiant": {"numero": "2497"}, "type": "QE",
    "auteur": {"identite": {"acteurRef": "PA793290"}},
    "minInt": {"developpe": "Ministère délégué chargé de la famille et de la petite enfance"},
    "minAttribs": {"minAttrib": attrib("2024-12-03", "PO847736",
                                       "Ministère délégué chargé de la famille et de la petite enfance")},
    "textesQuestion": {"texteQuestion": {"infoJO": jo("2024-12-03"),
                                         "texte": "Mme Gisèle Lelouis alerte Mme la ministre déléguée sur les "
                                                  "maltraitances et abus dans les foyers d'enfants."}},
    "textesReponse": None,
    "cloture": {"codeCloture": "AU", "libelleCloture": "Retrait à l'initiative de l'auteur",
                "dateCloture": "2025-02-04", "infoJO": None},
    "signalement": None,
}

QE_OPEN = {
    "uid": "QANR5L17QE17675", "identifiant": {"numero": "17675"}, "type": "QE",
    "auteur": {"identite": {"acteurRef": "PA840721"}},
    "minInt": {"developpe": "Ministère de l’économie"},
    "minAttribs": {"minAttrib": [attrib("2026-08-11", "PO873685", "Ministère de l’économie"),
                                 attrib("2026-08-18", "PO879409", "Ministère de l'action et des comptes publics")]},
    "textesQuestion": {"texteQuestion": {"infoJO": jo("2026-08-11"),
                                         "texte": "M. Marc Chavent attire l'attention de M. le ministre sur "
                                                  "la facturation dématérialisée en zone blanche."}},
    "textesReponse": None, "cloture": None,
    "signalement": {"dateDepotSignal": "2026-10-13", "infoJO": jo("2026-10-14")},
}

QE_TWO_ANSWERS = dict(QE_ANSWERED, uid="QANR5L17QE17917", identifiant={"numero": "17917"},
                      textesReponse={"texteReponse": [
                          {"infoJO": jo("2026-09-22", "9000", "20260038"), "texte": "Première réponse."},
                          {"infoJO": jo("2026-09-29", "9226", "20260039"),
                           "texte": "Le Gouvernement est attentif à la volonté de meilleure articulation des "
                                    "temps personnels et familiaux."}]})

QG = {
    "uid": "QANR5L17QG827", "identifiant": {"numero": "827"}, "type": "QG",
    "auteur": {"identite": {"acteurRef": "PA942"}, "groupe": {"abrege": "LIOT"}},
    "minInt": {"developpe": "Ministère chargé de l’industrie et de l’énergie"},
    "minAttribs": {"minAttrib": attrib("2025-06-25", "PO855096", "Ministère chargé de l’industrie et de l’énergie")},
    "textesQuestion": None,
    "textesReponse": {"texteReponse": {"infoJO": jo("2025-06-25", "6770", None, "JO_DEBAT"), "texte": (
        "</p><p align=\"CENTER\"> FRAUDE CUMCUM <a name=PG12></a> </p><br><strong>Mme la présidente . </strong>"
        "La parole est à M. Charles de Courson.<br><br><strong>M. Charles de Courson . </strong>Monsieur le "
        "ministre, comment le gouvernement peut-il demander aux citoyens de contribuer davantage ?<br><br>"
        "<strong>Mme Marie Pochon .</strong> Ils sont où ?<br><br><strong>M. Charles de Courson . </strong>"
        "Ma question est double. <i>(Applaudissements sur les bancs du groupe LIOT.)</i><br><br>"
        "<strong>Mme la présidente . </strong>La parole est à M. le ministre chargé de l’industrie.<br><br>"
        "<strong>M. Marc Ferracci,</strong><i> ministre chargé de l'industrie et de l'énergie . </i>Vous "
        "l'avez dit, le mécanisme CumCum consiste à éviter l'imposition sur les dividendes. Je le dis avec "
        "force : le principe de la disposition adoptée dans le PLF sera respecté.")}},
    "cloture": None, "signalement": None,
}


def zip_of(questions):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for q in questions:
            zf.writestr("json/{0}.json".format(q["uid"]), json.dumps({"question": q}))
    return buf.getvalue()


class FakeClient:
    def __init__(self, blobs):
        self.blobs, self.calls = blobs, []

    def get_bytes(self, url, feed, slug, **kw):
        self.calls.append(url)
        if url not in self.blobs:
            raise IOError("404 for {0}".format(url))
        return self.blobs[url]


class ParseTest(unittest.TestCase):
    def test_answered_qe(self):
        a = fr.parse_question(QE_ANSWERED)
        self.assertEqual(a.status, "answered")
        self.assertEqual(a.answered, "2026-03-31")
        self.assertTrue(a.ministry.startswith("Ministère des petites et moyennes entreprises"))
        self.assertEqual(a.asker, "M. Didier Le Gac")
        self.assertEqual(a.asker_id, "PA719404")
        self.assertIn("via le Guichet unique", a.question_text)
        self.assertNotIn("<em>", a.question_text)
        self.assertIn("9 millions", a.answer_text)
        self.assertIn("JO 20260013 p. 2751", a.refs)
        self.assertEqual(a.url, "https://questions.assemblee-nationale.fr/q17/17-10944QE.htm")
        self.assertIsNone(a.answered_by)
        self.assertEqual(a.language, "fr")

    def test_withdrawn_and_unanswered(self):
        self.assertEqual(fr.parse_question(QE_WITHDRAWN).status, "withdrawn")
        a = fr.parse_question(QE_OPEN)
        self.assertEqual(a.status, "unanswered")
        self.assertIsNone(a.due)
        self.assertIn("signalement 2026-10-13", a.refs)
        self.assertEqual(a.ministry, "Ministère de l'action et des comptes publics")

    def test_closed_answered_without_text_is_unreadable(self):
        q = dict(QE_OPEN, cloture={"codeCloture": "REP_PUB"})
        self.assertEqual(fr.parse_question(q).status, "unreadable")

    def test_two_answers_kept_latest_date(self):
        a = fr.parse_question(QE_TWO_ANSWERS)
        self.assertEqual(a.answered, "2026-09-29")
        self.assertIn("Première réponse.", a.answer_text)
        self.assertIn("articulation des temps", a.answer_text)

    def test_qg_exchange_split(self):
        a = fr.parse_question(QG)
        self.assertEqual(a.status, "answered")
        self.assertEqual(a.asker, "M. Charles de Courson")
        self.assertEqual(a.answered_by, "M. Marc Ferracci, ministre chargé de l'industrie et de l'énergie")
        self.assertIn("contribuer davantage", a.question_text)
        self.assertIn("Ma question est double", a.question_text)
        self.assertNotIn("Ils sont où", a.question_text)
        self.assertNotIn("La parole est", a.question_text)
        self.assertNotIn("Applaudissements", a.question_text)
        self.assertTrue(a.answer_text.startswith("Vous l'avez dit"))
        self.assertEqual(a.answered, "2025-06-25")

    def test_qg_without_minister_is_unreadable(self):
        q = dict(QG, textesReponse={"texteReponse": {"infoJO": jo("2025-06-25"), "texte":
                 "<strong>M. Charles de Courson . </strong>Une question."}})
        self.assertEqual(fr.parse_question(q).status, "unreadable")


def store_with_questions():
    conn = db.connect(":memory:")
    db.init_db(conn)
    for qid, date, title, areas in (("QE 10944", "2025-11-11", "Procédures", "[9]"),
                                    ("QE 17675", "2026-08-11", "Facturation", "[]"),
                                    ("QG 827", "2025-06-25", "Fraude CumCum", "[12]"),
                                    ("QE 99999", "2026-01-01", "Absent", "[9]")):
        conn.execute("INSERT INTO fr_questions (question_id, kind, date, title, areas, matched_terms, tier) "
                     "VALUES (?,?,?,?,?,?,?)", (qid, "written", date, title, areas, "[]", 1))
    conn.execute("INSERT INTO fr_members (acteur_ref, chamber, name) VALUES ('PA719404', 'an', 'Didier Le Gac')")
    return conn


class ReaderTest(unittest.TestCase):
    def setUp(self):
        self.client = FakeClient({fr.DUMP_URLS["QE"]: zip_of([QE_ANSWERED, QE_OPEN]),
                                  fr.DUMP_URLS["QG"]: zip_of([QG])})
        self.reader = fr.make_reader(self.client)

    def test_candidates_on_ground_only(self):
        keys = sorted(r["key"] for r in self.reader.candidates(store_with_questions()))
        self.assertEqual(keys, ["QE 10944", "QE 99999", "QG 827"])

    def test_dump_read_once(self):
        a = self.reader.fetch({"key": "QE 10944"})
        b = self.reader.fetch({"key": "QE 17675"})
        self.assertEqual((a.status, b.status), ("answered", "unanswered"))
        self.assertEqual(self.client.calls.count(fr.DUMP_URLS["QE"]), 1)
        self.assertEqual(self.reader.fetch({"key": "QE 99999"}).status, "unreadable")

    def test_failed_dump_not_asked_again(self):
        reader = fr.make_reader(FakeClient({}))
        self.assertEqual(reader.fetch({"key": "QE 1"}).status, "unreadable")
        self.assertEqual(reader.fetch({"key": "QE 2"}).status, "unreadable")
        self.assertEqual(len(reader.client.calls), 1)

    def test_run_stores_and_links(self):
        conn = store_with_questions()
        out = {o.key: o for o in pq_answers.run(conn, self.reader, log=lambda *a: None,
                                                today="2026-10-19")}
        self.assertEqual(out["QE 10944"].status, "answered")
        self.assertEqual(out["QE 10944"].asker_linked, 1)
        self.assertEqual(out["QG 827"].asker_linked, 0)
        self.assertEqual(out["QE 99999"].status, "unreadable")
        row = conn.execute("SELECT status, ministry, key_line FROM pq_answers WHERE cc='fr' AND "
                           "question_key='QG 827'").fetchone()
        self.assertEqual(row[0], "answered")
        self.assertTrue(row[2])


class DumpCacheTest(unittest.TestCase):
    """22 December 2026: fr_chamber and this reader read one dump once a run."""

    def setUp(self):
        import tempfile
        from unittest import mock
        tmp = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, tmp, True)
        for p in (mock.patch.object(fr, "DUMP_CACHE", tmp),
                  mock.patch.dict(os.environ, {"PM_DUMP_CACHE": "1"})):
            p.start()
            self.addCleanup(p.stop)

    def test_a_kept_dump_is_read_without_a_download(self):
        url = fr.DUMP_URLS["QE"]
        fr.keep_dump(url, zip_of([QE_ANSWERED, QE_OPEN]))
        client = FakeClient({})
        a = fr.make_reader(client).fetch({"key": "QE 10944", "url": None})
        self.assertEqual(client.calls, [])
        self.assertNotEqual(a.status, "unreadable")

    def test_a_download_is_kept_and_an_old_copy_ignored(self):
        url = fr.DUMP_URLS["QE"]
        client = FakeClient({url: zip_of([QE_ANSWERED, QE_OPEN])})
        fr.make_reader(client).fetch({"key": "QE 10944", "url": None})
        self.assertEqual(client.calls, [url])
        self.assertIsNotNone(fr.cached_dump(url))
        self.assertIsNone(fr.cached_dump(url, now=__import__("time").time() + 7 * 3600))

    def test_off_in_tests_by_default(self):
        with __import__("unittest").mock.patch.dict(os.environ, {"PM_DUMP_CACHE": "0"}):
            fr.keep_dump(fr.DUMP_URLS["QE"], b"x")
            self.assertIsNone(fr.cached_dump(fr.DUMP_URLS["QE"]))


class RecheckTest(unittest.TestCase):
    def test_only_the_current_legislature_is_rechecked(self):
        r = fr.FranceReader(None)
        self.assertTrue(r.recheck({"key": "QE 123"}))
        self.assertTrue(r.recheck({"key": "QG 17/5"}))
        self.assertFalse(r.recheck({"key": "QE 14/123"}))
        self.assertFalse(r.recheck({"key": "QE 16/9"}))


class BoldTurnsTest(unittest.TestCase):
    """The 14th legislature's questions au gouvernement of 2012-13 open each
    turn in <b>, not <strong>: 1,214 read as no minister speaking."""

    def test_the_minister_is_read(self):
        q, a, asker, by = fr.parse_qg_exchange(
            "<p align='center'>SITUATION EN CORSE </p><b>M. le président.</b> La parole est à M. Bertrand Pancher."
            "<br/><b>M. Bertrand Pancher. </b>Que ferez-vous ?<br/><b>M. Alain Vidalies,</b> <i>ministre délégué "
            "chargé des relations avec le Parlement. </i>Monsieur le député, nous agirons.")
        self.assertEqual((q, a, asker), ("Que ferez-vous ?", "Monsieur le député, nous agirons.",
                                         "M. Bertrand Pancher"))
        self.assertEqual(by, "M. Alain Vidalies, ministre délégué chargé des relations avec le Parlement")

    def test_strong_still_decides_where_it_is_used(self):
        self.assertEqual([n for n, _, _ in fr.turns("<strong>M. A.</strong> un <b>mot</b> fort")], ["M. A"])


if __name__ == "__main__":
    unittest.main()
