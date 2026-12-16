#!/usr/bin/env python3
"""House of Commons of Canada: recorded divisions, member positions and bills.

    python3 tools/ca_rollcalls.py                    # the current session
    python3 tools/ca_rollcalls.py --session 44-1     # an earlier one
    python3 tools/ca_rollcalls.py --dry-run          # count, store nothing
    python3 tools/ca_rollcalls.py --db /tmp/ca.db    # anywhere but the store

GROUNDWORK (26 September 2026). Nothing schedules this and nothing reads its
tables yet; see docs/canada-scope.md. Every source here is open, keyless and
official:

  * ourcommons.ca/Members/en/votes/xml?parlSession=P-S  -- every division of
    a session in ONE call (174 for 45-1, 928 for 44-1), with the House's own
    result and tallies.
  * ourcommons.ca/Members/en/votes/P/S/N/xml  -- every member's position on
    division N, with the caucus they voted in. ~250 KB each.
  * parl.ca/legisinfo/en/bills/json?parlsession=P-S  -- every bill of the
    session with status, sponsor and stage dates, in ONE call.

EVERY DIVISION IS STORED; POSITIONS ONLY WHERE THEY ARE USED. The division
list is one request, so it costs nothing to keep all of it and the watching
list is the proof it was read. Member positions are a request PER division,
and the 5CA only reads them on our ground, so they are fetched for divisions
with an area (23 of 174 in 45-1). `positions_fetched` is the flag, NOT the
row's existence: a --reclassify that gives an old division an area leaves
positions_fetched=0, and the next run fetches it. A collector that skips
work because the row exists is how the German members kept a NULL for ever.
--all-positions fetches every division, and is a backfill: run it from CI,
paced, and say so (the Bundestag IP block of 24 September 2026).

CLASSIFICATION is against the ENGLISH taxonomy, unchanged, plus
config/watchlist-ca.yaml. Unlike Germany this works: federal Canada is
bilingual and every subject line has an English text. The watchlist carries
what the taxonomy measurably missed.

Separation guarantee: writes ca_members, ca_divisions, ca_votes, ca_bills
and the shared gaps table only. ONE WRITER AT A TIME on the store.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ca_speaker_names, ca_store, db, drain, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "ca-rollcalls"
CURRENT_SESSION = "45-1"
TAXONOMY = os.path.join(ROOT, "config", "taxonomy.yaml")
WATCHLIST = os.path.join(ROOT, "config", "watchlist-ca.yaml")
# THE DIVISION LIST'S ADDRESS MOVED (17 November 2026). The House's votes page
# now offers its export at /Members/en/votes/xml with no query, for the
# current session only, and ?parlSession=P-S answers 302 to its 404 page
# (/ErrorPage/, which robots.txt disallows) from every network: read from a
# GitHub runner that day, with this UA. divisions_url() gives the bare export
# for CURRENT_SESSION and keeps the old form for an earlier session, which
# the House may no longer serve (a backfill then records a gap).
DIVISIONS = "https://www.ourcommons.ca/Members/en/votes/xml?parlSession={0}"
DIVISIONS_CURRENT = "https://www.ourcommons.ca/Members/en/votes/xml"
DIVISION = "https://www.ourcommons.ca/Members/en/votes/{0}/{1}/{2}/xml"
BILLS = "https://www.parl.ca/legisinfo/en/bills/json?parlsession={0}"
# The LIST leaves every sponsor field empty (SponsorPersonName is " " for all
# 187 bills of 45-1, measured 26 September 2026); the per-bill DETAIL has them.
BILL = "https://www.parl.ca/legisinfo/en/bill/{0}/{1}/json"
BUDGET_S = drain.DEFAULT_S
# Migration is collated, never campaigned (src/partner.py HIDDEN_AREAS). It
# still gets an area -- the row is honest about what it is -- but it does not
# earn a per-division fetch.
HIDDEN_AREAS = (11,)

SESSION_RE = re.compile(r"^(\d{1,2})-(\d)$")


def parse_session(code):
    """'45-1' -> (45, 1). Raises ValueError on anything else."""
    hit = SESSION_RE.match((code or "").strip())
    if not hit:
        raise ValueError("session must look like 45-1, not {0!r}".format(code))
    return int(hit.group(1)), int(hit.group(2))


def division_key(parl, sess, number, chamber="commons"):
    return "{0}-{1}-{2}-{3}".format(chamber, parl, sess, number)


def _text(el, tag):
    v = el.findtext(tag)
    return v.strip() if v is not None and v.strip() else None


def _int(el, tag):
    v = _text(el, tag)
    try:
        return int(v) if v is not None else None
    except ValueError:
        return None


def parse_divisions(xml_text):
    """The session's division list as dicts, in the House's order."""
    out = []
    for v in ET.fromstring(xml_text).findall("Vote"):
        out.append({
            "parliament": _int(v, "ParliamentNumber"),
            "session": _int(v, "SessionNumber"),
            "number": _int(v, "DecisionDivisionNumber"),
            "date": _text(v, "DecisionEventDateTime"),
            "subject": _text(v, "DecisionDivisionSubject"),
            "result": _text(v, "DecisionResultName"),
            "yeas": _int(v, "DecisionDivisionNumberOfYeas"),
            "nays": _int(v, "DecisionDivisionNumberOfNays"),
            "paired": _int(v, "DecisionDivisionNumberOfPaired"),
            "doc_type": _text(v, "DecisionDivisionDocumentTypeName"),
            "bill_number": _text(v, "BillNumberCode"),
        })
    return out


def position(p):
    """'Yea' / 'Nay' / 'Paired' from a participant, trusting the booleans
    over the display name when both are present."""
    if (p.findtext("IsVotePaired") or "").lower() == "true":
        return "Paired"
    if (p.findtext("IsVoteYea") or "").lower() == "true":
        return "Yea"
    if (p.findtext("IsVoteNay") or "").lower() == "true":
        return "Nay"
    return _text(p, "VoteValueName")


def settle_paired(participants, yeas, nays):
    """A member flagged Paired whom the House also names on a side is put on
    it only when its own printed count needs every such member there. Division
    609 of 44-1 (Bill S-210, 13 December 2023) prints 133 Nays, 132 without
    Steven Guilbeault, flagged both Paired and Nay. Otherwise paired is
    paired, whatever the display says."""
    for side, printed in (("Yea", yeas), ("Nay", nays)):
        both = [p for p in participants if p["position"] == "Paired" and p.get("shown") == side]
        have = sum(p["position"] == side for p in participants)
        if both and printed == have + len(both):
            for p in both:
                p["position"] = side
    return participants


def parse_participants(xml_text):
    out = []
    for p in ET.fromstring(xml_text).findall("VoteParticipant"):
        pid = _text(p, "PersonId")
        if not pid:
            continue
        name = " ".join(x for x in (_text(p, "PersonOfficialFirstName"),
                                    _text(p, "PersonOfficialLastName")) if x)
        out.append({"person_id": pid, "name": name or None,
                    "party": _text(p, "CaucusShortName"), "shown": _text(p, "VoteValueName"),
                    "constituency": _text(p, "ConstituencyName"),
                    "province": _text(p, "ConstituencyProvinceTerritoryName"),
                    "position": position(p)})
    return out


def classify(tax, wl, *fields):
    return filt.filter_item(tax, wl, *fields)



def classify_division(tax, wl, subject, parliament, session, bill_number):
    """classify() on the subject, plus the areas of a watched bill KEY
    (src/ca_store.add_bill_key_areas)."""
    return ca_store.add_bill_key_areas(classify(tax, wl, subject or ""),
                                       parliament, session, bill_number)


def on_our_ground(areas):
    return any(a not in HIDDEN_AREAS for a in (areas or []))


def store_division(conn, d, res, today):
    key = division_key(d["parliament"], d["session"], d["number"])
    conn.execute(
        "INSERT INTO ca_divisions (division_key, chamber, parliament, session, "
        "number, date, subject, result, yeas, nays, paired, doc_type, "
        "bill_number, areas, matched_terms, tier, first_seen, last_seen) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(division_key) DO UPDATE SET subject=excluded.subject, "
        "result=excluded.result, yeas=excluded.yeas, nays=excluded.nays, "
        "paired=excluded.paired, doc_type=excluded.doc_type, "
        "bill_number=excluded.bill_number, areas=excluded.areas, "
        "matched_terms=excluded.matched_terms, tier=excluded.tier, "
        "last_seen=excluded.last_seen",
        (key, "commons", d["parliament"], d["session"], d["number"], d["date"],
         d["subject"], d["result"], d["yeas"], d["nays"], d["paired"],
         d["doc_type"], d["bill_number"], json.dumps(res.issue_areas or []),
         json.dumps((res.matched_terms or []) + (res.watchlist_hits or [])),
         res.tier, today, today))
    return key


def store_positions(conn, key, participants, today):
    row = conn.execute("SELECT date FROM ca_divisions WHERE division_key=?", (key,)).fetchone()
    when = row[0] if row else None
    for p in participants:
        conn.execute(ca_store.MEMBER_UPSERT,
                     (p["person_id"], p["name"], p["party"], p["constituency"], p["province"],
                      today, today, when))
        conn.execute(
            "INSERT OR REPLACE INTO ca_votes (division_key, person_id, "
            "position, party) VALUES (?,?,?,?)",
            (key, p["person_id"], p["position"], p["party"]))
    conn.execute("UPDATE ca_divisions SET positions_fetched=1 "
                 "WHERE division_key=?", (key,))


def _gap(conn, today, detail):
    conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) "
                 "VALUES (?,?,?)", (today, FEED, detail))


def divisions_url(session):
    """The House's division list for `session` (see DIVISIONS_CURRENT)."""
    return DIVISIONS_CURRENT if session == CURRENT_SESSION else DIVISIONS.format(session)


