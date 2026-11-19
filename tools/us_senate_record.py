#!/usr/bin/env python3
"""US Senate roll calls from the Congressional Record, when senate.gov will not answer.

    python3 tools/us_senate_record.py                  # every day since the last stored vote
    python3 tools/us_senate_record.py --since 2026-09-30 --until 2026-10-02
    python3 tools/us_senate_record.py --db /tmp/us.db  # anywhere but the store
    python3 tools/us_senate_record.py --history --since 2012-01-01 --until 2012-12-31

WHY (30 October 2026). senate.gov's vote files are the Senate's own record
and stay the first source (tools/us_rollcalls.py pull_senate). They refuse
the Mac Mini; the GitHub half the Mini asks for has failed since 24 October,
and on 30 October senate.gov answered GitHub's runners with a bot challenge.
The store's last Senate vote was then roll 256 of 30 September. GovTrack challenges GitHub as
well. Never worked around: a challenge is a refusal.

The Congressional Record on www.govinfo.gov (GPO, keyless, read from the
Mini by tools/us_record.py since 21 October) prints every Senate roll call
in full, in the granule where it happened:

    The yeas and nays resulted--yeas 53, nays 47, as follows:
                      [Rollcall Vote No. 253 Leg.]
                                YEAS--53
    Armstrong
    ...
                                NAYS--47
    ...
    The PRESIDING OFFICER (Mr. Ricketts). On this vote, the yeas are 53,
    and the nays are 47.
    ...
    The motion was rejected.

("Ex." in place of "Leg." in executive session.) Names are surnames, with
the state in brackets only where two senators share one ("Scott (FL)").

WHAT IS STORED, AND HOW IT IS CHECKED. One us_divisions row per roll call,
keyed exactly as senate.gov's would be ('senate-119-2-253'), with
record_source 'crec', and one us_votes row per senator. Nothing is stored
for a roll call whose lists do not add up: each list must hold the number
its heading gives, and the yeas and nays must equal the clerk's tally line.
A surname is matched to ONE senator of the roster (the senators of the
latest stored Senate vote, then every senator the store knows), on the
accent-stripped end of the official name and the state when one is printed;
a name that matches nobody or more than one is a gap, never a guess.

The question, the result sentence and the bill are the Record's words
("The question is, Is it the sense of the Senate that debate on ... shall be
brought to a close?"; "The motion was rejected."), not senate.gov's
headings. A cloture motion's object ("the motion to proceed to Calendar
No. 548, H.R. 7008, a bill to ...") is the description, which the taxonomy
reads with the question; the bill is the one the question names.
Nominations carry no PN number here (legis_num NULL).

SENATE.GOV STILL WINS. tools/us_rollcalls.py pull_senate treats a 'crec'
row as not yet held: when senate.gov answers again it replaces the row and
its votes with its own file (amendment purpose, party at the vote, LIS IDs).

READING A DAY. The day's Daily Digest (one granule) says how many roll
calls the Senate took, the last one's number and their pages. A day with
none, or with all of them stored, costs the MODS and the Digest; otherwise
the Senate granules on those pages are read, and every Senate granule of a
class that can hold a roll call (SKIP_CLASSES below, from the classes of 30
September 2026) only when those pages do not give every vote counted.

WATCH.VOTE, THE SECOND FALLBACK (31 October 2026, Chris: "build 1"). After
the Record, this session's Senate roll calls still missing (none of
senate.gov, the Record) are read from watch.vote's documented public API
(keyless; 100 requests per 15 minutes, paced here at one per 10 s; at most
WV_MAX_PAGES list pages and WV_MAX_VOTES roll calls a run). Its positions
carry Bioguide IDs, so nothing is matched by name; a roll call is stored only
when every position is one we know and their count is the total it gives.
Rows carry record_source 'watchvote'; the Record never re-stores a held roll
call and senate.gov replaces either fallback. watch.vote's terms (section 4)
bar systematic scraping and redistribution: this reads a handful of roll
calls a week through the API it documents for programs, and only when both
official routes failed. --no-watch-vote reads the Record only.

PAST CONGRESSES (18 November 2026, Chris: "get data on the federal level
for all 50 states"). The store's Senate votes began in January 2025:
senate.gov's own files refuse both the Mini and GitHub, so the history
backfill (src/history_plans.py, us votes, periods 'senate-<year>') reads
the Record a year at a time with --history. The roster the names are
matched against is then the senators IN OFFICE ON THE DAY (TermRoster),
from the congress-legislators current and historical files (the same host
the crosswalk comes from): every Senate term with its state, party, start
and end. Nobody outside office that day can be matched, so two Senators
Brown, or a senator who has since left, are never confused; the party and
state stored with a position are the term's, not today's. Matching is the
same: the surname (the term holder's last name, or the end of the official
name) and the state when printed; none or more than one is a gap. Without
--history nothing changes. A history run never asks watch.vote, exits 3
on gaps (the backfill's 'partial', kept) and says when its clock stopped it.

Separation guarantee: writes us_divisions, us_votes, us_members (via
us_rollcalls.store_division) and the shared gaps table. ONE WRITER AT A
TIME on the store.
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, drain, filter as filt, us_store  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402
import us_record as rec  # noqa: E402  (the Record's MODS, sitemap and page readers)
import us_rollcalls as usr  # noqa: E402  (store_division, the classifier)

FEED = "us-senate-record"
SOURCE = "crec"
BUDGET_S = 900.0
# Senate granule classes that never hold a roll call: front matter, prayers,
# tributes, texts submitted for the Record, calendars and lists. Everything
# else (ALLOTHER, SCLOTURE, SLEGISLATIVE, SCONSENTAGREE, ...) is read.
SKIP_CLASSES = frozenset({
    "FRONTMATTER", "CALLTOORDER", "PRAYER", "PLEDGE", "ADJOURNMENT", "TRIBUTETO",
    "RECOGNIZING", "HONORING", "COMMENDING", "DESIGNATING", "SRESOLUTION", "SADDITIONAL",
    "MSGPRESIDENT", "SMSGEXEC", "SMSGHOUSE", "SMEASUREDCAL", "EXECUTIVECOMM", "SPETANDMEM",
    "SEXECREPORT", "SCOMMREPORT", "SINTROBILLS", "SSUBMISSION", "SCOSPONSORS", "SSTATEMENTS",
    "SSTATEMENTSIND", "SAMENDMENTSSUB", "SAMENDMENTTEXT", "SAMENDMENTTEXTIND", "SAUTHORITY",
    "SPRIVILEGES", "AUTHORIZEROTUNDA", "SNOMINATIONS", "SCONFIRMATIONS", "SWITHDRAWAL",
    "SREFERRED", "SDISCHARGED", "VOTEEXPLAIN", "PERSONALEXPLAIN"})
# SEXECCAL is READ (18 November 2026): in 2024 the Record files a nomination's
# roll call as "Vote on the Austin Nomination (Executive Calendar)", class
# SEXECCAL, and skipping the class lost those votes (24 January 2024: the
# Digest counted 4, the Record gave 2). The granules on the Digest's vote
# pages are read whatever their class (granules_to_read).

# "Imp." is a court of impeachment's roll call (17 April 2024: the twelve
# votes of the Mayorkas trial, 129 to 140).
# Printed variants (2021-2022): "[Rolllcall Vote No. 109 Leg.]", "[Rollcall Vote
# No. 307 Legislative]", "[Rollcall Vote 416 Leg.]". Each merged two roll calls.
VOTE_HEAD = re.compile(r"\[Rol+call Vote (?:No\. ?)?(\d+) (Leg|Ex|Imp)[a-z]*\.?\]")
# GPO's correction notes repeat a heading inside the vote ("the following
# appears: [Rollcall Vote No. 286 Ex.]", 19 November 2024); they are dropped.
NOTE_BLOCK = re.compile(r"=+ NOTE =+.*?=+ END NOTE =+", re.S)
TALLY = re.compile(r"(?:resulted|announced)--yeas (\d+), nays (\d+)")
# "NAYS--- 47" is printed too (22 March 2024, vote 110).
# "YEA--73" is printed too (29 July 2024, vote 220).
# "Yeas--10" in mixed case (22 December 2022) and "YEAS--50 -" with a stray
# dash (22 March 2022) are printed too.
LIST_HEAD = re.compile(r'^\s*(YEAS?|NAYS?|NOT VOTING|PRESENT|ANSWERED "PRESENT")-{2,3}\s*(\d+)'
                       r'\s*-?\s*$', re.I)
# A page break inside a name list: "[[Page S67]]" (10 January 2024, vote 5).
PAGE_MARK = re.compile(r"^\s*\[\[Page [A-Z]?\d+\]\]\s*$")
POSITION = {"YEAS": "Yea", "NAYS": "Nay", "NOT VOTING": "Not Voting",
            "PRESENT": "Present", 'ANSWERED "PRESENT"': "Present"}
_WORD = r"[A-Z](?:[^\W\d_]|['\-])*"
# A list's last name may end in a full stop: "Warnock." (19 November 2024, vote 283).
NAME = re.compile(r"^({0}(?: {0})?)(?: \(([A-Z]{{2}})\))?\.?$".format(_WORD))
QUESTION = re.compile(r"The question is,?\s+(.*?)(?=\s+The (?:yeas and nays|clerk will|result|"
                      r"PRESIDING|ACTING PRESIDENT)|\s+Is there a sufficient second|$)", re.S)
OUTCOME = re.compile(r"(The [^.]{0,200}? (?:was|is|were|are) (?:not )?(?:agreed to|rejected|"
                     r"confirmed|passed|adopted|sustained|ratified|tabled|withdrawn|"
                     r"invoked|overridden|defeated)[^.]*\.)")
# The motion's object ends at the first full stop that ends a line: "No. 548"
# inside it never does; the signers follow on the next lines.
CLOTURE_ON = re.compile(r"bring to a close debate on (.*?)\.[ \t]*\n", re.S)
BILL = re.compile(r"(?<![A-Za-z.])(H\.R\.|H\.\s?J\.\s?Res\.|S\.\s?J\.\s?Res\.|H\.\s?Con\.\s?Res\.|"
                  r"S\.\s?Con\.\s?Res\.|H\.\s?Res\.|S\.\s?Res\.|S\.)\s?(\d+)")
AMENDMENT = re.compile(r"amendment No\. (\d+)", re.I)
S_AMDT = re.compile(r"S\.\s?Amdt\.\s?(\d+)", re.I)

# watch.vote: the second fallback, for roll calls the Record did not give.
WV_SOURCE = "watchvote"
WV_FEED = "us-senate-watchvote"
WV_HOST = "watch.vote"
WV_LIST = "https://watch.vote/api/public/v1/votes?congress={0}&chamber=senate&limit=100&offset={1}"
WV_POSITIONS = "https://watch.vote/api/public/v1/votes/{0}/positions?page={1}"
# Keyless: 100 requests per 15 minutes, so one every 10 s keeps well inside
# it. A run reads at most WV_MAX_PAGES list pages (newest first; a session
# rarely passes 500 roll calls) and WV_MAX_VOTES roll calls.
WV_PACE_S = 10.0
WV_MAX_PAGES = 8
WV_MAX_VOTES = 25


def flat(text):
    return " ".join((text or "").split())


def fold(text):
    """Accent-stripped, lower case: 'Luján' -> 'lujan'."""
    return "".join(c for c in unicodedata.normalize("NFKD", text or "")
                   if not unicodedata.combining(c)).lower()


def bare_name(name):
    """'Angus S. King, Jr.' -> 'angus s. king': suffixes are never printed in a list."""
    return re.sub(r",?\s+(?:jr|sr|ii|iii|iv)\.?$", "", fold(" ".join((name or "").split())))


def legis_num(text):
    """The first bill the text names, as senate.gov writes it: 'S.J.Res. 197'."""
    hit = BILL.search(text or "")
    if not hit:
        return None
    return "{0} {1}".format(hit.group(1).replace(" ", ""), hit.group(2))


def _names(lines, i, want):
    """Read `want` names from lines[i:]; returns (names, next index) or (None, i)."""
    out = []
    while i < len(lines):
        line = lines[i]
        if not line.strip() or PAGE_MARK.match(line):
            i += 1
            if out and len(out) >= want and not PAGE_MARK.match(line):
                break
            continue
        pieces = [p for p in re.split(r"\s{2,}", line.strip()) if p]
        hits = [NAME.match(p) for p in pieces]
        if not all(hits) or LIST_HEAD.match(line):
            break
        out += [(h.group(1), h.group(2)) for h in hits]
        i += 1
    return out, i


def parse_record_votes(text):
    """Every roll call printed in one granule's text -> [vote dict]; a roll
    call whose lists do not add up comes back with 'error' set and no
    positions. The dict has us_rollcalls.parse_senate_vote's keys, positions
    holding printed names (name, state) to resolve."""
    out = []
    text = NOTE_BLOCK.sub("", text)
    heads = list(VOTE_HEAD.finditer(text))
    for k, head in enumerate(heads):
        start = heads[k - 1].end() if k else 0
        end = heads[k + 1].start() if k + 1 < len(heads) else len(text)
        before, after = text[start:head.start()], text[head.end():end]
        roll = int(head.group(1))
        d = {"chamber": "senate", "roll": roll, "executive": head.group(2) == "Ex",
             "error": None, "lists": {}}
        lines = after.split("\n")
        i, last = 0, 0
        while i < len(lines):
            m = LIST_HEAD.match(lines[i])
            if not m:
                i += 1
                continue
            label = m.group(1).upper()
            label, want = {"YEA": "YEAS", "NAY": "NAYS"}.get(label, label), int(m.group(2))
            names, i = _names(lines, i + 1, want)
            if len(names) != want:
                d["error"] = "{0} lists {1} name(s), heading says {2}".format(
                    label, len(names), want)
            d["lists"][label] = names
            last = i
        tail = flat("\n".join(lines[last:]))
        tally = list(TALLY.finditer(before))
        yeas, nays = len(d["lists"].get("YEAS", [])), len(d["lists"].get("NAYS", []))
        if not d["lists"]:
            d["error"] = d["error"] or "no lists after the heading"
        elif tally and (int(tally[-1].group(1)), int(tally[-1].group(2))) != (yeas, nays):
            d["error"] = d["error"] or "tally line says {0}-{1}, lists give {2}-{3}".format(
                tally[-1].group(1), tally[-1].group(2), yeas, nays)
        questions = list(QUESTION.finditer(flat(before)))
        question = flat(questions[-1].group(1)) if questions else None
        cloture = list(CLOTURE_ON.finditer(before))
        motion = flat(cloture[-1].group(1)) if cloture else None
        outcome = OUTCOME.search(tail)
        amend = AMENDMENT.search(question or "")
        low = tail.lower()
        d.update({
            "question": question,
            "description": "Cloture: {0}".format(motion) if motion else None,
            "legis_num": legis_num(question) or legis_num(motion),
            "result": outcome.group(1) if outcome else None,
            "vote_type": "3/5" if "three-fifths" in low else "2/3" if "two-thirds" in low else "1/2",
            "amendment_num": "S.Amdt. {0}".format(amend.group(1)) if amend else None,
            "yeas": yeas, "nays": nays,
            "present": (len(d["lists"].get("PRESENT", [])) +
                        len(d["lists"].get('ANSWERED "PRESENT"', []))) or None,
            "not_voting": len(d["lists"].get("NOT VOTING", [])) or None,
        })
        out.append(d)
    return out


class Roster:
    """Printed surname (and state) -> one senator. The senators of the latest
    stored Senate vote first; then every senator the store knows."""

    def __init__(self, conn, congress):
        latest = conn.execute(
            "SELECT division_key FROM us_divisions WHERE chamber='senate' AND congress<=? "
            "ORDER BY congress DESC, date DESC, roll DESC LIMIT 1", (congress,)).fetchone()
        self.pools = []
        if latest:
            self.pools.append(conn.execute(
                "SELECT v.bioguide, m.name, v.state, v.party, m.lis_id FROM us_votes v "
                "JOIN us_members m USING (bioguide) WHERE v.division_key=?", latest).fetchall())
        self.pools.append(conn.execute(
            "SELECT bioguide, name, state, party, lis_id FROM us_members "
            "WHERE chamber='senate' AND name IS NOT NULL").fetchall())

    def find(self, surname, state=None):
        want = fold(surname)
        for pool in self.pools:
            hits = {r[0]: r for r in pool
                    if (bare_name(r[1]) == want or bare_name(r[1]).endswith(" " + want))
                    and (state is None or r[2] == state)}
            if len(hits) == 1:
                return next(iter(hits.values()))
            if len(hits) > 1:
                return None
        return None


MEMBERS_CURRENT = "https://unitedstates.github.io/congress-legislators/legislators-current.json"
MEMBERS_HISTORICAL = usr.MEMBERS_HISTORICAL


def senate_terms(records):
    """congress-legislators records -> [(bioguide, full name, last name, state,
    party initial, lis, start, end)], one per Senate term."""
    out = []
    for r in records or []:
        ids, name = r.get("id") or {}, r.get("name") or {}
        if not ids.get("bioguide"):
            continue
        full = name.get("official_full") or " ".join(
            x for x in (name.get("first"), name.get("last")) if x)
        for t in r.get("terms") or []:
            if t.get("type") != "sen" or not t.get("start"):
                continue
            out.append((ids["bioguide"], full, name.get("last") or "", t.get("state"),
                        (t.get("party") or "")[:1] or None, ids.get("lis"), t["start"],
                        t.get("end") or "9999-12-31"))
    return out


class TermRoster:
    """Printed surname (and state) -> the one senator IN OFFICE ON THE DAY.
    Built once from every Senate term; .on(date) gives a Roster-like
    object for one day. A term's end day counts as in office (terms end
    and begin on 3 January at noon; the Senate seldom votes that day, and
    a successor who shares the surname and state does not exist)."""

    def __init__(self, terms):
        self.terms = list(terms)

    @classmethod
    def fetch(cls, client):
        records = []
        for url, what in ((MEMBERS_CURRENT, "legislators-current"),
                          (MEMBERS_HISTORICAL, "legislators-historical")):
            records += client.get_json(url, FEED, what, archive=False) or []
        return cls(senate_terms(records))

    def on(self, date):
        return _DayRoster([t for t in self.terms if t[6] <= date <= t[7]])


class _DayRoster:
    def __init__(self, terms):
        self.terms = terms

    def find(self, surname, state=None):
        want = fold(surname)
        hits = {t[0]: t for t in self.terms
                if (fold(t[2]) == want or bare_name(t[1]) == want
                    or bare_name(t[1]).endswith(" " + want))
                and (state is None or t[3] == state)}
        if len(hits) != 1:
            return None
        b, full, _last, st, party, lis, _s, _e = next(iter(hits.values()))
        return (b, full, st, party, lis)

    def find_cut(self, surname, state=None):
        """A list's LAST name with its last letter cut off by GPO's text
        ("Wyde" for Wyden, "Tilli" for Tillis: the list runs straight into
        the next paragraph, 2021-2022). Matched only when exactly one
        senator in office that day has a surname one letter longer that
        starts with it; resolve() asks only for a list's last name, and only
        a list whose count matched its heading reaches resolve()."""
        want = fold(surname)
        if len(want) < 3:
            return None
        hits = {}
        for t in self.terms:
            if state is not None and t[3] != state:
                continue
            for last in (fold(t[2]), bare_name(t[1]).split(" ")[-1]):
                if len(last) == len(want) + 1 and last.startswith(want):
                    hits[t[0]] = t
        if len(hits) != 1:
            return None
        b, full, _last, st, party, lis, _s, _e = next(iter(hits.values()))
        return (b, full, st, party, lis)


def resolve(d, roster):
    """Fill d['positions'] from the printed lists. Returns the names nobody
    (or more than one senator) answers to: those are left out."""
    d["positions"], unknown = [], []
    for label, names in d["lists"].items():
        for k, (surname, state) in enumerate(names):
            row = roster.find(surname, state)
            if row is None and k == len(names) - 1 and hasattr(roster, "find_cut"):
                row = roster.find_cut(surname, state)
            if row is None:
                unknown.append(surname + (" ({0})".format(state) if state else ""))
                continue
            bioguide, name, st, party, lis = row
            d["positions"].append({"lis_id": lis, "bioguide": bioguide, "name": name,
                                   "party": party, "state": st, "position": POSITION[label]})
    return unknown


def _gap(conn, today, detail):
    conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                 (today, FEED, detail))


def store_vote(conn, d, date, roster, tax, wl, today):
    """One parsed roll call into the store. Returns (stored, areas, gap detail)."""
    congress, session = us_store.congress_on(date), us_store.session_on(date)
    key = "senate-{0}-{1}-{2}".format(congress, session, d["roll"])
    if d["error"]:
        return False, [], "{0}: {1}; nothing stored".format(key, d["error"])
    if conn.execute("SELECT 1 FROM us_divisions WHERE division_key=?", (key,)).fetchone():
        return False, [], None
    unknown = resolve(d, roster)
    row = dict(d, congress=congress, session=session, date=date, amendment_author=None,
               amendment_text=None, amendment_key=usr.senate_amendment_key(
                   congress, d["amendment_num"]), purpose_source=None)
    _key, areas = usr.store_division(conn, row, tax, wl, today)
    conn.execute("UPDATE us_divisions SET record_source=? WHERE division_key=?", (SOURCE, key))
    gap = "{0}: no senator for {1}".format(key, ", ".join(unknown)) if unknown else None
    return True, areas, gap


def days_to_read(conn, client, today, since=None, until=None):
    """The Record's days from the day of the last stored Senate vote (read
    again: a day's later votes) to today."""
    if since is None:
        row = conn.execute("SELECT MAX(date) FROM us_divisions WHERE chamber='senate'").fetchone()
        since = row[0] if row and row[0] else (
            datetime.date.fromisoformat(today) - datetime.timedelta(days=14)).isoformat()
    until = until or today
    return sorted(rec.list_days_sitemap(client, since, until), key=lambda p: p["dateIssued"])


