"""UK councils on CMIS (Civica's committee system): the pages' parsers (22 December 2026).

Birmingham, East Suffolk, Castle Point, South Derbyshire, Midlothian and others publish their meetings
through CMIS, which has no web service like Modern.gov's. Its public pages are an ASP.NET (DotNetNuke)
site with a Telerik calendar:

* Meetings.aspx shows one month. The month's meetings are in the calendar's client state, the
  "appointments" JSON (id, an opaque internalID, start, subject "HH:MM Committee : Venue").
* Another month is the calendar's own postback, __EVENTARGUMENT {"Command":"NavigateToPreviousPeriod"}.
* A meeting's page is the postback {"Command":"Click","AppointmentID":"<internalID>"}, which redirects to
  .../Meetings/tabid/<t>/ctl/ViewMeetingPublic/mid/<m>/Meeting/<id>/Committee/<c>/SelectedTab/Documents/Default.aspx
* That page lists the meeting's documents (Document.ashx links with their titles: minutes, motions, written
  questions and answers, reports) and, where the council webcasts through Public-i, a link to its webcast.

Only what a person gets by clicking through the calendar: the same form posts, at the client's throttle.
The minutes are PDFs (tools/uk_councils_cmis.py reads them with pdftotext). A meeting's pack carries the
minutes of the meeting before it, so a moment from minutes is filed under the meeting whose pack held them,
with the document's own title saying which meeting it records.
"""

from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass, field
from urllib.parse import urljoin

_APPTS = re.compile(r'"appointments":"(\[.*?\])","')
_UNIQUE = re.compile(r'"_uniqueId":"([^"]*radSched[^"]*)"')
_HIDDEN = re.compile(r"<input[^>]*>", re.I)
_NAME = re.compile(r'name="([^"]*)"')
_VALUE = re.compile(r'value="([^"]*)"')
_MEETING = re.compile(r"ViewMeetingPublic(?:%2f|/)mid(?:%2f|/)(\d+)(?:%2f|/)Meeting(?:%2f|/)(\d+)"
                      r"(?:%2f|/)Committee(?:%2f|/)(\d+)", re.I)
_DOC = re.compile(r'<a[^>]*href="([^"]*Document\.ashx\?[^"]*)"[^>]*>(.*?)</a>', re.I | re.S)
_WEBCAST = re.compile(r'href="(https?://[\w.-]+\.public-i\.tv/core/portal/(?:home|webcast_interactive)/\d+)"', re.I)

# Documents worth reading: what was said and decided, not the officers' reports.
READ_DOC = re.compile(r"minute|motion|amendment|question|notice of motion|decision|record of", re.I)
SKIP_DOC = re.compile(r"agenda (?:document )?pack|agenda contents|^agenda$|front sheet|public pack", re.I)


@dataclass
class Appointment:
    id: int
    internal: str
    date: str           # YYYY-MM-DD
    time: str           # HH:MM
    title: str          # the committee or meeting name
    venue: str = ""
    url: str = ""       # list-view rows carry the meeting's own address


@dataclass
class Doc:
    title: str
    url: str


@dataclass
class MeetingPage:
    meeting_id: int
    committee_id: int | None
    module_id: int | None
    docs: list = field(default_factory=list)
    webcast: str | None = None


def form_fields(page):
    """The page's hidden form fields (view state and the like), for the next postback."""
    out = {}
    for tag in _HIDDEN.findall(page):
        if 'type="hidden"' not in tag.lower():
            continue
        n = _NAME.search(tag)
        if n:
            v = _VALUE.search(tag)
            out[n.group(1)] = html.unescape(v.group(1)) if v else ""
    return out


def scheduler(page):
    """The calendar's postback target (dnn$ctr397$MeetingCalendarPublic$radSchedPublicMeetings)."""
    m = _UNIQUE.search(page)
    return m.group(1) if m else None


def split_subject(subject):
    """"14:00 Meeting of the City Council : Council Chamber" -> ("14:00", "Meeting of the City Council",
    "Council Chamber")."""
    text = " ".join(html.unescape(subject or "").split())
    m = re.match(r"(\d{1,2}:\d\d)\s+(.*)$", text)
    when, rest = (m.group(1), m.group(2)) if m else ("", text)
    title, _, venue = rest.partition(" : ")
    return when, title.strip(), venue.strip()


