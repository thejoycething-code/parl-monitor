"""The country homes' sections (src/country_home.py), drawn by the UK's renderers.

Offline: an in-memory store with the tables each section reads, a scratch
5CA sheet directory and a scratch decisions log. The UK home itself must be
unchanged by the renderers' new parameters (home_page.render with no country
`extra` draws what it drew before: the off-state test in
tests/test_country_site.py covers the committed pages; the defaults are
pinned here).
"""

import datetime
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_home as ch  # noqa: E402
from src import home_page  # noqa: E402

TODAY = datetime.date(2026, 10, 19)
LABELS = {1: "Abortion", 2: "Assisted dying", 5: "Sex-based rights", 6: "Parental rights and education",
          7: "Free speech, privacy and civil liberties", 11: "Migration"}


def _doc(markdown):
    return home_page.parse(markdown)


def _store():
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
    CREATE TABLE gov_docs (cc TEXT, doc_id TEXT, title TEXT, doc_type TEXT, body TEXT, published TEXT,
        closing_date TEXT, url TEXT, areas TEXT);
    CREATE TABLE pl_questions (question_id TEXT, kind TEXT, date TEXT, title TEXT, text TEXT, asker TEXT,
        party TEXT, addressee TEXT, answered TEXT, url TEXT, areas TEXT, tier INTEGER);
    CREATE TABLE ie_schedule_days (chamber TEXT, date TEXT, status TEXT, items INTEGER, note TEXT,
        first_seen TEXT, last_seen TEXT);
    CREATE TABLE esr_bills (bill_key TEXT, region TEXT, title TEXT, status TEXT, presented TEXT, url TEXT,
        areas TEXT, last_seen TEXT);
    """)
    conn.executemany("INSERT INTO gov_docs VALUES (?,?,?,?,?,?,?,?,?)", [
        ("pl", "a", "Projekt ustawy [druk 1]", "bill_draft", "Sejm", "2026-10-08", None, "https://www.sejm.gov.pl/a", "[7]"),
        ("pl", "b", "Older", "guidance", "Ministry", "2026-09-01", None, "https://gov.pl/b", "[6]"),
        ("pl", "c", "Migration only", "guidance", "Ministry", "2026-10-10", None, "https://gov.pl/c", "[11]"),
        ("pl", "d", "Open consultation", "consultation", "Ministry", "2026-10-10", "2026-11-01", "https://gov.pl/d", "[1]"),
        ("pl", "e", "Too old", "guidance", "Ministry", "2026-06-01", None, "https://gov.pl/e", "[1]"),
    ])
    conn.executemany("INSERT INTO pl_questions VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", [
        ("q1", "interpellation", "2026-10-09", "Interpelacja w sprawie szkół", "Pełna treść.", "Olga Nowak",
         "KO", "minister edukacji; minister zdrowia", None, "https://sejm.gov.pl/q1", "[6]", 2),
        ("q2", "interpellation", "2026-10-12", "Interpelacja w sprawie aborcji", "Treść.", "Jan Kowal",
         "PiS", "minister zdrowia", None, "https://sejm.gov.pl/q2", "[1]", 1),
        ("q3", "interpellation", "2026-10-12", "Off ground", "x", "A", "B", "C", None, "https://sejm.gov.pl/q3", "[]", 2),
    ])
    conn.executemany("INSERT INTO ie_schedule_days VALUES (?,?,?,?,?,?,?)", [
        ("dail", "2026-10-21", "none", 0, "Dáil Éireann resumes on Tuesday, 20 October 2026", "2026-10-12", "2026-10-16"),
        ("seanad", "2026-10-20", "listed", 4, "", "2026-10-12", "2026-10-16"),
        ("seanad", "2026-10-21", "listed", 3, "", "2026-10-12", "2026-10-16"),
    ])
    conn.executemany("INSERT INTO esr_bills VALUES (?,?,?,?,?,?,?,?)", [
        ("an:1", "an", "Proposición de Ley de acoso escolar", "en tramitación", "2026-05-01", "https://parlamento/1", "[7]", "2026-10-17"),
        ("ri:2", "ri", "Proyecto cerrado", "cerrado", "2026-05-01", "https://parlamento/2", "[1]", "2026-10-17"),
        ("cb:3", "cb", "Off ground", "", "2026-05-01", "https://parlamento/3", "[]", "2026-10-17"),
    ])
    return conn


class UKUnchanged(unittest.TestCase):
    def test_defaults(self):
        self.assertEqual(home_page.PUBS_WORDS["group"], "Government and NHS, on our issues")
        self.assertEqual(home_page.PEOPLE_WORDS["link"], "/5ca.html")
        self.assertEqual(home_page.what_changed_card([]), "")
        self.assertTrue(home_page._not_sitting("Holyrood in recess until Sun 25 Oct"))
        self.assertFalse(home_page._not_sitting("Commons and Lords sitting"))

    def test_answered_line_still_reads(self):
        sec = {"name": "What ministers were asked - and what they said", "intro": [], "tables": [], "items": [],
               "quotes": [], "paras": ["**Abortion** (1 question)",
                                       "**[Q](https://x/1)** - A Member (Lab) asked Home Office, answered 12 Oct",
                                       "*Asked:* why.", "*Answered:* because."]}
        page = home_page._ministers(sec)
        self.assertIn('<span class="qa-d">answered 12 Oct</span>', page)

    def test_vote_context_is_last_vote(self):
        page = home_page._timeline([{"when": "Thursday 22 October", "where": "LORDS", "issue": "Abortion",
                                     "body": "**Debate**", "context": "the last Commons vote on this was X on 8 Sep"}],
                                   datetime.date(2026, 10, 19))
        self.assertIn("<b>Last vote:</b> X on 8 Sep", page)


class Sections(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.conn = _store()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_why_line_is_not_a_last_vote(self):
        doc = _doc("# X\n\n## Big dates\n\n> **BIG DATE** · **Tuesday 20 October** · SEJM · abortion\n>\n"
                   "> **Bill**, committee.\n>\n> *Context:* Amendments are before the committee.\n")
        ch.mark_contexts(doc)
        page = home_page._timeline(home_page.big_dates(doc["sections"][0]), TODAY)
        self.assertIn("<b>Why it matters:</b> Amendments are before the committee.", page)
        self.assertNotIn("Last vote", page)

    def test_empty_further_afield_is_drawn(self):
        doc = _doc("# X\n\n## Further afield · Mon 26 October to 20 December\n\n*Nothing on our issues in the published agendas yet.*\n")
        ch.open_windows(doc)
        self.assertEqual(doc["sections"][0]["paras"], ["*Nothing on our issues in the published agendas yet.*"])
        page = home_page.render(doc)
        self.assertIn("Further afield", page)

    def test_ireland_sitting_line(self):
        parts = ch.ie_sitting(self.conn, TODAY)
        self.assertEqual(parts, ["Dáil resumes 20 Oct (schedule read 16 Oct)",
                                 "Seanad sitting (business listed Tue 20 and Wed 21 Oct)"])

    def test_5ca_cards_from_the_sheets(self):
        head = "Decision-Maker,++,+,0,-,--,Target (Y/N),Based on,Confidence,Evidence items,Profile,Comments,Party,Where\n"
        with open(os.path.join(self.tmp, "pl-5ca-sejm-abortion.csv"), "w", encoding="utf-8") as h:
            h.write(head + "Anna Ally (PiS),1,,,,,,\"a vote, 4 weeks ago\",strong,3,,,PiS,\n"
                           "Ben Foe (KO),,,,,1,,\"a vote, 4 weeks ago\",strong,3,,,KO,\n"
                           "Cara Mild (KO),,1,,,,,\"a speech, 2 years ago\",weak,1,,,KO,\n"
                           "Dan Zero (KO),,,1,,,,\"a vote, 4 weeks ago\",strong,3,,,KO,\n")
        with open(os.path.join(self.tmp, "pl-5ca-sejm-marriage-family.csv"), "w", encoding="utf-8") as h:
            h.write(head + "Anna Ally (PiS),,1,,,,,\"a vote, 2 years ago\",strong,3,,,PiS,\n")
        sec, n = ch.people_section("pl", self.tmp)
        self.assertEqual(n, 3)                                   # Dan Zero is placed at 0: not a voice
        rows = sec["tables"][0]["rows"]
        self.assertEqual([r[1] for r in rows], ["With us, strongly", "Against us, strongly", "With us"])
        self.assertIn("Abortion (Sejm): placed on a vote, 4 weeks ago; strong. Placed on 1 other issue too.", rows[0][2])
        page = home_page._people(sec, words={"link": "/5ca-countries.html#cc-pl", "sub": "S", "more": "/m",
                                             "more_text": "All {0} placed →"})
        self.assertIn("All 3 placed →", page)
        self.assertIn('href="/5ca-countries.html#cc-pl"', page)
        self.assertEqual(ch.people_section("ie", self.tmp), (None, 0))

    def test_courts(self):
        doc = _doc("# X\n\n## Supreme Court of Canada\n\n*Context only.*\n\n- Judgments: 0.\n\n## Coverage\n\n- x\n")
        self.assertEqual(ch.courts(doc), ["Supreme Court of Canada"])
        self.assertEqual(doc["sections"][0]["name"], "Courts")
        self.assertEqual(doc["sections"][0]["intro"][0], "Supreme Court of Canada.")

    def test_publications(self):
        sec, note = ch.publications_section(self.conn, "pl", TODAY, LABELS)
        self.assertIsNone(note)
        self.assertEqual(len(sec["items"]), 2)                    # migration, open consultation, too old: out
        self.assertTrue(sec["items"][0].startswith("8 Oct · [Projekt ustawy (druk 1)](https://www.sejm.gov.pl/a) (Sejm, bill draft)"))
        page = home_page._statements_and_publications(sec, None, None, 2026,
                                                      words={"group": "Government, on our issues", "sub": "S"})
        self.assertIn("Government, on our issues", page)
        self.assertNotIn("NHS", page)
        self.assertEqual(ch.publications_section(self.conn, "es", TODAY, LABELS)[0], None)

    def test_ministers_without_pq_answers(self):
        sec, note = ch.ministers_section(self.conn, "pl", TODAY, LABELS)
        self.assertIn("pq_answers not in the store", note)
        page = home_page._ministers(sec)
        self.assertIn("tabled 12 Oct", page)
        self.assertNotIn("answered 12 Oct", page)
        self.assertIn("Jan Kowal (PiS)", page)
        self.assertIn("minister edukacji", page)
        self.assertNotIn("Off ground", page)

    def test_ministers_with_pq_answers(self):
        self.conn.executescript("""CREATE TABLE pq_answers (cc TEXT, question_key TEXT, status TEXT,
            question_text TEXT, answer_text TEXT, answered TEXT, due TEXT, ministry TEXT, answered_by TEXT,
            asker TEXT, asker_id TEXT, asker_linked INTEGER, url TEXT, refs TEXT, language TEXT, key_line TEXT,
            areas TEXT, matched_terms TEXT, tier INTEGER, answer_areas TEXT, answer_terms TEXT,
            fetched_at TEXT, checked_at TEXT, reader_version TEXT)""")
        self.conn.execute("INSERT INTO pq_answers (cc, question_key, status, question_text, answer_text, answered, "
                          "ministry, key_line, areas, fetched_at) VALUES ('pl', 'q1', 'answered', 'Pełne pytanie.', "
                          "'Odpowiedź. Druga.', '2026-10-16', 'Minister Edukacji', 'Odpowiedź.', '[6]', '2026-10-17')")
        page = home_page._ministers(ch.ministers_section(self.conn, "pl", TODAY, LABELS)[0])
        self.assertIn("answered 16 Oct", page)
        self.assertIn("Minister Edukacji", page)
        self.assertIn("Odpowiedź.", page)
        qs = ch.question_rows(self.conn, "pl", TODAY)
        self.assertEqual([q["answered"] for q in qs], [True, False])           # answered first

    def test_what_changed(self):
        items = [{"id": "pl-1", "title": "Bill one", "url": "https://x/1"}, {"id": "pl-2", "title": "Bill two"}]
        rows = ch.changed_rows([{"id": "pl-2", "kind": "stage", "old": "a", "new": "Second reading"},
                                {"id": "pl-1", "kind": "new", "text": "New on the tracker"}], items, "2026-10-12")
        self.assertIn('class="chg new">NEW</span> <a href="https://x/1">Bill one</a>', rows[0])
        self.assertIn("now at <b>Second reading</b>", rows[1])
        card = home_page.what_changed_card(rows, "From the tracker.")
        self.assertIn("What changed since last Monday", card)

    def test_decisions(self):
        with open(os.path.join(self.tmp, "decisions-de.yaml"), "w", encoding="utf-8") as h:
            h.write("decisions:\n  - id: a\n    decision: Who verifies the taxonomy?\n    owner: null\n"
                    "    decide_by: 2026-10-31\n    status: open\n")
        sec, note = ch.decisions_section("de", TODAY, [{"title": "X", "why": "still an open decision"}], self.tmp)
        self.assertIsNone(note)
        page = home_page._decisions(sec)
        self.assertIn("Who verifies the taxonomy? Owner: unassigned; decide by 31 Oct; 12 days left.", page)
        self.assertIn("not yet logged: X", page)
        self.assertEqual(ch.decisions_section("fr", TODAY, [], self.tmp)[0], None)

    def test_bills_all_legislatures(self):
        doc = _doc("# X\n\n## Bills we track\n\n| Bill or item | Where | Next | Issue | Why we track it | Movement |\n"
                   "|---|---|---|---|---|---|\n| 162/000123 | CONGRESO | none set | abortion | why | no change |\n")
        board, n = ch.bills_section(doc, self.conn, "es", TODAY, LABELS)
        self.assertEqual(n, 1)
        self.assertEqual(board["name"], "Bills we track, all legislatures")
        t = board["tables"][0]
        self.assertEqual(t["head"][:3], ["Bill or item", "Where", "Stage"])
        self.assertEqual(t["rows"][1][1:3], ["Andalucía", "en tramitación"])
        page = home_page._bills(board)
        self.assertIn("Proposición de Ley de acoso escolar", page)
        self.assertNotIn("Proyecto cerrado", page)


if __name__ == "__main__":
    unittest.main()
