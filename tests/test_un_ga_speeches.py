"""UN General Assembly verbatim records split by speaker (18 December 2026)."""

import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db  # noqa: E402
from src.ingest import un_pv  # noqa: E402
import un_ga_speeches as ug  # noqa: E402

RECORD = """United Nations A/77/PV.55
General Assembly
55th plenary meeting
Friday, 16 December 2022, 3 p.m.
Agenda item 3 ( continued )
Credentials of representatives
The President: The Assembly has before it a draft
resolution. Mr. President, I note nothing.
Mrs. Rodrigues-Birkett (Guyana): On behalf
of the Credentials Committee, I have the honour to introduce the report.
Mr. Kuzmin (Russian Federation) (spoke in
Russian): We cannot accept any reference to safe abortion in this text.
The President (spoke in French): I thank the speaker.
"""


def test_speakers_states_date_and_agenda():
    assert un_pv.meeting_date(RECORD) == "2022-12-16"
    got = un_pv.speeches(RECORD)
    assert [(s[1], s[2], s[3]) for s in got] == [
        ("The President", None, "3"), ("Mrs. Rodrigues-Birkett", "Guyana", "3"),
        ("Mr. Kuzmin", "Russian Federation", "3"), ("The President", None, "3")]
    assert got[2][4] == "We cannot accept any reference to safe abortion in this text."


def test_only_state_speeches_on_our_ground_are_stored():
    conn = db.init_db(sqlite3.connect(":memory:"))
    read, stored, gaps = ug.run(conn, None, [77], "2026-12-18", max_n=8, log=lambda *a: None,
                                text_of=lambda s: RECORD if s == "A/77/PV.1" else "")
    assert (read, stored, gaps) == (1, 1, [])
    row = conn.execute("SELECT speech_id, state, date FROM un_speeches").fetchone()
    assert row == ("A/77/PV.1#3", "Russian Federation", "2022-12-16")


SUMMARY = """Third Committee
Summary record of the 20th meeting
Held at Headquarters, New York, on Friday, 14 October 2022, at 3 p.m.
Agenda item 68: Promotion and protection of human rights (continued)
5. The Chair said that the Committee would continue its dialogue.
6. Mr. Pérez Ayestarán (Bolivarian Republic of
Venezuela) said that sanctions had a lethal impact.
7. Unilateral coercive measures constituted an attack.
8. Ms. Szelivanov (Repre sentative of the European Union, in its capacity as observer) said that
the Union supported safe abortion.
9. Mr. Kuzmenkov (Russian Federation) said that safe abortion was not a human right.
44. Mr. Blanco Conde (Dominican Republic) took the
Chair.
45. Ms. Khan (Special Rapporteur on the promotion and protection of the right to freedom of opinion
and expression), introducing her report, said that abortion was mentioned.
"""


def test_summary_record_split_by_numbered_paragraphs():
    assert un_pv.meeting_date(SUMMARY) == "2022-10-14"
    got = un_pv.summary_speeches(SUMMARY)
    assert [(s[1], s[2], s[3]) for s in got] == [
        ("The Chair", None, "68"), ("Mr. Pérez Ayestarán", "Bolivarian Republic of Venezuela", "68"),
        ("Ms. Szelivanov", None, "68"), ("Mr. Kuzmenkov", "Russian Federation", "68"),
        ("Mr. Blanco Conde", None, "68"), ("Ms. Khan", None, "68")]
    # A speaker's later paragraphs stay with them.
    assert "7. Unilateral coercive measures" in got[1][4]


def test_third_committee_stores_states_only():
    conn = db.init_db(sqlite3.connect(":memory:"))
    read, stored, gaps = ug.run(conn, None, [77], "2026-12-18", max_n=8, log=lambda *a: None,
                                body="third",
                                text_of=lambda s: SUMMARY if s == "A/C.3/77/SR.1" else "")
    assert (read, stored, gaps) == (1, 1, [])
    row = conn.execute("SELECT speech_id, body, state FROM un_speeches").fetchone()
    assert row == ("A/C.3/77/SR.1#4", "Third Committee", "Russian Federation")


COUNCIL = """United Nations S/PV.6302
Security Council
Sixty-fifth year
6302nd meeting
Tuesday, 27 April 2010, 10 a.m.
 The President : I give the floor to the representative of the United Kingdom.
 Sir Mark Lyall Grant (United Kingdom): We cannot accept any reference to safe abortion in this text.
"""


def test_council_reads_meetings_by_number_from_2010():
    conn = db.init_db(sqlite3.connect(":memory:"))
    asked = []

    def text_of(symbol):
        asked.append(symbol)
        if symbol == "S/PV.6302":
            return COUNCIL
        if symbol == "S/PV.6303":
            return COUNCIL.replace("27 April 2010", "15 December 2009")   # before 2010: not kept
        return ""
    read, stored, gaps = ug.run(conn, None, [63], "2026-12-18", log=lambda *a: None, text_of=text_of,
                                body="council")
    assert asked[0] == "S/PV.6300" and "S/PV.6322" in asked          # closed meetings leave holes
    assert (read, stored) == (2, 1)
    assert conn.execute("SELECT speech_id, body, state, speaker FROM un_speeches").fetchall() == [
        ("S/PV.6302#2", "Security Council", "United Kingdom", "Sir Mark Lyall Grant")]