_COUNT = {"no": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
          "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
          "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17,
          "eighteen": 18, "nineteen": 19, "twenty": 20}
RECORD_VOTES = re.compile(r"Record Votes?: (\w+) record votes? (?:was|were) taken today\."
                          r"(?: \(Total--(\d+)\))?", re.I)
# The pages follow, sometimes after print junk: "(Total--21) 30Record VPages
# S232-33, S235-36" (24 January 2024).
DIGEST_PAGES = re.compile(r"Pages? (S[S\d, -]+)")
_PAGE_RUN = re.compile(r"S(\d+)(?:-S?(\d+))?")


def expand_pages(text):
    """'Pages S5199-S5200, S5241' -> {5199, 5200, 5241}; 'S5301-11' -> 5301..5311."""
    out = set()
    for a, b in _PAGE_RUN.findall(text or ""):
        lo = hi = int(a)
        if b:
            # 'S5301-11': the end gives only its last digits.
            hi = int(a[:len(a) - len(b)] + b) if len(b) < len(a) else int(b)
        out.update(range(lo, max(lo, hi) + 1))
    return out


def parse_digest(text):
    """The Daily Digest's Senate chamber line -> (votes, total, pages), or
    None when it has none. 'Record Votes: Four record votes were taken today.
    (Total--256) Pages S5199-S5200, S5241' -> (4, 256, {5199, 5200, 5241})."""
    text = flat((text or "").replace("\x00", ""))
    hit = RECORD_VOTES.search(text)
    if not hit:
        return None
    word = hit.group(1).lower()
    n = int(word) if word.isdigit() else _COUNT.get(word)
    if n is None:
        return None
    pages = DIGEST_PAGES.search(text, hit.end())
    if pages and pages.start() - hit.end() > 40:
        pages = None
    return (n, int(hit.group(2)) if hit.group(2) else None,
            expand_pages(pages.group(1)) if pages else set())


