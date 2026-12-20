"""Which state roll calls' names are trusted (20 December 2026)."""

import sqlite3

from src import db, us_states_store as uss


def test_exact_tally():
    assert uss.positions_state({"yes": 2, "no": 1}, ["yes", "yes", "no"]) == uss.POS_EXACT


def test_every_yes_and_no_named_other_tallies_differ():
    # Texas: absent counted apart from the printed "other".
    got = uss.positions_state({"yes": 84, "no": 57, "other": 2},
                              ["yes"] * 84 + ["no"] * 57 + ["absent"] * 11 + ["not voting"] * 3)
    assert got == uss.POS_SIDES


def test_one_yes_short_is_trusted():
    # South Carolina: the presiding officer's vote counted but not named.
    got = uss.positions_state({"yes": 20, "no": 76, "other": 28},
                              ["yes"] * 19 + ["no"] * 76 + ["excused"] * 28)
    assert got == uss.POS_ONE_SHORT


def test_more_names_than_tally_or_two_short_is_not():
    assert uss.positions_state({"yes": 28, "no": 33, "other": 1},
                               ["yes"] * 32 + ["no"] * 34 + ["excused"]) == 0
    assert uss.positions_state({"yes": 20, "no": 10}, ["yes"] * 18 + ["no"] * 10) == 0
    assert uss.positions_state({"yes": 20, "no": 10}, []) == 0


def _store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    return conn


def _vote(conn, vid, yes, no, other, names, ok=0):
    conn.execute("INSERT INTO uss_votes (vote_id, bill_id, state, yes, no, other, positions, positions_ok) "
                 "VALUES (?, 'ocd-bill/x', 'sc', ?, ?, ?, ?, ?)", (vid, yes, no, other, len(names), ok))
    for i, o in enumerate(names):
        conn.execute("INSERT INTO uss_vote_people (vote_id, seq, voter_name, option) VALUES (?,?,?,?)",
                     (vid, i, "n{0}".format(i), o))


def test_recheck_raises_only_untrusted_rows():
    conn = _store()
    _vote(conn, "a", 3, 1, 0, ["yes", "yes", "no"])             # one short -> 3
    _vote(conn, "b", 2, 1, 5, ["yes", "yes", "no", "excused"])  # sides named -> 2
    _vote(conn, "c", 2, 1, 0, ["yes", "no", "no", "no"])        # wrong -> stays 0
    _vote(conn, "d", 2, 1, 0, ["yes", "yes", "no"], ok=1)       # left alone
    assert uss.recheck_positions(conn) == {3: 1, 2: 1}
    got = dict(conn.execute("SELECT vote_id, positions_ok FROM uss_votes"))
    assert got == {"a": 3, "b": 2, "c": 0, "d": 1}
    assert uss.recheck_positions(conn) == {}
