"""Australia's Federal Parliament committees (29 October 2026: Chris, "fill
all gaps we can including exploring alternative methods").

WHY NOT APH. Inquiries, their terms of reference, hearings, submissions,
evidence and reports are on www.aph.gov.au, which answers every request of
ours with an Azure WAF block page (403; docs/australia-scope.md). They are
not worked around. Two open sources say a good deal of what they would:

1. THE PARLIAMENTARY HANDBOOK API (handbookapi.aph.gov.au/api/, a documented
   API in src/robots_guard's DOCUMENTED_APIS; it answers, unlike the rest of
   aph.gov.au):
     * `committees?$filter=Current eq true`: 70 committees on 29 October
       2026 (House 18, Senate 29, Joint 23), each with its chamber, type
       ('Senate Legislative and General Purpose Standing', 'Joint Select',
       ...), start date and the Parliaments it sat in (ParliamentList);
     * `committeemembers('<CID>')`: every member it ever had, with the PHID,
       the role ('Chair, Member', 'Deputy Chair', 'Substitute member') and
       the service dates (an open one ends '0001-01-01'). Only the key form
       answers ('$filter' on CID is refused).
   STALE MEMBERSHIP. "Current" is not always current: CH105 (the House's
   Agriculture committee) lists only the 47th Parliament, and its seven
   members' services are still open although the House that appointed them
   was dissolved on 28 March 2025. So, as the Parliament's own rules have
   it: a committee whose ParliamentList lacks the current Parliament is
   stale (kept, never shown as current); a House or joint committee's
   membership ends with the House, so an open service there that began
   before the current Parliament first met is stale; and a member the store
   knows has left Parliament (au_members.current = 0) is stale wherever.
   Each stale row carries why (`stale`), and the page counts seats only from
   the rest. A seat is a Member, Chair or Deputy Chair; a Senate "substitute
   member" or "participating member" is not.

2. THE HANSARD's COMMITTEES sections (the OpenAustralia scrapedxml day files
   the divisions read): one minor heading per item, "<committee>; <event>",
   with the words said. Kept, as au_committee_events:
     * 'report': a report presented ("I present the report of the Finance
       and Public Administration References Committee on financial support
       for ..."), its subject from those words;
     * 'response': a government response to a report presented;
     * 'reference': a matter or bill referred by motion "for inquiry and
       report by <date>", with whether the Senate agreed (its "Question
       agreed to", or the division's count);
     * 'referral': each bill the Selection of Bills Committee's report
       recommends be referred, to which committee and by when (the report
       is incorporated in the Hansard; whether the Senate adopted it is said
       the same way);
     * 'reporting_date': a reporting date extended ("be extended to
       <date>");
     * 'appointment' (a select committee established, its terms and
       reporting date), 'membership' (a change), 'other' (a direction to a
       committee, a scrutiny digest...).
   Bills are the section's <bills> tags and the titles the words name,
   joined to au_bills by title.

WHAT IS NOT HERE, said on the page: hearings, witnesses, submissions and
evidence, terms of reference beyond what the motion says, and reports' text
(all on aph.gov.au); a report the Hansard records only by its title in a
list is kept as that line.

Pure functions over the raw replies; the collector is tools/au_committees.py.
"""

from __future__ import annotations

import datetime
import json
import re
import xml.etree.ElementTree as ET

FEED = "au-committees"
API = "https://handbookapi.aph.gov.au/api/"
COMMITTEES_URL = API + "committees?$filter=Current%20eq%20true"
MEMBERS_URL = API + "committeemembers('{0}')"
CURRENT_PARLIAMENT = 48
FIRST_MEETING = "2025-07-22"       # the 48th Parliament first met (tools/au_monitor.FIRST_MEETING)
EXCERPT = 600
OA_PAGE = {"house": "https://www.openaustralia.org.au/debate/?id={0}",
           "senate": "https://www.openaustralia.org.au/senate/?id={0}"}
