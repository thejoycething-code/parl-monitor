"""The party a federal member held on the day of a speech (tools/ca_speech_party.py)."""

import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tools import ca_speech_party as tool  # noqa: E402


def store(votes, speeches, members=()):
    conn = sqlite3.connect(":memory:")
    conn.executescript("CREATE TABLE ca_divisions (division_key TEXT, date TEXT);"
                       "CREATE TABLE ca_votes (division_key TEXT, person_id TEXT, position TEXT, party TEXT);"
                       "CREATE TABLE ca_members (person_id TEXT, party TEXT, as_of TEXT);"
                       "CREATE TABLE ca_speeches (speech_id TEXT, person_id TEXT, date TEXT, speaker TEXT, party TEXT);")
    for i, (who, date, party) in enumerate(votes):
        conn.execute("INSERT INTO ca_divisions VALUES (?,?)", (str(i), date))
        conn.execute("INSERT INTO ca_votes VALUES (?,?,'Yea',?)", (str(i), who, party))
    conn.executemany("INSERT INTO ca_speeches VALUES (?,?,?,?,?)", speeches)
    conn.executemany("INSERT INTO ca_members VALUES (?,?,?)", members)
    return conn


def parties(conn):
    tool.fill(conn, log=lambda *_: None)
    return dict(conn.execute("SELECT speech_id, party FROM ca_speeches"))


VOTES = [("1", "2017-03-01T18:00:00", "Liberal"), ("1", "2018-10-01T18:00:00", "Conservative"),
         ("2", "2017-03-01", "NDP"), ("2", "2022-03-01", "NDP"), ("9", "2022-06-01", "PSG")]


def test_both_sides_must_agree():
    got = parties(store(VOTES, [
        ("before", "1", "2016-02-01", "Ms. A", None), ("between", "1", "2018-01-01", "Ms. A", None),
        ("after", "1", "2019-02-01", "Ms. A", None), ("day", "1", "2018-10-01", "Ms. A", None),
        ("same", "2", "2020-02-01", "Mr. B", None)]))
    assert got == {"before": "Liberal", "between": None, "after": "Conservative", "day": "Conservative", "same": "NDP"}


def test_one_side_never_crosses_an_election():
    got = parties(store(VOTES, [("next", "1", "2020-02-01", "Ms. A", None), ("gone", "3", "2017-02-01", "Mr. C", None),
                                ("who", None, "2017-02-01", "Mr. D", None)],
                        members=[("3", "Liberal", "2024-05-01")]))
    assert got == {"next": None, "gone": None, "who": None}


def test_a_printed_label_is_evidence_and_a_filled_row_is_not():
    conn = store(VOTES, [("label", "1", "2018-06-01", "Ms. A (Riding, CPC)", "Conservative"),
                         ("july", "1", "2018-07-01", "Ms. A", None), ("may", "1", "2018-05-01", "Ms. A", None)])
    assert parties(conn) == {"label": "Conservative", "july": "Conservative", "may": None}
    assert parties(conn)["may"] is None
    assert "2018-07-01" not in tool.DayParty(conn).seen["1"]


def test_a_province_is_no_party_and_a_stored_party_stands():
    got = parties(store(VOTES, [("bad", "9", "2022-06-16", "Hon. K (Senator, Nova Scotia, Lib.)", "Nova Scotia"),
                                ("kept", "2", "2017-03-01", "Mr. B", "Liberal")]))
    assert got == {"bad": "PSG", "kept": "Liberal"}


def test_the_weekly_and_the_backfill_run_it():
    for path in ("jobs/ca-weekly.sh", "jobs/ca-backfill.sh", ".github/workflows/ca-weekly.yml"):
        with open(os.path.join(ROOT, path), encoding="utf-8") as fh:
            assert "tools/ca_speech_party.py" in fh.read()
