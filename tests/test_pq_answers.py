"""The country-neutral half of the government's answers to country questions
(src/pq_answers.py, 19 October 2026): store, gate, apply, re-check, the key
line and the edition's line. Each country's reader has its own tests."""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs  # noqa: E402
from src import db  # noqa: E402
from src import pq_answers as pa  # noqa: E402


def store():
    conn = db.init_db(db.connect(":memory:"))
    cs.ensure_schema(conn, ["nl"])
    for qid, date, title, areas in (
            ("2026Z001", "2026-10-01", "Vragen over abortus", "[1]"),
            ("2026Z002", "2026-10-08", "Vragen over de abortuspil", "[1]"),
            ("2026Z003", "2026-10-09", "Vragen over wachtlijsten", "[]")):
        conn.execute("INSERT INTO nl_questions (question_id, kind, date, title, areas, "
                     "matched_terms, tier) VALUES (?,?,?,?,?,?,?)",
                     (qid, "written", date, title, areas, '["abortus"]' if areas != "[]" else "[]",
                      1 if areas != "[]" else None))
    conn.execute("CREATE TABLE t_members (persoon_id TEXT)")
    conn.execute("INSERT INTO t_members VALUES ('p-1')")
    conn.commit()
    return conn


class FakeReader(pa.Reader):
    cc = "nl"
    table = "nl_questions"
    key_col = "question_id"
    member_table = "t_members"
    member_key = "persoon_id"

    def __init__(self, answers):
        self.answers = answers
        self.fetched = []

    def candidates(self, conn):
        return pa.on_ground_rows(conn, "SELECT question_id AS key, date, title, areas "
                                       "FROM nl_questions")

    def fetch(self, row):
        self.fetched.append(row["key"])
        got = self.answers[row["key"]]
        if isinstance(got, Exception):
            raise got
        return got


ANSWERED = pa.Answer(
    "answered",
    question_text="Bent u bekend met het bericht over euthanasie bij psychisch lijden?",
    answer_text="Antwoord vraag 1. Ja. Het kabinet heeft geen plannen om de Wet afbreking "
                "zwangerschap te wijzigen. In de kliniek worden ook draagmoederschap en "
                "anticonceptie besproken.",
    answered="2026-10-12", ministry="Minister van Volksgezondheid", asker="Kamerlid A",
    asker_id="p-1", url="https://example.org/a", language="nl")


class GateTests(unittest.TestCase):
    def test_question_text_adds_its_tier1_area_and_the_answer_none(self):
        conn = store()
        reader = FakeReader({"2026Z001": ANSWERED,
                             "2026Z002": pa.Answer("unanswered", question_text="Abortus?",
                                                   due="2026-11-05")})
        out = {o.key: o for o in pa.run(conn, reader)}
        o = out["2026Z001"]
        # euthanasia (area 2) is in the question's own words: it is placed.
        self.assertIn(2, o.applied)
        self.assertTrue(o.changed)
        areas = json.loads(conn.execute("SELECT areas FROM nl_questions WHERE question_id='2026Z001'")
                           .fetchone()[0])
        self.assertEqual(areas, [1, 2])
        # surrogacy (area 10) is only in the answer: review only, never placed.
        self.assertIn(10, o.answer_only)
        self.assertNotIn(10, areas)
        row = conn.execute("SELECT * FROM pq_answers WHERE question_key='2026Z001'").fetchone()
        self.assertEqual(json.loads(row["answer_areas"]), [10])
        self.assertEqual(row["asker_linked"], 1)
        self.assertEqual(row["status"], "answered")
        self.assertIn("Wet afbreking zwangerschap", row["key_line"])

    def test_off_ground_questions_are_never_read(self):
        conn = store()
        reader = FakeReader({"2026Z001": ANSWERED, "2026Z002": ANSWERED})
        pa.run(conn, reader)
        self.assertNotIn("2026Z003", reader.fetched)

    def test_the_apply_never_removes(self):
        conn = store()
        conn.execute("UPDATE nl_questions SET areas='[1, 5]' WHERE question_id='2026Z001'")
        pa.run(conn, FakeReader({"2026Z001": ANSWERED, "2026Z002": ANSWERED}))
        areas = json.loads(conn.execute("SELECT areas FROM nl_questions WHERE question_id='2026Z001'")
                           .fetchone()[0])
        self.assertEqual(areas, [1, 2, 5])


