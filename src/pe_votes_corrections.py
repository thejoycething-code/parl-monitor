"""Peru: stored positions put right from the scanned sheet (15 December 2026).

A vote that adds up is never read again, so a wrong or missing member in one
needs its own way in. 26 votes of 2011-2015 that added up only because the
presiding member was counted as 'no response' were read again, and every row
below was then checked by eye on its sheet. They are a list, not a rule
(pe_votes_corrections.tsv):

  position  the member is stored at `was`; the sheet prints `now`
  add       the member is on the sheet, at `now`, and not in the stored vote
  link      the stored name is this member's, whose key it lacked

Nothing is deleted. A vote's changes are made together, and only if the vote is
still as listed and its members then give the sheet's printed SI, NO,
abstentions and no-responses exactly. Each change leaves a line in
pe_votes_corrections with what stood before; `restore` goes back by it.

SHEETS (pe_votes_sheets.tsv) are votes the reader could not make add up, stored
as totals alone, whose scan a person can read whole: four of October to December
2011 on subjects the Monitor follows (the femicide law twice, paternity suits,
the censure of the Minister for Women). Every member was read by eye; the eight
printed totals and the six parties' subtotals all come out exactly, and on
three of the four each name was compared with the reader's own reading too. One is stored only while its
record has no member's vote.
"""

import csv
import json
import os

LIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pe_votes_corrections.tsv")
SHEETS = os.path.join(os.path.dirname(LIST), "pe_votes_sheets.tsv")
# What each sheet prints: SI, NO, ABST, SR, AUS, LO, LE, SUS; and its time.
PRINTED = {
    "congreso/sicr-2011-10-13-1230-p3": ((27, 51, 14, 0, 12, 21, 3, 1), "12:30"),
    "congreso/sicr-2011-11-30-1920-p8": ((100, 0, 0, 2, 12, 7, 7, 1), "19:20"),
    "congreso/sicr-2011-12-01-0000-p13": ((81, 4, 7, 12, 13, 7, 5, 0), "16:23"),
    "congreso/sicr-2011-12-01-1540-p9": ((22, 63, 4, 4, 24, 7, 5, 0), "15:40")}
CODES = ("SI", "NO", "ABST", "SR", "AUS", "LO", "LE", "SUS")
HELD = ("yes", "no", "abstain", "no_answer", "absent", "on_leave", "time", "counts_match")
SHEET_SCHEMA = """CREATE TABLE IF NOT EXISTS pe_votes_sheets (
    division_key TEXT PRIMARY KEY,
    was          TEXT,               -- JSON: the record's totals, time and counts_match before
    members      INTEGER,            -- rows added
    corrected_on TEXT
) WITHOUT ROWID"""
SCHEMA = """CREATE TABLE IF NOT EXISTS pe_votes_corrections (
    division_key TEXT NOT NULL,
    name_raw     TEXT NOT NULL,
    change       TEXT NOT NULL,      -- position / add / link
    was          TEXT,               -- the position before; NULL: the member was not there
    was_key      TEXT,
    was_inferred INTEGER,
    now          TEXT,
    now_key      TEXT,
    corrected_on TEXT,
    PRIMARY KEY (division_key, name_raw, change)
) WITHOUT ROWID"""