def pull_divisions(conn, client, today, session=CURRENT_SESSION, tax=None,
                   wl=None, log=print, limit=None, budget=None,
                   all_positions=False):
    """Store every division of one session; fetch positions on our ground.

    Returns (listed, ours, fetched, gaps)."""
    tax = tax if tax is not None else filt.load_taxonomy(TAXONOMY)
    wl = wl if wl is not None else filt.load_watchlist(WATCHLIST)
    parl, sess = parse_session(session)
    rows = parse_divisions(client.get_text(divisions_url(session), FEED,
                                           "divisions-" + session, archive=False))
    # The bare export is the House's current session; a row of any other is
    # never stored under this one.
    rows = [d for d in rows if (d["parliament"], d["session"]) == (parl, sess)]
    ours = 0
    for d in rows:
        res = classify_division(tax, wl, d["subject"], d["parliament"],
                                d["session"], d["bill_number"])
        store_division(conn, d, res, today)
        if on_our_ground(res.issue_areas):
            ours += 1
    conn.commit()
    want = conn.execute(
        "SELECT division_key, number, areas, yeas, nays FROM ca_divisions d "
        "WHERE parliament=? AND session=? AND (positions_fetched=0 OR (chamber='commons' AND paired>0 "
        # read before settle_paired: a paired member short on a side
        "AND (SELECT COUNT(*) FROM ca_votes v WHERE v.division_key=d.division_key AND v.position='Paired')>paired-1 "
        "AND (SELECT COUNT(*) FROM ca_votes v WHERE v.division_key=d.division_key AND v.position IN ('Yea','Nay'))"
        "<yeas+nays)) ORDER BY number", (parl, sess)).fetchall()
    fetched = gaps = 0
    for key, number, areas, yeas, nays in want:
        if not all_positions and not on_our_ground(json.loads(areas or "[]")):
            continue
        if limit is not None and fetched >= limit:
            log("  fetch cap ({0}) reached; the rest lands on the next run "
                "-- disclosed, not silent".format(limit))
            break
        if budget is not None and budget.exhausted():
            log(budget.disclose("division positions", fetched))
            break
        try:
            text = client.get_text(DIVISION.format(parl, sess, number), FEED,
                                   "division-{0}".format(key), archive=False)
            participants = settle_paired(parse_participants(text), yeas, nays)
        except (FetchError, ET.ParseError) as exc:
            _gap(conn, today, "{0}: {1}".format(key, exc))
            log("  [gap] {0}: {1}".format(key, str(exc)[:70]))
            gaps += 1
            if getattr(exc, "host_closed", False):
                break           # the House closed for the run: the rest wait a week
            continue
        if not participants:
            # An empty participant list is not a division nobody voted in.
            # Record it and leave positions_fetched=0 so it is asked again.
            _gap(conn, today, "{0}: no participants returned".format(key))
            gaps += 1
            continue
        store_positions(conn, key, participants, today)
        conn.commit()
        fetched += 1
    return len(rows), ours, fetched, gaps