class RunTests(unittest.TestCase):
    def test_newest_first_and_the_limit_leaves_the_rest(self):
        conn = store()
        reader = FakeReader({"2026Z001": ANSWERED, "2026Z002": ANSWERED})
        out = pa.run(conn, reader, limit=1, log=lambda *a: None)
        self.assertEqual(reader.fetched, ["2026Z002"])
        self.assertEqual({o.key: o.status for o in out}["2026Z001"], "skipped")

    def test_an_answered_question_is_read_once(self):
        conn = store()
        reader = FakeReader({"2026Z001": ANSWERED, "2026Z002": ANSWERED})
        pa.run(conn, reader)
        reader.fetched = []
        out = pa.run(conn, reader)
        self.assertEqual(reader.fetched, [])
        self.assertTrue(all(o.cached for o in out))

    def test_an_unanswered_question_is_asked_again_after_the_recheck(self):
        conn = store()
        reader = FakeReader({"2026Z001": pa.Answer("unanswered", question_text="Abortus?"),
                             "2026Z002": ANSWERED})
        pa.run(conn, reader, today="2026-10-12")
        reader.fetched = []
        pa.run(conn, reader, today="2026-10-13")
        self.assertEqual(reader.fetched, [])            # too soon
        reader.answers["2026Z001"] = ANSWERED
        pa.run(conn, reader, today="2026-10-20")
        self.assertEqual(reader.fetched, ["2026Z001"])
        self.assertEqual(conn.execute("SELECT status FROM pq_answers WHERE question_key='2026Z001'")
                         .fetchone()[0], "answered")

    def test_a_daily_sweep_reads_new_questions_but_leaves_rechecks_to_the_weekly(self):
        from unittest import mock
        conn = store()
        reader = FakeReader({"2026Z001": pa.Answer("unanswered", question_text="Abortus?"),
                             "2026Z002": ANSWERED})
        pa.run(conn, reader, today="2026-10-12", log=lambda *a: None)
        reader.fetched = []
        with mock.patch.dict(os.environ, {"SWEEP_MODE": "daily"}):
            pa.run(conn, reader, today="2026-10-30", log=lambda *a: None)
        self.assertEqual(reader.fetched, [])            # due, but daily: left
        pa.run(conn, reader, today="2026-10-30", log=lambda *a: None)
        self.assertEqual(reader.fetched, ["2026Z001"])  # the weekly re-checks

    def test_a_daily_sweep_still_reads_a_new_question(self):
        from unittest import mock
        conn = store()
        reader = FakeReader({"2026Z001": ANSWERED, "2026Z002": ANSWERED})
        with mock.patch.dict(os.environ, {"SWEEP_MODE": "daily"}):
            pa.run(conn, reader, today="2026-10-12", log=lambda *a: None)
        self.assertEqual(sorted(reader.fetched), ["2026Z001", "2026Z002"])

    def test_a_frozen_question_is_not_asked_again(self):
        conn = store()
        reader = FakeReader({"2026Z001": pa.Answer("unanswered", question_text="Abortus?"),
                             "2026Z002": ANSWERED})
        reader.recheck = lambda row: False
        pa.run(conn, reader, today="2026-10-12")
        reader.fetched = []
        pa.run(conn, reader, today="2026-10-30")
        self.assertEqual(reader.fetched, [])

    def test_a_failure_is_a_gap_and_keeps_the_last_good_read(self):
        conn = store()
        reader = FakeReader({"2026Z001": pa.Answer("unanswered", question_text="Abortus?"),
                             "2026Z002": RuntimeError("HTTP Error 503")})
        out = {o.key: o for o in pa.run(conn, reader, today="2026-10-12")}
        self.assertEqual(out["2026Z002"].status, "unreadable")
        self.assertIn("could not read the answer", out["2026Z002"].gap)
        self.assertIsNone(conn.execute("SELECT 1 FROM pq_answers WHERE question_key='2026Z002'")
                          .fetchone())
        gaps = [r[0] for r in conn.execute("SELECT detail FROM gaps WHERE feed='nl-pq-answers'")]
        self.assertTrue(gaps and "503" in gaps[0])
        reader.answers["2026Z001"] = RuntimeError("timeout")
        out = {o.key: o for o in pa.run(conn, reader, today="2026-10-20")}
        self.assertEqual(out["2026Z001"].status, "unanswered")  # the stored read stands
        self.assertTrue(out["2026Z001"].gap)

    def test_offline_fetches_nothing(self):
        conn = store()
        reader = FakeReader({"2026Z001": ANSWERED, "2026Z002": ANSWERED})
        out = pa.run(conn, reader, offline=True)
        self.assertEqual(reader.fetched, [])
        self.assertTrue(all(o.status == "skipped" for o in out))

    def test_a_version_change_reads_again(self):
        conn = store()
        reader = FakeReader({"2026Z001": ANSWERED, "2026Z002": ANSWERED})
        pa.run(conn, reader)
        reader.version = "2"
        reader.fetched = []
        pa.run(conn, reader)
        self.assertEqual(sorted(reader.fetched), ["2026Z001", "2026Z002"])


