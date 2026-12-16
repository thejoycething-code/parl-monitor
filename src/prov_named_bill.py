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
# or, the word left out, "THAT (No. 211) – The Personal Information ... Act"
# (12 September 2013, 9 November 2017, 23 May 2019).
_MB_BILL = re.compile(r"\b(?:Bill|THAT)\s*\(\s*No\.\s*(\d(?:\s?\d){0,2})\s*\)", re.I)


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


# -- bills held only by the votes on them -------------------------------------

# "BILL 16: AN ACT TO AMEND THE EDUCATION ACT – AMENDMENT TO CLAUSE 4 (RE: ...)"
# (Northwest Territories), "BILL 3 — ELECTION AMENDMENT ACT, 2017 | Hon. A.
# Wilkinson: I move ..." (British Columbia).
_HEADED = re.compile(r"^BILL\s+(\d+)\s*[:\u2014]\s*(\S.*)$", re.S)
_HEADED_END = re.compile(r"\s+[\u2013\u2014-]\s+|\s*\|", re.S)
_ON_TITLE_END = r"(?=,?\s+(?:it\s+)?(?:was|which|having)\b|,?\s*\.\s+(?:The|After)\b)"
_SMALL = {"a", "an", "and", "as", "by", "for", "in", "of", "on", "or", "the", "to", "with", "without"}


def _cased(title):
    """A heading printed in capitals, as the Assembly's own list casts it."""
    words = title.lower().split(" ")
    return " ".join(w if i and w in _SMALL else re.sub(r"(^|[-(/])([a-z])", lambda m: m.group(1) + m.group(2).upper(), w)
                    for i, w in enumerate(words))


def printed_title(prov, number, question):
    """The title the vote's own question prints for bill `number`, or None."""
    q = " ".join((question or "").split())
    if prov in ("nt", "bc"):
        m = _HEADED.match(q)
        if not m or m.group(1) != str(number):
            return None
        title = re.sub(r",? as amended$", "", _HEADED_END.split(m.group(2))[0], flags=re.I)
        title = re.sub(r"(\d{4})- (\d{4})", r"\1-\2", title).strip(" ,.")
        return (_cased(title) if title == title.upper() else title) or None
    if prov == "on":
        found = re.findall(r"\bBill " + re.escape(str(number)) + r", (An Act\b(?:(?!\bBill \d).)+?)" + _ON_TITLE_END, q)
        return found[-1].strip(" ,.") if found else None
    return None


def add_named(conn, prov, log=print, dry_run=False):
    """Give each bill that recorded votes name and the store does not hold a
    record of its own: its number and the title those votes print, nothing
    else. Votes that print different titles for one number add nothing. A bill
    already held is never touched, and the Assembly's own list, if it is ever
    read, replaces the title. Returns the bills added."""
    if prov not in ("nt", "bc", "on"):
        return 0
    titles = {}
    for bkey, leg, sess, question in conn.execute(
            "SELECT d.bill_key, d.legislature, d.session, d.question FROM prov_divisions d WHERE d.prov=? "
            "AND d.bill_key IS NOT NULL AND NOT EXISTS (SELECT 1 FROM prov_bills b WHERE b.bill_key=d.bill_key) "
            "ORDER BY d.date, d.division_key", (prov,)).fetchall():
        number = bkey.rsplit("/", 1)[1]
        title = printed_title(prov, number, question)
        entry = titles.setdefault(bkey, (leg, sess, number, {}))
        if title:
            entry[3].setdefault(re.sub(r"\W+", " ", title).lower().strip(), title)
    tax = wl = None
    added = 0
    for bkey, (leg, sess, number, found) in sorted(titles.items()):
        if len(found) != 1:
            log("  {0}: not added, its votes print {1}".format(bkey, "no title" if not found else sorted(found.values())))
            continue
        title = next(iter(found.values()))
        added += 1
        if dry_run:
            log("  {0}: {1}".format(bkey, title))
            continue
        if tax is None:
            tax, wl = pc.load_taxonomy(), pc.load_watchlist(prov)
        res = pc.classify(tax, wl, prov, title=title, bill_key=bkey)
        ps.store_bill(conn, {"bill_key": bkey, "prov": prov, "legislature": leg, "session": sess, "number": number,
                             "title_en": title, "text_read": 0, "areas": res.areas, "matched_terms": res.terms,
                             "tier": res.tier, "excerpt": res.excerpt})
    log("  {0}: {1} bill(s) added from the votes that name them".format(prov, added))
    return added