SEAT_ROLES = ("Member", "Chair", "Deputy Chair")
MONTHS = {m: n for n, m in enumerate(("january", "february", "march", "april", "may", "june", "july",
                                      "august", "september", "october", "november", "december"), 1)}

NOT_COLLECTED = ("Not collected: public hearings, witnesses, submissions and evidence, inquiries' full terms of "
                 "reference and the reports' own text. They are published only on aph.gov.au, which refuses our "
                 "collectors (an Azure WAF block page); they are not worked around.")


class Unreadable(ValueError):
    """The Handbook answered with something that is not its list."""


def _value(payload, what):
    rows = payload.get("value") if isinstance(payload, dict) else payload
    if not isinstance(rows, list):
        raise Unreadable("no {0} in the answer".format(what))
    return rows


def _day(value):
    v = (value or "").strip()[:10]
    return "" if not v or v.startswith("0001") else v


# --- the Handbook -------------------------------------------------------------

def parse_committees(payload):
    """[{cid, name, chamber, ctype, started, ended, parliaments, member_count}]."""
    out = []
    for r in _value(payload, "committees"):
        cid = (r.get("CID") or "").strip()
        if not cid:
            continue
        out.append({"cid": cid, "name": " ".join((r.get("CommitteeName") or "").split()),
                    "chamber": (r.get("CommitteeChamber") or "").strip(),
                    "ctype": (r.get("CommitteeType") or "").strip(),
                    "started": _day(r.get("StartDate")), "ended": _day(r.get("EndDate")),
                    "parliaments": sorted(int(p) for p in (r.get("ParliamentList") or []) if str(p).isdigit()),
                    "member_count": r.get("CurrentMemberCount")})
    if not out:
        raise Unreadable("no committee with a CID")
    return out


def committee_stale(c, parliament=CURRENT_PARLIAMENT):
    """Why a committee the Handbook calls current is not, or None."""
    if c["ended"]:
        return "the Handbook gives it an end date ({0})".format(c["ended"])
    if c["parliaments"] and parliament not in c["parliaments"]:
        return ("the Handbook lists it for the {0} Parliament(s) only, not the {1}th, though it marks it "
                "current").format(", ".join("{0}th".format(p) for p in c["parliaments"]), parliament)
    return None


def parse_members(payload):
    """[{phid, name, roles, started, ended}] for one committee, every service."""
    out = []
    for r in _value(payload, "committee members"):
        phid = (r.get("PHID") or "").strip()
        if not phid:
            continue
        out.append({"phid": phid, "name": " ".join((r.get("Name") or "").split()),
                    "roles": " ".join((r.get("MemberTypes") or "").split()),
                    "started": _day(r.get("ServiceStartDate")), "ended": _day(r.get("ServiceEndDate"))})
    return out


def member_stale(m, committee, left=False):
    """Why an open service is not a current seat, or None (see STALE MEMBERSHIP)."""
    if m["ended"]:
        return None
    why = committee_stale(committee)
    if why:
        return "the committee is stale: " + why
    if committee["chamber"] in ("House", "Joint") and m["started"] and m["started"] < FIRST_MEETING:
        return ("a House or joint committee's membership ends with the House; this service began {0}, before "
                "the {1}th Parliament first met ({2})").format(m["started"], CURRENT_PARLIAMENT, FIRST_MEETING)
    if left:
        return "the member is no longer in Parliament (au_members)"
    return None


def is_seat(roles):
    parts = [p.strip() for p in (roles or "").split(",")]
    return any(p in SEAT_ROLES for p in parts)


def display_name(handbook):
    """'WHITEAKER, Ellie' -> 'Ellie Whiteaker'; 'BROCKMAN, William (Slade)' ->
    'Slade Brockman' (the name in brackets is the one the member goes by)."""
    surname, _, rest = (handbook or "").partition(",")
    known = re.search(r"\(([^)]+)\)", rest)
    first = known.group(1).strip() if known else rest.strip()
    last = re.sub(r"[A-Z]{2,}", lambda m: m.group(0)[0] + m.group(0)[1:].lower(), surname.strip())
    last = re.sub(r"\bMc([a-z])", lambda m: "Mc" + m.group(1).upper(), last)
    return " ".join(x for x in (first, last) if x)


