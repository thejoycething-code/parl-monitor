"""Prince Edward Island's bills from the Clerk's words in Hansard, and two
slips found with them: a Manitoba question that leaves out the word Bill, and
a Commons member flagged both Paired and Nay."""

import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import prov_named_bill, prov_store as ps  # noqa: E402
from src.ingest import prov_pe_hansard_bills as hb  # noqa: E402
from tools import ca_rollcalls, pe_hansard_bills as tool  # noqa: E402

OLD = """Speaker: Shall it carry? Carried.
Clerk: An Act to Amend the Police Act, Bill No. 114, read a first time.
Speaker: The hon. Member.
Clerk: Order No. 18, An Act to Amend the Climate Leadership Act, Bill No.
=====PAGE
60, ordered for second reading.
Clerk: That the bill be read a second time.
Clerk: Intimate Images Protection Act, Bill No.118, read a second time.
Speaker: Carried."""
NEW = """Clerk: Order No. 2, An Act to Amend the Health Information Act, Bill No. 3, ordered for third reading.
Speaker: Shall it carry? Carried.
Clerk: Bill No. 3, An Act to Amend the Health Information Act, read a third time.
Speaker: The hon. Member."""


def test_both_orders_of_the_clerks_words():
    assert hb.heard(OLD) == [
        ("114", "An Act to Amend the Police Act", "First Reading"),
        ("60", "An Act to Amend the Climate Leadership Act", None),
        ("118", "Intimate Images Protection Act", "Second Reading")]
    assert hb.heard(NEW) == [("3", "An Act to Amend the Health Information Act", None),
                             ("3", "An Act to Amend the Health Information Act", "Third Reading")]


def test_a_misread_number_is_dropped_and_readings_gathered():
    police = "An Act to Amend the Police Act"
    got = hb.collate([(66, 2, "2021-05-12", [("14", police, "Second Reading")]),
                      (66, 2, "2021-05-11", [("114", police, "First Reading")]),
                      (66, 2, "2021-05-13", [("114", police, "Third Reading")])])
    assert list(got) == [(66, 2, "114")]
    assert [(s["stage"], s["date"]) for s in got[(66, 2, "114")]["stages"]] == [
        ("First Reading", "2021-05-11"), ("Third Reading", "2021-05-13")]


def test_held_bills_are_left_alone():
    conn = sqlite3.connect(":memory:")
    ps.ensure_schema(conn)
    ps.store_bill(conn, {"bill_key": "pe-65-3/114", "prov": "pe", "legislature": 65, "session": 3, "number": "114",
                         "title_en": "Plastic Bag Reduction Act"})
    days = [(65, 3, "2018-06-05", [("114", "Plastic Bags Reduction Act", "Second Reading"),
                                   ("144", "Plastic Bag Reduction Act", "Third Reading"),
                                   ("55", "An Act to Amend the Judicature Act", "First Reading")])]
    assert tool.store(conn, days, log=lambda *_: None) == (1, 0, 1)
    assert conn.execute("SELECT number, title_en, latest_stage FROM prov_bills ORDER BY number").fetchall() == [
        ("114", "Plastic Bag Reduction Act", None), ("55", "An Act to Amend the Judicature Act", "First Reading")]


def test_manitoba_question_without_the_word_bill():
    q = "Mr. EWASKO moved: THAT (No. 211) – The Personal Information Protection Act, be now read a Third Time and passed."
    assert prov_named_bill.manitoba(q, "Third Reading") == ("211", "Third Reading")


def test_a_paired_member_takes_a_side_only_when_the_printed_count_needs_it():
    def people():
        return [{"position": "Yea", "shown": "Yea"}, {"position": "Nay", "shown": "Nay"},
                {"position": "Paired", "shown": "Nay"}, {"position": "Paired", "shown": "Paired"}]
    assert [p["position"] for p in ca_rollcalls.settle_paired(people(), 1, 2)] == ["Yea", "Nay", "Nay", "Paired"]
    assert [p["position"] for p in ca_rollcalls.settle_paired(people(), 1, 1)] == ["Yea", "Nay", "Paired", "Paired"]