class KeyLineTests(unittest.TestCase):
    def test_the_sentence_carrying_a_question_term(self):
        text = ("Antwoord vraag 1. Ja. Het kabinet volgt de ontwikkelingen nauwgezet. "
                "Over euthanasie bij jonge mensen verschijnt in maart een evaluatie.")
        self.assertTrue(pa.key_line(text, ["euthanasie*"]).startswith("Over euthanasie"))

    def test_the_first_substantive_sentence_otherwise(self):
        text = "Antwort. Sehr geehrte Frau Präsidentin. Die Bundesregierung plant keine Änderung des Gesetzes."
        self.assertEqual(pa.key_line(text), "Die Bundesregierung plant keine Änderung des Gesetzes.")

    def test_english_decline_shape_first(self):
        text = ("I thank the Deputy for his question. Funding was increased last year. "
                "The Department does not hold information on the number of procedures.")
        self.assertIn("does not hold", pa.key_line(text, ["abortion"], language="en"))

    def test_clipped_at_a_word(self):
        line = pa.key_line("Het kabinet " + "zeer " * 100 + "einde.", limit=60)
        self.assertLessEqual(len(line), 60)
        self.assertTrue(line.endswith("..."))

    def test_empty(self):
        self.assertEqual(pa.key_line(None), "")


class EditionTests(unittest.TestCase):
    def test_annotate_adds_one_line_and_fixes_the_takeaway(self):
        conn = store()
        pa.run(conn, FakeReader({"2026Z001": ANSWERED, "2026Z002": pa.Answer(
            "unanswered", question_text="Abortus?", due="2026-11-05")}))
        items = [{"kind": "question", "key": "2026Z001", "lines": [], "url": None,
                  "takeaway": "Written question from X; no answer recorded yet"},
                 {"kind": "question", "key": "2026Z002", "lines": [], "url": "u"},
                 {"kind": "vote", "key": "2026Z001", "lines": []}]
        pa.annotate(conn, "nl", items)
        self.assertEqual(len(items[0]["lines"]), 1)
        self.assertTrue(items[0]["lines"][0].startswith("Answered on 12 Oct by Minister van "
                                                        "Volksgezondheid: “"))
        self.assertEqual(items[0]["takeaway"], "Written question from X")
        self.assertEqual(items[0]["url"], "https://example.org/a")
        self.assertEqual(items[1]["lines"], ["No answer yet (due 5 Nov)."])
        self.assertEqual(items[2]["lines"], [])
        for it in items:
            for line in it["lines"]:
                self.assertNotIn("—", line)

    def test_a_store_without_the_table_is_left_alone(self):
        import sqlite3
        conn = sqlite3.connect(":memory:")
        items = [{"kind": "question", "key": "x", "lines": []}]
        self.assertEqual(pa.annotate(conn, "nl", items), items)
        self.assertEqual(items[0]["lines"], [])

    def test_the_edition_never_carries_the_answer_itself(self):
        r = {"status": "answered", "answer_text": "A" * 5000, "ministry": "M", "answered_by": None,
             "answered": "2026-10-01", "due": None, "key_line": "Short line."}
        self.assertLess(len(pa.edition_line(r)), pa.KEY_LINE_CHARS + 80)


if __name__ == "__main__":
    unittest.main()