# --- the Hansard ---------------------------------------------------------------

EVENTS = (
    (re.compile(r"^government responses? to (?:the )?reports?", re.I), "response"),
    (re.compile(r"^(?:interim |final |additional )?reports?$", re.I), "report"),
    (re.compile(r"^references?$", re.I), "reference"),
    (re.compile(r"^(?:reporting dates?|extension of time)", re.I), "reporting_date"),
    (re.compile(r"^(?:appointment|establishment)", re.I), "appointment"),
    (re.compile(r"^membership", re.I), "membership"),
)
_DATE = r"(\d{1,2} (?:January|February|March|April|May|June|July|August|September|October|November|December) \d{4})"
_REPORT_BY = re.compile(r"for inquiry and report by " + _DATE, re.I)
_EXTENDED = re.compile(r"(?:be extended to|extended to|now report by|report by) " + _DATE, re.I)
_REFERRAL = re.compile(r"^\([a-z]{1,3}\)\s*(?P<bills>.+?)\s+be referred(?: immediately)? to the (?P<cmte>.+?) for "
                       r"inquiry and report by " + _DATE, re.I)
_BILL_TITLE = re.compile(r"((?:[A-Z(][\w'’()\-–,.]*\s+){1,24}?Bill \d{4}(?: \[No\. \d+\])?)")
def iso_date(text):
    m = re.match(r"(\d{1,2}) (\w+) (\d{4})", (text or "").strip())
    if not m or m.group(2).lower() not in MONTHS:
        return None
    try:
        return datetime.date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1))).isoformat()
    except ValueError:
        return None


def _squash(text):
    return " ".join((text or "").replace("\xa0", " ").split())


def _office(raw):
    """'uk.org.publicwhip/lord/100917' -> 'lord/100917'."""
    parts = (raw or "").rsplit("/", 2)
    return "/".join(parts[-2:]) if len(parts) >= 2 and parts[-1] not in ("unknown", "") else None


def _segment(raw):
    return (raw or "").rsplit("/", 1)[-1] or None


def event_kind(minor):
    committee, _, what = (minor or "").rpartition(";")
    committee, what = _squash(committee), _squash(what)
    if not committee:
        return None, None
    if committee.lower().startswith("selection of bills committee") and what.lower().startswith("report"):
        return committee, "referrals"
    for pattern, kind in EVENTS:
        if pattern.match(what):
            return committee, kind
    return committee, "other"


_CONNECT = frozenset(("and", "of", "the", "for", "to", "on", "in", "with", "&", "a", "an", "at", "by"))
_YEAR = re.compile(r"^\d{4}(?: \[No\. \d+\])?$")


def bill_titles(text):
    """Bill titles named in a passage, verbatim, in order: 'the provisions of
    the Domestic Gas Reservation Bill 2026, Domestic Gas Reservation Levy Bill
    2026, and ...' gives each one. Walks back from each 'Bill <year>' over
    capitalised words, anything in brackets and the small words between
    them, stopping at the previous title, a comma or a lower-case word."""
    words = (text or "").split()
    out = []
    for i in range(1, len(words)):
        if words[i - 1] != "Bill" or not re.match(r"^\d{4}\b", words[i]):
            continue
        year = re.match(r"^\d{4}", words[i]).group(0)
        got, depth, j = ["Bill", year], 0, i - 2
        while j >= 0:
            w = words[j]
            if depth == 0 and (w.endswith(",") or w.endswith(";") or w.endswith(":") or re.match(r"^\d{4}\W*$", w)):
                break
            depth += w.count(")") - w.count("(")
            if depth > 0 or w.startswith("(") or w[0].isupper() or w[0].isdigit() or w.lower() in _CONNECT \
                    or w.endswith(")"):
                got.insert(0, w)
                if depth < 0:
                    depth = 0
                j -= 1
                continue
            break
        while got and (got[0].lower() in _CONNECT or got[0].lower() in ("provisions", "exposure", "draft")):
            got.pop(0)
        title = " ".join(got).strip(" ,;")
        if len(got) > 2 and title not in out:
            out.append(title)
    return out