# THE LIST FEED'S OWN DATES (9 October 2026, for tools/ca_monitor.py). The
# list's LatestBillEventDateTime is a placeholder ('0001-01-01T00:00:00') for
# every bill, and IsGovernmentBill is False for every bill, C-9 included
# (measured on all 191 bills of 45-1). The stage dates (Passed*DateTime,
# ReceivedRoyalAssentDateTime) and the document type are real, so a bill's
# last completed stage and its date come from them, with no extra call.
STAGE_DATES = ("PassedHouseFirstReadingDateTime", "PassedHouseSecondReadingDateTime",
               "PassedHouseThirdReadingDateTime", "PassedSenateFirstReadingDateTime",
               "PassedSenateSecondReadingDateTime", "PassedSenateThirdReadingDateTime",
               "ReceivedRoyalAssentDateTime")


def _day(value):
    """'2026-06-10' from an ISO date-time; None for the placeholder or nothing."""
    value = (value or "")[:10]
    return value if value[:4].isdigit() and value[:4] > "1900" else None


def introduced_at(b):
    """First reading in the chamber the bill started in. A bill revived from
    the session before has none in this one (first_read finds it); the OTHER
    chamber's is not it: 43-2's C-210 was dated 25 May 2021, the day the
    Senate first saw a bill introduced in February 2020."""
    number = b.get("NumberCode") or ""
    keys = ["PassedHouseFirstReadingDateTime", "PassedSenateFirstReadingDateTime"]
    if number[:1] in ("C", "S"):
        keys = keys[:1] if number[0] == "C" else keys[1:]
    days = [d for d in (_day(b.get(k)) for k in keys) if d]
    return min(days) if days else None


