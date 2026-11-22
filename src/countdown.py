"""The countdown: what is coming up on our issues, nearest days first.

Christopher approved the "A · Countdown" layout on 15 October 2026 for the UK
weekly edition (the canvas) and its Monday channel post. One timeline holds
Westminster, the Northern Ireland Assembly, Holyrood, the Senedd and the
devolved governments, every row tagged with where it happens:

  * BIG DATES: the rows the judge scored 3, at most three, inside the 8-week
    horizon, nearest first. Each gets When, Where, issue, a linked title with
    its lead member, and one line of Context (the last Commons vote on the
    issue where the vote tracker has one, else the judge's why-line).
  * THIS WEEK: Monday to Sunday of the edition week, plus "All week" rows for
    bills in committee (Westminster and devolved).
  * FURTHER AFIELD: next Monday to the end of the 8-week horizon.

Slack canvas markdown has no row shading, so a big date is marked in its
table row by bold text and a "BIG DATE" marker in the When cell.

Nothing here writes to the store. The devolved tables are READ, exactly as
the old Devolved section read them: the watching-brief separation stands.
"""

from __future__ import annotations

import datetime
import json
import os
import re
from dataclasses import dataclass, field

HORIZON_WEEKS = 8
BIG_MAX = 3
BIG_SCORE = 3
BIG_LABEL = "BIG DATE"

COMMONS, LORDS = "COMMONS", "LORDS"
JOINT = "JOINT COMMITTEE"   # round 3: a joint committee of both Houses is not COMMONS
UK_GOVT = "UK GOVT"         # round 3: UK Government consultations (gov.uk)
NI_ASSEMBLY, NI_GOVT = "NI ASSEMBLY", "NI GOVT"
HOLYROOD, SCOT_GOVT = "HOLYROOD", "SCOT GOVT"
SENEDD, WELSH_GOVT = "SENEDD", "WELSH GOVT"
DEADLINE = "DEADLINE"
# Round 5 (16 October 2026): a non-departmental regulator is not the UK
# Government. Its rows carry the body's own name (Ofcom's call for evidence
# was tagged UK GOVT in the round-4 test). Keys are folded organisation names.
REGULATOR_TAGS = {"ofcom": "OFCOM", "nhs england": "NHS ENGLAND",
                  "equality and human rights commission": "EHRC", "ehrc": "EHRC",
                  "human fertilisation and embryology authority": "HFEA", "hfea": "HFEA",
                  "nice": "NICE", "general medical council": "GMC", "gmc": "GMC",
                  "care quality commission": "CQC", "nursing and midwifery council": "NMC",
                  "office for students": "OFS", "ofsted": "OFSTED", "charity commission": "CHARITY COMMISSION"}
REGULATOR = "REGULATOR"     # a regulator the table above does not name
TAGS = (COMMONS, LORDS, JOINT, UK_GOVT, NI_ASSEMBLY, NI_GOVT, HOLYROOD, SCOT_GOVT, SENEDD,
        WELSH_GOVT, DEADLINE, REGULATOR) + tuple(sorted(set(REGULATOR_TAGS.values())))


def regulator_tag(organisation, regulator=False):
    """The Where tag for a document's organisation: a regulator's own name
    (OFCOM, NHS ENGLAND, EHRC, HFEA), REGULATOR for one not named, or None
    for a government department. `organisation` may list several bodies
    ('A; B'): the first regulator found wins."""
    for org in (organisation or "").split(";"):
        key = " ".join(org.lower().split())
        if key in REGULATOR_TAGS:
            return REGULATOR_TAGS[key]
    return REGULATOR if regulator else None


_CALL_FOR = re.compile(r"\bcalls? for (evidence|input|views|information)\b", re.I)


def deadline_detail(title, doc_type=None, committee=False):
    """Round 5 (16 October 2026): the deadline wording follows the item.
    A committee inquiry: 'evidence closes'; a call for evidence: 'call for
    evidence closes' (a call for input or views says so); a consultation:
    'consultation closes'."""
    if committee:
        return "evidence closes"
    if "call_for_evidence" in (doc_type or ""):
        return "call for evidence closes"
    m = _CALL_FOR.search(title or "")
    if m:
        return "call for {0} closes".format(m.group(1).lower())
    return "consultation closes"


def _closing(detail):
    return (detail or "").endswith("closes")
NATION_GOVT = {"ni": NI_GOVT, "scotland": SCOT_GOVT, "wales": WELSH_GOVT, "nhse": "NHS England"}

# The devolved watching briefs hide migration (area 11) everywhere they are
# shown, as the old Devolved section did (run_weekly.devolved_from_store).
DEVOLVED_HIDDEN = (11,)

NOT_COLLECTED = "Holyrood and Senedd: forward business not collected yet."

_DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
_DAYS_LONG = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
              "Saturday", "Sunday"]
_MONTHS = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep",
           "Oct", "Nov", "Dec"]
_MONTHS_LONG = ["", "January", "February", "March", "April", "May", "June",
                "July", "August", "September", "October", "November",
                "December"]

# What's On categories that add nothing to the title they sit beside.
_QUIET_CATEGORIES = {"private members' bills", "legislation", "main business",
                     "main chamber business"}


# -- dates --------------------------------------------------------------------

def _date(iso):
    try:
        return datetime.date.fromisoformat(str(iso)[:10])
    except (TypeError, ValueError):
        return None


def day_label(iso):
    """The one date format everywhere: 'Thu 22 Oct'."""
    d = _date(iso)
    if not d:
        return "Not yet dated"
    return "{0} {1} {2}".format(_DAYS[d.weekday()], d.day, _MONTHS[d.month])


def short_day(iso):
    """The Slack post's date column: 'Thu 22'."""
    d = _date(iso)
    return "{0} {1}".format(_DAYS[d.weekday()], d.day) if d else ""


def long_day(iso):
    """'Thursday 22 October', for a big date's heading line."""
    d = _date(iso)
    if not d:
        return "Not yet dated"
    return "{0} {1} {2}".format(_DAYS_LONG[d.weekday()], d.day, _MONTHS_LONG[d.month])


def windows(week_commencing):
    """(week_start, week_end, further_start, horizon_end) as dates. Further
    afield runs from next Monday for 8 weeks -- exactly the window the What's
    On ingest reads (run_weekly.ingest_whatson), so nothing gathered falls
    off the page: from Mon 19 Oct it is Mon 26 Oct to Sun 20 Dec."""
    ws = _date(week_commencing)
    we = ws + datetime.timedelta(days=6)
    fs = we + datetime.timedelta(days=1)
    return ws, we, fs, fs + datetime.timedelta(days=7 * HORIZON_WEEKS - 1)


def span_label(start, end, long=False):
    """'Mon 19 to Sun 25 October' / 'Mon 26 October to 13 December'."""
    if long:
        return "{0} {1} {2} to {3} {4}".format(
            _DAYS[start.weekday()], start.day, _MONTHS_LONG[start.month],
            end.day, _MONTHS_LONG[end.month])
    if start.month == end.month:
        return "{0} {1} to {2} {3} {4}".format(
            _DAYS[start.weekday()], start.day, _DAYS[end.weekday()], end.day,
            _MONTHS_LONG[end.month])
    return "{0} {1} {2} to {3} {4} {5}".format(
        _DAYS[start.weekday()], start.day, _MONTHS_LONG[start.month],
        _DAYS[end.weekday()], end.day, _MONTHS_LONG[end.month])


# -- rows ---------------------------------------------------------------------

@dataclass
class Row:
    date: str = None           # ISO; None for a running ("All week") row
    where: str = ""            # one of TAGS
    title: str = ""            # plain text
    url: str = None
    detail: str = None         # "short debate", "committee stage", ...
    lead: str = None           # lead member
    note: str = None           # the judge's why-line, or a fact about the row
    areas: list = field(default_factory=list)
    score: int = None
    bill_id: int = None
    running: bool = False
    clock: int = 24 * 60 + 1   # minutes, for ordering within a day
    kind: str = "event"        # event | deadline | consultation | ni | sp | sd | running
    extra_md: str = None       # pre-rendered markdown after the title (running rows)
    context: str = None        # set on big dates
    big: bool = False
    venue: str = None          # What's On venue ("Main Chamber", "General Committee", ...)
    session: str = None        # NI committee session line ("Closed, 10:30 AM - 11:00 AM")
    also: list = field(default_factory=list)   # later sittings folded into this row (ISO dates)

    @property
    def when(self):
        return "All week" if self.running else day_label(self.date)

    def sort_key(self):
        return (self.date or "", self.clock, TAGS.index(self.where) if self.where in TAGS else 99,
                self.title.lower())


def issue_label(areas, names=None):
    if names is None:
        from src.digest import AREA_NAMES as names
    seen = []
    for a in areas or []:
        try:
            label = names.get(int(a))
        except (TypeError, ValueError):
            label = None
        if label and label not in seen:
            seen.append(label)
    return " · ".join(seen)


def _clean(text):
    return " ".join(str(text or "").replace("|", "/").split())


_PROCEDURAL = re.compile(r"\b(stage|reading|motion|consent|extension|amendment)\b", re.I)


def _plain_title(title):
    """'Extension of Committee Stage: Conversion Practices (Criminalisation)
    Bill (NIA Bill 45/22-27)' -> 'Conversion Practices (Criminalisation)
    Bill: extension of committee stage'. Bracketed housekeeping goes."""
    t = re.sub(r"\s*\((?:NIA Bill [^)]*|dinner break business|[A-Z][a-z]+ Committee)\)", "", _clean(title))
    m = re.match(r"^([^:]+):\s+(.+\bBill\b.*)$", t)
    if m and _PROCEDURAL.search(m.group(1)) and "Bill" not in m.group(1):
        t = "{0}: {1}".format(m.group(2), m.group(1)[:1].lower() + m.group(1)[1:].lower())
    return t


# Parliamentary filler a reader does not need in a one-line post (round 2,
# Chris, 16 October 2026: "Baroness Deech: age of consent to puberty
# blockers", not a title cut off with "...").
_FILLER = [
    (re.compile(r"^(?:the )?age (?:at which|it would be considered appropriate for) an? "
                r"(?:individual|person|child|young person) (?:to be able to |can |could |should be able to )?"
                r"consent to (?:the administration of )?", re.I), "age of consent to "),
    (re.compile(r"^(?:provision for|the provision of) the ", re.I), ""),
    (re.compile(r"^(?:the )?(?:government's|his majesty's government's) (?:plans|policy|approach) (?:for|on|to) ",
                re.I), ""),
    (re.compile(r"^(?:the )?potential merits of ", re.I), ""),
    (re.compile(r"\s+-\s+(?=(?:committee|report|second|third) (?:stage|reading))", re.I), ", "),
]
_BOUNDARIES = (": ", " - ", ", ", " and ", " on the ", " of the ", " for ", " in ")


def compress(text, limit=64):
    """A title made short by sense, not by length: filler phrases go, then
    the title is cut at the last natural boundary (colon, dash, comma, 'and')
    that fits, and only as a last resort at a word. Never an ellipsis.
    Returns (text, rewritten): rewritten says a filler phrase was removed,
    so the text now starts mid-sentence and reads lower case after a name."""
    t = _clean(text)
    rewritten = False
    for pattern, sub in _FILLER:
        t2 = pattern.sub(sub, t)
        if t2 != t and pattern.pattern.startswith("^"):
            rewritten = True
        t = t2
    if not rewritten and t:
        t = t[:1].upper() + t[1:]
    if len(t) > limit:
        t = re.sub(r"\s*\([^)]*\)", "", t)
    if len(t) > limit:
        head = t[:limit]
        cut = max((head.rfind(b) for b in _BOUNDARIES), default=-1)
        t = head[:cut].rstrip(" ,;:-") if cut >= limit // 2 else head.rsplit(" ", 1)[0].rstrip(" ,;:-")
    return t, rewritten


