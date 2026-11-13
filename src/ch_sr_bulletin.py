"""Swiss Council of States (Staenderat): every member's vote, spring 2014 to
winter 2021, from the Amtliches Bulletin's vote protocols (13 November 2026).

The Staenderat publishes its votes as a spreadsheet per session only from
the Fruehjahrssession 2022 (tools/ch_rollcalls.py reads those). Before that,
from the Fruehjahrssession 2014 when it began voting electronically, each
vote whose names were published has a one-page PDF protocol:

    https://www.parlament.ch/poly/AbstimmungSR/<leg>/out/Abstimmung_<leg>_<VoteId>.pdf

  * <leg> is the legislature of the session (49 to HS15, 50 from WS15, 51
    from WS19); the wrong one is a 404.
  * <VoteId> is the Staenderat's own running "Erfassung-Nr.", the same number
    the spreadsheets call Referenznummer, so a vote is keyed 'sr-<VoteId>'
    whichever source read it.

THERE IS NO LISTING (the directory pages answer an F5 "Request Rejected").
The Bulletin's OData Transcript entity carries each Staenderat vote's result
block with its VoteId, business and day; a protocol exists only when the
block's text holds [NAM] (names published). Before 2022 the council named
only final votes, votes on the whole, spending-brake votes and votes taken
on request (Art. 44a GRS): measured on 13 November 2026, 1,821 of the
4,154 votes of 3 March 2014 to 31 January 2022. The others have totals only
and are not stored here.

THE PROTOCOL gives names and canton, never a PersonNumber: two columns of
"<Lastname> <Firstname> <sym> <canton>", where + is Ja, - Nein, =
Enthaltung, E excused (Art. 44a Abs. 6 GRS), 0 did not take part and P the
President, who does not vote. A long name wraps over lines ("Gmuer-" /
"Schoenenberger" / "Andrea + LU ..."). Members are matched on "Lastname
Firstname" and canton against MemberCouncilHistory's Staenderat mandates,
and the mandate must cover the vote's day; no match, or two, is no match.

Probe and fixtures: tests/fixtures/ch/sr_bulletin/ (PROBE.md).
"""

from __future__ import annotations

import datetime
import re
import unicodedata

PDF_URL = "https://www.parlament.ch/poly/AbstimmungSR/{0}/out/Abstimmung_{0}_{1}.pdf"
# The first electronic Staenderat vote: Fruehjahrssession 2014.
PDF_FROM = "2014-03-01"
SYMBOLS = {"+": "Ja", "-": "Nein", "=": "Enthaltung", "E": "Entschuldigt",
           "0": "Nicht teilgenommen", "P": "Präsident"}
_ENTRY = re.compile(r"(\S.*?) ([+\-=E0P]) ([A-Z]{2})(?= |$)")
_DATE = re.compile(r"Abstimmung vom / Vote du:\s*(\d{2})\.(\d{2})\.(\d{4})")
_TOTAL = re.compile(r"^([+\-=E0])\s.*?(\d+)\s*$")
_REF = re.compile(r"Erfassung-Nr\.\s*:\s*(\d+)")


def transcript_filter(session_id):
    """The OData filter for a session's Staenderat vote blocks (IdSession is
    a string on Transcript: unquoted it is a 400)."""
    return ("Language eq 'DE' and MeetingCouncilAbbreviation eq 'S' and VoteId ne null "
            "and IdSession eq '{0}'".format(int(session_id)))


TRANSCRIPT_FIELDS = "ID,VoteId,Text,MeetingDate,VoteBusinessNumber,IdSession"
HISTORY_FILTER = ("CouncilAbbreviation eq 'SR' and (DateLeaving eq null or "
                  "DateLeaving ge datetime'2014-01-01T00:00:00')")


def votes(transcript_rows):
    """[{vote_id, business_id, date, named}] of a session's vote blocks, one
    per VoteId, in order."""
    out, seen = [], set()
    for r in transcript_rows:
        try:
            vid = int(r.get("VoteId"))
        except (TypeError, ValueError):
            continue
        if vid in seen:
            continue
        seen.add(vid)
        day = str(r.get("MeetingDate") or "")
        bid = r.get("VoteBusinessNumber")
        try:
            bid = int(bid) if bid and int(bid) >= 1000000 else None
        except (TypeError, ValueError):
            bid = None
        out.append({"vote_id": vid, "business_id": bid,
                    "date": "{0}-{1}-{2}".format(day[:4], day[4:6], day[6:8]) if len(day) == 8 else None,
                    "named": "[NAM]" in (r.get("Text") or "")})
    return sorted(out, key=lambda v: v["vote_id"])


def _join_wrapped(lines):
    """Member lines with a wrapped name joined back: a line holding no entry
    is the start of the next line's first name ('Gmuer-' + 'Schoenenberger'
    + 'Andrea + LU ...')."""
    out, carry = [], ""
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if not _ENTRY.search(line):
            carry = carry + line if carry.endswith("-") or not carry else carry + " " + line
            continue
        if carry:
            line = (carry + line) if carry.endswith("-") and not carry.endswith(" -") else carry + " " + line
            carry = ""
        out.append(line)
    return out