def last_stage_at(b):
    days = [d for d in (_day(b.get(k)) for k in STAGE_DATES) if d]
    return max(days) if days else None


def latest_event_at(b):
    """LEGISinfo's own latest-event time, or (it prints the placeholder
    '0001-01-01T00:00:00' on almost every bill, seen 15 November 2026) the
    bill's latest stage date, else its first reading: never the placeholder,
    which sorts a bill's sponsorship before every vote in the 5CA."""
    value = b.get("LatestBillEventDateTime")
    return value if _day(value) else (last_stage_at(b) or introduced_at(b))


def is_government(b):
    """From the document type ('House Government Bill', 'Senate Government
    Bill'); the list's IsGovernmentBill flag is False for every bill."""
    kind = b.get("BillDocumentTypeNameEn")
    if kind:
        return int("Government" in kind)
    flag = b.get("IsGovernmentBill")
    return None if flag is None else int(bool(flag))


def pull_bills(conn, client, today, session=CURRENT_SESSION, tax=None, wl=None):
    """Store every bill of one session. Returns (listed, ours). The list names
    no sponsor (every session, 15 December 2026), so one already stored stands."""
    tax = tax if tax is not None else filt.load_taxonomy(TAXONOMY)
    wl = wl if wl is not None else filt.load_watchlist(WATCHLIST)
    parl, sess = parse_session(session)
    bills = client.get_json(BILLS.format(session), FEED, "bills-" + session,
                            archive=False) or []
    ours = 0
    for b in bills:
        if b.get("IsProForma"):
            continue    # C-1 and S-1: introduced to assert the House's right, never debated
        number = b.get("NumberCode")
        res = ca_store.correct_areas(classify(tax, wl, b.get("LongTitleEn") or "", b.get("ShortTitleEn") or ""),
                                     parl, sess, number)
        if on_our_ground(res.issue_areas):
            ours += 1
        conn.execute(
            "INSERT INTO ca_bills (bill_key, parliament, session, number, "
            "legisinfo_id, long_title, short_title, status, is_government, "
            "sponsor, latest_event, latest_event_at, royal_assent_at, areas, "
            "matched_terms, tier, first_seen, last_seen, sponsor_person_id, "
            "bill_type, introduced_at, last_stage, last_stage_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(bill_key) DO UPDATE SET long_title=excluded.long_title, "
            "sponsor_person_id=COALESCE(excluded.sponsor_person_id, sponsor_person_id), "
            "short_title=excluded.short_title, status=excluded.status, "
            "is_government=excluded.is_government, bill_type=excluded.bill_type, "
            "introduced_at=COALESCE(excluded.introduced_at, NULLIF(introduced_at, ?)), "
            "last_stage=excluded.last_stage, "
            "last_stage_at=excluded.last_stage_at, "
            "sponsor=COALESCE(excluded.sponsor, sponsor), latest_event=excluded.latest_event, "
            "latest_event_at=excluded.latest_event_at, "
            "royal_assent_at=excluded.royal_assent_at, areas=excluded.areas, "
            "matched_terms=excluded.matched_terms, tier=excluded.tier, "
            "last_seen=excluded.last_seen",
            ("{0}-{1}/{2}".format(parl, sess, number), parl, sess, number,
             str(b.get("Id") or ""), b.get("LongTitleEn"),
             b.get("ShortTitleEn") or None, b.get("StatusNameEn"),
             is_government(b),
             (b.get("SponsorPersonName") or "").strip() or None, b.get("LatestBillEventTypeNameEn"),
             latest_event_at(b), b.get("ReceivedRoyalAssentDateTime") if _day(b.get("ReceivedRoyalAssentDateTime")) else None,
             json.dumps(res.issue_areas or []),
             json.dumps((res.matched_terms or []) + (res.watchlist_hits or [])),
             res.tier, today, today,
             str(b.get("SponsorPersonId")) if b.get("SponsorPersonId") else None,
             b.get("BillDocumentTypeNameEn"), introduced_at(b),
             b.get("LatestCompletedMajorStageNameWithChamberSuffix")
             or b.get("LatestCompletedMajorStageNameEn"), last_stage_at(b),
             # a revived House bill stored with the Senate's date, or the reverse
             _day(b.get("Passed{0}FirstReadingDateTime".format("Senate" if (number or "").startswith("C") else "House")))))
    conn.commit()
    return len(bills), ours