def short_title(row):
    """The Slack post's text for a row: 'Lead: short title'."""
    title = _plain_title(row.title)
    if row.lead:
        short, rewritten = compress(title, 72)
        base = "{0}: {1}".format(row.lead, short)
    else:
        short, rewritten = compress(title, 80)
        base = short[:1].upper() + short[1:]
    if row.kind in ("deadline", "consultation") and "closes" not in base.lower():
        base += ", " + (row.detail if _closing(row.detail) else
                        "consultation closes" if row.kind == "consultation" else "evidence closes")
    return base


def _minutes(hhmm):
    m = re.match(r"\s*(\d{1,2})[:.](\d{2})", hhmm or "")
    return int(m.group(1)) * 60 + int(m.group(2)) if m else 24 * 60 + 1


def house_tag(house, venue=None, title=None):
    """What's On house + venue -> tag. Westminster Hall is the Commons; Grand
    Committee is the Lords; a joint committee of both Houses (What's On house
    "Joint Select & Joint Committees", or a committee named "(Joint
    Committee)") is JOINT COMMITTEE (round 3, 16 October 2026: the Joint
    Committee on the Draft Conversion Practices Bill was tagged COMMONS)."""
    h = (house or "").lower()
    v = (venue or "").lower()
    if h.startswith("joint") or "(joint committee)" in (title or "").lower() \
            or re.match(r"^joint committee\b", (title or "").strip().lower()):
        return JOINT
    if "grand committee" in v or h.startswith("lord"):
        return LORDS
    if "westminster hall" in v or h.startswith("common"):
        return COMMONS
    return (house or "").upper()


def _legacy(title):
    """Rows stored before 2026-09-07 carry only the diary label:
    '4.30pm, Commons Westminster Hall debate. e-petition ...'."""
    head, _, what = (title or "").partition(". ")
    when, _, where = head.partition(", ")
    return when.strip(), where.strip(), (what or head).strip()


def _bill_for(title, ev, board_titles):
    if ev.get("bill_id"):
        try:
            return int(ev["bill_id"])
        except (TypeError, ValueError):
            pass
    low = (title or "").lower()
    for t, bid in (board_titles or {}).items():
        tl = (t or "").lower()
        if tl and (low.startswith(tl) or low.startswith("the " + tl)):
            return bid
    return None


def from_whatson(line, board_titles=None):
    """A What's On line (digest.Line with .event) -> Row."""
    ev = getattr(line, "event", None) or {}
    title = ev.get("description") or ev.get("bill_name")
    venue = ev.get("type")
    legacy_when = None
    if not title:
        legacy_when, legacy_where, title = _legacy(ev.get("title") or line.text)
        venue = venue or legacy_where
        if not ev.get("house"):
            ev = dict(ev, house=(legacy_where or line.text or "").split(" ")[0].rstrip(":"))
    url = getattr(line, "url", None) or (
        "https://whatson.parliament.uk/event/cal{0}".format(ev["event_id"])
        if ev.get("event_id") else None)
    category = (ev.get("category") or "").strip()
    detail = category.lower() if category and category.lower() not in _QUIET_CATEGORIES \
        and category.lower() not in (title or "").lower() else None
    if (venue or "") == "General Committee":
        detail = "Public Bill Committee"
    members = ev.get("members") or []
    why = ""
    if ev.get("title") is not None or ev.get("event_id"):
        why = line.text if line.text and line.text != ev.get("title") else ""
    tag = line.tag if isinstance(line.tag, int) else None
    return Row(date=getattr(line, "date", None), where=house_tag(ev.get("house"), venue, title),
               title=_clean(title), url=url, detail=detail,
               lead=members[0] if members else None, note=_clean(why) or None,
               areas=list(getattr(line, "areas", None) or []), score=tag,
               bill_id=_bill_for(title, ev, board_titles),
               clock=_minutes(ev.get("start_time") or legacy_when), kind="event", venue=venue)


def from_deadline(d):
    """A Westminster consultation or committee call for evidence -> Row."""
    evidence = d.get("type") == "Evidence"
    title = _clean(d.get("title"))
    why = _clean(d.get("why"))
    committee = d.get("committee")
    if evidence and committee and why.startswith(committee):
        why = why[len(committee):].lstrip("; ").strip()
    # A UK Government consultation (the gov.uk feed) is UK GOVT; a committee's
    # call for evidence stays DEADLINE (round 3, 16 October 2026); a
    # regulator's consultation carries the regulator's name (round 5).
    where = DEADLINE if evidence else (regulator_tag(d.get("regulator"), regulator=bool(d.get("regulator")))
                                       or UK_GOVT)
    return Row(date=d.get("deadline"), where=where, title=title, url=d.get("url"),
               detail=deadline_detail(title, committee=evidence),
               lead=None, note=why or None, areas=list(d.get("areas") or []),
               score=d.get("score"), kind="deadline",
               extra_md=committee)


def board_titles(edition):
    return {r.title: r.bill_id for r in (edition.board_rows or [])
            if getattr(r, "bill_id", None) and r.bill_id > 0}


def rows_from_edition(edition, titles=None):
    """The rows the edition already carries: What's On lines (week_ahead and
    further_ahead) and Westminster deadlines closing inside the horizon."""
    ws, _we, _fs, he = windows(edition.week_commencing)
    titles = board_titles(edition) if titles is None else titles
    rows = [from_whatson(l, titles) for l in list(edition.week_ahead or []) + list(edition.further_ahead or [])]
    rows += [from_deadline(d) for d in edition.deadlines or []
             if d.get("deadline") and ws.isoformat() <= d["deadline"] <= he.isoformat()]
    return rows


def timeline_for(edition):
    """The edition's timeline: as built from the store (run_weekly), or, for
    an edition assembled by hand (tests, tools/make_sample.py), from the
    lines it carries."""
    if edition.timeline:
        return list(edition.timeline)
    rows = rows_from_edition(edition)
    ws, _we, _fs, he = windows(edition.week_commencing)
    nation = {"Scotland": SCOT_GOVT, "Wales": WELSH_GOVT, "N. Ireland": NI_GOVT}
    for c in (edition.devolved or {}).get("consultations") or []:
        d = _date((c.get("closes") or "")[:10])
        if d and ws <= d <= he:
            rows.append(Row(date=d.isoformat(), where=nation.get(c.get("nation"), NI_GOVT),
                            title=_clean(c.get("title")), url=c.get("url"),
                            detail=deadline_detail(c.get("title")), kind="consultation"))
    rows = fold_sittings(dedupe(rows), edition.week_commencing)
    for r in mark_big(rows, edition.week_commencing):
        r.context = r.note
    return rows


# -- reading the store (read only) -------------------------------------------

def _areas(raw, hidden=DEVOLVED_HIDDEN):
    try:
        got = json.loads(raw or "[]")
    except (TypeError, ValueError):
        return []
    return [a for a in got if a not in hidden]


def _table_exists(conn, name):
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table', 'view') AND name=?",
                        (name,)).fetchone() is not None


def devolved_consultations(conn, start, end):
    """dg_consultations on our ground closing inside the window."""
    if not _table_exists(conn, "dg_consultations"):
        return []
    cols = [c[1] for c in conn.execute("PRAGMA table_info(dg_consultations)")]
    score_col = "triage_score" if "triage_score" in cols else "NULL"
    why_col = "why_it_matters" if "why_it_matters" in cols else "NULL"
    out = []
    for r in conn.execute(
            "SELECT nation, title, url, closes, areas, {0} AS score, {1} AS why "
            "FROM dg_consultations WHERE closes IS NOT NULL AND closes >= ? AND closes <= ? "
            "ORDER BY closes".format(score_col, why_col), (start.isoformat(), end.isoformat())):
        areas = _areas(r["areas"])
        if not areas:
            continue
        out.append(Row(date=r["closes"], where=NATION_GOVT.get(r["nation"], (r["nation"] or "").upper()),
                       title=_clean(r["title"]), url=r["url"], detail=deadline_detail(r["title"]),
                       note=_clean(r["why"]) or None, areas=areas, score=r["score"],
                       kind="consultation"))
    return out


_BILL_NAME = re.compile(r"^(?:[A-Za-z ]*Stage[^:]*:\s*)?(.*?\bBill\b(?:\s*\(NIA Bill [^)]*\))?)")


def _ni_bill_name(text):
    """'Conversion Practices (Criminalisation) Bill: Oral evidence from RaISe'
    -> 'Conversion Practices (Criminalisation) Bill'."""
    m = _BILL_NAME.match(_clean(text))
    if not m or "Bill" not in m.group(1):
        return None
    name = re.sub(r"\s*\(NIA Bill [^)]*\)$", "", m.group(1)).strip(" -:")
    return name or None


def ni_rows(conn, start, end):
    """NI Assembly business on our ground: the forward Order Paper (ni_items
    kind 'plenary') and committee agendas (ni_agenda)."""
    out = []
    if _table_exists(conn, "ni_items"):
        cols = [c[1] for c in conn.execute("PRAGMA table_info(ni_items)")]
        score_col = "triage_score" if "triage_score" in cols else "NULL"
        for r in conn.execute(
                "SELECT title, dated, category, areas, url, {0} AS score FROM ni_items "
                "WHERE kind = 'plenary' AND dated >= ? AND dated <= ? ORDER BY dated".format(score_col),
                (start.isoformat(), end.isoformat())):
            areas = _areas(r["areas"])
            if not areas:
                continue
            cat = (r["category"] or "").strip()
            out.append(Row(date=r["dated"], where=NI_ASSEMBLY, title=_clean(r["title"]),
                           url=r["url"], detail=("plenary" if not cat or cat == "Motion"
                                                 else "plenary, " + cat.lower()),
                           areas=areas, score=r["score"], kind="ni"))
    if _table_exists(conn, "ni_agenda"):
        seen = set()
        for r in conn.execute(
                "SELECT committee, business, item_type, session, dated, areas FROM ni_agenda "
                "WHERE dated >= ? AND dated <= ? ORDER BY dated, item_order",
                (start.isoformat(), end.isoformat())):
            areas = _areas(r["areas"])
            if not areas:
                continue
            key = (r["dated"], (r["business"] or "").lower())
            if key in seen:
                continue
            seen.add(key)
            session = r["session"] or ""
            m = re.search(r"(\d{1,2}):(\d{2})\s*(AM|PM)", session)
            clock = 24 * 60 + 1
            if m:
                h = int(m.group(1)) % 12 + (12 if m.group(3) == "PM" else 0)
                clock = h * 60 + int(m.group(2))
            out.append(Row(date=r["dated"], where=NI_ASSEMBLY, title=_clean(r["business"]),
                           detail=_clean(r["committee"]) or None, areas=areas, clock=clock,
                           kind="ni", session=session or None))
    return out


def ni_running(conn, week_start, horizon_end, lookback_days=42):
    """NI bills on our ground in committee: a committee agenda (or an Order
    Paper motion on the committee stage) names them inside the window.
    Returns [(bill name, committee, areas)]."""
    if not _table_exists(conn, "ni_agenda"):
        return []
    since = (week_start - datetime.timedelta(days=lookback_days)).isoformat()
    bills = {}
    for r in conn.execute(
            "SELECT committee, business, item_type, dated, areas FROM ni_agenda "
            "WHERE dated >= ? AND dated <= ? ORDER BY dated DESC",
            (since, horizon_end.isoformat())):
        areas = _areas(r["areas"])
        if not areas:
            continue
        name = _ni_bill_name(r["business"])
        if not name:
            continue
        kind = (r["item_type"] or "").lower()
        if "committee" not in kind and "evidence" not in kind and "deliberation" not in (r["business"] or "").lower():
            continue
        bills.setdefault(name, (name, _clean(r["committee"]), areas))
    return list(bills.values())