_END = r"(?=,? together with\b|, entitled\b|,? and I move\b|\.\s*I move\b|\.?\s*I seek leave\b|,? and seek leave\b|\.\s|\.$|$)"
_SUBJECTS = (
    re.compile(r"\binquiry into (?:the )?(?P<s>.+?)" + _END, re.I),
    re.compile(r"\bentitled[:,]?\s+(?P<s>.+?)" + _END, re.I),
    re.compile(r"\breport of the [^.]*?Committee on (?![A-Z])(?P<s>.+?)" + _END),
    re.compile(r"\bI present (?:the |an |a )?(?P<s>.+?)" + _END, re.I),
)


_PROCEDURE = re.compile(r"^(?:Leave granted|by leave|I move|At the request of [^,]+, I move|I, and also on behalf|"
                        r"The question is|Question agreed to|I seek leave)\b[^.]{0,80}[.:\u2014-]?\s*$", re.I)


def _subject(paras):
    first = " ".join(paras[:1])
    for pattern in _SUBJECTS:
        m = pattern.search(first)
        if m and len(m.group("s")) > 8:
            return _squash(m.group("s")).rstrip(".,")
    return None


def _clip(text, n=EXCERPT):
    t = _squash(text)
    return t if len(t) <= n else t[:n - 1].rsplit(" ", 1)[0] + "…"


def _outcome(section):
    """'agreed', 'negatived' or None from what the chair said and the divisions
    in a section (the last decision counts: an amendment's division comes first)."""
    got = None
    for kind, value in section["decisions"]:
        if kind == "said":
            low = value.lower()
            if "question agreed to" in low or "report adopted" in low:
                got = "agreed"
            elif "question negatived" in low:
                got = "negatived"
        elif kind == "division":
            ayes, noes = value
            got = "agreed" if ayes > noes else "negatived"
    return got


def _sections(root):
    """The COMMITTEES sections of one scrapedxml day file: each a dict with
    the minor heading, its <bills> tags, the first speech's paragraphs, all
    paragraphs, the decisions in order, and the first speech's id and speaker."""
    major, cur, out = None, None, []
    for el in root:
        tag = el.tag
        if tag == "major-heading":
            major = _squash("".join(el.itertext())).upper()
            cur = None
        elif tag == "minor-heading":
            cur = None
            if major == "COMMITTEES":
                cur = {"minor": _squash("".join(el.itertext())), "bills": [], "first": [], "paras": [],
                       "decisions": [], "segment": None, "speaker": None, "office": None}
                out.append(cur)
        elif cur is None:
            continue
        elif tag == "bills":
            for b in el.iter("bill"):
                bid = (b.get("id") or "").strip()
                if re.match(r"^[rs]\d+$", bid) and bid not in cur["bills"]:
                    cur["bills"].append(bid)
        elif tag == "speech":
            paras = [_squash("".join(p.itertext())) for p in el.iter("p")]
            paras = [p for p in paras if p]
            cur["paras"] += paras
            for p in paras:
                cur["decisions"].append(("said", p))
            if not cur["first"] and el.get("talktype") != "interjection" and paras:
                cur["first"] = paras
                cur["segment"] = _segment(el.get("id"))
                cur["speaker"] = el.get("speakername")
                cur["office"] = _office(el.get("speakerid"))
        elif tag == "division":
            c = el.find("divisioncount")
            if c is not None:
                try:
                    cur["decisions"].append(("division", (int(c.get("ayes") or 0), int(c.get("noes") or 0))))
                except ValueError:
                    pass
    return out