def fill_sponsors(conn, client, today, session=CURRENT_SESSION, log=print, budget=None):
    """Fetch the detail record for each bill ON OUR GROUND that has no sponsor
    yet, and store the sponsor's name and PersonId. Returns (filled, gaps).

    Sponsorship is evidence in the 5CA (a chosen act of advancing a text), so
    only our bills are worth the call; the rest keep a NULL sponsor."""
    parl, sess = parse_session(session)
    rows = conn.execute("SELECT bill_key, number, areas FROM ca_bills WHERE parliament=? "
                        "AND session=? AND sponsor_person_id IS NULL",
                        (parl, sess)).fetchall()
    filled = gaps = 0
    for key, number, areas in rows:
        if not on_our_ground(json.loads(areas or "[]")):
            continue
        if budget is not None and budget.exhausted():
            log(budget.disclose("bill sponsors", filled))
            break
        try:
            d = client.get_json(BILL.format(session, number.lower()), FEED,
                                "bill-{0}-{1}".format(session, number), archive=False)
        except (FetchError, ValueError) as exc:
            _gap(conn, today, "{0}: {1}".format(key, exc))
            gaps += 1
            if getattr(exc, "host_closed", False):
                break           # LEGISinfo's host closed for the run
            continue
        d = (d[0] if isinstance(d, list) and d else d) or {}
        pid = d.get("SponsorPersonId")
        if not pid:
            continue
        conn.execute("UPDATE ca_bills SET sponsor=?, sponsor_person_id=? WHERE bill_key=?",
                     ((d.get("SponsorPersonName") or "").strip() or None, str(pid), key))
        filled += 1
    conn.commit()
    return filled, gaps


def first_read(client, session, detail, lists):
    """The day a bill was first introduced. A bill revived after a prorogation
    names the bill it was (ReinstatedFromBillDocumentId) in the session before
    of the same Parliament, whose own record has the date, or names its own
    predecessor in turn. None when no record gives one."""
    parl, sess = parse_session(session)
    while True:
        day = introduced_at(detail)
        was = detail.get("ReinstatedFromBillDocumentId")
        if day or not was or sess <= 1:
            return day
        sess -= 1
        before = "{0}-{1}".format(parl, sess)
        if before not in lists:
            lists[before] = {b.get("Id"): b for b in client.get_json(BILLS.format(before), FEED, "bills-" + before,
                                                                     archive=False) or []}
        old = lists[before].get(was)
        if not old:
            return None
        if introduced_at(old):
            return introduced_at(old)
        d = client.get_json(BILL.format(before, old["NumberCode"].lower()), FEED,
                            "bill-{0}-{1}".format(before, old["NumberCode"]), archive=False)
        detail = (d[0] if isinstance(d, list) and d else d) or {}