def forward_business(conn, start, end):
    """Holyrood and Senedd forward business, from sp_agenda / sd_agenda when
    those tables exist (another collector builds them). Returns
    (rows, note): note is the line to print for whatever is not collected."""
    rows, missing = [], []
    for table, parl, govt, label in (("sp_agenda", HOLYROOD, SCOT_GOVT, "Holyrood"),
                                     ("sd_agenda", SENEDD, WELSH_GOVT, "Senedd")):
        # db.init_db creates both tables (PR #204), so "collected" means the
        # collector has written rows, not that the table exists.
        if not _table_exists(conn, table) or \
                conn.execute("SELECT COUNT(*) FROM {0}".format(table)).fetchone()[0] == 0:
            missing.append(label)
            continue
        cols = [c[1] for c in conn.execute("PRAGMA table_info({0})".format(table))]
        body_col = next((c for c in ("body", "house", "house_body", "chamber") if c in cols), None)
        got = conn.execute(
            "SELECT dated, {0} AS body, business, item_type, {1} AS url, areas, {3} AS item_time FROM {2} "
            "WHERE dated >= ? AND dated <= ? ORDER BY dated".format(
                body_col or "NULL", "url" if "url" in cols else "NULL", table,
                "item_time" if "item_time" in cols else "NULL"),
            (start.isoformat(), end.isoformat())).fetchall()
        for r in got:
            areas = _areas(r["areas"])
            # A booked slot with no subject ("to be announced") or a
            # procedural item cannot be on our ground, whatever it matched.
            if not areas or (r["item_type"] or "").lower() in ("to be announced", "procedural"):
                continue
            body = _clean(r["body"])
            tag = govt if "government" in body.lower() or "minister" in body.lower() else parl
            item_type = _clean(r["item_type"])
            detail = ", ".join(x for x in (item_type[:1].lower() + item_type[1:] if item_type else "",
                                           body if body and body.lower() not in (label.lower(), "chamber", "plenary")
                                           else "") if x) or None
            rows.append(Row(date=(r["dated"] or "")[:10], where=tag, title=_clean(r["business"]),
                            url=r["url"], detail=detail, areas=areas, clock=_minutes(r["item_time"]),
                            kind="sp" if table == "sp_agenda" else "sd"))
    if len(missing) == 2:
        note = NOT_COLLECTED
    elif missing:
        note = "{0}: forward business not collected yet.".format(missing[0])
    else:
        note = None
    return rows, note


def devolved_running(conn, week_start, days=90):
    """Holyrood and Senedd bills on our ground at a committee stage (Stage 1
    or 2) that moved in the last `days`: their own "All week" rows."""
    since = (week_start - datetime.timedelta(days=days)).isoformat()
    out = []
    for table, sql, tag in (
            ("sp_bills", "SELECT name AS title, latest_stage AS stage, latest_stage_date AS dated, areas FROM sp_bills",
             HOLYROOD),
            ("sd_bills", "SELECT title, latest_stage AS stage, stage_date AS dated, areas FROM sd_bills", SENEDD)):
        if not _table_exists(conn, table):
            continue
        for r in conn.execute(sql):
            if not _areas(r["areas"]) or not re.match(r"Stage [12]\b", r["stage"] or ""):
                continue
            if not r["dated"] or r["dated"] < since:
                continue
            out.append((tag, _clean(r["title"]), r["stage"], _areas(r["areas"])))
    return out


# -- vote tracker context -----------------------------------------------------

def load_tracker(conn, path):
    """Signed-off Commons divisions from config/vote_tracker.yaml joined to
    cv_divisions: [{id, date, title, ayes, noes, area, issue, short, bill, url}]."""
    import yaml
    if not path or not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as handle:
        cfg = yaml.safe_load(handle) or {}
    hidden = set(cfg.get("hidden_areas") or [])
    issues = {i.get("id"): i for i in cfg.get("issues") or [] if i.get("id")}
    out = []
    if not _table_exists(conn, "cv_divisions"):
        return out
    for d in cfg.get("divisions") or []:
        if not d.get("signed_off") or d.get("source") == "hansard":
            continue
        issue = issues.get(d.get("issue")) or {}
        if issue.get("area") in hidden:
            continue
        row = conn.execute("SELECT date, title, ayes, noes FROM cv_divisions WHERE division_id = ?",
                           (d.get("id"),)).fetchone()
        if not row:
            continue
        out.append({"id": d["id"], "date": row["date"], "title": row["title"],
                    "ayes": row["ayes"], "noes": row["noes"], "area": issue.get("area"),
                    "issue": issue.get("name") or d.get("issue"), "short": d.get("short"),
                    "bill": (issue.get("bill") or "").split(" - ")[0].strip(),
                    "our_side": str(d.get("our_side") or "").lower() or None,
                    "url": "https://votes.parliament.uk/Votes/Commons/Division/{0}".format(d["id"])})
    out.sort(key=lambda v: (v["date"], v["id"]), reverse=True)
    return out


def _result(v):
    if v.get("ayes") is None or v.get("noes") is None:
        return ""
    word = "carried" if v["ayes"] > v["noes"] else "rejected"
    return "{0} {1} to {2}".format(word, v["ayes"], v["noes"])


def _on(iso, year):
    d = _date(iso)
    if not d:
        return ""
    return "{0} {1}".format(d.day, _MONTHS_LONG[d.month]) + ("" if d.year == year else " {0}".format(d.year))


def context_for(row, tracker, board_titles=None, year=None, devolved_votes=None):
    """One line of Context: the Commons votes on this bill, else the last
    vote on it in its own legislature (devolved_votes: dicts with where,
    title, date), else the last Commons vote on the row's issue, else the
    judge's why-line."""
    year = year or (_date(row.date).year if _date(row.date) else datetime.date.today().year)
    if row.where in (NI_ASSEMBLY, HOLYROOD, SENEDD):
        name = _ni_bill_name(row.title)
        label = {NI_ASSEMBLY: "NI Assembly", HOLYROOD: "Holyrood", SENEDD: "Senedd"}[row.where]
        if name:
            for v in sorted(devolved_votes or [], key=lambda v: v.get("date") or "", reverse=True):
                if v.get("where") == label and name.lower() in (v.get("title") or "").lower():
                    what = re.split(r":\s+", v["title"])[0] if ":" in v["title"] else v["title"]
                    return "the last Assembly vote on this bill was at {0} on {1}{2}.".format(
                        what if what.lower() != name.lower() else "the bill", _on(v["date"], year),
                        ", " + v["result"].lower() if v.get("result") else "") if row.where == NI_ASSEMBLY \
                        else "the last {0} vote on this bill was on {1}.".format(label, _on(v["date"], year))
    bill_title = None
    if row.bill_id and board_titles:
        bill_title = next((t for t, b in board_titles.items() if b == row.bill_id), None)
    if not bill_title:
        low = row.title.lower()
        bill_title = next((v["bill"] for v in tracker if v["bill"] and low.startswith(v["bill"].lower())), None)
    if bill_title:
        # The division itself must be on the bill (its title starts with the
        # bill's name): an issue card can also hold an Opposition Day vote.
        on_bill = [v for v in tracker if v["bill"] and v["bill"].lower() == bill_title.lower()
                   and (v["title"] or "").lower().startswith(bill_title.lower())]
        if on_bill:
            parts = ["[{0}]({1}) ({2}, {3})".format(v["short"] or "the division", v["url"],
                                                    _topic_case(v["issue"] or ""), _result(v))
                     for v in sorted(on_bill, key=lambda v: v["id"])[:3]]
            return "in the Commons this bill carried votes on {0}, on {1}. {2}".format(
                " and ".join(parts), _on(on_bill[0]["date"], year),
                "Amendments on the same ground can be tabled again at this stage."
                if row.where == LORDS else "").strip()
    for v in tracker:
        if v["area"] in (row.areas or []):
            return "the last Commons vote on this issue was [{0}]({1}), {2} on {3}.".format(
                _clean(v["title"]), v["url"], _result(v), _on(v["date"], year))
    return row.note


# -- key questions ---------------------------------------------------------------

KEY_QUESTIONS_DAYS = 21
KEY_QUESTIONS_MAX = 6
KEY_HIDDEN = (11,)     # migration: collated, never campaigned (as the judgments and the devolved tables)


_TO_ASK = re.compile(r"^(?:To ask (?:the )?(?:Scottish|Welsh|Northern Ireland)? ?(?:Government|Executive|"
                     r"First Minister|Cabinet Secretary[^,]*|Minister[^,]*)[, ]*|To ask the [A-Z][^,]*?,\s*)", re.I)

# The question form's standard openings (round 3, Chris, 16 October 2026:
# Holyrood summaries "start with boilerplate"). After "To ask the Scottish
# Government", what is left of the opening says nothing about the subject:
# "what assessment it has made of the risk of modern slavery ..." is about
# the risk of modern slavery. Order matters: the first match wins.
_OPENINGS = [
    (re.compile(r"^in (?:the )?light of [^,]+(?:,[^,]+?)*?,\s*(?=(?:what|whether|how|when|which|why|for what)\b)", re.I), ""),
    (re.compile(r"^(?:what|which) (?:assessment|analysis|estimate|evaluation) (?:it|the Scottish Government|"
                r"the Government|the Minister) (?:has made|makes|has carried out|will make) (?:of|regarding) ", re.I), ""),
    (re.compile(r"^what (?:consideration|thought) it (?:has given|is giving|gives) to ", re.I), ""),
    (re.compile(r"^what (?:action|steps|measures|work) it (?:is taking|has taken|will take|plans to take) to ", re.I), ""),
    (re.compile(r"^what (?:action|steps|measures) it (?:is taking|has taken|will take) (?:on|regarding|in relation to) ", re.I), ""),
    (re.compile(r"^what it is doing to ", re.I), ""),
    (re.compile(r"^what (?:its|the Scottish Government's|the Government's) (?:position|policy|response) is (?:on|regarding|to) ", re.I),
     "position on "),
    (re.compile(r"^what (?:its|the Scottish Government's) (?:position|policy) is on ", re.I), "position on "),
    (re.compile(r"^whether it (?:has any plans|plans|intends|will consider) to ", re.I), "plans to "),
    (re.compile(r"^for what reason ", re.I), "why "),
    (re.compile(r"^will the (?:Cabinet Secretary|Cabinet Minister|Minister|First Minister|Counsel General)[^?]*? (?:make a statement|"
                r"provide an update) on ", re.I), ""),
    (re.compile(r"^what (?:discussions|engagement) it has had with [^,]+? (?:regarding|about|on) ", re.I), "talks on "),
]

# Where a long question may be cut: before a new phrase, never inside one.
_PHRASE_BREAKS = (", ", "; ", " as a result of ", " in light of ", " following ", " through ", " under ", " across ", " within ",
                  " in order to ", " so that ", " including ", " such as ", " and what ", " and whether ",
                  " and how ", " and ", " in ", " for ", " with ", " by ", " when ", " where ")
# A cut must not leave the text ending on a word that needs what follows.
_DANGLING = {"to", "of", "the", "a", "an", "who", "which", "that", "for", "and", "or", "in", "on", "by",
             "with", "its", "their", "his", "her", "from", "at", "as", "into", "is", "are", "be", "it",
             "this", "these", "those", "any", "what", "whether", "how", "under", "between", "than"}