def start_page(granule_id):
    hit = re.search(r"-PgS(\d+)", granule_id or "")
    return int(hit.group(1)) if hit else None


def granules_to_read(granules, pages=None):
    """The Senate granules that can hold a roll call; given the Digest's
    pages, those starting on one of them, whatever their class (the Digest
    says a roll call is there), and the last granule of a readable class
    starting before it (it may run onto the page)."""
    every = [g for g in granules if g["granule_class"] == "SENATE" and start_page(g["granule_id"])]
    senate = [g for g in every if (g["sub_class"] or "") not in SKIP_CLASSES]
    if not pages:
        return senate
    keep = set()
    for p in pages:
        before = [g["granule_id"] for g in senate if start_page(g["granule_id"]) < p]
        keep.update(g["granule_id"] for g in every if start_page(g["granule_id"]) == p)
        keep.update(before[-1:])
    return [g for g in every if g["granule_id"] in keep]


def read_digest(client, pid, granules):
    """The day's (votes, total, pages) from its Daily Digest, or None."""
    for g in granules:
        if g["granule_class"] == "DAILYDIGEST" and g["sub_class"] == "DDSCHAMBER":
            try:
                return parse_digest(rec.page_text(client.get_bytes(
                    rec.PAGE.format(pid, g["granule_id"]), FEED, g["granule_id"])))
            except FetchError:
                return None
    return None


