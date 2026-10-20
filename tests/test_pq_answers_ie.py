"""Ireland's reader for src/pq_answers.py (src/pq_answers_ie.py). No network."""

import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, pq_answers, pq_answers_ie as ie  # noqa: E402

# Abridged from /v1/questions?question_id=...&show_answers=true, 19 October 2026.
WRITTEN = {"question": {
    "by": {"showAs": "Ken O'Flynn", "memberCode": "Ken-O'Flynn.D.2024-11-29"},
    "to": {"showAs": "Health"},
    "debateSection": {"showAs": "Health Services", "debateSectionId": "dbsect_400"},
    "questionType": "written", "questionNumber": 797,
    "showAs": "797. Deputy Ken O'Flynn asked the Minister for Health the waiting time for an "
              "assessment of need in Cork; and if she will make a statement on the matter. "
              "[71884/26]",
    "uri": "https://data.oireachtas.ie/ie/oireachtas/question/2026-10-13/pq_797",
    "date": "2026-10-13",
    "house": {"uri": "https://data.oireachtas.ie/ie/oireachtas/house/dail/34"},
    "answerText": "Minister for Health As this is a service matter, I have asked the Health "
                  "Service Executive to respond to the Deputy directly, as soon as possible."}}
ORAL = {"question": {
    "by": {"showAs": "Matt Carthy", "memberCode": "Matt-Carthy.D.2020-02-08"},
    "to": {"showAs": "Justice"},
    "debateSection": {"showAs": "Refugee Appeals Tribunal", "debateSectionId": "dbsect_5"},
    "questionType": "oral", "questionNumber": 3,
    "showAs": "3. Deputy Matt Carthy asked the Minister for Justice, Home Affairs and Migration "
              "the number of appeals currently pending before the International Protection "
              "Appeals Tribunal. [70838/26]",
    "uri": "https://data.oireachtas.ie/ie/oireachtas/question/2026-10-07/pq_3",
    "date": "2026-10-07",
    "answerText": "Deputy Matt Carthy The previous system has a backlog. What is the current "
                  "backlog?\nMinister of State at the Department of Justice, Home Affairs and "
                  "Migration (Deputy Colm Brophy) It is a central priority for me that the system "
                  "is firm, fair and effective.\nDeputy Matt Carthy What about the backlog?"}}
UNANSWERED = {"question": dict(WRITTEN["question"], answerText="",
                               uri="https://data.oireachtas.ie/ie/oireachtas/question/2026-10-13/pq_738")}


class FakeClient:
    def __init__(self, records):
        self.records, self.calls = records, []

    def get_json(self, url, feed, slug, timeout=None, archive=True):
        self.calls.append(url)
        return {"head": {}, "results": self.records}


class ParseTests(unittest.TestCase):
    def test_written(self):
        a = ie.from_record(WRITTEN)
        self.assertEqual(a.status, "answered")
        self.assertEqual(a.answered, "2026-10-13")
        self.assertEqual(a.ministry, "Minister for Health")
        self.assertTrue(a.answer_text.startswith("As this is a service matter"))
        self.assertIn("[71884/26]", a.question_text)
        self.assertEqual(a.asker_id, "Ken-O'Flynn.D.2024-11-29")
        self.assertEqual(a.refs[0], "71884/26")
        self.assertEqual(a.url, "https://www.oireachtas.ie/en/debates/question/2026-10-13/797/")

    def test_oral_from_the_ministers_turn(self):
        a = ie.from_record(ORAL)
        self.assertEqual(a.ministry,
                         "Minister of State at the Department of Justice, Home Affairs and Migration")
        self.assertEqual(a.answered_by, "Colm Brophy")
        self.assertTrue(a.answer_text.startswith("It is a central priority"))
        self.assertIn("Deputy Matt Carthy What about the backlog?", a.answer_text)

    def test_unanswered(self):
        a = ie.from_record(UNANSWERED)
        self.assertEqual(a.status, "unanswered")
        self.assertIsNone(a.answered)
        self.assertIsNone(a.answer_text)

    def test_no_uri_is_unreadable(self):
        self.assertEqual(ie.from_record({"question": {"showAs": "x"}}).status, "unreadable")

    def test_split_label(self):
        self.assertEqual(ie.split_label("Minister for Health (Deputy Jennifer Carroll MacNeill)"),
                         ("Minister for Health", "Jennifer Carroll MacNeill"))
        self.assertEqual(ie.split_label("Minister for Health"), ("Minister for Health", None))
        self.assertEqual(ie.split_label(None), (None, None))