def parse_protocol(text):
    """One protocol's text -> {ref, date, short_number, draft, subject,
    meaning_yes, meaning_no, totals, members: [(name, position, canton)]}.
    Raises ValueError when the text is not a Staenderat vote protocol."""
    lines = [ln.rstrip() for ln in (text or "").splitlines()]
    try:
        start = next(i for i, ln in enumerate(lines) if ln.startswith("Abstimmung vom / Vote du:"))
        end = next(i for i, ln in enumerate(lines) if ln.startswith("Legende"))
    except StopIteration:
        raise ValueError("not a Staenderat vote protocol")
    members = []
    for line in _join_wrapped(lines[start + 1:end]):
        for name, sym, canton in _ENTRY.findall(line):
            members.append((" ".join(name.split()), SYMBOLS[sym], canton))
    if not members:
        raise ValueError("a protocol with no members")
    totals = {}
    for ln in lines[end + 1:]:
        if ln.startswith("Bedeutung"):
            break
        m = _TOTAL.match(ln.strip())
        if m:
            totals[SYMBOLS[m.group(1)]] = int(m.group(2))
    head = lines[:start]
    body = "\n".join(lines)
    subject = []
    for i, ln in enumerate(head):
        if ln.startswith("Gegenstand / Objet du vote:"):
            subject = [ln.split(":", 1)[1].strip()] + [x.strip() for x in head[i + 1:] if x.strip()]
            break
    number = next((ln.split()[0] for ln in head[1:3] if re.match(r"^\d{2}\.\d{3}", ln.strip())), None)
    business_title = next((ln.strip() for ln in head[1:3] if re.match(r"^\d{2}\.\d{3}", ln.strip())), None)
    draft = None
    if number and re.search(r"-\d+$", number) and business_title:   # a draft: '21.035-1'
        i = head.index(next(ln for ln in head if ln.strip() == business_title))
        draft = head[i + 1].strip() if i + 1 < len(head) and not head[i + 1].startswith("Gegenstand") else None
    d = _DATE.search(body)
    ref = _REF.search(body)
    meaning = {}
    for ln in lines:
        if ln.startswith("Bedeutung Ja"):
            meaning["yes"] = ln.split(":", 1)[1].strip() or None
        elif ln.startswith("Bedeutung Nein"):
            meaning["no"] = ln.split(":", 1)[1].strip() or None
    return {"ref": int(ref.group(1)) if ref else None,
            "date": "{0}-{1}-{2}".format(d.group(3), d.group(2), d.group(1)) if d else None,
            "short_number": re.sub(r"-\d+$", "", number) if number else None,
            "business_title": re.sub(r"^\S+\s+", "", business_title) if business_title else None,
            "draft": draft, "subject": " / ".join(s for s in subject if s) or None,
            "meaning_yes": meaning.get("yes"), "meaning_no": meaning.get("no"),
            "totals": totals, "members": members}


def _fold(text):
    t = unicodedata.normalize("NFKD", text or "")
    t = "".join(c for c in t if not unicodedata.combining(c))
    return " ".join(t.replace("’", "'").lower().split())


def _odata_day(value):
    m = re.match(r"/Date\((-?\d+)", str(value or ""))
    if not m:
        return None
    return (datetime.datetime(1970, 1, 1) + datetime.timedelta(milliseconds=int(m.group(1)))
            ).date().isoformat()


class History:
    """MemberCouncilHistory's Staenderat mandates -> a protocol's names."""

    def __init__(self, rows):
        self.by_name = {}
        for r in rows:
            if not r.get("PersonNumber"):
                continue
            m = {"person_number": int(r["PersonNumber"]), "first_name": r.get("FirstName"),
                 "last_name": r.get("LastName"), "canton": r.get("CantonAbbreviation"),
                 "parl_group": r.get("ParlGroupAbbreviation"), "party": r.get("PartyAbbreviation"),
                 "from": _odata_day(r.get("DateJoining")), "to": _odata_day(r.get("DateLeaving"))}
            key = _fold("{0} {1}".format(m["last_name"] or "", m["first_name"] or ""))
            self.by_name.setdefault(key, []).append(m)

    def resolve(self, name, canton, day=None):
        """The mandate of the member printed as `name` for `canton` sitting on
        `day`, or None. Nothing is guessed: no single match is no match."""
        hits = [m for m in self.by_name.get(_fold(name), []) if m["canton"] == canton]
        if day:
            sitting = [m for m in hits if (not m["from"] or m["from"] <= day)
                       and (not m["to"] or day <= m["to"])]
            hits = sitting or hits
        people = {m["person_number"] for m in hits}
        if len(people) != 1:
            return None
        return max(hits, key=lambda m: m["from"] or "")
