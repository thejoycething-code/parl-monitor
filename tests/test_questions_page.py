"""The questions and answers page (src/questions_page.py, 24 October 2026)."""

import datetime
import json
import os
import re
import sqlite3
import tempfile
import unittest

from src import questions_page as qp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = datetime.date(2026, 10, 24)


def store():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE items (id, title, url, event_date, date_tabled, issue_areas, triage_score, why_it_matters, extra, mp_refs, source_feed)")
    conn.execute("CREATE TABLE mp_events (member_id, date, kind, ref, line, areas)")
    conn.execute("CREATE TABLE members (id, name, party, seat, house, current_mp, since, list_as, current_peer)")
    conn.execute("INSERT INTO members VALUES (4131, 'Jim Shannon', 'DUP', 'Strangford', 'Commons', 1, NULL, NULL, 0)")
    answer = "No such assessments have been made, but the Government continues to support surrogacy."
    for qid, heading in ((1, "Surrogacy: Reform"), (2, "Child Rearing: Surrogacy")):
        conn.execute("INSERT INTO items VALUES (?,?,?,?,?,?,?,?,?,?, 'pq')", (
            "pq:%d" % qid, "PQ %d (Commons): %s, answered 2026-10-13" % (qid, heading), "https://q/%d" % qid, "2026-10-13",
            "2026-10-06", "[10]", 3, "Shows no assessment of disputes.", json.dumps({
                "heading": heading, "house": "Commons", "department": "DHSC", "member": "Jim Shannon", "party": "DUP",
                "question_text": "To ask about " + heading, "answer_text": answer}), "4131"))
    conn.execute("INSERT INTO items VALUES ('pq:3', 'PQ 3', 'u', '2026-10-13', NULL, '[11]', 3, '', '{}', NULL, 'pq')")   # migration only
    conn.execute("CREATE TABLE pq_awaiting (id, uin, house, heading, question_text, member_id, member, party, department, tabled, due, areas, url, seen)")
    conn.execute("INSERT INTO pq_awaiting VALUES ('9', '35625', 'Lords', NULL, 'To ask His Majesty''s Government what steps they are taking on palliative care in care homes.', "
                 "1, 'Lord Patten', 'Conservative', 'DHSC', '2026-10-14', '2026-10-28', '[2]', 'https://q/9', '2026-10-24')")
    return conn


class QuestionsPage(unittest.TestCase):
    def build(self):
        with tempfile.TemporaryDirectory() as site:
            with open(qp.build(site, store(), {2: "Assisted dying", 10: "Surrogacy"}, today=TODAY), encoding="utf-8") as h:
                page = h.read()
        return page, json.loads(re.search(r"window\.QA = (\{.*?\});", page, re.S).group(1).replace("<\\/", "</"))

    def test_repeats_fold_and_link_to_the_profile(self):
        _page, d = self.build()
        rows = [r for r in d["rows"] if not r["wt"]]
        self.assertEqual(len(rows), 1)                                   # two questions, one answer; migration left out
        self.assertEqual([m["t"] for m in rows[0]["more"]], ["Surrogacy: Reform"])
        self.assertEqual(rows[0]["pf"], "/politicians/mps/4131.html")
        self.assertEqual(rows[0]["tg"], ["none"])                        # 4A
        self.assertEqual(rows[0]["w"], "Shows no assessment of disputes.")  # 4B

    def test_awaiting_is_there_but_hidden_by_default(self):
        page, d = self.build()
        wait = [r for r in d["rows"] if r["wt"]]
        self.assertEqual(len(wait), 1)
        self.assertEqual((wait[0]["due"], wait[0]["pf"]), ("2026-10-28", "/politicians/peers/1.html"))
        self.assertTrue(wait[0]["t"].startswith("What steps they are taking"))      # a Lords question titled from its text
        self.assertIn('<button data-v="answered" class="on">', page)
        self.assertIn('data-v="awaiting"', page)

    def test_every_parliament_has_a_tab_and_the_ticker_shows_what_was_revealed(self):
        page, _d = self.build()
        self.assertEqual(re.findall(r'<button data-v="(\w+)"', page.split('id="qa-parl"')[1].split("</div>")[0]),
                         ["westminster", "holyrood", "senedd", "stormont"])
        self.assertIn('class="qa-tick"', page)
        self.assertIn("Shows no assessment of disputes.", page.split('class="qa-tick"')[1][:2000])

    def test_tags_read_the_answer(self):
        self.assertEqual(qp.tags("Information is not held centrally."), ["notheld"])
        self.assertEqual(qp.tags("The Government has no plans to change the law."), ["plans"])
        self.assertEqual(qp.tags("I refer the hon. Member to the answer I gave on 3 June."), ["refer"])
        self.assertEqual(qp.tags("", holding=True), ["holding"])

    def test_wired_into_deploy_monday_and_the_sunday_pull(self):
        for rel, needle in (("jobs/deploy-tracker.sh", "tools/make_questions_page.py"), ("run_monday.py", "_questions_page.build("),
                            ("jobs/sunday-pull.sh", "tools/pull_pq_awaiting.py")):
            with open(os.path.join(ROOT, rel), encoding="utf-8") as h:
                self.assertIn(needle, h.read(), rel)
