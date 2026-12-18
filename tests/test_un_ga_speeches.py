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
