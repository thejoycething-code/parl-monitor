"""Montana roll calls named from the Legislature's vote sheets (tools/us_states_mt_votes.py). No network."""

import json
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db  # noqa: E402
import us_states_mt_votes as mt  # noqa: E402

ROSTER = {"content": [
    {"chamber": {"houseCode": "H"}, "lawEntity": {"firstName": f, "lastName": l},
     "position": {"description": p} if p else None}
    for f, l, p in (("Kim", "Abbott", ""), ("Casey", "Knudsen", ""), ("Rhonda", "Knudsen", ""),
                    ("Matt", "Regier", "Speaker"), ("Amy", "Regier", ""), ("Tyson", "Running Wolf", ""),
                    ("Brandon", "Ler", ""))]}

FLOOR = """                                MONTANA HOUSE OF REPRESENTATIVES
                                      VOTE TABULATION
DATE: April 13, 2023                                                     SEQ. NO: 2145
                               AYES      NOES         EXCUSED   ABSENT
                                 4        2               0        0

                                                PASSED
    N Abbott           Y       Knudsen R          Y     Running Wolf
    N Knudsen C        Y       Regier A           Y     Mr. Speaker

IN THE CHAIR: Mr. Speaker
"""

COMMITTEE = """  HOUSE COMMITTEE ON (H) JUDICIARY
Rep. Ler made a Motion that SB 154 Be Amended
               YEAS \u2013 2 NAYS - 1
  Y    Ler, Brandon
  N    Abbott, Kim
  Y    Knudsen, Rhonda

Rep. Ler made a Motion that SB 154 Be Concurred In
               YEAS \u2013 2 NAYS - 2
  Y    Ler, Brandon
  N    Abbott, Kim; by proxy
  N    Knudsen, Casey
  Y    Regier, Amy
       Running Wolf, Tyson
"""


def test_floor_and_committee_sheets_name_roster_members():
    roster = mt.roster_rows(ROSTER)
    rows, tally = mt.parse_floor(FLOOR)
    assert tally == (4, 2) and len(rows) == 6
    names = {mt.floor_member(label, roster, "H"): o for label, o in rows}
    assert names == {"Kim Abbott": "no", "Rhonda Knudsen": "yes", "Tyson Running Wolf": "yes",
                     "Casey Knudsen": "no", "Amy Regier": "yes", "Matt Regier": "yes"}
    assert mt.floor_member("Knudsen", roster, "H") is None      # two Knudsens: not guessed
    assert mt.floor_member("Green", roster, "H") == "Green"     # off the roster: kept as printed, never linked
    blocks = mt.parse_committee(COMMITTEE)
    assert [b[0] for b in blocks] == [(2, 1), (2, 2)]
    got = mt.people_committee(blocks, {"yes": 2, "no": 2}, roster, "H")
    assert got == [("Brandon Ler", "yes"), ("Kim Abbott", "no"), ("Casey Knudsen", "no"), ("Amy Regier", "yes"),
                   ("Tyson Running Wolf", "other")]
    assert mt.people_committee(blocks, {"yes": 3, "no": 0}, roster, "H") is None
    assert mt.legislature("20231") == 68 and mt.near_days("2023-03-01") == ("2023-02-28", "2023-03-02")


class Client:
    def __init__(self):
        self.asked = []

    def get_json(self, url, feed, slug):
        self.asked.append(url)
        if "legislators/findBySession" in url:
            return ROSTER
        if "/archive/v1/bills/" in url:
            return {"billType": "SB", "billNumber": 154, "billActions": [
                {"date": "2023-04-13T16:17:00", "voteSeq": "H2145", "yesVotes": "4", "noVotes": "2",
                 "actionType": {"description": "(H) 3rd Reading Concurred"}}]}
        if "folders/findByPath" in url:
            assert "68%2F20231%2FBills%2FFloorVotes%2FHouse" in url
            return {"id": 8340}
        if "listByFolderFileName" in url:
            assert "fileName=073.2145.pdf" in url
            return [{"fileName": "073.2145.pdf",
                     "attributes": [{"name": "DocumentLink", "stringValue": "https://docs.legmt.gov/t?1"}]}]
        raise AssertionError(url)

    def post_json(self, url, body, feed, slug):
        assert json.loads(body) == {"date": "04/13/2023"}
        return [{"id": {"legDD": 73, "sessionId": 20231}}]

    def get_bytes(self, url, feed, slug):
        return b"%PDF"


def test_run_names_a_held_floor_vote(monkeypatch):
    monkeypatch.setattr(mt, "_pdftotext", lambda raw: FLOOR)
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.execute("INSERT INTO uss_bills (bill_id, bill_key, state, session, identifier, title, triage_score) "
                 "VALUES ('b', 'MT/2023/SB154', 'mt', '2023', 'SB 154', 'T', 3)")
    conn.execute("INSERT INTO uss_votes (vote_id, bill_id, state, session, date, motion, chamber, yes, no, other, "
                 "url, positions, positions_ok) VALUES ('v', 'b', 'mt', '2023', '2023-04-13', "
                 "'(H) 3rd Reading Concurred', 'lower', 4, 2, 0, 'https://bills.legmt.gov/#/bill/20231/LC0908', 0, 0)")
    stats = mt.run(conn, Client(), log=lambda *a: None)
    assert stats["stored"] == 1 and stats["gaps"] == 0
    assert conn.execute("SELECT positions, positions_ok FROM uss_votes WHERE vote_id='v'").fetchone() == (6, 1)
    assert conn.execute("SELECT COUNT(*) FROM uss_vote_people WHERE vote_id='v' AND option='yes'").fetchone() == (4,)
