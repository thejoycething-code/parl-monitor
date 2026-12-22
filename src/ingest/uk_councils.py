"""UK council meetings: committees, meetings and minutes from Modern.gov.

Chris, 22 December 2026: "Build cities and councils for the UK only for now".
This replaces the 5 December rule of no city or county councils, for the UK
only; other countries' councils stay out.

Most councils in England and Wales, and many in Scotland and Northern Ireland,
run Modern.gov for their committee papers (config/uk_councils.yaml, made by
tools/uk_councils_survey.py, says which and where). Every Modern.gov site
answers the same public web service, mgWebService.asmx, with plain GETs:

  * GetCommittees                     -> committees (id, title, category, expired)
  * GetMeetings?lCommitteeId&sFromDate&sToDate (dd/mm/yyyy) -> meetings
  * GetMeeting?lMeetingId             -> the meeting: attendees (name, party,
    role, ward), webcast flag, and every agenda item with its minute as HTML
    (minutesnonemptyhtmlbody), so no PDF has to be read.

Minutes are third-person ("Councillor Evans submitted the following motion,
which was seconded by Councillor Astley"), so a moment's speaker is the
Councillor the matched passage names, or else the item's mover. A moment is a
passage of one agenda item's minute that the issue filter puts on our ground;
the store keeps it in uk_council_moments for the James Bot top-three alerts
(one sitting = council + meeting id), never in items/mp_events, so nothing here
can reach the Monday digest.
"""

from __future__ import annotations

import datetime
import hashlib
import html as htmllib
import re
from dataclasses import dataclass, field

SERVICE = "mgWebService.asmx/"


def committees_url(base):
    return base + SERVICE + "GetCommittees"


def meetings_url(base, cid, since, until):
    return "{0}{1}GetMeetings?lCommitteeId={2}&sFromDate={3}&sToDate={4}".format(
        base, SERVICE, cid, since.strftime("%d/%m/%Y"), until.strftime("%d/%m/%Y"))


def meeting_url(base, mid):
    return "{0}{1}GetMeeting?lMeetingId={2}".format(base, SERVICE, mid)


def public_meeting_url(base, cid, mid):
    """The meeting's page for people: papers, minutes and any webcast link."""
    return "{0}ieListDocuments.aspx?CId={1}&MId={2}".format(base, cid, mid)


def _tag(block, name):
    m = re.search(r"<{0}>(.*?)</{0}>".format(name), block, re.S)
    return htmllib.unescape(m.group(1)).strip() if m else ""


def _uk_date(text):
    m = re.match(r"\s*(\d{1,2})/(\d{1,2})/(\d{4})", text or "")
    if not m:
        return None
    try:
        return datetime.date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
    except ValueError:
        return None


def plain(html_text):
    """Readable text of a minute's HTML: paragraphs and list items on lines."""
    t = htmllib.unescape(html_text or "")
    # Word's HTML wraps lines inside a paragraph: only tags end a line
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", t)
    t = re.sub(r"(?i)<br\s*/?>|</p>|</li>|</div>|</h\d>|</tr>", "\n", t)
    t = re.sub(r"<[^>]+>", " ", t)
    t = htmllib.unescape(t).replace("\xa0", " ")
    lines = [" ".join(ln.split()) for ln in t.split("\n")]
    return "\n".join(ln for ln in lines if ln)


@dataclass
class Committee:
    id: int
    title: str
    category: str = ""
    live: bool = True


def parse_committees(xml):
    out = []
    for b in re.findall(r"<committee>(.*?)</committee>", xml or "", re.S):
        try:
            cid = int(_tag(b, "committeeid"))
        except ValueError:
            continue
        live = _tag(b, "committeedeleted") != "True" and _tag(b, "committeeexpired") != "True"
        out.append(Committee(cid, _tag(b, "committeetitle"), _tag(b, "committeecategory"), live))
    return out


# What we read: full council (motions), the executive, scrutiny, health,
# children, schools, SACRE (RE in schools), equalities, communities, policy
# and licensing policy. What we skip: planning, audit, pensions, staffing,
# appeals, standards hearings and licensing hearings, which never touch our
# ground and are most of the volume.
_KEEP = re.compile(
    r"\bcouncil\b|cabinet|executive|scrutiny|overview|health|wellbeing|well-being|children|"
    r"young people|school|education|sacre|religious education|adult|social care|equalit|"
    r"communit|inclusion|policy|corporate parenting|families|public protection|safer|"
    r"licensing committee$|licensing policy|culture|libraries|leisure", re.I)
_SKIP = re.compile(
    r"planning|development control|development management|audit|pension|appeal|"
    r"appointment|disciplinary|personnel|employment|remuneration|standards|"
    r"hearing|sub[- ]committee hearing|licensing sub|licensing panel|investigat|"
    r"parish|town council|governance committee|treasury|constitution\b|"
    r"member development|joint negotiating|grievance|staffing|chief officer", re.I)


def wanted(committee):
    if not committee.live:
        return False
    title = committee.title
    if _SKIP.search(title):
        return False
    return bool(_KEEP.search(title) or re.search(r"council meeting|full council|executive|cabinet",
                                                  committee.category or "", re.I))


@dataclass
class MeetingRef:
    id: int
    date: str
    webcast: bool = False