def fill_details(conn, client, today, session=CURRENT_SESSION, log=print, budget=None):
    """The sponsor, and the first reading of a revived bill, of every stored
    bill without them, ours or not, from its own record (the list gives
    neither). Returns (bills filled, gaps). One call a bill, once: a bill
    whose record names no sponsor is asked again."""
    parl, sess = parse_session(session)
    rows = conn.execute("SELECT bill_key, number, introduced_at FROM ca_bills WHERE parliament=? AND session=? "
                        "AND (sponsor_person_id IS NULL OR introduced_at IS NULL) ORDER BY number", (parl, sess)).fetchall()
    filled = gaps = 0
    lists = {}
    for n, (key, number, introduced) in enumerate(rows):
        if budget is not None and budget.exhausted():
            log(budget.disclose("bill records", n))
            break
        try:
            d = client.get_json(BILL.format(session, number.lower()), FEED,
                                "bill-{0}-{1}".format(session, number), archive=False)
            d = (d[0] if isinstance(d, list) and d else d) or {}
            if d.get("NumberCode") != number:
                raise ValueError("LEGISinfo answered with bill {0!r}".format(d.get("NumberCode")))
            day = introduced or first_read(client, session, d, lists)
        except (FetchError, ValueError) as exc:
            _gap(conn, today, "{0}: {1}".format(key, exc))
            gaps += 1
            if getattr(exc, "host_closed", False):
                break
            continue
        pid = d.get("SponsorPersonId")
        filled += conn.execute(
            "UPDATE ca_bills SET sponsor=COALESCE(sponsor, ?), sponsor_person_id=COALESCE(sponsor_person_id, ?), "
            "introduced_at=COALESCE(introduced_at, ?) WHERE bill_key=? AND (? IS NOT NULL OR ? IS NOT NULL)",
            ((d.get("SponsorPersonName") or "").strip() or None if pid else None, str(pid) if pid else None, day, key,
             pid, day if not introduced else None)).rowcount
        if filled % 50 == 0:
            conn.commit()
    conn.commit()
    return filled, gaps


def reclassify(conn, tax=None, wl=None, log=print):
    """Re-derive areas offline after a taxonomy or watchlist change.

    Leaves positions_fetched alone: a division that GAINS an area here is
    fetched by the next ordinary run, because it is still 0."""
    tax = tax if tax is not None else filt.load_taxonomy(TAXONOMY)
    wl = wl if wl is not None else filt.load_watchlist(WATCHLIST)
    changed = 0
    # COMMONS rows only. tools/ca_senate.py classifies Senate divisions on
    # the vote title AND the bill's title, so re-deriving them here from the
    # subject alone would drop areas the bill title supplied.
    for key, subject, areas, parl, sess, bill in conn.execute(
            "SELECT division_key, subject, areas, parliament, session, "
            "bill_number FROM ca_divisions WHERE chamber = 'commons'").fetchall():
        res = classify_division(tax, wl, subject, parl, sess, bill)
        new = json.dumps(res.issue_areas or [])
        if new != (areas or "[]"):
            changed += 1
        conn.execute("UPDATE ca_divisions SET areas=?, matched_terms=?, tier=? "
                     "WHERE division_key=?",
                     (new, json.dumps((res.matched_terms or []) + (res.watchlist_hits or [])),
                      res.tier, key))
    conn.commit()
    log("ca-rollcalls: reclassified; {0} division(s) changed area".format(changed))
    return changed