def held(conn, date, rolls):
    """True when every roll call numbered is already stored."""
    if not rolls:
        return False
    n = conn.execute("SELECT COUNT(*) FROM us_divisions WHERE chamber='senate' AND congress=? "
                     "AND session=? AND roll IN ({0})".format(",".join("?" * len(rolls))),
                     (us_store.congress_on(date), us_store.session_on(date), *rolls)).fetchone()[0]
    return n == len(rolls)


def read_day(conn, client, pkg, roster, tax, wl, today, log=print, budget=None):
    """(stored, ours, gaps) for one day's Record.

    The Daily Digest says how many roll calls the day had, the last one's
    number and their pages: a day with none, or with all of them stored,
    costs two requests, and otherwise only the granules on those pages are
    read. Without a Digest line, or when those pages do not give every vote
    it counts, every Senate granule that can hold a roll call is read."""
    pid, date = pkg["packageId"], pkg["dateIssued"]
    if isinstance(roster, TermRoster):
        roster = roster.on(date)
    try:
        granules = rec.parse_mods(client.get_bytes(rec.MODS.format(pid), FEED,
                                                   "mods-{0}".format(pid)))
    except (FetchError, ValueError) as exc:
        _gap(conn, today, "{0} MODS: {1}".format(pid, exc))
        conn.commit()
        return 0, 0, 1
    dd = read_digest(client, pid, granules)
    if dd is not None:
        n, total, _pages = dd
        if n == 0 or (total and held(conn, date, list(range(total - n + 1, total + 1)))):
            return 0, 0, 0
    first = granules_to_read(granules, dd[2] if dd else None)
    stored, ours, gaps, found = _read_granules(conn, client, pid, date, first, roster, tax, wl,
                                               today, log, budget)
    if dd is not None and len(found) < dd[0]:
        rest = [g for g in granules_to_read(granules) if g not in first]
        s, o, g, more = _read_granules(conn, client, pid, date, rest, roster, tax, wl, today,
                                       log, budget)
        stored, ours, gaps, found = stored + s, ours + o, gaps + g, found | more
        if len(found) < dd[0] and not (budget is not None and budget.exhausted()):
            detail = "{0}: the Digest counts {1} roll call(s), the Record printed {2}".format(
                pid, dd[0], len(found))
            _gap(conn, today, detail)
            log("  [gap] " + detail)
            gaps += 1
    conn.commit()
    return stored, ours, gaps