def parse_committee_business(raw, chamber, date):
    """One scrapedxml day file -> [event]. An event: {key, chamber, date,
    committee, kind, subject, bill_titles, bills, report_by, outcome, excerpt,
    text (for classification, never stored whole), segment, speaker, url}."""
    root = ET.fromstring(raw)
    events = []
    for n, sec in enumerate(_sections(root), 1):
        committee, kind = event_kind(sec["minor"])
        if not committee:
            continue
        first = sec["first"]
        said = " ".join(first)
        url = OA_PAGE[chamber].format(sec["segment"]) if sec["segment"] else None
        base = {"chamber": chamber, "date": date, "committee": committee, "bills": list(sec["bills"]),
                "segment": sec["segment"], "speaker": sec["speaker"], "office": sec["office"], "url": url,
                "outcome": None}
        if kind == "referrals":
            m_no = re.search(r"REPORT NO\. (\d+) OF (\d{4})", " ".join(sec["paras"]))
            for i, p in enumerate(sec["paras"]):
                m = _REFERRAL.match(p)
                if not m:
                    continue
                titles = bill_titles(m.group("bills"))
                events.append(dict(base, key="{0}-{1}-{2}-r{3}".format(chamber, date, n, i), kind="referral",
                                   committee=_squash(m.group("cmte")),
                                   subject="; ".join(titles) or _clip(m.group("bills"), 200),
                                   bill_titles=titles, report_by=iso_date(m.group(3)),
                                   outcome=_outcome(sec), excerpt=_clip(p),
                                   text=p, via="Selection of Bills Committee report {0}".format(
                                       "No. {0} of {1}".format(*m_no.groups()) if m_no else "").strip()))
            continue
        if kind in ("reference", "appointment"):
            whole = " ".join(sec["first"])
            m = _REPORT_BY.search(whole) or _EXTENDED.search(whole)
            titles = bill_titles(" ".join(p for p in first[:3] if "Bill" in p))
            matters = [p for p in first if re.match(r"^\([a-z]{1,3}\)", p)]
            motion = next((p for p in first if re.search(r"\bbe (?:referred|established)\b", p)), "")
            # "That the following matter be referred to the X Committee for
            # inquiry and report by 20 November 2026: The rise in ..." -> "The rise in ..."
            motion = re.sub(r"^That the following matters? be referred to .*?" + _DATE + r"[^:]*:\s*", "", motion) or motion
            said_ = [p for p in first if not _PROCEDURE.match(p)]
            subject = "; ".join(titles) or _clip(" ".join(matters[:2]) or motion or " ".join(said_[:1]) or said, 240)
            events.append(dict(base, key="{0}-{1}-{2}".format(chamber, date, n), kind=kind,
                               subject=subject, bill_titles=titles, report_by=iso_date(m.group(1)) if m else None,
                               outcome=_outcome(sec), excerpt=_clip(said), text=" ".join(first[:12])))
            continue
        if kind == "reporting_date":
            m = _EXTENDED.search(said)
            if not m:
                continue                 # "If there is no objection, the business is postponed."
            subj = re.search(r"report of the .+? on (.+?) be extended", said, re.I)
            events.append(dict(base, key="{0}-{1}-{2}".format(chamber, date, n), kind=kind,
                               subject=_squash(subj.group(1)) if subj else None,
                               bill_titles=bill_titles(said), report_by=iso_date(m.group(1)) if m else None,
                               outcome=_outcome(sec), excerpt=_clip(said), text=said))
            continue
        titles = bill_titles(" ".join(first[:1]))
        events.append(dict(base, key="{0}-{1}-{2}".format(chamber, date, n), kind=kind,
                           subject=_subject(first) or (titles[0] if titles else None),
                           bill_titles=titles, report_by=None, excerpt=_clip(said),
                           text=" ".join(first[:8])))
    return events