def summary(conn, log=print):
    n = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
    log("  store: {0} division(s), {1} with positions, {2} member(s), "
        "{3} position(s), {4} bill(s)".format(
            n("SELECT COUNT(*) FROM ca_divisions"),
            n("SELECT COUNT(*) FROM ca_divisions WHERE positions_fetched=1"),
            n("SELECT COUNT(*) FROM ca_members"),
            n("SELECT COUNT(*) FROM ca_votes"),
            n("SELECT COUNT(*) FROM ca_bills")))
    log("  Matched against the ENGLISH taxonomy plus config/watchlist-ca.yaml, "
        "a groundwork draft nobody in Canada has reviewed.")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--session", default=CURRENT_SESSION, help="parliament-session, e.g. 45-1")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--all-positions", action="store_true",
                    help="fetch member positions for EVERY division (a backfill: CI, paced, announced)")
    ap.add_argument("--no-bills", action="store_true")
    ap.add_argument("--bills-only", action="store_true",
                    help="the session's bills, with every sponsor and first reading; no votes")
    ap.add_argument("--reclassify", action="store_true",
                    help="re-derive areas for stored divisions, offline")
    ap.add_argument("--budget-seconds", type=float, default=BUDGET_S)
    ap.add_argument("--limit", type=int, help="stop after this many position fetches")
    ap.add_argument("--dry-run", action="store_true",
                    help="count the session's divisions and bills, store nothing")
    args = ap.parse_args()
    parse_session(args.session)
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    today = datetime.date.today().isoformat()
    if args.dry_run:
        rows = parse_divisions(client.get_text(divisions_url(args.session), FEED,
                                               "divisions-" + args.session, archive=False))
        bills = client.get_json(BILLS.format(args.session), FEED,
                                "bills-" + args.session, archive=False) or []
        print("ca-rollcalls: {0}: {1} division(s), {2} bill(s)".format(
            args.session, len(rows), len(bills)))
        return 0
    conn = ca_store.ensure_schema(db.init_db(db.connect(args.db)))
    if args.reclassify:
        reclassify(conn)
        summary(conn)
        conn.close()
        return 0
    tax = filt.load_taxonomy(TAXONOMY)
    wl = filt.load_watchlist(WATCHLIST)
    # A list the House will not give is ONE gap and the run goes on (22
    # October 2026: www.ourcommons.ca answered 403 and this step died with a
    # traceback before the bills were asked for). What is stored stands.
    listed = ours = fetched = gaps = 0
    try:
        if not args.bills_only:
            listed, ours, fetched, gaps = pull_divisions(
                conn, client, today, session=args.session, tax=tax, wl=wl,
                limit=args.limit, budget=drain.Budget(args.budget_seconds),
                all_positions=args.all_positions)
    except (FetchError, ET.ParseError) as exc:
        _gap(conn, today, "division list {0}: {1}".format(args.session, exc))
        conn.commit()
        print("  [gap] ca-rollcalls: the House's division list for {0} unreadable: {1}; the "
              "divisions stored stand".format(args.session, str(exc)[:120]))
        listed = ours = fetched = 0
        gaps = 1
    if not args.bills_only:
        print("ca-rollcalls: {0}: {1} division(s) listed, {2} on our ground, "
              "{3} position fetch(es), {4} gap(s).".format(args.session, listed, ours,
                                                            fetched, gaps))
    if not args.no_bills:
        try:
            blisted, bours = pull_bills(conn, client, today, session=args.session,
                                        tax=tax, wl=wl)
            filled, sgaps = fill_sponsors(conn, client, today, session=args.session)
            # the rest of the session's bills: all of them when asked for the
            # bills alone, else as many as two minutes allow
            more, dgaps = fill_details(conn, client, today, session=args.session, budget=drain.Budget(
                args.budget_seconds if args.bills_only else min(args.budget_seconds, 120)))
            filled, sgaps = filled + more, sgaps + dgaps
        except (FetchError, ValueError) as exc:
            _gap(conn, today, "bills {0}: {1}".format(args.session, exc))
            conn.commit()
            print("  [gap] ca-rollcalls: LEGISinfo's bills for {0} unreadable: {1}; the bills "
                  "stored stand".format(args.session, str(exc)[:120]))
            blisted = bours = filled = 0
            sgaps = 1
        gaps += sgaps
        print("  {0} bill(s) listed, {1} on our ground, {2} sponsor(s) or date(s) filled.".format(
            blisted, bours, filled))
    ca_speaker_names.apply(conn, log=print)
    summary(conn)
    conn.close()
    # 3 = stored what it could, with gaps (the house pattern, 22 October 2026).
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