def appointments(page):
    m = _APPTS.search(page)
    if not m:
        return []
    try:
        rows = json.loads(json.loads('"' + m.group(1) + '"'))
    except ValueError:
        return []
    out = []
    for r in rows:
        start = (r.get("start") or "").replace("/", "-")
        when, title, venue = split_subject(r.get("subject"))
        if not start[:10] or not r.get("internalID"):
            continue
        out.append(Appointment(id=int(r["id"]), internal=r["internalID"], date=start[:10],
                               time=when or start[11:16], title=title, venue=venue))
    return out


def click_argument(appt):
    return json.dumps({"Command": "Click", "AppointmentID": appt.internal}, separators=(",", ":"))


PREVIOUS = json.dumps({"Command": "NavigateToPreviousPeriod"}, separators=(",", ":"))
NEXT = json.dumps({"Command": "NavigateToNextPeriod"}, separators=(",", ":"))


def parse_meeting_page(page, base):
    """The documents and webcast of a meeting page (the postback's answer, after its redirect)."""
    m = _MEETING.search(page)
    if not m:
        return None
    docs, seen = [], set()
    for href, label in _DOC.findall(page):
        title = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", label)).split())
        url = urljoin(base, html.unescape(href))
        if not title or url in seen:
            continue
        seen.add(url)
        docs.append(Doc(title=title, url=url))
    cast = _WEBCAST.search(page)
    return MeetingPage(meeting_id=int(m.group(2)), committee_id=int(m.group(3)), module_id=int(m.group(1)),
                       docs=docs, webcast=cast.group(1) if cast else None)


def meeting_url(meetings_url, page):
    """The meeting's own public address (Meetings/tabid/<t>/ctl/ViewMeetingPublic/...), from its page."""
    m = re.search(r'(?:ReturnUrl=)([^"&]*ViewMeetingPublic[^"&]*)', page)
    if m:
        from urllib.parse import unquote
        return urljoin(meetings_url, unquote(m.group(1)))
    m = re.search(r'href="([^"]*ViewMeetingPublic[^"]*)"', page)
    return urljoin(meetings_url, html.unescape(m.group(1))) if m else None


# The list view some CMIS sites show instead of the calendar (Nottinghamshire, 22 Dec 2026): one grid of the
# month's meetings, a month-and-year picker that posts back, and plain links to each meeting's page.
_PICKER = re.compile(r'name="([^"]*\$monthYearPicker)"')
_LIST_ROW = re.compile(r'<a[^>]*href="([^"]*ViewMeetingPublic/mid/\d+/Meeting/(\d+)/[^"]*)"[^>]*>\s*'
                       r'(\d{1,2}) ([A-Za-z]{3})[a-z]* (\d{4}) (\d{1,2}:\d\d)\s*-\s*([^<]+?)\s*</a>')
_MON = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}


def month_picker(page):
    """The list view's month picker field (dnn$ctr397$MeetingCalendarPublicList$monthYearPicker), if any."""
    m = _PICKER.search(page)
    return m.group(1) if m else None


def list_rows(page, base):
    out, seen = [], set()
    for href, mid, d, mon, y, when, title in _LIST_ROW.findall(page):
        if mon.title() not in _MON or mid in seen:
            continue
        seen.add(mid)
        out.append(Appointment(id=int(mid), internal="", date="%s-%02d-%02d" % (y, _MON[mon.title()], int(d)),
                               time=when, title=" ".join(html.unescape(title).split()),
                               url=urljoin(base, html.unescape(href))))
    return out


def month_fields(fields, picker, year, month):
    """The postback that turns the list view to a month."""
    import calendar
    label = "%s %d" % (calendar.month_name[month], year)
    stamp = "%d-%02d-01-00-00-00" % (year, month)
    client_id = picker.replace("$", "_")
    return dict(fields, **{
        picker: "%d-%02d-01" % (year, month), picker + "$dateInput": label,
        client_id + "_dateInput_ClientState": json.dumps({
            "enabled": True, "emptyMessage": "", "validationText": stamp, "valueAsString": stamp,
            "minDateStr": "1980-01-01-00-00-00", "maxDateStr": "2099-12-31-00-00-00",
            "lastSetTextBoxValue": label}, separators=(",", ":")),
        "__EVENTTARGET": picker, "__EVENTARGUMENT": ""})


def docs_to_read(docs):
    return [d for d in docs if READ_DOC.search(d.title) and not SKIP_DOC.search(d.title)]