# --- storing (read by the page and the agenda) ----------------------------------

def dumps(values):
    return json.dumps(list(values or []), ensure_ascii=False)


def loads(raw):
    try:
        got = json.loads(raw) if isinstance(raw, str) else (raw or [])
    except (TypeError, ValueError):
        return []
    return list(got) if isinstance(got, list) else []


def norm_committee(name):
    """A committee's name as a key: 'Senate Economics Legislation Committee',
    'Economics Legislation Committee' and 'Economics: Legislation' agree."""
    n = (name or "").lower()
    n = re.sub(r"\b(senate|standing|parliamentary|joint|select|committee|the|on|of|for|house of representatives)\b", " ", n)
    n = re.sub(r"[^a-z0-9]+", " ", n)
    return " ".join(n.split())


def tab_of(committee, chamber):
    """'Joint' for a joint committee, else the chamber whose Hansard recorded it."""
    if re.search(r"\bjoint\b", committee or "", re.I):
        return "Joint"
    return "Senate" if chamber == "senate" else "House"


# --- the store ---------------------------------------------------------------------

def store_committees(conn, rows, stamp):
    for c in rows:
        conn.execute(
            "INSERT INTO au_committees (cid, name, chamber, ctype, started, ended, parliaments, member_count, stale, "
            "first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(cid) DO UPDATE SET name=excluded.name, "
            "chamber=excluded.chamber, ctype=excluded.ctype, started=excluded.started, ended=excluded.ended, "
            "parliaments=excluded.parliaments, member_count=excluded.member_count, stale=excluded.stale, "
            "last_seen=excluded.last_seen",
            (c["cid"], c["name"], c["chamber"], c["ctype"], c["started"], c["ended"] or None, dumps(c["parliaments"]),
             c["member_count"], committee_stale(c), stamp, stamp))
    conn.commit()


def store_members(conn, committee, rows, stamp):
    """Every service of one committee; `stale` says why an open one is no seat."""
    left = {r[0] for r in conn.execute("SELECT phid FROM au_members WHERE phid IS NOT NULL AND current = 0")}
    held = {r[0] for r in conn.execute("SELECT phid FROM au_members WHERE phid IS NOT NULL AND current = 1")}
    conn.execute("DELETE FROM au_committee_members WHERE cid = ?", (committee["cid"],))
    for m in rows:
        conn.execute(
            "INSERT OR REPLACE INTO au_committee_members (cid, phid, name, roles, started, ended, stale, last_seen) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (committee["cid"], m["phid"], m["name"], m["roles"], m["started"], m["ended"] or None,
             member_stale(m, committee, left=m["phid"] in left and m["phid"] not in held), stamp))
    conn.execute("UPDATE au_committees SET members_read = ? WHERE cid = ?", (stamp, committee["cid"]))
    conn.commit()


def store_events(conn, chamber, date, events, stamp):
    """Replace one day's events with this read of it."""
    conn.execute("DELETE FROM au_committee_events WHERE chamber = ? AND date = ?", (chamber, date))
    for e in events:
        conn.execute(
            "INSERT OR REPLACE INTO au_committee_events (event_key, chamber, date, committee, kind, subject, "
            "bill_titles, bills, report_by, outcome, via, excerpt, speaker, office_id, own_areas, areas, areas_from, "
            "matched_terms, tier, url, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (e["key"], chamber, date, e["committee"], e["kind"], e.get("subject"), dumps(e.get("bill_titles")),
             dumps(e.get("bills")), e.get("report_by"), e.get("outcome"), e.get("via"), e.get("excerpt"),
             e.get("speaker"), e.get("office"), dumps(e.get("own_areas")), dumps(e.get("areas")),
             e.get("areas_from"), dumps(e.get("terms")), e.get("tier"), e.get("url"), stamp, stamp))
    conn.commit()


# --- the page --------------------------------------------------------------------