def parse_meetings(xml):
    out = []
    for b in re.findall(r"<meeting>(.*?)</meeting>", xml or "", re.S):
        try:
            mid = int(_tag(b, "meetingid"))
        except ValueError:
            continue
        day = _uk_date(_tag(b, "meetingdate"))
        if day:
            out.append(MeetingRef(mid, day, _tag(b, "iswebcast") == "True"))
    return out


@dataclass
class Attendee:
    name: str
    party: str = ""
    role: str = ""
    ward: str = ""
    url: str = ""


@dataclass
class Item:
    id: int
    number: str
    title: str
    agenda: str
    minute: str


@dataclass
class Meeting:
    id: int
    date: str
    webcast: bool
    minutes_published: bool
    attendees: list = field(default_factory=list)
    items: list = field(default_factory=list)


def parse_meeting(xml):
    xml = xml or ""
    head = xml.split("<agendaitems>", 1)[0]
    try:
        mid = int(_tag(head, "meetingid"))
    except ValueError:
        return None
    m = Meeting(mid, _uk_date(_tag(head, "meetingdate")) or "", _tag(head, "iswebcast") == "True",
                _tag(head, "minutepublished") == "True")
    for a in re.finditer(r"<attendee\b([^>]*)>(.*?)</attendee>", xml, re.S):
        attrs = dict((k, htmllib.unescape(v)) for k, v in re.findall(r'(\w+)="([^"]*)"', a.group(1)))
        if attrs.get("name"):
            m.attendees.append(Attendee(attrs["name"].strip(), attrs.get("politicalparty", "").strip(),
                                        attrs.get("roledescription", "").strip(),
                                        attrs.get("ward", "").strip(), _tag(a.group(2), "url")))
    for b in re.findall(r"<agendaitem>(.*?)</agendaitem>", xml, re.S):
        # linked documents nest their own <title>s: read the item's own fields
        own = re.sub(r"<linkeddocuments>.*?</linkeddocuments>", "", b, flags=re.S)
        try:
            iid = int(_tag(own, "agendaitemid"))
        except ValueError:
            continue
        m.items.append(Item(iid, _tag(own, "fulldisplaynumberformat").rstrip("."),
                            plain(_tag(own, "agendaitemtitle")), plain(_tag(own, "agendatext")),
                            plain(_tag(own, "minutesnonemptyhtmlbody"))))
    return m


_TITLES = r"(?:Councillors?|Cllrs?\.?|County Councillor|Mayor|Lord Mayor|Provost|Bailie)"
_NAME = r"((?:[A-Z]\.? ?){0,3}[A-Z][A-Za-z'’\-]+(?: [A-Z][A-Za-z'’\-]+){0,2})"
_COUNCILLOR = re.compile(r"\b(?:Councillors?|Cllrs?\.?|County Councillor) " + _NAME)
_MOVER = re.compile(r"\b(?:Councillors?|Cllrs?\.?) " + _NAME +
                    r",? (?:submitted|proposed|moved|presented|introduced|asked|raised)")
_STOP = {"The", "This", "Council", "Leader", "Members", "Member", "Chair", "Deputy"}


def _clean_name(name):
    words = [w for w in name.split() if w not in _STOP]
    return " ".join(words).strip(" ,.")


_OFFICE = re.compile(r"^(?:The )?((?:Executive|Cabinet|Lead|Portfolio) Member for [A-Z][\w ,&'’-]{3,80}?|"
                     r"Leader of the Council|Deputy Leader(?: of the Council)?|"
                     r"(?:Lord )?Mayor|Provost|Chair|Vice-Chair)"
                     r"(?: \(Councillor " + _NAME + r"\))? (?:said|stated|reported|advised|explained|"
                     r"confirmed|responded|noted|added|informed|welcomed|introduced|outlined)")


def office_in(passage):
    """(office, name or None) when the passage opens with an office holder
    speaking ("The Executive Member for Schools said..."), else (None, None)."""
    m = _OFFICE.search(passage.strip())
    if not m:
        return None, None
    return m.group(1).strip(), (_clean_name(m.group(2)) if m.group(2) else None)


def speaker_in(passage, minute):
    """The Councillor a moment is about: named in the passage, else the
    item's mover; None where the minute names nobody."""
    m = _MOVER.search(passage) or _COUNCILLOR.search(passage) or _MOVER.search(minute)
    if not m:
        return None
    return _clean_name(m.group(1)) or None


def party_of(name, attendees):
    """(party, role) of the attendee whose name ends with this one."""
    if not name:
        return "", ""
    key = name.lower().split()
    surname = key[-1]
    hits = [a for a in attendees if a.name.lower().split()[-1:] == [surname]]
    if len(key) > 1:
        narrowed = [a for a in hits if key[0].strip(".")[:1] in
                    [w[:1] for w in a.name.lower().split()[1:-1]]]
        hits = narrowed or hits
    if len(hits) == 1:
        return hits[0].party, hits[0].role
    return "", ""


def quote_of(passage, limit=400):
    text = " ".join(passage.split())
    if len(text) <= limit:
        return text
    cut = text[:limit]
    stop = max(cut.rfind(". "), cut.rfind("; "))
    return (cut[:stop + 1] if stop > limit // 2 else cut.rsplit(" ", 1)[0]) + "..."


def moment_id(council, meeting_id, item_id, passage):
    h = hashlib.sha1(" ".join(passage.split()).encode("utf-8")).hexdigest()[:10]
    return "ukc:{0}:{1}:{2}:{3}".format(council, meeting_id, item_id, h)
