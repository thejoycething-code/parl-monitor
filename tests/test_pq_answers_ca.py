"""Canada's written questions (tools/ca_chamber.py) and reader (src/pq_answers_ca.py). No network."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, pq_answers, pq_answers_ca as ca  # noqa: E402

# Abridged from www.ourcommons.ca/written-questions/45-1/q-800, 19 October 2026.
ANSWERED = """<main><section id="written-question-profile" data-written-question-id="13860611">
<h1 class="answered"><span class="question-number">Q-800</span></h1>
<div class="question-attributes-section">
 <div id="attribute-asked-by"><div><div class="label">Asked by</div><div class="value">
  <a href="//www.ourcommons.ca/Members/en/scott-anderson(89259)">
   Scott Anderson
  </a><span class="constituency">(Vernon—Lake Country—Monashee)</span></div></div></div>
 <div id="attribute-date-asked"><div><div class="label">Date asked</div>
  <div class="value">January 27, 2026</div></div></div>
 <div id="attribute-status"><div class="status"><div class="label">Answered</div>
  <div class="value">March 23, 2026</div></div></div>
 <div id="attribute-response"><div><div class="label">Response from</div>
  <div class="value">Department of National Defence</div></div></div>
</div>
<div class="question-text"><div class="content"><div class="expandable-text"><div class="text">
 With regard to the Vernon Cadet Training Centre location: (a) since 2015, what are the details
 of any buildings or land which have been sold; and (b) what are the government&#x27;s future plans?