PARTY = {"Australian Labor Party": "ALP", "Liberal Party": "LIB", "Liberal National Party": "LNP",
         "National Party": "NAT", "Australian Greens": "GRN", "Pauline Hanson's One Nation Party": "ONP",
         "Independent": "IND", "Jacqui Lambie Network": "JLN", "United Australia Party": "UAP",
         "Centre Alliance": "CA", "Katter's Australian Party": "KAP", "Country Liberal Party": "CLP",
         "Australia's Voice": "AV"}
HIDDEN = (11,)
KIND_LABEL = {"referral": "Referred to the committee", "reference": "Referral moved", "reporting_date":
              "Reporting date changed", "appointment": "Select committee moved", "membership": "Membership change",
              "other": "In the Hansard"}


def _rows(conn, sql, args=()):
    try:
        return conn.execute(sql, args).fetchall()
    except Exception:                                       # noqa: BLE001 - a table this store lacks
        return []


def panel(conn):
    """{tab: [[line, None]]}: the current committees with their seats, from
    the Handbook, stale committees and services left out."""
    parties = {r[0]: PARTY.get(r[1], r[1]) for r in _rows(conn, "SELECT phid, party FROM au_members WHERE phid IS NOT NULL")}
    known = {r[0]: r[1] for r in _rows(conn, "SELECT phid, name FROM au_members WHERE phid IS NOT NULL AND name IS NOT NULL")}
    seats = {}
    for cid, phid, name, roles in _rows(conn, "SELECT cid, phid, name, roles FROM au_committee_members "
                                              "WHERE ended IS NULL AND stale IS NULL ORDER BY cid, name"):
        if is_seat(roles):
            seats.setdefault(cid, []).append((phid, name, roles))
    out = {}
    for cid, name, chamber, ctype, read in _rows(conn, "SELECT cid, name, chamber, ctype, members_read FROM au_committees "
                                                       "WHERE stale IS NULL ORDER BY name"):
        tab = "Joint" if chamber == "Joint" else ("Senate" if chamber == "Senate" else "House")
        got = seats.get(cid, [])
        if not read:
            line = "{0} ({1}): members not read yet".format(name, ctype)
        else:
            chair = [known.get(p) or display_name(n) for p, n, r in got if r.startswith("Chair")]
            split = {}
            for phid, _n, _r in got:
                party = parties.get(phid) or "party not matched"
                split[party] = split.get(party, 0) + 1
            line = "{0} ({1}): {2} seat{3}{4}{5}".format(
                name, ctype, len(got), "" if len(got) == 1 else "s",
                "; " + ", ".join("{0} {1}".format(k, v) for k, v in sorted(split.items(), key=lambda kv: (-kv[1], kv[0])))
                if got else "", "; chair " + chair[0] if chair else "")
        out.setdefault(tab, []).append([line, None])
    return out


def _card_key(committee, bills, titles, subject):
    if bills:
        return (norm_committee(committee), "b:" + ",".join(sorted(bills)))
    if titles:
        return (norm_committee(committee), "t:" + ",".join(sorted(t.lower() for t in titles)))
    return (norm_committee(committee), "s:" + re.sub(r"[^a-z0-9]+", " ", (subject or "").lower()).strip()[:60])


