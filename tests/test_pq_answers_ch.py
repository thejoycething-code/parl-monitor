"""Switzerland: the Federal Council's answers (src/pq_answers_ch.py).

Samples abridged from ws.parlament.ch/odata.svc Business records as served on
19 October 2026: 26.3867 (Ip. Klopfenstein Broggini, translated into every
language), 26.7930 (Fra. Bregy, answered in French only: the German record
says so) and an open interpellation. No network.
"""

import os
import sys
import unittest
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, pq_answers, pq_answers_ch as ch  # noqa: E402

ROLES = {"results": [{"Role": 7, "MemberCouncilNumber": 4272, "ParlGroupNumber": None}]}


def rec(bid, lang, q, a, status="Stellungnahme zum Vorstoss liegt vor", dept="Justiz- und Polizeidepartement",
        roles=ROLES, by="Klopfenstein Broggini Delphine", short="26.3867"):
    return {"ID": bid, "Language": lang, "BusinessShortNumber": short, "BusinessTypeAbbreviation": "Ip.",
            "SubmittedText": q, "FederalCouncilResponseText": a,
            "FederalCouncilProposalDate": "/Date(1788307200000)/", "BusinessStatusText": status,
            "BusinessStatusDate": "/Date(1788344709000)/", "ResponsibleDepartmentName": dept,
            "SubmittedBy": by, "BusinessRoles": roles}


IP = [rec(20263867, "DE", "<p>Seit Dezember&nbsp;2024 hat die Schweiz 17 zwangsweise Rückführungen nach "
                          "Burundi vollzogen.</p><ol><li>Wie beurteilt der Bundesrat die Lage?</li></ol>",
          "<p>1. und 2. Das Staatssekretariat für Migration (SEM) verfolgt laufend und aufmerksam die "
          "Entwicklung der Lage in den Herkunftsstaaten.</p>"),
      rec(20263867, "FR", "<p>Depuis décembre 2024, la Suisse a exécuté 17 renvois forcés vers le Burundi.</p>",
          "<p>1. et 2. Le Secrétariat d’État aux migrations (SEM) suit en permanence l’évolution de la "
          "situation.</p>", dept="Département fédéral de justice et police"),
      rec(20263867, "IT", "<p>Da dicembre 2024, la Svizzera ha eseguito 17 rimpatri.</p>",
          "<p>1./2. La Segreteria di Stato della migrazione (SEM) segue attentamente.</p>",
          dept="Dipartimento federale di giustizia e polizia")]

FRA = [rec(20267930, "DE", "<p>2025 hat das eidgenössische Parlament einen zusätzlichen Kredit bewilligt.</p>",
           "<p>Die Antwort des Bundesrates existiert nur in französischer Sprache. (Bitte wechseln Sie auf "
           "der Homepage oben rechts die Sprache)</p>", status="Erledigt", short="26.7930",
           dept="Departement für Wirtschaft, Bildung und Forschung", by="Bregy Philipp Matthias",
           roles={"results": [{"Role": 7, "MemberCouncilNumber": 4230}]}),
       rec(20267930, "FR", "<p>Se fondant sur la loi sur l’agriculture, le Parlement fédéral a approuvé un "
                           "crédit.</p>",
           "<p>L’évaluation provisoire des données de l’Office fédéral de l’agriculture montre que les "
           "cantons avaient demandé des aides fédérales pour environ 1,1&nbsp;million de francs.</p>",
           status="Liquidé", short="26.7930",
           dept="Département de l'économie, de la formation et de la recherche", by="Bregy Philipp Matthias",
           roles={"results": [{"Role": 7, "MemberCouncilNumber": 4230}]}),
       rec(20267930, "IT", None, None, status="Liquidato", short="26.7930")]

OPEN = [rec(20264200, "DE", "<p>Wie viele Schwangerschaftsabbrüche ...?</p>", None, status="Eingereicht",
            short="26.4200", roles={"results": [{"Role": 7, "MemberCouncilNumber": None, "ParlGroupNumber": 5}]},
            by="Grüne Fraktion")]