def _phrase_cut(text, limit):
    """Cut `text` to at most `limit` characters at a phrase boundary, never
    leaving it on a dangling word (round 3: "affecting individuals who")."""
    t = text.strip()
    if len(t) <= limit:
        return t
    head = t[:limit + 1]
    # The LATEST boundary that leaves a whole phrase wins, whichever kind it
    # is ("..., transgender and gender diverse individuals" before " with ",
    # not "cisgender female" before the list's first comma).
    best = -1
    for brk in _PHRASE_BREAKS:
        i = head.rfind(brk)
        while i >= limit * 0.45 and i > best:
            last = re.sub(r"[^a-z]", "", head[:i].rstrip(" ,;:-").rsplit(" ", 1)[-1].lower())
            if last not in _DANGLING:
                best = i
                break
            i = head.rfind(brk, 0, i)
    if best > 0:
        return head[:best].rstrip(" ,;:-")
    words = head.rsplit(" ", 1)[0].split(" ")
    while len(words) > 3 and re.sub(r"[^a-z]", "", words[-1].lower()) in _DANGLING:
        words.pop()
    return " ".join(words).rstrip(" ,;:-")


def question_summary(text, limit=110):
    """A devolved written question as its subject: the "To ask the Scottish
    Government" preamble and the standard opening go, then the text is cut
    at a sentence or phrase boundary (round 3, 16 October 2026)."""
    t = _clean(re.sub(r"<[^>]+>", " ", text or ""))
    t = _TO_ASK.sub("", t)
    for pattern, sub in _OPENINGS:
        t2 = pattern.sub(sub, t, count=1)
        if t2 != t:
            t = t2
            break
    m = re.match(r"^(.+?[.!?])(\s|$)", t)
    t = (m.group(1) if m else t).rstrip(".?! ")
    t = _phrase_cut(t, limit)
    return t[:1].upper() + t[1:] if t else t


def _person(name):
    """'Mochan, Carol' -> 'Carol Mochan'."""
    name = _clean(name)
    if name.count(", ") == 1:
        last, first = name.split(", ")
        return "{0} {1}".format(first, last)
    return name


def _first_sentence(text, limit=160):
    t = _clean(re.sub(r"<[^>]+>", " ", text or ""))
    t = _TO_ASK.sub("", t)
    t = t[:1].upper() + t[1:] if t else t
    m = re.match(r"^(.+?[.!?])(\s|$)", t)
    t = m.group(1) if m else t
    return compress(t, limit)[0]


def _numbers(refs):
    """['HL3714', 'HL3710', 'HL3711', ...] -> 'HL3710–HL3714' when they run
    on; else a short list."""
    refs = sorted(set(r for r in refs if r), key=lambda r: (re.sub(r"\d+", "", r),
                                                           int(re.sub(r"\D", "", r) or 0)))
    if len(refs) > 2:
        pre = {re.sub(r"\d+.*$", "", r) for r in refs}
        nums = [re.search(r"(\d+)", r) for r in refs]
        if len(pre) == 1 and all(nums):
            n = [int(x.group(1)) for x in nums]
            if n == list(range(n[0], n[0] + len(n))):
                return "{0}\u2013{1}".format(refs[0], refs[-1])
    if len(refs) > 4:
        return ", ".join(refs[:4]) + " and {0} more".format(len(refs) - 4)
    return ", ".join(refs)


def key_questions(conn, week_commencing, days=KEY_QUESTIONS_DAYS, limit=KEY_QUESTIONS_MAX):
    """Key questions (round 2, 16 October 2026): the most important
    parliamentary questions on our issues answered since the last edition.

    Window: answered in the `days` before the edition's Monday (three weeks,
    not one, so a week whose questions sweep came back thin still surfaces
    the answers the last edition missed). Sources, read only: Westminster
    written questions (items 'pq:%', judge-scored at the Sunday pull),
    Holyrood (sp_items kind 'question'), the Senedd (sd_items) and the NI
    Assembly (ni_items kind 'question'). Only rows on our ground: their areas
    less migration (KEY_HIDDEN).

    Score: the judge's triage_score where the row has one. A devolved row
    the judge has not reached ranks by its taxonomy tier instead (tier 1 ->
    2, tier 2 -> 1); NI rows carry no tier, so an unscored NI question
    counts as 1. Only score 2 or 3 is shown.

    Clusters: several questions from one member, answered the same day, on
    the same area (Westminster: the same department too) become ONE row --
    Baroness Maclean's HL3710-HL3714 of 2 October 2026 is one row, not five.
    Ranked by score, then most recent; at most `limit` rows. Upcoming oral
    questions are rows of the This week / Further afield tables already and
    are not repeated here: only ANSWERED questions are read.
    """
    ws = _date(week_commencing)
    since = (ws - datetime.timedelta(days=days)).isoformat()
    until = ws.isoformat()
    qs = []

    def on_ground(raw):
        return [a for a in _areas(raw, hidden=KEY_HIDDEN)]

    for r in conn.execute(
            "SELECT id, title, url, event_date, triage_score, why_it_matters, issue_areas, extra "
            "FROM items WHERE id LIKE 'pq:%' AND triage_score >= 2 AND event_date >= ? AND event_date < ?",
            (since, until)):
        areas = on_ground(r["issue_areas"])
        if not areas:
            continue
        ex = json.loads(r["extra"]) if r["extra"] else {}
        house = (ex.get("house") or "").lower()
        qs.append({"where": LORDS if house.startswith("lord") else COMMONS, "answered": r["event_date"],
                   "ref": ex.get("uin") or "", "asker": ex.get("member") or "", "url": r["url"],
                   "heading": ex.get("heading") or r["title"], "group": ex.get("department") or "",
                   "score": r["triage_score"], "why": _clean(r["why_it_matters"]), "areas": areas})

    def col(table, name):
        cols = [c[1] for c in conn.execute("PRAGMA table_info({0})".format(table))]
        return name if name in cols else "NULL AS {0}".format(name)

    def tier_score(score, tier):
        if score is not None:
            return score
        return 2 if tier == 1 else 1

    if _table_exists(conn, "sp_items"):
        names = {}
        if _table_exists(conn, "sp_members"):
            names = {m["person_id"]: m["name"] for m in conn.execute("SELECT person_id, name FROM sp_members")}
        for r in conn.execute(
                "SELECT reference, title, answered, msp_id, areas, {0}, {1}, {2}, answer "
                "FROM sp_items WHERE kind = 'question' AND answered >= ? AND answered < ?".format(
                    col("sp_items", "tier"), col("sp_items", "triage_score"), col("sp_items", "why_it_matters")),
                (since, until)):
            areas = on_ground(r["areas"])
            if areas:
                qs.append({"where": HOLYROOD, "answered": r["answered"][:10], "ref": r["reference"] or "",
                           "asker": _person(names.get(r["msp_id"]) or ""), "url": None, "heading": question_summary(r["title"]),
                           "group": "", "score": tier_score(r["triage_score"], r["tier"]),
                           "why": _clean(r["why_it_matters"]) or _first_sentence(r["answer"]), "areas": areas})
    if _table_exists(conn, "sd_items"):
        for r in conn.execute(
                "SELECT reference, body, answered, member_name, areas, {0}, {1}, {2}, answer "
                "FROM sd_items WHERE kind = 'question' AND answered >= ? AND answered < ?".format(
                    col("sd_items", "tier"), col("sd_items", "triage_score"), col("sd_items", "why_it_matters")),
                (since, until)):
            areas = on_ground(r["areas"])
            if areas:
                qs.append({"where": SENEDD, "answered": r["answered"][:10], "ref": r["reference"] or "",
                           "asker": r["member_name"] or "", "url": None, "heading": question_summary(r["body"]),
                           "group": "", "score": tier_score(r["triage_score"], r["tier"]),
                           "why": _clean(r["why_it_matters"]) or _first_sentence(r["answer"]), "areas": areas})
    if _table_exists(conn, "ni_items"):
        for r in conn.execute(
                "SELECT reference, title, answered, {0}, areas, {1}, {2}, answer, url "
                "FROM ni_items WHERE kind = 'question' AND answered >= ? AND answered < ?".format(
                    col("ni_items", "tabler"), col("ni_items", "triage_score"), col("ni_items", "why_it_matters")),
                (since, until)):
            areas = on_ground(r["areas"])
            if areas:
                qs.append({"where": NI_ASSEMBLY, "answered": r["answered"][:10], "ref": r["reference"] or "",
                           "asker": r["tabler"] or "", "url": r["url"], "heading": question_summary(r["title"]),
                           "group": "", "score": tier_score(r["triage_score"], None),
                           "why": _clean(r["why_it_matters"]) or _first_sentence(r["answer"]), "areas": areas})

    clusters, index = [], {}
    for q in sorted(qs, key=lambda q: (-(q["score"] or 0), q["answered"]), reverse=False):
        if (q["score"] or 0) < 2:
            continue
        key = (q["where"], q["asker"].lower(), q["answered"], q["group"], q["areas"][0])
        c = index.get(key)
        if c is None:
            c = {"where": q["where"], "answered": q["answered"], "asker": q["asker"], "score": q["score"],
                 "url": q["url"], "why": q["why"], "areas": list(q["areas"]), "refs": [], "headings": []}
            index[key] = c
            clusters.append(c)
        c["refs"].append(q["ref"])
        h = _clean(q["heading"])
        if h and h not in c["headings"]:
            c["headings"].append(h)
        if not c["why"] and q["why"]:
            c["why"] = q["why"]
    clusters.sort(key=lambda c: c["answered"], reverse=True)
    clusters.sort(key=lambda c: -(c["score"] or 0))
    return clusters[:limit]


def render_key_questions(rows, names=None):
    if not rows:
        return None
    out = ["## Key questions", "",
           "*The most important questions on our issues answered since the last edition, "
           "several from one member on one day as one row.*", "",
           "| Answered | Where | Question | What the answer said / why it matters |", "|---|---|---|---|"]
    for c in rows:
        nums = _numbers(c["refs"])
        label = "[{0}]({1})".format(nums, c["url"]) if c.get("url") and nums else nums
        theme = "; ".join(c["headings"][:3]) + ("; and more" if len(c["headings"]) > 3 else "")
        q = ", ".join(x for x in (label, c["asker"]) if x)
        if theme:
            q += ": " + theme
        out.append("| {0} | {1} | {2} | {3} |".format(
            day_label(c["answered"]), c["where"], q.replace("|", "/"), (c["why"] or "-").replace("|", "/")))
    out.append("")
    return "\n".join(out)


# -- petitions and gov.uk documents (round 3) ------------------------------------
#
# Two tables another collector builds (16 October 2026): uk_petitions
# (petition.parliament.uk) and govuk_docs (gov.uk consultations and
# publications). Read only, when present; absent or empty, the edition says
# so in its coverage notes and shows nothing. Columns read are the agreed
# ones; a column the store lacks reads as NULL, so a narrower table still
# renders.

PETITIONS_MAX = 6
PUBLICATIONS_MAX = 5
PUBLICATIONS_DAYS = 7
PETITIONS_NOTE = "UK Parliament petitions: not collected yet (uk_petitions)."
GOVUK_NOTE = "UK Government consultations and publications: not collected yet (govuk_docs)."
PETITION_HIDDEN = (11,)     # migration: collated, never campaigned (as Key questions)


def _has_rows(conn, table):
    return _table_exists(conn, table) and \
        conn.execute("SELECT COUNT(*) FROM {0}".format(table)).fetchone()[0] > 0


def _select(conn, table, cols, where="", params=()):
    have = {c[1] for c in conn.execute("PRAGMA table_info({0})".format(table))}
    sel = ", ".join(c if c in have else "NULL AS {0}".format(c) for c in cols)
    return conn.execute("SELECT {0} FROM {1} {2}".format(sel, table, where), params).fetchall()


def _threshold(r):
    t = (r["threshold_reached"] or "").lower()
    if t in ("10k", "100k"):
        return t
    n = r["signatures"] or 0
    return "100k" if n >= 100000 else "10k" if n >= 10000 else None