def wanted():
    """{division_key: [row, ...]} of the list."""
    out = {}
    with open(LIST, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            out.setdefault(r["division_key"], []).append(r)
    return out


def _fits(conn, key):
    """The members' positions give the printed totals that were read."""
    printed = conn.execute("SELECT yes, no, abstain, no_answer FROM pe_divisions WHERE division_key=?",
                           (key,)).fetchone()
    tally = dict(tuple(r) for r in conn.execute(
        "SELECT position, COUNT(*) FROM pe_votes WHERE division_key=? GROUP BY position", (key,)))
    return bool(printed) and all(n is None or n == tally.get(p, 0)
                                 for n, p in zip(tuple(printed), ("SI", "NO", "ABST", "SR")))


def _one(conn, r, today):
    """Make one change; False when the stored vote is not as listed."""
    k, mk = r["division_key"], r["member_key"]
    held = [tuple(x) for x in conn.execute(
        "SELECT name_raw, position, member_key, inferred FROM pe_votes WHERE division_key=? AND "
        "(member_key=? OR name_raw=?)", (k, mk, r["name_raw"]))]
    if r["change"] == "add":
        if held:
            return False
        name, old = r["name_raw"], (None, None, None)
        conn.execute("INSERT INTO pe_votes (division_key, name_raw, member_key, bancada, position, inferred) "
                     "VALUES (?,?,?,?,?,0)", (k, name, mk, r["bancada"], r["now"]))
    else:
        if len(held) != 1:
            return False
        name, old = held[0][0], held[0][1:]
        if r["change"] == "position":
            if old[0] != r["was"]:
                return False
            conn.execute("UPDATE pe_votes SET position=?, inferred=0 WHERE division_key=? AND name_raw=?",
                         (r["now"], k, name))
        else:
            if old[0] != r["now"] or old[1] is not None:
                return False
            conn.execute("UPDATE pe_votes SET member_key=? WHERE division_key=? AND name_raw=?", (mk, k, name))
    conn.execute("INSERT OR REPLACE INTO pe_votes_corrections VALUES (?,?,?,?,?,?,?,?,?)",
                 (k, name, r["change"]) + tuple(old) + (r["now"], mk, today))
    return True


def sheets():
    """{division_key: [(name_raw, member_key, bancada, position), ...]}."""
    with open(SHEETS, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    return {k: [(r["name_raw"], r["member_key"], r["bancada"], r[k]) for r in rows] for k in PRINTED}


def store_sheets(conn, today, dry_run=False):
    """(votes stored whole, [votes left and why])."""
    conn.execute(SHEET_SCHEMA)
    conn.commit()
    stored, left = 0, []
    for key, rows in sheets().items():
        printed, time = PRINTED[key]
        was = conn.execute("SELECT {0} FROM pe_divisions WHERE division_key=?".format(", ".join(HELD)), (key,)).fetchone()
        tally = [sum(1 for r in rows if r[3] == c) for c in CODES]
        if was is None or was[-1] or conn.execute("SELECT 1 FROM pe_votes WHERE division_key=? LIMIT 1", (key,)).fetchone():
            left.append((key, "not as listed"))
            continue
        if tuple(tally) != printed or sum(printed) + 1 != len({r[1] for r in rows}):
            left.append((key, "would not give the printed totals"))
            continue
        stored += 1
        if dry_run:
            continue
        conn.execute("INSERT INTO pe_votes_sheets VALUES (?,?,?,?)",
                     (key, json.dumps(dict(zip(HELD, tuple(was)))), len(rows), today))
        conn.executemany("INSERT INTO pe_votes (division_key, name_raw, member_key, bancada, position, inferred) "
                         "VALUES (?,?,?,?,?,0)", [(key,) + r for r in rows])
        conn.execute("UPDATE pe_divisions SET {0} WHERE division_key=?".format(", ".join(h + "=?" for h in HELD)),
                     printed[:5] + (printed[5] + printed[6], time, 1, key))
    conn.commit()
    return stored, left


def restore_sheets(conn):
    """The records as they stood, totals alone; returns how many. The members'
    votes stand whole in the list and can be stored again."""
    conn.execute(SHEET_SCHEMA)
    rows = [tuple(r) for r in conn.execute("SELECT division_key, was FROM pe_votes_sheets")]
    for key, was in rows:
        conn.execute("DELETE FROM pe_votes WHERE division_key=?", (key,))
        conn.execute("UPDATE pe_divisions SET {0} WHERE division_key=?".format(", ".join(h + "=?" for h in HELD)),
                     tuple(json.loads(was)[h] for h in HELD) + (key,))
    conn.execute("DELETE FROM pe_votes_sheets")
    conn.commit()
    return len(rows)


def apply(conn, today, dry_run=False):
    """(changes made, votes changed, [votes left as they were and why])."""
    conn.execute(SCHEMA)
    conn.commit()
    made = votes = 0
    left = []
    for key, rows in wanted().items():
        if conn.execute("SELECT 1 FROM pe_votes_corrections WHERE division_key=?", (key,)).fetchone():
            left.append((key, "already corrected"))
            continue
        conn.execute("SAVEPOINT one")
        as_listed = all(_one(conn, r, today) for r in rows)
        ok = as_listed and _fits(conn, key)
        if not ok or dry_run:
            conn.execute("ROLLBACK TO one")
        conn.execute("RELEASE one")
        if ok:
            made, votes = made + len(rows), votes + 1
        else:
            left.append((key, "would not give the printed totals" if as_listed else "not as listed"))
    conn.commit()
    return made, votes, left


def restore(conn):
    """Put every corrected row back as it was, by the ledger; returns how many.
    A row that was added goes: it stands whole in the list and can be added again."""
    conn.execute(SCHEMA)
    rows = [tuple(r) for r in conn.execute("SELECT * FROM pe_votes_corrections")]
    for k, name, change, was, was_key, was_inferred, _now, _key, _on in rows:
        if change == "add":
            conn.execute("DELETE FROM pe_votes WHERE division_key=? AND name_raw=?", (k, name))
        else:
            conn.execute("UPDATE pe_votes SET position=?, member_key=?, inferred=? WHERE division_key=? AND name_raw=?",
                         (was, was_key, was_inferred, k, name))
    conn.execute("DELETE FROM pe_votes_corrections")
    conn.commit()
    return len(rows)