class ParseTest(unittest.TestCase):
    def test_translated_stores_german(self):
        a = ch.parse_business(IP, "26.3867")
        self.assertEqual(a.status, "answered")
        self.assertEqual(a.language, "de")
        self.assertEqual(a.answered, "2026-09-02")
        self.assertEqual(a.ministry, "Justiz- und Polizeidepartement")
        self.assertEqual(a.answered_by, "Bundesrat")
        self.assertEqual(a.asker_id, "4272")
        self.assertIn("Seit Dezember 2024", a.question_text)
        self.assertIn("- Wie beurteilt der Bundesrat die Lage?", a.question_text)
        self.assertTrue(a.answer_text.startswith("1. und 2. Das Staatssekretariat"))
        self.assertEqual(a.url, "https://www.parlament.ch/de/ratsbetrieb/suche-curia-vista/geschaeft?AffairId=20263867")

    def test_original_language_only(self):
        a = ch.parse_business(FRA, "26.7930")
        self.assertEqual(a.language, "fr")
        self.assertEqual(a.answered_by, "Conseil fédéral")
        self.assertIn("1,1 million", a.answer_text)
        self.assertTrue(a.question_text.startswith("Se fondant"))
        self.assertEqual(a.ministry, "Département de l'économie, de la formation et de la recherche")
        self.assertIn("/fr/", a.url)

    def test_unanswered_group_question(self):
        a = ch.parse_business(OPEN, "26.4200")
        self.assertEqual(a.status, "unanswered")
        self.assertIsNone(a.asker_id)
        self.assertEqual(a.asker, "Grüne Fraktion")

    def test_closed_without_answer_is_unreadable_withdrawn_is_withdrawn(self):
        closed = [dict(OPEN[0], BusinessStatusText="Erledigt")]
        self.assertEqual(ch.parse_business(closed, "26.4200").status, "unreadable")
        gone = [dict(OPEN[0], BusinessStatusText="Zurückgezogen")]
        self.assertEqual(ch.parse_business(gone, "26.4200").status, "withdrawn")

    def test_mask(self):
        self.assertNotIn("IVG", ch.mask("Artikel 42 IVG"))
        self.assertIn("IVG", ch.mask("IVG und Schwangerschaft"))


class FakeClient:
    def __init__(self, recs):
        self.recs, self.urls = recs, []

    def get_json(self, url, feed, slug, **kw):
        self.urls.append(url)
        flat = urllib.parse.unquote(url)
        return {"d": {"results": [r for r in self.recs if "ID eq {0}".format(r["ID"]) in flat]}}


def store():
    conn = db.connect(":memory:")
    db.init_db(conn)
    for bid, short, typ, date, areas in ((20263867, "26.3867", "Ip.", "2026-06-19", "[5]"),
                                         (20267930, "26.7930", "Fra.", "2026-09-22", "[12]"),
                                         (20264200, "26.4200", "Ip.", "2026-09-30", "[]"),
                                         (20263999, "26.3999", "Mo.", "2026-09-30", "[1]")):
        conn.execute("INSERT INTO ch_businesses (business_id, short_number, business_type, title_de, "
                     "submission_date, areas, matched_terms, tier) VALUES (?,?,?,?,?,?,?,?)",
                     (bid, short, typ, "Titel " + short, date, areas, "[]", 1))
    conn.execute("INSERT INTO ch_members (person_number, last_name) VALUES (4272, 'Klopfenstein Broggini')")
    return conn


class ReaderTest(unittest.TestCase):
    def test_candidates_questions_on_ground(self):
        r = ch.make_reader(FakeClient([]))
        keys = [x["key"] for x in r.candidates(store())]
        self.assertEqual(sorted(keys), ["26.3867", "26.7930"])
        self.assertEqual(r.todo, [20267930, 20263867])          # newest first

    def test_one_request_for_the_batch(self):
        client = FakeClient(IP + FRA)
        conn = store()
        out = {o.key: o for o in pq_answers.run(conn, ch.make_reader(client), log=lambda *a: None,
                                                today="2026-10-19")}
        self.assertEqual(len(client.urls), 1)
        self.assertEqual(out["26.3867"].status, "answered")
        self.assertEqual(out["26.3867"].asker_linked, 1)
        self.assertEqual(out["26.7930"].asker_linked, 0)
        row = conn.execute("SELECT language, key_line FROM pq_answers WHERE cc='ch' AND "
                           "question_key='26.7930'").fetchone()
        self.assertEqual(row[0], "fr")
        self.assertTrue(row[1])

    def test_missing_business_is_unreadable(self):
        r = ch.make_reader(FakeClient([]))
        self.assertEqual(r.fetch({"key": "26.1", "business_id": 20260001}).status, "unreadable")

    def test_a_long_closed_question_with_nothing_in_the_bulletin_is_permanent(self):
        from src import pq_answers
        o = pq_answers.Outcome("19.3545", "2019-05-02", "t", "unreadable")
        o.gap = "could not read the answer (19.3545: closed with no response text; 0 Bulletin subject(s) for the business)"
        self.assertTrue(ch._permanent(o, today="2026-12-23"))
        o.gap = o.gap.replace("0 Bulletin subject(s) for the business", "no Federal Council turn under Bulletin subject 16332")
        self.assertTrue(ch._permanent(o, today="2026-12-23"))
        self.assertFalse(ch._permanent(o, today="2019-06-01"), "a recent one may still come")
        o.gap = o.gap.replace("no Federal Council turn under", "no Bulletin transcript yet for")
        self.assertFalse(ch._permanent(o, today="2026-12-23"), "a transcript can still come")

    def test_url_filter(self):
        url = ch.business_url([20263867, 20267930])
        self.assertIn("ID%20eq%2020263867%20or%20ID%20eq%2020267930", url)
        self.assertIn("$expand=BusinessRoles", url)


if __name__ == "__main__":
    unittest.main()