def petitions_from_store(conn, week_commencing):
    """Petitions on our issues past 10,000 signatures (the Government
    responds) or 100,000 (considered for a debate), and still news: open,
    awaiting a response or a debate, debated or answered from the last
    edition on, or with a debate inside the horizon. 100k first, then
    signatures. Returns (rows, note): note is the coverage line when the
    table is absent or empty."""
    if not _has_rows(conn, "uk_petitions"):
        return [], PETITIONS_NOTE
    ws, _we, _fs, he = windows(week_commencing)
    since = (ws - datetime.timedelta(days=7)).isoformat()
    # The petitions noise list (round 5, 16 October 2026): measured false
    # positives take an area off for the edition only (config/
    # uk-petitions-noise.yaml, src/uk_petition_noise.py).
    from src.uk_petition_noise import PetitionNoise
    mute = PetitionNoise()
    out = []
    for r in _select(conn, "uk_petitions", ("petition_id", "title", "state", "signatures", "threshold_reached",
                                            "response_date", "debate_date", "url", "areas", "matched_terms")):
        areas = _areas(r["areas"], hidden=PETITION_HIDDEN)
        try:
            terms = json.loads(r["matched_terms"] or "[]")
        except (TypeError, ValueError):
            terms = []
        areas, _muted = mute.judge(r["petition_id"], r["title"], areas, terms)
        th = _threshold(r)
        if not areas or not th:
            continue
        state = (r["state"] or "").lower()
        debate = (r["debate_date"] or "")[:10] or None
        response = (r["response_date"] or "")[:10] or None
        # The collector stores the API state (open / closed); the older
        # lifecycle words are read too.
        live = state in ("open", "awaiting_response", "awaiting_debate", "debated_pending", "")
        recent = (debate and debate >= since) or (response and response >= since)
        if not (live or recent):
            continue
        if debate and debate > he.isoformat() and not live:
            continue
        out.append({"id": str(r["petition_id"] or ""), "title": _clean(r["title"]), "state": state,
                    "signatures": r["signatures"] or 0, "threshold": th, "response_date": response,
                    "debate_date": debate, "areas": areas,
                    "url": r["url"] or ("https://petition.parliament.uk/petitions/{0}".format(r["petition_id"])
                                        if r["petition_id"] else None)})
    out.sort(key=lambda p: (p["threshold"] != "100k", -(p["signatures"] or 0)))
    return out, None


def petition_rows(petitions, existing, week_commencing):
    """Timeline rows for petition debates inside the horizon, unless What's
    On already carries the debate (its title names the petition number)."""
    ws, _we, _fs, he = windows(week_commencing)
    have = " ".join("{0} {1}".format(r.title, r.url or "") for r in existing).lower()
    out = []
    for p in petitions:
        d = _date(p["debate_date"])
        if not d or not (ws <= d <= he):
            continue
        if p["id"] and p["id"] in have:
            continue
        out.append(Row(date=d.isoformat(), where=COMMONS, title="e-petition {0}: {1}".format(p["id"], p["title"])
                       if p["id"] else p["title"], url=p["url"], detail="Westminster Hall petition debate",
                       note="{0:,} signatures".format(p["signatures"]), areas=list(p["areas"]),
                       kind="petition", venue="Westminster Hall"))
    return out


def _petition_status(p, week_commencing=None):
    if p["debate_date"]:
        when = day_label(p["debate_date"])
        if week_commencing and p["debate_date"] < week_commencing:
            return "debated in Westminster Hall, {0}".format(when)
        return "debate in Westminster Hall, {0}".format(when)
    if p["threshold"] == "100k":
        return "over 100,000: considered for a debate"
    if p["response_date"]:
        return "Government responded {0}".format(day_label(p["response_date"])[4:])
    return "over 10,000: the Government responds"


def render_petitions(petitions, limit=PETITIONS_MAX, week_commencing=None):
    if not petitions:
        return None
    out = ["## Petitions", "",
           "*Petitions on our issues past 10,000 signatures (the Government responds) or 100,000 "
           "(considered for a debate).*", "",
           "| Petition | Signatures | Where it stands | Issue |", "|---|---|---|---|"]
    for p in petitions[:limit]:
        title = "[{0}]({1})".format(p["title"], p["url"]) if p.get("url") else p["title"]
        out.append("| {0} | {1:,} | {2} | {3} |".format(title.replace("|", "/"), p["signatures"],
                                                         _petition_status(p, week_commencing), issue_label(p["areas"]) or "-"))
    if len(petitions) > limit:
        out.append("")
        out.append("*{0} more on the petitions site.*".format(len(petitions) - limit))
    out.append("")
    return "\n".join(out)


def govuk_from_store(conn, week_commencing):
    """(consultation rows for the timeline, key publications, note). A
    consultation on our ground closing inside the horizon is a UK GOVT
    deadline row; publications on our ground updated in the week before the
    edition, at most PUBLICATIONS_MAX, most matched terms first."""
    if not _has_rows(conn, "govuk_docs"):
        return [], [], GOVUK_NOTE
    ws, _we, _fs, he = windows(week_commencing)
    since = (ws - datetime.timedelta(days=PUBLICATIONS_DAYS)).isoformat()
    rows, pubs = [], []
    for r in _select(conn, "govuk_docs", ("base_path", "title", "doc_type", "organisation", "public_updated_at",
                                          "closing_date", "url", "areas", "matched_terms", "source",
                                          "matched_in", "excerpt", "flagged")):
        # A match found only in a document's text is not shown (18 October
        # 2026, Chris: the daily Breakfast Briefing places those, under its
        # own rules); the edition lists heading matches only.
        if (r["matched_in"] or "heading") == "text":
            continue
        areas = _areas(r["areas"], hidden=PETITION_HIDDEN)
        if not areas:
            continue
        kind = (r["doc_type"] or "").lower()
        url = r["url"] or ("https://www.gov.uk" + r["base_path"] if r["base_path"] else None)
        if kind == "closed_consultation":
            continue        # closed, outcome not yet published: nothing to do or read
        # gov.uk's content_store_document_type: open_consultation (or a bare
        # "consultation") is a deadline; consultation_outcome, the
        # Government's response, is a publication.
        if kind in ("open_consultation", "consultation", "open_call_for_evidence"):
            close = _date(r["closing_date"])
            if close and ws <= close <= he:
                # Ofcom, NHS England, EHRC, HFEA: the regulator's own tag,
                # never UK GOVT (round 5, 16 October 2026).
                where = regulator_tag(r["organisation"], regulator=(r["source"] or "govuk") != "govuk") or UK_GOVT
                rows.append(Row(date=close.isoformat(), where=where, title=_clean(r["title"]), url=url,
                                detail=deadline_detail(r["title"], kind), areas=areas, kind="consultation",
                                extra_md=_clean(r["organisation"]) or None))
            continue
        updated = (r["public_updated_at"] or "")[:10]
        if updated and since <= updated < ws.isoformat():
            try:
                terms = json.loads(r["matched_terms"] or "[]")
            except (TypeError, ValueError):
                terms = []
            pubs.append({"title": _clean(r["title"]), "url": url, "type": kind.replace("_", " "),
                         "organisation": _clean(r["organisation"]), "date": updated, "areas": areas,
                         "weight": len(terms)})
    pubs.sort(key=lambda p: p["date"], reverse=True)
    pubs.sort(key=lambda p: -p["weight"])
    return rows, pubs[:PUBLICATIONS_MAX], None


def render_publications(pubs):
    if not pubs:
        return None
    # A regulator (NHS England, Ofcom) is not the UK Government (round 5).
    regs = any(regulator_tag(p.get("organisation")) for p in pubs)
    out = ["## Government publications", "",
           "*UK Government{0} publications on our issues from the last week.*".format(
               " and regulator" if regs else ""), ""]
    for p in pubs:
        title = "[{0}]({1})".format(p["title"], p["url"]) if p.get("url") else p["title"]
        bits = [x for x in (p.get("organisation"), p.get("type")) if x]
        out.append("- {0} · {1}{2} · {3}".format(day_label(p["date"])[4:], title,
                                                 " ({0})".format(", ".join(bits)) if bits else "",
                                                 issue_label(p["areas"]) or "-"))
    out.append("")
    return "\n".join(out)


# -- official statistics (22 October 2026) ----------------------------------------
#
# stats_releases (tools/stats_watch.py): the UK, Public Health Scotland and
# National Records of Scotland release calendars, filtered to our topics
# (config/stats_watch.yaml). Two lists: what came out in the week before the
# edition, and what is due in the next STATS_AHEAD_WEEKS, each with its date
# and whether that date is confirmed. Chris, 22 October 2026: watch the
# abortion statistics, and marriage, conceptions and the rest.

STATS_NOTE = "Official statistics release calendars: not collected yet (stats_watch)."
STATS_AHEAD_WEEKS = 10
STATS_UPCOMING_MAX = 14
STATS_RELEASED_MAX = 8
STATS_NEW_DAYS = 7


def stats_from_store(conn, week_commencing):
    """(released, upcoming, note). released: releases dated in the seven days
    before the edition; upcoming: dated (or given a month) from the edition's
    Monday to STATS_AHEAD_WEEKS on, cancelled ones only when the cancellation
    is news (seen in the last week). Abortion and the other area-1 topics
    first in each list, then marriage and family, then the rest, by date
    within each."""
    if not _has_rows(conn, "stats_releases"):
        return [], [], STATS_NOTE
    ws = _date(week_commencing)
    since = (ws - datetime.timedelta(days=7)).isoformat()
    until = (ws + datetime.timedelta(weeks=STATS_AHEAD_WEEKS)).isoformat()
    new_since = (ws - datetime.timedelta(days=STATS_NEW_DAYS)).isoformat()
    # The first run sees everything for the first time: nothing it stored is
    # "newly announced".
    first_run = conn.execute("SELECT MIN(first_seen) FROM stats_releases").fetchone()[0] or ""
    released, upcoming = [], []
    for r in _select(conn, "stats_releases", ("key", "source", "title", "producer", "release_date", "date_text",
                                              "state", "url", "areas", "first_seen", "previous_date",
                                              "date_changed_on")):
        areas = _areas(r["areas"], hidden=())
        state = (r["state"] or "").lower()
        item = {"title": _clean(r["title"]), "url": r["url"], "producer": _clean(r["producer"]),
                "date": r["release_date"], "date_text": r["date_text"], "state": state, "areas": areas,
                "new": (r["first_seen"] or "") >= new_since and (r["first_seen"] or "") > first_run,
                "moved_from": r["previous_date"] if (r["date_changed_on"] or "") >= new_since else None}
        when = r["release_date"]
        if when and since <= when < ws.isoformat():
            if state != "cancelled":
                released.append(item)
            continue
        if when and ws.isoformat() <= when < until:
            if state == "cancelled" and not item["new"] and not item["moved_from"]:
                continue
            upcoming.append(item)
        elif not when and r["date_text"]:
            # A month only (PHS): due inside the window when that month is.
            m = re.match(r"^([A-Za-z]+)\s+(\d{4})$", r["date_text"].strip())
            if m and m.group(1) in _MONTHS_LONG:
                first = datetime.date(int(m.group(2)), _MONTHS_LONG.index(m.group(1)), 1).isoformat()
                if ws.replace(day=1).isoformat() <= first < until:
                    item["sort"] = first
                    upcoming.append(item)

    # Abortion (area 1) first, then marriage and family (area 9: marriages,
    # births, adoption, children in care), then the rest; by date within each.
    def order(i):
        rank = 0 if 1 in i["areas"] else 1 if 9 in i["areas"] else 2
        return (rank, i.get("date") or i.get("sort") or "9999", i["title"])
    released.sort(key=order)
    upcoming.sort(key=order)
    return released[:STATS_RELEASED_MAX], upcoming[:STATS_UPCOMING_MAX], None


def _stats_date(i, year):
    d = _date(i.get("date"))
    if d:
        return day_label(d.isoformat()) + (" {0}".format(d.year) if d.year != year else "")
    return i.get("date_text") or "Not yet dated"