def _read_granules(conn, client, pid, date, todo, roster, tax, wl, today, log, budget):
    """(stored, ours, gaps, roll numbers printed) for these granules."""
    stored = ours = gaps = 0
    found = set()
    for g in todo:
        if budget is not None and budget.exhausted():
            log(budget.disclose("Senate Record granules", stored))
            break
        try:
            text = rec.page_text(client.get_bytes(rec.PAGE.format(pid, g["granule_id"]), FEED,
                                                  g["granule_id"]))
        except FetchError as exc:
            _gap(conn, today, "{0}: {1}".format(g["granule_id"], exc))
            conn.commit()
            gaps += 1
            continue
        for d in parse_record_votes(text):
            found.add(d["roll"])
            ok, areas, gap = store_vote(conn, d, date, roster, tax, wl, today)
            if gap:
                _gap(conn, today, gap)
                log("  [gap] " + gap)
                gaps += 1
            if ok:
                stored += 1
                ours += usr.on_our_ground(areas)
                log("  {0} vote {1}: {2}-{3}, {4}".format(date, d["roll"], d["yeas"], d["nays"],
                                                         (d["question"] or "")[:70]))
            conn.commit()
    return stored, ours, gaps, found


def pull(conn, client, today, since=None, until=None, tax=None, wl=None, log=print,
         budget=None, history=False, roster=None):
    tax = tax if tax is not None else filt.load_taxonomy(usr.TAXONOMY)
    wl = wl if wl is not None else usr.empty_watchlist()
    try:
        days = days_to_read(conn, client, today, since, until)
    except FetchError as exc:
        _gap(conn, today, "CREC sitemap: {0}".format(exc))
        conn.commit()
        log("  [gap] the Record's sitemap did not answer: {0}".format(str(exc)[:80]))
        return 0, 0, 1
    if roster is None and history:
        try:
            roster = TermRoster.fetch(client)
        except (FetchError, ValueError) as exc:
            _gap(conn, today, "congress-legislators: {0}".format(exc))
            conn.commit()
            log("  [gap] the senators' terms did not answer: {0}".format(str(exc)[:80]))
            return 0, 0, 1
    if roster is None:
        roster = Roster(conn, us_store.congress_on(today))
    stored = ours = gaps = 0
    for n, pkg in enumerate(days):
        if budget is not None and budget.exhausted():
            log(budget.disclose("Record days", n))
            break
        s, o, g = read_day(conn, client, pkg, roster, tax, wl, today, log=log, budget=budget)
        stored, ours, gaps = stored + s, ours + o, gaps + g
    return stored, ours, gaps


