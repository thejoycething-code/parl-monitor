"""The bill a recorded vote names in its own question, where the reader
stored none or the one before it (15 December 2026).

Ontario's Votes and Proceedings of 2010 to 2012 put a reading in one
sentence, "The deferred vote on the motion for Third Reading of Bill 163, An
Act to ..., was carried on the following division", where later years give the
reading a heading of its own; and a first reading put to a division is always
one sentence. Manitoba's print "Bill ( No. 27)" and "Bill (No. 1 1)" with
stray spaces. 73 such votes were stored with no bill, and 15 of Ontario's
under the bill of the item before ("the Bill was accordingly read the second
time ... The question having been put on the motion for Second Reading of
Bill 83").

Only the vote's OWN question counts. A vote to adjourn the debate on a bill,
to set its timetable, or on a report that mentions one is not a vote on the
bill, and stays as it is.
"""

from __future__ import annotations

import json
import re

from src import prov_classify as pc, prov_store as ps

_BILL = r"Bill\s+(Pr\s?\d+|\d+)\b"
_ON_READING = re.compile(r"\b(Second|Third) Reading of " + _BILL, re.I)
_ON_FIRST = re.compile(r"\b" + _BILL + r",(?:(?!\bBill\s+(?:Pr)?\d).)*?\bwas introduced and read the first time"
                       r"(?:\.\s*(?:Carried|Lost))?\s+on the following division", re.I | re.S)
_ON_END = re.compile(r"\b(?:carried|lost|negatived|defeated) o[nf] the following division\W*$", re.I)
# A committee's report of ONE bill, put to a vote at once (four in 2010 and 2011).
_ON_REPORT = re.compile(r"begs to report the following Bill(?: as amended| without amendment)?\s*:\W*" + _BILL +
                        r"(?:(?!\bBill\s+(?:Pr)?\d).)*\. The motion having been put, (?:was|it was) "
                        r"(?:carried|lost) o[nf] the following division\W*$", re.I | re.S)
# After the reading is named, any of these puts another question to the House.
_OTHER_QUESTION = re.compile(
    r"\bmoved\b|\badjourn|\bResolution Number|\bNotice of Motion|\bGovernment Order\b|\ballocation\b|\bclosure\b|"
    r"\bprevious question\b|\bamendment (?:to|was|moved)|\bon the amendment|\bbe amended\b|\baccordingly read\b|"
    r"\bOrdered (?:referred|for)\b|\bdischarged\b|\bwas passed\b|\bdeclared carried\b|\breport\b.{0,40}\badopt|\bBill\s+(?:Pr)?\d", re.I)
_MB_BILL = re.compile(r"\bBill\s*\(\s*No\.\s*(\d(?:\s?\d){0,2})\s*\)", re.I)


# An amendment at report stage names its bill with no "No.": "Mr. SWAN then
# moved: THAT Bill 16 be amended in Clause 18 by ...".
_MB_AMENDMENT = re.compile(r"\bmoved:\s*THAT Bill (\d{1,3}) be amended\b")


def ontario(question):
    """(bill number, stage) the question puts, or None."""
    q = " ".join((question or "").split())
    first = None
    for first in _ON_FIRST.finditer(q):
        pass
    if first and not q[first.end():].strip(" :-.–—"):
        return first.group(1).replace(" ", ""), "First Reading"
    if not _ON_END.search(q):
        return None
    report = _ON_REPORT.search(q)
    if report:
        return report.group(1).replace(" ", ""), "Report Stage"
    last = None
    for last in _ON_READING.finditer(q):
        pass
    if not last:
        return None
    if re.search(r"\b(?:allocation|closure|amendment to the motion)\b[^.]*$", q[:last.start()], re.I):
        return None
    if _OTHER_QUESTION.search(q[last.end():]):
        return None
    return last.group(2).replace(" ", ""), last.group(1).title() + " Reading"


def manitoba_numbers(text):
    """Every "Bill (No. 27)" number in a text, its stray spaces closed up."""
    return [re.sub(r"\s", "", n) for n in _MB_BILL.findall(text or "")]


def manitoba(question, stage):
    """(bill number, stage) of a reading whose question names one bill, or of
    an amendment moved to one, or None."""
    amended = set(_MB_AMENDMENT.findall(question or ""))
    if stage == "Motion" and len(amended) == 1:
        return amended.pop(), "Report Stage"
    numbers = set(manitoba_numbers(question))
    if stage not in ("Second Reading", "Third Reading") or len(numbers) != 1:
        return None
    return numbers.pop(), stage