def _stats_line(i, upcoming, year):
    title = "[{0}]({1})".format(i["title"], i["url"]) if i.get("url") else i["title"]
    bits = [i["producer"]] if i.get("producer") else []
    if upcoming:
        if i["state"] == "cancelled":
            bits.append("**cancelled**")
        elif i["state"] in ("provisional", "month only"):
            bits.append("provisional date")
        if i.get("moved_from"):
            bits.append("moved from {0}".format(day_label(i["moved_from"])))
        elif i.get("new"):
            bits.append("newly announced")
    return "- {0} · {1}{2} · {3}".format(_stats_date(i, year), title,
                                         " ({0})".format(", ".join(bits)) if bits else "",
                                         issue_label(i["areas"]) or "-")


def render_stats(released, upcoming, week_commencing=None):
    if not released and not upcoming:
        return None
    ws = _date(week_commencing) if week_commencing else None
    year = ws.year if ws else None
    out = ["## Official statistics", "",
           "*Releases on our issues from the UK, Scottish and Northern Ireland statistics calendars.*", ""]
    if released:
        out += ["**Out last week**", ""] + [_stats_line(i, False, year) for i in released] + [""]
    if upcoming:
        out += ["**Coming up**", ""] + [_stats_line(i, True, year) for i in upcoming] + [""]
    return "\n".join(out)


def merge_consultations(rows, govuk_rows):
    """gov.uk consultation rows join the timeline unless the edition's own
    consultation feed already holds them (same URL or same title and day);
    then the existing row keeps its place and takes the UK GOVT tag."""
    out = list(rows)
    index = {}
    for r in out:
        if r.kind in ("deadline", "consultation"):
            if r.url:
                index[r.url.rstrip("/").lower()] = r
            index[(r.date, r.title.lower())] = r
    for g in govuk_rows:
        hit = index.get((g.url or "").rstrip("/").lower()) or index.get((g.date, g.title.lower()))
        if hit:
            # A consultation (not a committee's evidence call) takes the gov.uk
            # row's tag: UK GOVT, or the regulator's name (round 5).
            if hit.where in (DEADLINE, UK_GOVT) and hit.detail != "evidence closes":
                hit.where = g.where
            continue
        out.append(g)
    return out


_PROPER = {"england", "scotland", "wales", "welsh", "scottish", "northern", "ireland", "irish", "uk",
           "british", "britain", "government", "parliament", "lords", "commons", "christian", "christians",
           "muslim", "muslims", "jewish", "islam", "church", "bbc", "ofcom", "europe", "european"}


def _topic_case(text):
    """'Gender Dysphoria: Hormone Treatments' -> 'gender dysphoria: hormone
    treatments' (a Hansard heading in Title Case, read in a sentence);
    acronyms and the names in _PROPER keep their capitals."""
    def word(w):
        bare = re.sub(r"[^A-Za-z]", "", w)
        if not bare or bare.isupper() and len(bare) > 1 or bare.lower() in _PROPER:
            return w
        return w.lower()
    return " ".join(word(w) for w in (text or "").split())


def key_question_line(rows):
    """The Slack post's one line: the top row, and how many more."""
    if not rows:
        return None
    c = rows[0]
    n = len([r for r in c["refs"] if r]) or 1
    house = {COMMONS: "Commons", LORDS: "Lords", HOLYROOD: "Holyrood", SENEDD: "Senedd",
             NI_ASSEMBLY: "NI Assembly"}.get(c["where"], c["where"])
    theme = c["headings"][0] if c["headings"] else issue_label(c["areas"])
    theme = _topic_case(compress(theme, 60)[0])
    line = "*Key questions:* {0} {1} question{2}{3} on {4} (answered {5})".format(
        n, house, "" if n == 1 else "s", " from " + c["asker"] if c["asker"] else "",
        theme, day_label(c["answered"])[4:])
    if len(rows) > 1:
        line += " · + {0} more in the edition".format(len(rows) - 1)
    return line


# -- latest votes ---------------------------------------------------------------

_SENEDD_PART = re.compile(r"^(.*?)[.,]?\s+((?:Motion|Amendment)\b.*)$")
_NI_AMENDMENT = re.compile(r"^Amendment (\d+) - (.*?)(?:\s*\(Day \d+\))?$")


def _vote_base(title):
    """(debate, part) for one division's title, so the votes of one debate
    group: Senedd 'Item 5. Reform UK Debate - grooming gangs. Amendment 1,
    tabled...' -> ('Item 5. Reform UK Debate - grooming gangs', 'Amendment 1...');
    NI 'Amendment 97 - Consideration Stage: Justice Bill (NIA Bill 7/22-27)
    (Day 4)' -> ('Consideration Stage: Justice Bill (NIA Bill 7/22-27)',
    'Amendment 97'); Commons 'Health Bill: Report Stage: New Clause 142' ->
    ('Health Bill: Report Stage', 'New Clause 142')."""
    t = _clean(title)
    m = _NI_AMENDMENT.match(t)
    if m:
        return m.group(2), "Amendment " + m.group(1)
    m = _SENEDD_PART.match(t)
    if m and m.group(1).strip(" .-:"):
        return m.group(1).strip(" .-:"), m.group(2).strip(" .")
    if t.count(": ") >= 2:
        base, part = t.rsplit(": ", 1)
        return base, part
    return t, None


def _part_text(part, result):
    """One vote within a debate: the result says it best when it names what
    was voted on ('Amendment has been agreed' -> 'amendment agreed')."""
    res = _clean(result).replace(" has been ", " ").replace(" have been ", " ")
    if res and re.match(r"^(motion|amendment)", res, re.I):
        return res[:1].lower() + res[1:]
    return ", ".join(x for x in (part, res) if x)


def group_votes(votes):
    """Votes of one debate on one day in one legislature become ONE entry
    (round 2, 16 October 2026: the Senedd grooming-gangs motion and its
    amendments were four lines). Order is kept (newest first)."""
    out, index = [], {}
    for v in votes:
        base, part = _vote_base(v.get("title") or "")
        key = (v.get("date"), v.get("where"), base.lower())
        entry = index.get(key)
        if entry is None:
            entry = {"date": v.get("date"), "where": v.get("where"), "title": base,
                     "url": v.get("url"), "result": v.get("result"), "parts": []}
            index[key] = entry
            out.append(entry)
        entry["parts"].append({"label": part, "url": v.get("url"), "result": v.get("result")})
    for e in out:
        if len(e["parts"]) == 1:
            only = e["parts"][0]
            e["title"] = e["title"] + (": " + only["label"] if only["label"] else "")
            e["parts"] = []
    return out


def vote_line(v):
    """The markdown for one (grouped) vote: '16 Sep · **Senedd** · debate:
    motion without amendment rejected; amendment agreed; ...'."""
    head = "{0} · **{1}** · ".format(day_label(v.get("date"))[4:], v.get("where") or "")
    if not v.get("parts"):
        title = v.get("title") or ""
        if v.get("url"):
            title = "[{0}]({1})".format(title, v["url"])
        return head + title + (", " + v["result"] if v.get("result") else "")
    bits = []
    for p in v["parts"]:
        text = _part_text(p["label"], p["result"])
        if p["url"] and p["label"]:
            label = "[{0}]({1})".format(p["label"], p["url"])
            text = label + (", " + _clean(p["result"]).replace(" has been ", " ") if p.get("result") else "")
        bits.append(text)
    return head + "{0}: {1}".format(v.get("title") or "", "; ".join(bits))


# -- recorded votes, last week only ------------------------------------------------
#
# Round 6 (Chris, 16 October 2026): "Latest votes on our issues" left in
# round 5 because it went stale (a five-week-old Second Reading led it). The
# section comes back as RECORDED VOTES, the name the fifteen country editions
# use, holding ONLY the divisions of the edition's window: Monday to Sunday
# before the edition's Monday. Westminster (Commons and Lords) and the three
# devolved legislatures, on our ground, one line per debate (the motion and
# its amendments together, as round 2 grouped them), each part with its
# result and tally, linked. A week with none says so in one line. It sits
# under Reference straight after the bills board, where the country
# editions keep their Recorded votes. Read only, as everything here.

RECORDED_HEADING = "Recorded votes"
NO_RECORDED_VOTES = "No recorded votes on our issues last week."
VOTES_HIDDEN = (11,)        # migration: collated, never campaigned
COMMONS_DIVISION = "https://votes.parliament.uk/Votes/Commons/Division/{0}"
LORDS_DIVISION = "https://votes.parliament.uk/Votes/Lords/Division/{0}"
_ITEM_DIVISION = re.compile(r"^Division #\d+ \((\d+)-(\d+)\): (.*?)(?: \(matched on clause text\))?$")
_LEDGER_REF = re.compile(r"^div:([cl])(\d+):(.*)$")


def votes_window(week_commencing):
    """(start, end) dates: Monday to Sunday of the week before the edition."""
    ws = windows(week_commencing)[0]
    return ws - datetime.timedelta(days=7), ws - datetime.timedelta(days=1)


def _shown_score(score, tier, tier_ok=(1,)):
    """A judged row shows at 2 or 3; an unjudged one only on a tier it trusts
    (never a raw tier-2 keyword hit)."""
    if score is not None:
        return score >= 2
    return tier in tier_ok


def westminster_votes(conn, start, end, tracker=None):
    """Commons and Lords divisions on our ground dated start..end: the vote
    tracker's signed-off divisions, the weekly sweep's division items (a
    title match or a clause-text match; src/clausetext.py) the judge kept or
    has not read at tier 1, and every division whose voters the ledger holds
    on our ground (mp_events, div:c / div:l). One entry per division."""
    s, e = start.isoformat(), end.isoformat()
    found = {}

    def put(house, did, date, title, ayes=None, noes=None, url=None):
        key = (house, int(did))
        got = found.setdefault(key, {"house": house, "id": int(did), "date": date, "title": None,
                                     "ayes": None, "noes": None, "url": None})
        got["title"] = got["title"] or _clean(title) or None
        got["date"] = got["date"] or date
        if got["ayes"] is None and ayes is not None:
            got["ayes"], got["noes"] = ayes, noes
        got["url"] = got["url"] or url

    for v in tracker or []:
        if v.get("date") and s <= v["date"][:10] <= e:
            put("Commons", v["id"], v["date"][:10], v["title"], v.get("ayes"), v.get("noes"), v.get("url"))
    if _table_exists(conn, "items"):
        for r in _select(conn, "items", ("id", "event_date", "title", "url", "issue_areas", "tier",
                                         "triage_score"),
                         "WHERE item_type = 'division' AND event_date >= ? AND event_date <= ?", (s, e)):
            if not _areas(r["issue_areas"], VOTES_HIDDEN) or not _shown_score(r["triage_score"], r["tier"]):
                continue
            m = _ITEM_DIVISION.match(" ".join((r["title"] or "").split()))
            did = (r["id"] or "").split(":")[-1]
            if not m or not did.isdigit():
                continue
            house = "Lords" if "/lords/" in (r["url"] or "").lower() else "Commons"
            put(house, did, r["event_date"][:10], m.group(3), int(m.group(1)), int(m.group(2)), r["url"])
    if _table_exists(conn, "mp_events"):
        lobbies = {}
        for r in _select(conn, "mp_events", ("ref", "date", "line", "areas"),
                         "WHERE kind = 'vote' AND date >= ? AND date <= ? AND "
                         "(ref LIKE 'div:c%' OR ref LIKE 'div:l%')", (s, e)):
            m = _LEDGER_REF.match(r["ref"] or "")
            if not m or not _areas(r["areas"], VOTES_HIDDEN):
                continue
            house = "Lords" if m.group(1) == "l" else "Commons"
            line = r["line"] or ""
            put(house, m.group(2), (r["date"] or "")[:10], line.split(": ", 1)[1] if ": " in line else None)
            c = lobbies.setdefault((house, int(m.group(2))), {})
            c[m.group(3)] = c.get(m.group(3), 0) + 1
        for key, c in lobbies.items():
            v = found[key]
            if v["ayes"] is None and key[0] == "Lords":
                v["ayes"], v["noes"] = c.get("aye", 0), c.get("no", 0)
    if _table_exists(conn, "cv_divisions"):
        for (house, did), v in found.items():
            if house != "Commons" or (v["ayes"] is not None and v["title"]):
                continue
            row = conn.execute("SELECT date, title, ayes, noes FROM cv_divisions WHERE division_id = ?",
                               (did,)).fetchone()
            if row:
                v["title"] = v["title"] or _clean(row["title"])
                if v["ayes"] is None:
                    v["ayes"], v["noes"] = row["ayes"], row["noes"]
    out = []
    for (house, did), v in found.items():
        url = v["url"] or (LORDS_DIVISION if house == "Lords" else COMMONS_DIVISION).format(did)
        if v["ayes"] is None:
            result, tally = "", "tally not in the store"
        else:
            result = "carried" if v["ayes"] > v["noes"] else "rejected"
            tally = ("Contents {0}, Not contents {1}" if house == "Lords" else "Ayes {0}, Noes {1}").format(
                v["ayes"], v["noes"])
        debate, part = _vote_base(v["title"] or "Division {0}".format(did))
        out.append({"date": v["date"], "where": house, "debate": debate, "part": part, "url": url,
                    "result": result, "tally": tally, "order": "{0:08d}".format(did)})
    return out