def inquiries(conn, labels, today):
    """{tab: [cards]} in src/committees_page's card shape: one per inquiry or
    bill on our issues, from the Hansard's committee business (see the
    module docstring). Each Hansard item is a line under 'In the Hansard';
    a reporting date still ahead is a line of its own (the page's Coming up);
    reports and government responses are the publications."""
    today = today.isoformat() if hasattr(today, "isoformat") else str(today)[:10]
    groups = {}
    for (key, chamber, date, committee, kind, subject, titles, bills, report_by, outcome, via, excerpt, areas,
         url) in _rows(conn, "SELECT event_key, chamber, date, committee, kind, subject, bill_titles, bills, report_by, "
                             "outcome, via, excerpt, areas, url FROM au_committee_events ORDER BY date, event_key"):
        shown = [a for a in (int(x) for x in loads(areas) if str(x).isdigit()) if a not in HIDDEN]
        bills_, titles_ = loads(bills), loads(titles)
        g = groups.setdefault(_card_key(committee, bills_, titles_, subject), {
            "committee": committee, "chamber": chamber, "titles": [], "subject": None, "ar": set(), "s": [], "p": [],
            "report_by": None, "moved": [], "reported": None, "terms": ""})
        g["ar"].update(shown)
        if titles_ and not g["titles"]:
            g["titles"] = titles_
        if subject and (not g["subject"] or kind in ("reference", "appointment", "referral")):
            g["subject"] = subject
        if kind in ("report", "response"):
            interim = bool(re.search(r"\binterim\b", excerpt or "", re.I))
            g["p"].append({"d": date, "ty": "Report" if kind == "report" else "Government Response",
                           "t": (("Interim report" if interim else "Report") if kind == "report" else "Government response")
                           + (": " + subject if subject else ""), "u": url or "", "dep": "", "rt": 0, "id": len(g["p"]) + 1,
                           "ans": False})
            if kind == "report" and not interim:
                g["reported"] = date
            continue
        if kind in ("reference", "referral", "appointment") and outcome != "negatived":
            g["moved"].append(date)
            if kind in ("reference", "appointment") and excerpt and not g["terms"]:
                g["terms"] = excerpt
        if report_by and outcome != "negatived" and kind in ("reference", "referral", "appointment", "reporting_date"):
            g["report_by"] = report_by
        what = KIND_LABEL.get(kind, "In the Hansard")
        if outcome:
            what += " ({0})".format("agreed" if outcome == "agreed" else "negatived")
        bits = [via] if via else []
        if report_by:
            bits.append("report by " + report_by)
        g["s"].append({"d": date, "e": "", "ty": what, "loc": "Senate" if chamber == "senate" else "House",
                       "tr": "", "w": [], "b": "; ".join(bits) or (excerpt or "")[:200], "u": url or ""})
    out = {}
    for (committee, _k), g in groups.items():
        if not g["ar"]:
            continue
        resp = [p for p in g["p"] if p["ty"] == "Government Response"]
        for p in g["p"]:
            if p["ty"] == "Report" and resp:
                p["ans"] = True
        if g["report_by"] and g["report_by"] >= today and not g["reported"]:
            g["s"].append({"d": g["report_by"], "e": "", "ty": "Reporting date", "loc": "", "tr": "", "w": [],
                           "b": "The committee is due to report", "u": ""})
        dates = [s["d"] for s in g["s"]] + [p["d"] for p in g["p"]]
        live = bool(g["moved"]) and not g["reported"]
        title = "; ".join(g["titles"]) if g["titles"] else (g["subject"] or g["committee"])
        tab = tab_of(g["committee"], g["chamber"])
        g["p"].sort(key=lambda p: p["d"], reverse=True)
        out.setdefault(tab, []).append({
            "i": "", "t": title, "ty": "Bill" if g["titles"] else "Inquiry", "c": g["committee"], "h": "",
            "st": "open" if live else "closed", "od": min(dates) if dates else "",
            "cd": "" if live else (g["reported"] or (max(dates) if dates else "")),
            "sc": g["terms"], "more": False, "u": "",
            "ar": [labels.get(a, str(a)) for a in sorted(g["ar"])], "ev": [], "s": g["s"], "p": g["p"],
            "sh": "In the Hansard", "su": ["Hansard item", "Hansard items"]})
    for tab, cards in out.items():
        cards.sort(key=lambda c: max([s["d"] for s in c["s"]] + [p["d"] for p in c["p"]] + [""]), reverse=True)
        for n, c in enumerate(cards):
            c["i"] = "au{0}{1}".format(tab[:1].lower(), n)
    return out