class ReaderTests(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(db.connect(":memory:"))
        for key, areas in (("2026-10-13/pq_797", "[5]"), ("2026-10-13/pq_1", "[]"),
                           ("2026-10-07/pq_3", "[11]")):
            self.conn.execute("INSERT INTO ie_questions (question_key, date, heading, question, "
                              "areas) VALUES (?,?,?,?,?)", (key, key[:10], "Heading", "q", areas))

    def test_candidates_on_our_ground_only(self):
        rows = ie.make_reader(None).candidates(self.conn)
        self.assertEqual([r["key"] for r in rows], ["2026-10-13/pq_797"])
        self.assertEqual(rows[0]["title"], "Heading")

    def test_fetch_reads_the_day_once_and_matches_by_uri(self):
        client = FakeClient([WRITTEN, UNANSWERED])
        r = ie.make_reader(client)
        a = r.fetch({"key": "2026-10-13/pq_797"})
        b = r.fetch({"key": "2026-10-13/pq_738"})
        self.assertEqual((a.status, b.status), ("answered", "unanswered"))
        self.assertEqual(len(client.calls), 1)
        self.assertIn("date_start=2026-10-13", client.calls[0])

    def test_fetch_missing_question_is_unreadable(self):
        r = ie.make_reader(FakeClient([]))
        self.assertEqual(r.fetch({"key": "2026-10-13/pq_9"}).status, "unreadable")
        self.assertEqual(r.fetch({"key": "nonsense"}).status, "unreadable")

    def test_process_stores_and_links_asker(self):
        self.conn.execute("INSERT INTO ie_members (member_code, name) VALUES (?, ?)",
                          ("Ken-O'Flynn.D.2024-11-29", "Ken O'Flynn"))
        r = ie.make_reader(None)
        taxes, wl, mask = r.taxonomy()
        row = {"key": "2026-10-13/pq_797", "date": "2026-10-13", "title": "Health Services",
               "areas": "[5]"}
        o = pq_answers.process(self.conn, r, row, ie.from_record(WRITTEN), taxes, wl, mask)
        self.assertEqual(o.status, "answered")
        got = self.conn.execute("SELECT asker_linked, ministry, key_line, refs FROM pq_answers "
                                "WHERE cc='ie'").fetchone()
        self.assertEqual(got[0], 1)
        self.assertEqual(got[1], "Minister for Health")
        self.assertTrue(got[2].startswith("As this is a service matter"))
        self.assertIn("71884/26", json.loads(got[3]))


class WeeklyHookTests(unittest.TestCase):
    def test_keep_answer_stores_from_the_record_held(self):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import ie_questions as iq
        import ie_rollcalls as roll
        from src import filter as filt
        conn = db.init_db(db.connect(":memory:"))
        tax = filt.load_taxonomy(roll.TAXONOMY)
        q = iq.parse_question(WRITTEN)
        res = iq.classify(tax, roll.empty_watchlist(), q)
        iq.store_question(conn, q, res, None, "2026-10-19")
        pq = (ie.make_reader(None), ([tax], roll.empty_watchlist(), roll.strip_offices))
        self.assertEqual(iq.keep_answer(conn, pq, WRITTEN, q, res, "2026-10-19", log=lambda *a: None), 0)
        got = conn.execute("SELECT status, answer_text FROM pq_answers WHERE cc='ie' AND "
                           "question_key='2026-10-13/pq_797'").fetchone()
        self.assertEqual(got[0], "answered")
        self.assertTrue(got[1].startswith("As this is a service matter"))


if __name__ == "__main__":
    unittest.main()
