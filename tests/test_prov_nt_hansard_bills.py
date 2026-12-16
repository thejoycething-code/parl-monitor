"""Northwest Territories bills, readings and sponsors from the words of the
motions in Hansard (src/ingest/prov_nt_hansard_bills.py)."""

import json
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import prov_store as ps  # noqa: E402
from src.ingest import prov_nt_hansard_bills as hb  # noqa: E402
from tools import nt_hansard_bills as tool  # noqa: E402

DAY = """Notices of Motion for First Reading of Bills
BILL 32: AN ACT TO AMEND THE PHARMACY ACT
HON. GLEN ABERNETHY: Thank you, Mr. Speaker. I give notice that on Friday, June 6, 2014, I'll move that Bill 32,
An Act to Amend the Pharmacy Act, be read for the first time.
MR. SPEAKER: Thank you. First reading of bills.
BILL 29: HUMAN TISSUE DONATION ACT
HON. GLEN ABERNETHY: Thank you, Mr. Speaker. I move, seconded by the honourable Member for Tu Nedhe, that Bill 29,
Human Tissue Donat ion Act, be read for the first time. Thank you.
MR. SPEAKER: Bill 29 has had first reading and is ready for second reading.
---Carried
BILL 8: WRITE-OFF OF DEBTS ACT, 2013-2014
HON. BOB MCLEOD: I move, seconded by the honourable Member for Great Slave, that Bill 8, Write-off of Debts Act,
2013 -2014, be read for the third time.
MR. SPEAKER: The motion is defeated.
---Defeated
MR. DOLYNNY: I move, seconded by the honourable Member for Great Slave, that Bill 9, Lost Act, be read for the second time.
"""


def test_readings_movers_and_answers():
    assert hb.heard(DAY) == [
        ("29", "Human Tissue Donat ion Act", "First Reading", "passed", "Hon. Glen Abernethy"),
        ("8", "Write-off of Debts Act, 2013-2014", "Third Reading", "defeated", "Hon. Bob McLeod")]


def test_names_as_printed():
    assert [hb._name(x) for x in ("HON. VINCE McKAY", "HON. R.J. SIMPSON", "MR. O'REILLY", "Hon. Bob McLeod")] == [
        "Hon. Vince McKay", "Hon. R.J. Simpson", "Mr. O'Reilly", "Hon. Bob McLeod"]


def line(number, title, stage, who=None):
    return (number, title, stage, "passed", who)


def test_spelling_and_sponsor():
    got = hb.collate([
        (17, 5, "2014-06-04", [line("29", "Human Tissue Donat ion Act", "First Reading", "Hon. Glen Aber Nethy")]),
        (17, 5, "2014-06-05", [line("29", "Human Tissue Donation Act", "Second Reading", "Hon. Tom Beaulieu")]),
        (17, 5, "2014-06-06", [line("30", "Public Service Act", "Second Reading", "Hon. Glen Abernethy"),
                               line("31", "Elections Act", "First Reading", "Hon. Glen Abernethy")])])
    b = got[(17, 5, "29")]
    assert (b["title"], b["sponsor"]) == ("Human Tissue Donation Act", "Hon. Glen Abernethy")
    assert [(s["stage"], s["date"]) for s in b["stages"]] == [("First Reading", "2014-06-04"), ("Second Reading", "2014-06-05")]
    assert got[(17, 5, "30")]["sponsor"] == "Hon. Glen Abernethy"        # first reading never moved on the floor


def test_only_blanks_are_filled():
    conn = sqlite3.connect(":memory:")
    ps.ensure_schema(conn)
    for number, title, stages, sponsor in (("1", "Ombud Act", None, None), ("2", "Forest Act", [{"stage": "First Reading", "date": "2018-02-01"}], "Mr. X"),
                                           ("3", "Wildlife Act", None, None)):
        ps.store_bill(conn, {"bill_key": "nt-18-3/" + number, "prov": "nt", "legislature": 18, "session": 3, "number": number,
                             "title_en": title, "stages": stages, "sponsor": sponsor})
    who = "Hon. Louis Sebert"
    n = tool.store(conn, [(18, 3, "2018-05-01", [
        line("1", "Ombuds Act", "First Reading", who), line("2", "Forest Act", "First Reading", who),
        line("3", "Corrections Act", "First Reading", who), line("4", "Land Act", "First Reading", who)])], log=lambda *_: None)
    assert n == {"new": 1, "staged": 1, "sponsored": 1, "unlike": 1, "agree": 0, "differ": 1}
    rows = {r[0]: (r[1], json.loads(r[2]) if r[2] else None, r[3]) for r in conn.execute("SELECT number, title_en, stages, sponsor FROM prov_bills")}
    assert rows["1"] == ("Ombud Act", [{"stage": "First Reading", "date": "2018-05-01", "status": "passed"}], who)
    assert rows["2"] == ("Forest Act", [{"stage": "First Reading", "date": "2018-02-01"}], "Mr. X")
    assert rows["3"] == ("Wildlife Act", None, None)
    assert rows["4"][0] == "Land Act" and rows["4"][2] == who
