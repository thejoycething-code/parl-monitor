"""Wyoming roll calls re-read from the Legislature (tools/us_states_wy_votes.py). No network."""

import json
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db  # noqa: E402
import us_states_wy_votes as wy  # noqa: E402

ROSTER = [{"firstName": f, "lastName": l, "name": "{0} {1}".format(f, l)} for f, l in (
    ("Lloyd", "Larsen"), ("J.T.", "Larson"), ("Dan", "Zwonitzer"), ("Dave", "Zwonitzer"), ("Donald", "Burkhart, Jr"),
    ("Albert", "Sommers"), ("Mike", "Yin"), ("Ken", "Chestek"))]


def test_split_joins_first_names_initials_and_suffixes():
    got = wy.split_names("Larsen, Lloyd, Larson, JT, Zwonitzer, Dan, Zwonitzer, Dave, Burkhart, Jr, Speaker Sommers",
                         ROSTER)
    assert got == ["Lloyd Larsen", "J.T. Larson", "Dan Zwonitzer", "Dave Zwonitzer", "Donald Burkhart, Jr",
                   "Albert Sommers"]
    assert wy.split_names("Zwonitzer", ROSTER) is None          # two of them: not guessed
    assert wy.split_names("Nobody", ROSTER) is None
    assert wy.split_names("", ROSTER) == []
    assert wy.bill_number("HB 148") == "HB0148" and wy.same_day("2025-03-03T17:55:37", "2025-03-04")
    assert not wy.same_day("2025-03-01T10:00:00", "2025-03-04")


class Client:
    def __init__(self):
        self.asked = []

    def get_text(self, url, feed, slug, **kw):
        self.asked.append(url)
        if "/legislator/" in url:
            return json.dumps(ROSTER)
        return json.dumps({"rollCalls": [
            {"chamber": "H", "voteDate": "2024-03-04T18:00:00", "yesVotesCount": 6, "noVotesCount": 2,
             "yesVotes": "Larsen, Lloyd, Larson, JT, Zwonitzer, Dan, Zwonitzer, Dave, Burkhart, Jr, Speaker Sommers",
             "noVotes": "Yin, Chestek", "absentVotes": "", "excusedVotes": "", "conflictVotes": ""}]})


def test_run_rewrites_an_overrun_roll_call_with_the_legislatures_names():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.execute("INSERT INTO uss_bills (bill_id, bill_key, state, session, identifier, title, triage_score) "
                 "VALUES ('b', 'WY/2024/HB148', 'wy', '2024', 'HB 148', 'T', 3)")
    conn.execute("INSERT INTO uss_votes (vote_id, bill_id, state, session, date, motion, chamber, yes, no, other, "
                 "positions, positions_ok) VALUES ('v', 'b', 'wy', '2024', '2024-03-05', 'H Concur', 'lower', 6, 2, 0, "
                 "10, 0)")
    for i, n in enumerate(["Larsen", "Lloyd", "Larson", "JT", "Zwonitzer", "Dan", "Zwonitzer", "Dave", "Yin",
                           "Chestek"]):
        conn.execute("INSERT INTO uss_vote_people (vote_id, seq, voter_name, person_id, option) VALUES "
                     "('v', ?, ?, NULL, 'yes')", (i, n))
    stats = wy.run(conn, Client(), log=lambda *a: None)
    assert stats["stored"] == 1 and stats["gaps"] == 0
    assert conn.execute("SELECT positions, positions_ok FROM uss_votes WHERE vote_id='v'").fetchone() == (8, 1)
    names = [r[0] for r in conn.execute("SELECT voter_name FROM uss_vote_people WHERE vote_id='v' ORDER BY seq")]
    assert names[0] == "Lloyd Larsen" and names[-1] == "Ken Chestek" and len(names) == 8