CUT_GAP = re.compile(r"^(senate-\d+-\d+-\d+): no senator for ")


def repair_cut(conn, client, today, roster, log=print, budget=None):
    """Add the positions a Record copy left out because GPO's text cut a
    list's last name short (19 November 2026: 37 roll calls of 2021-2022
    stored before find_cut). Only a vote the Record gave ('crec') and a
    'no senator for' gap named; its day is read again, and the vote is
    repaired only when its lists still match their headings, every printed
    name now resolves, and the stored positions plus the missing ones are
    exactly the printed names. Positions are only ADDED: no stored row is
    changed or deleted. Returns (votes repaired, positions added, left)."""
    keys = sorted({m.group(1) for (detail,) in conn.execute(
        "SELECT detail FROM gaps WHERE detail LIKE 'senate-%: no senator for %'")
        for m in [CUT_GAP.match(detail or "")] if m})
    todo = {}
    for key in keys:
        row = conn.execute("SELECT date, roll FROM us_divisions WHERE division_key=? "
                           "AND chamber='senate' AND record_source=?", (key, SOURCE)).fetchone()
        if row and row[0]:
            todo.setdefault(row[0], []).append((key, row[1]))
    repaired = added = left = 0
    for date in sorted(todo):
        if budget is not None and budget.exhausted():
            left += sum(len(v) for d, v in todo.items() if d >= date)
            log(budget.disclose("Record days to repair", repaired))
            break
        day = roster.on(date) if isinstance(roster, TermRoster) else roster
        pid = "CREC-{0}".format(date)
        want = dict((roll, key) for key, roll in todo[date])
        found = {}
        try:
            granules = rec.parse_mods(client.get_bytes(rec.MODS.format(pid), FEED,
                                                       "mods-{0}".format(pid)))
            dd = read_digest(client, pid, granules)
            first = granules_to_read(granules, dd[2] if dd else None)
            rest = [g for g in granules_to_read(granules) if g not in first]
            for g in first + rest:
                if len(found) == len(want):
                    break
                text = rec.page_text(client.get_bytes(rec.PAGE.format(pid, g["granule_id"]),
                                                      FEED, g["granule_id"]))
                for d in parse_record_votes(text):
                    if d["roll"] in want and not d["error"]:
                        found[d["roll"]] = d
        except (FetchError, ValueError) as exc:
            log("  [gap] repair {0}: {1}".format(pid, str(exc)[:80]))
            left += len(want)
            continue
        for roll, key in sorted(want.items()):
            d = found.get(roll)
            if d is None:
                log("  repair {0}: not found with matching lists; left".format(key))
                left += 1
                continue
            unknown = resolve(d, day)
            printed = sum(len(v) for v in d["lists"].values())
            have = {b for (b,) in conn.execute(
                "SELECT bioguide FROM us_votes WHERE division_key=?", (key,))}
            new = [p for p in d["positions"] if p["bioguide"] not in have]
            if unknown or len(have) + len(new) != printed or len(d["positions"]) != printed:
                log("  repair {0}: names still do not add up ({1} stored, {2} new, {3} printed"
                    "{4}); left".format(key, len(have), len(new), printed,
                                        ", unknown " + ", ".join(unknown) if unknown else ""))
                left += 1
                continue
            for p in new:
                if not conn.execute("SELECT 1 FROM us_members WHERE bioguide=?",
                                    (p["bioguide"],)).fetchone():
                    conn.execute(us_store.MEMBER_UPSERT,
                                 (p["bioguide"], None, p["party"], p["state"], None, "senate",
                                  p.get("lis_id"), date, today, today))
                    usr.fill_name(conn, p["bioguide"], p["name"])
                conn.execute("INSERT INTO us_votes (division_key, bioguide, position, party, "
                             "state) VALUES (?,?,?,?,?)",
                             (key, p["bioguide"], p["position"], p["party"], p["state"]))
                log("  repair {0}: added {1} ({2})".format(key, p["name"], p["position"]))
            conn.commit()
            repaired += 1
            added += len(new)
    return repaired, added, left