def devolved_votes(conn, start, end):
    """Holyrood, Senedd and NI Assembly divisions on our ground dated
    start..end, as westminster_votes' entries. Holyrood's tier-2 keyword
    hits wait for the judge, as the old devolved section had them."""
    from src.devolved_intel import NI_DIVISION, SD_PLENARY, SP_MOTION, base_ref
    s, e = start.isoformat(), end.isoformat()
    out = []
    if _table_exists(conn, "sp_divisions"):
        for r in _select(conn, "sp_divisions", ("key", "dated", "title", "reference", "result", "vote_for",
                                                "vote_against", "abstentions", "areas", "tier", "triage_score"),
                         "WHERE source = 'votesmotion' AND dated >= ? AND dated <= ?", (s, e)):
            if not _areas(r["areas"], VOTES_HIDDEN) or not _shown_score(r["triage_score"], r["tier"]):
                continue
            ref = r["reference"] or ""
            out.append({"date": r["dated"][:10], "where": "Holyrood", "debate": _clean(r["title"]),
                        "part": (("amendment " if "." in ref else "motion ") + ref) if ref else None,
                        "url": SP_MOTION.format(base_ref(ref)) if ref else None,
                        "result": _clean(r["result"]).lower(),
                        "tally": "For {0}, Against {1}, Abstentions {2}".format(
                            r["vote_for"] or 0, r["vote_against"] or 0, r["abstentions"] or 0)
                        if r["vote_for"] is not None else "tally not in the store",
                        "order": ref})
    if _table_exists(conn, "sd_divisions"):
        for r in _select(conn, "sd_divisions", ("key", "meeting_id", "dated", "title", "total_for",
                                                "total_against", "total_abstain", "result", "areas",
                                                "triage_score"),
                         "WHERE dated >= ? AND dated <= ?", (s, e)):
            if not _areas(r["areas"], VOTES_HIDDEN) or not _shown_score(r["triage_score"], 1):
                continue
            debate, part = _vote_base(r["title"])
            # 'Amendment has been agreed' under 'Amendment 1, tabled ...' reads
            # 'Amendment 1, tabled ..., agreed': the label already names it.
            res = _clean(r["result"]).replace(" has been ", " ").replace(" have been ", " ")
            res = re.sub(r"^(motion as amended|motion|amendment)\s+", "", res, flags=re.I) if part else res
            out.append({"date": r["dated"][:10], "where": "Senedd", "debate": debate, "part": part,
                        "url": SD_PLENARY.format(r["meeting_id"]) if r["meeting_id"] else None,
                        "result": res[:1].lower() + res[1:],
                        "tally": "For {0}, Against {1}, Abstain {2}".format(
                            r["total_for"] or 0, r["total_against"] or 0, r["total_abstain"] or 0)
                        if r["total_for"] is not None else "tally not in the store",
                        "order": str(r["key"])})
    if _table_exists(conn, "ni_divisions"):
        for r in _select(conn, "ni_divisions", ("doc_id", "subject", "bill", "item_name", "dated",
                                                "areas", "triage_score"),
                         "WHERE dated >= ? AND dated <= ?", (s, e)):
            if not _areas(r["areas"], VOTES_HIDDEN) or (r["triage_score"] is not None
                                                        and r["triage_score"] < 2):
                continue
            subject = re.sub(r"\s*\[.*$", "", _clean(r["subject"])).lstrip("-#0123456789 ")
            debate, part = _vote_base(subject)
            if part is None:
                debate = _clean(r["item_name"]) or _clean(r["bill"]) or debate
                m = re.search(r"\bAmendment (\d+)", subject)
                part = "Amendment " + m.group(1) if m else None
            out.append({"date": r["dated"][:10], "where": "NI Assembly", "debate": debate, "part": part,
                        "url": NI_DIVISION.format(r["doc_id"]) if r["doc_id"] else None,
                        "result": "", "tally": "result and tally not in the store",
                        "order": str(r["doc_id"])})
    return out


_WHERE_ORDER = {"Commons": 0, "Lords": 1, "Holyrood": 2, "Senedd": 3, "NI Assembly": 4}


def group_recorded(votes):
    """One entry per debate (date, legislature, debate), its parts in order:
    {date, where, debate, parts: [{label, url, result, tally}]}; dated order,
    Westminster first on a day."""
    out, index = [], {}
    for v in sorted(votes, key=lambda v: (v["date"] or "", _WHERE_ORDER.get(v["where"], 9),
                                          (v["debate"] or "").lower(), str(v.get("order") or ""))):
        key = (v["date"], v["where"], (v["debate"] or "").lower())
        entry = index.get(key)
        if entry is None:
            entry = {"date": v["date"], "where": v["where"], "debate": v["debate"], "parts": []}
            index[key] = entry
            out.append(entry)
        entry["parts"].append({"label": v["part"], "url": v["url"], "result": v["result"],
                               "tally": v["tally"]})
    return out


def recorded_votes(conn, week_commencing, tracker=None):
    """The grouped recorded votes of the edition's window (votes_window)."""
    start, end = votes_window(week_commencing)
    return group_recorded(westminster_votes(conn, start, end, tracker) + devolved_votes(conn, start, end))


def _outcome(p):
    res, tally = p.get("result") or "", p.get("tally") or ""
    if res and tally:
        return "{0} ({1})".format(res, tally)
    return res or tally


def recorded_vote_line(entry):
    """'Tue 8 Sep · **Commons** · Health Bill: Report Stage: [New Clause
    142](u), rejected (Ayes 108, Noes 357); [New Clause 143](u), rejected
    (Ayes 106, Noes 302)'. Parts that share one page link the debate."""
    head = "{0} · **{1}** · ".format(day_label(entry["date"]), entry["where"])
    parts = entry["parts"]
    if len(parts) == 1 and not parts[0]["label"]:
        p = parts[0]
        title = "[{0}]({1})".format(entry["debate"], p["url"]) if p["url"] else entry["debate"]
        return head + title + (", " + _outcome(p) if _outcome(p) else "")
    same_url = len(parts) > 1 and len({p["url"] for p in parts}) == 1
    bits = []
    for p in parts:
        label = p["label"] or "the question"
        if p["url"] and not same_url:
            label = "[{0}]({1})".format(label, p["url"])
        bits.append(label + (", " + _outcome(p) if _outcome(p) else ""))
    debate = entry["debate"]
    if same_url and parts[0]["url"]:
        debate = "[{0}]({1})".format(debate, parts[0]["url"])
    return head + "{0}: {1}".format(debate, "; ".join(bits))


# -- B4: wins and losses since last week (22 November 2026) ----------------------

def wins_losses(edition):
    """(wins, losses, other) lines for last week (votes_window):
    * a signed-off division whose `our_side` lobby carried is a win, one
      whose lobby lost a loss (config/vote_tracker.yaml);
    * a board bill that fell is listed neutrally, as is Royal Assent: which
      way a bill's end went for us is a human call;
    * a petition the Government answered in the window, also neutral."""
    start, end = votes_window(edition.week_commencing)
    s, e = start.isoformat(), end.isoformat()
    wins, losses, other = [], [], []
    for v in edition.tracker or []:
        if not (v.get("date") and s <= v["date"][:10] <= e) or v.get("ayes") is None or v.get("noes") is None:
            continue
        side = v.get("our_side")
        if side not in ("aye", "no"):
            continue
        carried = v["ayes"] > v["noes"]
        won = carried if side == "aye" else not carried
        line = "{0} · Commons · [{1}]({2}): {3}".format(day_label(v["date"][:10]), v.get("short") or v.get("title"),
                                                        v["url"], _result(v))
        if v.get("bill"):
            line += " ({0})".format(v["bill"])
        (wins if won else losses).append(line)
    for r in edition.board_rows or []:
        when = getattr(r, "closed_date", None) or ""
        if getattr(r, "transition", None) in ("FALLEN", "ROYAL_ASSENT") and s <= when[:10] <= e:
            what = "fell" if r.transition == "FALLEN" else "received Royal Assent"
            other.append("{0} · [{1}]({2}) {3}".format(day_label(when[:10]), r.title, r.link, what))
    for p in getattr(edition, "petitions", None) or []:
        rd = p.get("response_date") or ""
        if s <= rd[:10] <= e:
            title = "[{0}]({1})".format(p["title"], p["url"]) if p.get("url") else p["title"]
            other.append("{0} · Government answered the petition {1} ({2:,} signatures)".format(
                day_label(rd[:10]), title, p.get("signatures") or 0))
    return wins, losses, other


def render_wins_losses(edition):
    wins, losses, other = wins_losses(edition)
    if not (wins or losses or other):
        return None
    start, end = votes_window(edition.week_commencing)
    out = ["## Wins and losses since last week", "",
           "*{0}. A vote is a win or a loss by the side signed off in the vote tracker; "
           "bills and petitions are listed for you to call.*".format(span_label(start, end)), ""]
    if wins:
        out += ["**Went our way**", ""] + ["- " + l for l in wins] + [""]
    if losses:
        out += ["**Went against us**", ""] + ["- " + l for l in losses] + [""]
    if other:
        out += ["**Also happened**", ""] + ["- " + l for l in other] + [""]
    return "\n".join(out)


def render_recorded_votes(groups, week_commencing):
    """The Recorded votes block: one line per debate, or the single line
    saying there were none."""
    start, end = votes_window(week_commencing)
    out = ["## " + RECORDED_HEADING, ""]
    if not groups:
        return "\n".join(out + [NO_RECORDED_VOTES, ""])
    out += ["*Divisions on our issues last week ({0}), at Westminster and in the devolved "
            "legislatures, one line per debate. Results and tallies are the record; which way a "
            "vote went for us is a human call.*".format(span_label(start, end)), ""]
    out += ["- " + recorded_vote_line(g) for g in groups]
    out.append("")
    return "\n".join(out)


# -- assembly -----------------------------------------------------------------

_PRIVATE = re.compile(r"\b(private|closed|in camera)\b", re.I)


def is_private(row):
    """A meeting the public cannot attend (a select committee's private
    meeting, an NI committee's closed session) is never a BIG DATE (round 2,
    16 October 2026); it can still be a row in the tables."""
    return bool(_PRIVATE.search(row.detail or "") or _PRIVATE.search(row.session or ""))