def unheaded_yukon(conn, log=print, dry_run=False):
    """Yukon's stored votes whose question has no heading of its own, read
    again as prov_yt._question_on now reads them: a bill or stage that only
    the day's earlier business named is taken off, and one the question
    itself names is put on. Each change is logged. Returns the votes changed."""
    from src.ingest import prov_yt as yt
    tax = wl = None
    off = on = 0
    for dkey, leg, sess, question, stage, old, areas in conn.execute(
            "SELECT division_key, legislature, session, question, stage, bill_key, areas FROM prov_divisions "
            "WHERE prov='yt' AND kind='recorded' ORDER BY date, division_key").fetchall():
        if not question or (yt._ITEM.search(question) and old):
            continue
        bills, stages = yt._question_on(question)
        bkey = ps.bill_key("yt", leg, sess, bills[-1]) if bills else None
        now = (stages[-1][0] + " Reading" if stages[-1][0] else stages[-1][1]) if stages else None
        if yt._ITEM.search(question) and not bkey or (bkey, now) == (old, stage):
            continue
        log("  {0}: {1} {2} -> {3} {4}".format(dkey, old, stage, bkey, now))
        off += bool(old and not bkey)
        on += bool(bkey and bkey != old)
        if dry_run:
            continue
        if tax is None:
            tax, wl = pc.load_taxonomy(), pc.load_watchlist("yt")
        b_areas, terms, tier = ps.bill_areas(conn, bkey)
        res = pc.classify(tax, wl, "yt", texts=[question], bill_key=bkey,
                          inherit=pc.Result(b_areas, terms, tier) if b_areas else None)
        conn.execute("UPDATE prov_divisions SET bill_key=?, stage=?, areas=?, matched_terms=?, tier=? WHERE division_key=?",
                     (bkey, now, json.dumps(res.areas or []), json.dumps(res.terms or []), res.tier, dkey))
    log("  yt: {0} vote(s) taken off a bill the question does not name, {1} put on the one it does".format(off, on))
    return off + on


def relink(conn, prov, log=print, dry_run=False):
    """File each stored recorded vote under the bill its own question names,
    with the stage, and tag it as the reader would. A vote that already has
    another bill is moved only in Ontario, where the sentence is whole; each
    move is logged with the bill it left. Who voted which way is never
    touched. Returns the votes linked or moved."""
    if prov == "yt":
        return unheaded_yukon(conn, log, dry_run)
    if prov not in ("on", "mb"):
        return 0
    rows = conn.execute(
        "SELECT division_key, legislature, session, question, stage, bill_key FROM prov_divisions WHERE prov=? "
        "AND kind='recorded' AND (bill_key IS NULL OR prov='on') ORDER BY date, division_key", (prov,)).fetchall()
    tax = wl = None
    linked = moved = ours = unheld = 0
    for dkey, leg, sess, question, stage, old in rows:
        found = ontario(question) if prov == "on" else manitoba(question, stage)
        if not found:
            continue
        bkey = ps.bill_key(prov, leg, sess, found[0])
        if (old, stage) == (bkey, found[1]):
            continue
        unheld += not conn.execute("SELECT 1 FROM prov_bills WHERE bill_key=?", (bkey,)).fetchone()
        if tax is None:
            tax, wl = pc.load_taxonomy(), pc.load_watchlist(prov)
        areas, terms, tier = ps.bill_areas(conn, bkey)
        res = pc.classify(tax, wl, prov, texts=[question], bill_key=bkey,
                          inherit=pc.Result(areas, terms, tier) if areas else None)
        linked += not old
        moved += bool(old)
        ours += bool(res.areas)
        if old or dry_run:
            log("  {0}: {1} {2} -> {3} {4}".format(dkey, old, stage, bkey, found[1]))
        if dry_run:
            continue
        conn.execute("UPDATE prov_divisions SET bill_key=?, stage=?, areas=?, matched_terms=?, tier=? "
                     "WHERE division_key=?",
                     (bkey, found[1], json.dumps(res.areas or []), json.dumps(res.terms or []), res.tier, dkey))
    log("  {0}: {1} vote(s) given the bill they name, {2} moved from another bill; {3} of them on our ground; "
        "{4} name a bill we do not hold".format(prov, linked, moved, ours, unheld))
    return linked + moved