def wv_missing(conn, client, today):
    """[(watch.vote id, roll, date)] of this session's Senate roll calls the
    store does not hold, oldest first. watch.vote lists newest first; paging
    stops at the first roll call of an earlier session."""
    congress, session = us_store.congress_on(today), us_store.session_on(today)
    have = {r for (r,) in conn.execute(
        "SELECT roll FROM us_divisions WHERE chamber='senate' AND congress=? AND session=?",
        (congress, session))}
    out = []
    for page in range(WV_MAX_PAGES):
        body = client.get_json(WV_LIST.format(congress, page * 100), WV_FEED,
                               "list-{0}-{1}".format(congress, page))
        votes = body.get("votes") or []
        for v in votes:
            date = (v.get("date") or "")[:10]
            if not date or us_store.congress_on(date) != congress or \
                    us_store.session_on(date) != session:
                return sorted(out, key=lambda t: t[1])
            if v.get("voteNumber") and int(v["voteNumber"]) not in have:
                out.append((v["id"], int(v["voteNumber"]), date))
        if len(votes) < 100:
            break
    return sorted(out, key=lambda t: t[1])


def wv_vote(conn, client, vote_id):
    """One roll call from watch.vote as a vote dict ready for store_division,
    or (None, reason) when it does not add up."""
    positions, vote, page, pages = [], None, 1, 1
    while page <= pages:
        body = client.get_json(WV_POSITIONS.format(vote_id, page), WV_FEED,
                               "positions-{0}-{1}".format(vote_id, page))
        vote = vote or body.get("vote") or {}
        positions += body.get("positions") or []
        pages = int(body.get("pageCount") or 1)
        page += 1
    total = int((body or {}).get("total") or len(positions))
    if len(positions) != total:
        return None, "watch.vote gave {0} of {1} positions".format(len(positions), total)
    d = {"chamber": "senate", "roll": int(vote.get("voteNumber") or 0), "positions": []}
    for p in positions:
        pos = usr.POSITIONS.get(p.get("position"))
        if pos is None or not p.get("bioguideId"):
            return None, "watch.vote position {0!r} for {1!r}".format(p.get("position"),
                                                                      p.get("bioguideId"))
        lis = conn.execute("SELECT lis_id FROM us_members WHERE bioguide=?",
                           (p["bioguideId"],)).fetchone()
        d["positions"].append({"lis_id": lis[0] if lis else None, "bioguide": p["bioguideId"],
                               "name": p.get("name"), "party": p.get("party"),
                               "state": p.get("state"), "position": pos})
    count = {k: sum(1 for p in d["positions"] if p["position"] == k)
             for k in ("Yea", "Nay", "Present", "Not Voting")}
    question = vote.get("question")
    amend = S_AMDT.search(question or "") or AMENDMENT.search(question or "")
    d.update({"question": question, "description": None, "legis_num": legis_num(question),
              "result": vote.get("result"), "vote_type": None,
              "amendment_num": "S.Amdt. {0}".format(amend.group(1)) if amend else None,
              "yeas": count["Yea"], "nays": count["Nay"], "present": count["Present"] or None,
              "not_voting": count["Not Voting"] or None})
    return d, None