def mark_big(rows, week_commencing, limit=BIG_MAX):
    """Flag up to `limit` score-3 dated rows inside the horizon, nearest first."""
    ws, _we, _fs, he = windows(week_commencing)
    for r in rows:
        r.big = False
    cands = sorted((r for r in rows if not r.running and r.score == BIG_SCORE and _date(r.date)
                    and ws <= _date(r.date) <= he and not is_private(r)), key=Row.sort_key)
    for r in cands[:limit]:
        r.big = True
    return cands[:limit]


def split(rows, week_commencing):
    """(this_week, further_afield) by date; running rows lead this week."""
    ws, we, fs, he = windows(week_commencing)
    this_week, further = [], []
    for r in sorted(rows, key=Row.sort_key):
        if r.running:
            continue
        d = _date(r.date)
        if not d:
            continue
        if ws <= d <= we:
            this_week.append(r)
        elif fs <= d <= he:
            further.append(r)
    this_week += [r for r in rows if r.running]
    return this_week, further


_SITTING = re.compile(r"\s*\((?:day|sitting|part) [^)]*\)", re.I)


def fold_sittings(rows, week_commencing):
    """One row per run of sittings. A Bill in committee sits many times: the
    Health Bill's Lords committee has seven days booked, the Immigration and
    Asylum Bill's Public Bill Committee two sittings a day. Within each table
    the first sitting keeps the row and the later dates ride on it; a Bill
    whose "All week" row already says it is in committee this week loses its
    committee sittings from the week's table."""
    ws, we, fs, he = windows(week_commencing)
    running_titles = set()
    for r in rows:
        if r.running and r.where in (COMMONS, LORDS):
            running_titles.update(t.strip().lower() for t in r.title.split(", "))
    out, groups = [], {}
    for r in sorted(rows, key=Row.sort_key):
        d = _date(r.date)
        if r.running or r.kind != "event" or not d:
            out.append(r)
            continue
        base = _SITTING.sub("", r.title).strip().lower()
        committee = r.venue == "General Committee" or "committee stage" in base
        if not committee:
            out.append(r)
            continue
        bill = re.split(r"\s+-\s+|:\s+", base)[0]
        if d <= we and r.venue == "General Committee" and bill in running_titles:
            continue
        table = "week" if d <= we else "further"
        key = (table, r.where, base)
        first = groups.get(key)
        if first is None:
            groups[key] = r
            out.append(r)
            continue
        if r.date != first.date and r.date not in first.also:
            first.also.append(r.date)
        if (r.score or 0) > (first.score or 0):
            first.score = r.score
            first.note = r.note or first.note
    return out


def _also(row, cap=4):
    if not row.also:
        return None
    dates = [day_label(x) for x in sorted(row.also)]
    more = len(dates) - cap
    text = ", ".join(dates[:cap])
    return "then " + text + (" and {0} more".format(more) if more > 0 else "")


def dedupe(rows):
    seen, out = set(), []
    for r in rows:
        key = (r.date, r.where, r.title.lower()[:80])
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
    return out


# -- rendering: the canvas -----------------------------------------------------

def _title_md(row, bold=False):
    title = row.title
    if row.url:
        title = "[{0}]({1})".format(title, row.url)
    return "**{0}**".format(title) if bold else title


def _note(row):
    """A why-line shows only where the judge kept the row (score 2 or 3, or
    unscored): on a low score it argues against the row it sits in."""
    if row.score is not None and row.score < 2:
        return None
    return row.note


def what_cell(row):
    if row.extra_md and row.running:
        return row.extra_md
    parts = []
    if row.kind in ("deadline", "consultation") and row.extra_md:
        parts.append("{0}, {1}".format(_clean(row.extra_md), _title_md(row, row.big)))
    else:
        parts.append(_title_md(row, row.big))
    if row.detail:
        parts.append(row.detail)
    if row.lead:
        parts.append(row.lead)
    if _also(row):
        parts.append(_also(row))
    cell = ", ".join(parts)
    if _note(row):
        cell += ". *{0}*".format(_note(row).rstrip(".") + ".")
    return cell


def when_cell(row):
    if row.big:
        return "**{0} · {1}**".format(row.when, BIG_LABEL)
    return row.when


def render_table(rows, names=None):
    out = ["| When | Where | What | Issue |", "|---|---|---|---|"]
    for r in rows:
        out.append("| {0} | {1} | {2} | {3} |".format(
            when_cell(r), r.where, what_cell(r).replace("|", "/"),
            issue_label(r.areas, names) or "-"))
    return out


# -- B2: "Do this week" (Chris, 22 November 2026, monitor ideas board) --------
DO_MAX = 3
DEFAULT_OWNER = "Chris"
_DEADLINE_KINDS = ("deadline", "consultation")


_OWNERS = None


def load_owners(path=None):
    """config/settings.yaml `action_owners`, read once ({} when absent)."""
    global _OWNERS
    if _OWNERS is None or path:
        import os
        import yaml
        path = path or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "settings.yaml")
        try:
            with open(path, encoding="utf-8") as handle:
                _OWNERS = (yaml.safe_load(handle) or {}).get("action_owners") or {}
        except (OSError, ValueError):
            _OWNERS = {}
    return _OWNERS


def action_owner(areas, owners=None):
    """The owner for an action on these issue areas: config/settings.yaml
    `action_owners` (area number or "default" -> name), else Chris."""
    owners = owners or {}
    for a in areas or []:
        name = owners.get(str(a)) or owners.get(a)
        if name:
            return name
    return owners.get("default") or DEFAULT_OWNER


def do_items(rows, week_start, week_end, owners=None, cap=DO_MAX):
    """Up to `cap` actions from the week's rows: big dates first, then
    deadlines, earliest first. Each is (verb line, owner, by-date ISO, row)."""
    ws, we = str(week_start), str(week_end)
    pool = [r for r in rows if r.date and ws <= r.date <= we and not r.running
            and (r.big or r.kind in _DEADLINE_KINDS)]
    pool.sort(key=lambda r: (not r.big, r.date, r.clock, r.title.lower()))
    out, seen = [], set()
    for r in pool:
        key = (r.url or r.title).lower()
        if key in seen:
            continue
        seen.add(key)
        if r.kind in _DEADLINE_KINDS or (r.detail or "").endswith(("closes", "evidence closes")):
            verb, by = "Send our response", r.date
        else:
            verb = "Brief members and supporters before"
            d = _date(r.date)
            by = (d - datetime.timedelta(days=1)).isoformat() if d else r.date
            if by < ws:
                by = r.date
        out.append((verb, action_owner(r.areas, owners), by, r))
        if len(out) >= cap:
            break
    return out


def render_do_this_week(rows, week_start, week_end, owners=None, names=None):
    """The box at the top of the edition: a to-do, not a reference list."""
    items = do_items(rows, week_start, week_end, owners if owners is not None else load_owners())
    if not items:
        return None
    out = ["## Do this week", ""]
    for n, (verb, owner, by, r) in enumerate(items, 1):
        what = _title_md(r)
        if verb.endswith("before"):
            line = "{0} {1}: {2} ({3})".format(verb, day_label(r.date), what, r.where)
        else:
            line = "{0}: {1} ({2})".format(verb, what, r.where)
        out.append("{0}. {1} · **Owner:** {2} · **By:** {3}".format(n, line, owner, day_label(by)))
    out.append("")
    out.append("*From this week's big dates and deadlines; everything else below is reference.*")
    out.append("")
    return "\n".join(out)


def render_big_dates(big, names=None):
    if not big:
        return None
    out = ["## Big dates", ""]
    for r in big:
        head = "> **{0}** · **{1}** · {2}".format(BIG_LABEL, long_day(r.date), r.where)
        issue = issue_label(r.areas, names)
        if issue:
            head += " · " + issue
        body = _title_md(r, bold=True)
        tail = [x for x in (r.detail, r.lead) if x]
        if tail:
            body += ", " + ", ".join(tail)
        out.append(head)
        out.append(">")
        out.append("> " + body.rstrip(".") + ".")
        if r.context:
            out.append(">")
            out.append("> *Context:* " + r.context.rstrip(".") + ".")
        # A country row's session why-line (src/country_whylines.py, 19 October
        # 2026); the UK's Row has none, so its big dates print as before.
        why = getattr(r, "why", None)
        if why and why != r.context:
            out.append(">")
            out.append("> *Why it matters:* " + why.rstrip(".") + ".")
        out.append("")
    return "\n".join(out)


# -- rendering: the Slack channel post ----------------------------------------

SLACK_TEXT_CAP = 3500        # well inside chat.postMessage's limits
THIS_WEEK_POST_CAP = 8
FURTHER_POST_ROWS = 3


def _mrkdwn_link(text, url):
    text = text.replace("<", "").replace(">", "").replace("|", "/")
    return "<{0}|{1}>".format(url, text) if url else text


def slack_post(edition, canvas_url=None, tracker_url=None):
    """The channel post: header, BIG DATE lines, THIS WEEK rows, the next few
    FURTHER AFIELD rows and a '+ N more to <date>' line, then the links."""
    ws, we, fs, he = windows(edition.week_commencing)
    rows = list(edition.timeline or [])
    big = [r for r in rows if r.big]
    this_week, further = split(rows, edition.week_commencing)
    this_week = [r for r in this_week if not r.running]
    lines = ["*On our issues, from {0}* · Edition {1}".format(day_label(ws.isoformat()), edition.number)]
    if getattr(edition, "sitting_line", None):
        lines.append("_{0}_".format(edition.sitting_line))
    lines.append("")
    for r in big:
        lines.append("*{0}* *{1}* · `{2}` {3}".format(
            BIG_LABEL, day_label(r.date), r.where, _mrkdwn_link(short_title(r), r.url)))
    if big:
        lines.append("")
    lines.append("*THIS WEEK*")
    if this_week:
        for r in this_week[:THIS_WEEK_POST_CAP]:
            text = short_title(r)
            lines.append("{0} · `{1}` {2}".format(short_day(r.date), r.where,
                                                   "*{0}*".format(text) if r.big else text))
        if len(this_week) > THIS_WEEK_POST_CAP:
            lines.append("+ {0} more this week, in the edition".format(len(this_week) - THIS_WEEK_POST_CAP))
    elif edition.mode == "recess":
        lines.append("Neither House sits this week.")
    else:
        lines.append("Nothing on our issues in the diary this week.")
    if further:
        lines.append("")
        lines.append("*FURTHER AFIELD*")
        for r in further[:FURTHER_POST_ROWS]:
            text = short_title(r)
            lines.append("{0} · `{1}` {2}".format(short_day(r.date), r.where,
                                                   "*{0}*".format(text) if r.big else text))
        rest = further[FURTHER_POST_ROWS:]
        if rest:
            main = sorted(rest, key=lambda r: (-(r.score or 0), r.sort_key()))[:3]
            main.sort(key=Row.sort_key)
            named = " · ".join("{0} {1}".format(compress(_plain_title(r.title), 44)[0], day_label(r.date)[4:])
                               for r in main)
            lines.append("+ {0} more to {1} {2}: {3}".format(
                len(rest), he.day, _MONTHS[he.month], named))
    kq = key_question_line(getattr(edition, "key_questions", None) or [])
    if kq:
        lines += ["", kq]
    text = "\n".join(lines)
    if len(text) > SLACK_TEXT_CAP:
        text = text[:SLACK_TEXT_CAP].rsplit("\n", 1)[0] + "\n(more in the edition)"
    links = []
    if canvas_url:
        links.append(_mrkdwn_link("Open the edition", canvas_url))
    if tracker_url:
        links.append(_mrkdwn_link("Vote tracker", tracker_url))
    if links:
        text += "\n\n" + " · ".join(links)
    return text