</div></div></div></div>
<a class="topic" href="/written-questions/questions?text=x">British Columbia</a>
<a class="topic" href="/written-questions/questions?text=y">Privatization</a>
</section>
<button data-government-response-id="13978371"
 data-sessional-paper-number=&quot;8555-451-800&quot;></button></main>"""
AWAITING = (ANSWERED.replace('<div class="label">Answered</div>',
                             '<div class="label">Awaiting response</div>')
            .replace("March 23, 2026", "December 2, 2026"))
WITHDRAWN = ANSWERED.replace('<div class="label">Answered</div>', '<div class="label">Withdrawn</div>')

LIST = """<a class="question-tile-container" href="/written-questions/45-1/q-1563">
<h3 class="question-number">Q-1563</h3><div class="row attributes"><div class="attribute col-12">
<div class="label">Date asked</div>
<div class="value">October 15, 2026</div></div></div></a>
<a class="question-tile-container" href="/written-questions/45-1/q-1201">
<div class="label">Date asked</div>
                    <div class="value">August 30, 2026</div></a>"""


class ParseTests(unittest.TestCase):
    def test_answered(self):
        q = ca.parse_page(ANSWERED, "45-1/q-800")
        self.assertEqual(q["asker"], "Scott Anderson")
        self.assertEqual(q["asker_id"], "89259")
        self.assertEqual(q["asked"], "2026-01-27")
        self.assertEqual(q["topics"], ["British Columbia", "Privatization"])
        self.assertEqual(q["papers"], ["8555-451-800"])
        self.assertIn("government's future plans", q["text"])
        a = ca.to_answer(q)
        self.assertEqual((a.status, a.answered, a.ministry), ("answered", "2026-03-23",
                                                              "Department of National Defence"))
        self.assertIsNone(a.answer_text)
        self.assertEqual(a.refs, ["Q-800", "8555-451-800"])
        self.assertEqual(pq_answers.edition_line(
            {"status": "answered", "answer_text": None, "ministry": a.ministry,
             "answered_by": None, "answered": a.answered, "key_line": None, "due": None}),
            "Answered on 23 Mar by Department of National Defence.")

    def test_awaiting_has_due_date(self):
        a = ca.to_answer(ca.parse_page(AWAITING, "45-1/q-800"))
        self.assertEqual((a.status, a.due, a.answered), ("unanswered", "2026-12-02", None))

    def test_withdrawn(self):
        self.assertEqual(ca.to_answer(ca.parse_page(WITHDRAWN, "45-1/q-800")).status, "withdrawn")

    def test_not_a_question_page(self):
        self.assertIsNone(ca.parse_page("<html>error</html>", "45-1/q-1"))
        self.assertEqual(ca.to_answer(None).status, "unreadable")

    def test_title_of(self):
        q = ca.parse_page(ANSWERED, "45-1/q-800")
        self.assertEqual(ca.title_of(q["text"]),
                         "With regard to the Vernon Cadet Training Centre location")

    def test_iso_date(self):
        self.assertEqual(ca.iso_date("May 7, 2026"), "2026-05-07")
        self.assertIsNone(ca.iso_date("Monday"))

    def test_tiles(self):
        import ca_chamber
        self.assertEqual(ca_chamber.tiles(LIST), [("45-1/q-1563", "2026-10-15"),
                                                  ("45-1/q-1201", "2026-08-30")])


class FakeClient:
    def __init__(self, page, view="", ret=""):
        self.page, self.view, self.ret, self.calls, self.headers = page, view, ret, [], []
        self.last_set_cookies = []

    def get_text(self, url, feed, slug, **kw):
        self.calls.append(url)
        self.headers.append(kw.get("headers"))
        if "/ajax/file-content" in url:
            return self.ret
        if "section=all" in url:
            self.last_set_cookies = [".AspNetCore.Antiforgery.x=abc; path=/; samesite=strict; httponly"]
            return self.view
        return self.page


# Abridged from the House's return viewer for 45-1/q-1587 (10 December 2026).
VIEW = '<html><head><meta name="request-verification-token" content="TOKEN123" /></head></html>'
RETURN = (
    '{"key":"main","content":"<div class=\\"section-content\\" data-section-code=\\"cov\\">'
    '<div class=\\"coverpage\\">Tabled on December 7, 2026 Sessional Paper 8555-451-1587</div></div>'
    '<div class=\\"section-content\\" data-section-code=\\"GAC\\"><div class=\\"response\\">'
    '<h3>Global Affairs Canada</h3><p>Reply by: the Minister of International Trade</p>'
    '<p>The Government&#x27;s decision is informed by analyses.</p></div></div>"}\n')


class ReaderTests(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(db.connect(":memory:"))
        for qid, areas in (("45-1/q-800", "[2]"), ("45-1/q-801", "[]")):
            self.conn.execute("INSERT INTO ca_questions (question_id, kind, date, title, areas, url) "
                              "VALUES (?,?,?,?,?,?)", (qid, "written", "2026-01-27", "With regard",
                                                       areas, ca.PAGE.format(qid)))
        self.conn.execute("INSERT INTO ca_members (person_id, name, party) VALUES ('89259', "
                          "'Scott Anderson', 'Conservative')")

    def test_candidates(self):
        rows = ca.make_reader(None).candidates(self.conn)
        self.assertEqual([r["key"] for r in rows], ["45-1/q-800"])

    def test_fetch_and_process(self):
        client = FakeClient(ANSWERED, VIEW, RETURN)
        r = ca.make_reader(client)
        a = r.fetch({"key": "45-1/q-800"})
        self.assertEqual(client.calls, [
            "https://www.ourcommons.ca/written-questions/45-1/q-800",
            "https://www.ourcommons.ca/written-questions/45-1/q-800/13978371?section=all",
            "https://www.ourcommons.ca/written-questions/45-1/q-800/13978371/ajax/file-content?section=all"])
        sent = client.headers[2]
        self.assertEqual(sent["RequestVerificationToken"], "TOKEN123")
        self.assertEqual(sent["Cookie"], ".AspNetCore.Antiforgery.x=abc")
        self.assertIn("Global Affairs Canada", a.answer_text)
        self.assertIn("The Government's decision is informed by analyses.", a.answer_text)
        self.assertNotIn("Sessional Paper", a.answer_text)
        taxes, wl, mask = r.taxonomy()
        o = pq_answers.process(self.conn, r, {"key": "45-1/q-800", "date": "2026-01-27",
                                              "title": "With regard", "areas": "[2]"},
                               a, taxes, wl, mask)
        self.assertEqual((o.status, o.asker_linked), ("answered", 1))

    def test_no_token_keeps_answer_without_text(self):
        client = FakeClient(ANSWERED, "<html></html>", RETURN)
        a = ca.make_reader(client).fetch({"key": "45-1/q-800"})
        self.assertEqual((a.status, a.answer_text), ("answered", None))
        self.assertEqual(len(client.calls), 2)

    def test_unanswered_reads_no_return(self):
        client = FakeClient(AWAITING, VIEW, RETURN)
        ca.make_reader(client).fetch({"key": "45-1/q-800"})
        self.assertEqual(len(client.calls), 1)

    def test_return_text_real_reply(self):
        path = os.path.join(ROOT, "tests", "fixtures", "ca-return-q-1475.ndjson")
        with open(path, encoding="utf-8") as fh:
            text = ca.return_text(fh.read())
        self.assertTrue(text)
        self.assertNotIn("Sessional Paper", text)

    def test_bad_key_is_unreadable(self):
        self.assertEqual(ca.make_reader(FakeClient("")).fetch({"key": "x"}).status, "unreadable")


class EditionTests(unittest.TestCase):
    def test_question_section_one_line_per_question(self):
        import sqlite3
        import ca_monitor
        conn = db.init_db(db.connect(":memory:"))
        conn.row_factory = sqlite3.Row
        conn.execute("INSERT INTO ca_questions (question_id, kind, date, title, asker, answered, url, "
                     "areas) VALUES ('45-1/q-800', 'written', '2026-10-14', 'With regard to X', "
                     "'Scott Anderson', NULL, 'u', '[2]')")
        conn.execute("INSERT INTO ca_questions (question_id, kind, date, title, asker, url, areas) "
                     "VALUES ('45-1/q-801', 'written', '2026-10-14', 'Migration only', 'A', 'u', '[11]')")
        conn.execute("INSERT INTO ca_members (person_id, name, party) VALUES ('89259', 'Scott "
                     "Anderson', 'Conservative')")
        pq_answers.store(conn, "ca", "45-1/q-800", pq_answers.Answer(
            "unanswered", question_text="q", due="2026-11-28", asker_id="89259"), "2026-10-19")
        out = ca_monitor.question_section(conn, "2026-10-12", "2026-10-19", {})
        body = [x for x in out if x.startswith("- [")]
        self.assertEqual(len(body), 1)
        self.assertIn("[Q-800](u) **Scott Anderson** (Conservative)", body[0])
        self.assertIn("No answer yet (due 28 Nov).", body[0])


if __name__ == "__main__":
    unittest.main()