def fill_from_watch_vote(conn, client, today, tax=None, wl=None, log=print, budget=None,
                         limit=WV_MAX_VOTES):
    """This session's Senate roll calls that neither senate.gov nor the Record
    gave, from watch.vote's public API. Returns (stored, ours, gaps)."""
    tax = tax if tax is not None else filt.load_taxonomy(usr.TAXONOMY)
    wl = wl if wl is not None else usr.empty_watchlist()
    try:
        todo = wv_missing(conn, client, today)
    except (FetchError, ValueError) as exc:
        _gap(conn, today, "watch.vote list: {0}".format(exc))
        conn.commit()
        log("  [gap] watch.vote did not answer: {0}".format(str(exc)[:80]))
        return 0, 0, 1
    stored = ours = gaps = 0
    for n, (vote_id, roll, date) in enumerate(todo):
        if n >= limit or (budget is not None and budget.exhausted()):
            log("  watch.vote: {0} roll call(s) left for the next run".format(len(todo) - n))
            break
        key = "senate-{0}-{1}-{2}".format(us_store.congress_on(date), us_store.session_on(date),
                                          roll)
        try:
            d, why = wv_vote(conn, client, vote_id)
        except (FetchError, ValueError) as exc:
            d, why = None, str(exc)
        if d is None or d["roll"] != roll:
            detail = "{0}: {1}; nothing stored".format(key, why or "watch.vote roll number differs")
            _gap(conn, today, detail)
            conn.commit()
            log("  [gap] " + detail)
            gaps += 1
            continue
        row = dict(d, congress=us_store.congress_on(date), session=us_store.session_on(date),
                   date=date, amendment_author=None, amendment_text=None,
                   amendment_key=usr.senate_amendment_key(us_store.congress_on(date),
                                                          d["amendment_num"]),
                   purpose_source=None)
        _key, areas = usr.store_division(conn, row, tax, wl, today)
        conn.execute("UPDATE us_divisions SET record_source=? WHERE division_key=?",
                     (WV_SOURCE, key))
        conn.commit()
        stored += 1
        ours += usr.on_our_ground(areas)
        log("  {0} vote {1} (watch.vote): {2}-{3}, {4}".format(
            date, roll, d["yeas"], d["nays"], (d["question"] or "")[:70]))
    return stored, ours, gaps


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--since", help="first Record day (default: the last stored Senate vote's)")
    ap.add_argument("--until", help="last Record day (default: today)")
    ap.add_argument("--budget-seconds", type=float, default=BUDGET_S)
    ap.add_argument("--no-watch-vote", action="store_true",
                    help="read the Record only, not watch.vote after it")
    ap.add_argument("--history", action="store_true",
                    help="a past period (the history backfill): match names against the "
                         "senators in office on each day; no watch.vote; exit 3 on gaps")
    ap.add_argument("--repair-cut", action="store_true",
                    help="add the positions left out of stored Record votes by a list's "
                         "last name cut short (the 'no senator for' gaps); nothing else")
    args = ap.parse_args()
    if args.repair_cut:
        today = datetime.date.today().isoformat()
        client = guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), FEED)
        conn = db.init_db(db.connect(args.db))
        try:
            roster = TermRoster.fetch(client)
        except (FetchError, ValueError) as exc:
            print("  [gap] the senators' terms did not answer: {0}".format(str(exc)[:80]))
            return 1
        r, a, left = repair_cut(conn, client, today, roster,
                                budget=drain.Budget(args.budget_seconds))
        conn.close()
        print("us-senate-record: repaired {0} vote(s), {1} position(s) added, {2} left".format(
            r, a, left))
        return 3 if left else 0
    if args.history and not args.since:
        ap.error("--history needs --since")
    today = datetime.date.today().isoformat()
    http = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    http.set_host_throttle(WV_HOST, WV_PACE_S)
    client = guard(http, FEED)
    conn = db.init_db(db.connect(args.db))
    budget = drain.Budget(args.budget_seconds)
    stored, ours, gaps = pull(conn, client, today, since=args.since, until=args.until,
                              budget=budget, history=args.history)
    print("us-senate-record: {0} new Senate vote(s) from the Congressional Record, "
          "{1} on our ground, {2} gap(s)".format(stored, ours, gaps))
    if args.history:
        conn.close()
        return 3 if gaps else 0
    if not args.no_watch_vote and not budget.exhausted():
        s, o, g = fill_from_watch_vote(conn, client, today, budget=budget)
        print("us-senate-record: {0} more from watch.vote, {1} on our ground, "
              "{2} gap(s)".format(s, o, g))
        gaps += g
    conn.close()
    return 1 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
