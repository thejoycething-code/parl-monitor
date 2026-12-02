"""Observatory: findings counted twice, withheld when the counts disagree."""

import datetime
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import observatory


def store():
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
        CREATE TABLE members (id INTEGER PRIMARY KEY, name TEXT, party TEXT, seat TEXT, house TEXT,
                              current_mp INTEGER, since TEXT, list_as TEXT, current_peer INTEGER);
        CREATE TABLE mp_events (member_id INTEGER, date TEXT, kind TEXT, ref TEXT, line TEXT,
                                areas TEXT, excerpt TEXT);
        CREATE TABLE edm_signatures (edm_id INTEGER, edition TEXT, count INTEGER);
        CREATE TABLE edms (id INTEGER PRIMARY KEY, title TEXT, areas TEXT);
    """)
    # 20 Labour MPs, 12 Conservatives, one Independent.
    for i in range(1, 21):
        conn.execute("INSERT INTO members VALUES (?,?,?,?,?,1,'','',0)",
                     (i, "Lab %d" % i, "Labour (Co-op)" if i == 1 else "Labour", "", "Commons"))
    for i in range(21, 33):
        conn.execute("INSERT INTO members VALUES (?,?,?,?,?,1,'','',0)",
                     (i, "Con %d" % i, "Conservative", "", "Commons"))
    conn.execute("INSERT INTO members VALUES (40,'Ind','Independent','','Commons',1,'','',0)")

    def vote(mid, div, side, area, date="2025-06-20", title="Test Bill: Third Reading"):
        conn.execute("INSERT INTO mp_events VALUES (?,?,?,?,?,?,NULL)",
                     (mid, date, "vote", "div:c%d:%s" % (div, side),
                      "Voted %s: %s" % (side.title(), title), "[%d]" % area))

    # Division 1, area 2: Labour 14 aye / 6 no (30% rebel), Conservatives all no.
    for i in range(1, 21):
        vote(i, 1, "aye" if i <= 14 else "no", 2)
    for i in range(21, 33):
        vote(i, 1, "no", 2)
    vote(40, 1, "aye", 2)
    # Member 21 in both lobbies on division 2: an abstention, on neither side.
    for i in range(1, 21):
        vote(i, 2, "aye", 1, title="Crime Bill: New Clause 1")
    for i in range(21, 33):
        vote(i, 2, "no", 1, title="Crime Bill: New Clause 1")
    vote(21, 2, "aye", 1, title="Crime Bill: New Clause 1")
    # Debate and questions.
    conn.execute("INSERT INTO mp_events VALUES (1,'2025-03-01','pq','pq:1','Q','[2]',NULL)")
    conn.execute("INSERT INTO mp_events VALUES (1,'2025-04-01','debate','h:1','Spoke','[2]',NULL)")
    conn.execute("INSERT INTO mp_events VALUES (2,'2025-03-01','pq','pq:2','Q','[2]',NULL)")
    conn.execute("INSERT INTO mp_events VALUES (3,'2026-06-01','debate','h:2','Spoke','[2, 1]',NULL)")
    conn.execute("INSERT INTO mp_events VALUES (3,'2025-01-01','debate','h:3','Spoke','[99]',NULL)")
    conn.executemany("INSERT INTO edm_signatures VALUES (?,?,?)",
                     [(7, "2026-11-02", 10), (7, "2026-11-30", 14), (8, "2026-11-02", 5),
                      (8, "2026-11-30", 5)])
    conn.execute("INSERT INTO edms VALUES (7, 'Hospice funding', '[2]')")
    return conn


class ObservatoryTest(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        self.members = observatory._member_index(self.conn)

    def test_labour_coop_counts_as_labour(self):
        self.assertEqual(self.members[1]["party"], "Labour")

    def test_conscience_split_and_largest_rebellion(self):
        f = observatory.conscience_issues(self.conn, self.members)
        rows = {r["area"]: r for r in f["rows"]}
        self.assertEqual(rows["Assisted dying"]["split"], 1)
        self.assertEqual(rows["Assisted dying"]["largest_rebellion_pct"], 30)
        self.assertEqual(rows["Assisted dying"]["largest_rebellion_party"], "Labour")
        # The both-lobbies abstention leaves the Conservatives united on division 2.
        self.assertEqual(rows["Abortion"]["split"], 0)
        self.assertEqual(f["check"][0], f["check"][1])

    def test_independents_never_count_as_a_split_party(self):
        f = observatory.conscience_issues(self.conn, self.members)
        self.assertNotIn("Independent", " ".join(f["lines"]))

    def test_questions_to_speeches(self):
        f = observatory.questions_to_speeches(self.conn, self.members)
        row = [r for r in f["rows"] if r["area"] == "Assisted dying"][0]
        self.assertEqual((row["askers"], row["then_spoke"]), (2, 1))
        self.assertEqual(f["check"][0], f["check"][1])

    def test_votes_without_voice_threshold_follows_division_count(self):
        f = observatory.votes_without_voice(self.conn, self.members)
        rows = {r["area"]: r for r in f["rows"]}
        # Area 2 had one division, so one vote qualifies; members 1, 2 and 3 have a voice.
        self.assertEqual(rows["Assisted dying"]["regular_voters"], 33)
        self.assertEqual(rows["Assisted dying"]["never_spoke_or_asked"], 30)
        self.assertEqual(f["check"][0], f["check"][1])

    def test_rows_carry_the_area_number(self):
        # The Breakfast Briefing tags stories by area number, not name (02.12.2026).
        result = observatory.run(self.conn, today=datetime.date(2026, 12, 2))
        for f in result["published"]:
            for r in f["rows"]:
                if "area" in r:
                    self.assertIn(r["area_id"], observatory.UK_AREAS)

    def test_unknown_area_tags_are_ignored(self):
        f = observatory.issue_carriers(self.conn, self.members)
        self.assertEqual(sum(r["contributions"] for r in f["rows"]), 3)
        self.assertEqual(f["check"][0], f["check"][1])

    def test_rising_issues(self):
        f = observatory.rising_issues(self.conn, self.members, today=datetime.date(2026, 12, 2))
        rows = {r["area"]: r for r in f["rows"]}
        self.assertEqual(rows["Assisted dying"]["last_12m"], 1)
        self.assertEqual(rows["Assisted dying"]["prior_12m"], 3)

    def test_edm_momentum(self):
        f = observatory.edm_momentum(self.conn, self.members)
        self.assertEqual(f["check"], (4, 4))
        self.assertIn("Hospice funding", f["lines"][1])

    def test_disagreeing_counts_are_withheld(self):
        bad = lambda conn, members: {"key": "bad", "title": "Bad", "method": "",
                                     "lines": ["x"], "rows": [], "check": (1, 2)}
        saved = observatory.FINDINGS
        observatory.FINDINGS = (bad,)
        try:
            result = observatory.run(self.conn, today=datetime.date(2026, 12, 2))
        finally:
            observatory.FINDINGS = saved
        self.assertEqual(result["published"], [])
        self.assertEqual(result["withheld"][0]["key"], "bad")
        self.assertIn("Withheld", observatory.to_markdown(result))

    def test_full_run_publishes_everything_on_a_consistent_store(self):
        result = observatory.run(self.conn, today=datetime.date(2026, 12, 2))
        self.assertEqual(result["withheld"], [])
        md = observatory.to_markdown(result)
        self.assertNotIn("—", md)          # no em dashes in rendered output


if __name__ == "__main__":
    unittest.main()
