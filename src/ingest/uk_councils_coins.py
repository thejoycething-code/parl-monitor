"""UK councils on Northgate's committee pages ("COINS", the .asp site): Glasgow first (22 December 2026).

Glasgow publishes its committees at onlineservices.glasgow.gov.uk/councillorsandcommittees/, plain GET pages:

* allCommittees.asp?sort=1&page=0&rec=500 lists every body (without page=0&rec it shows ten): committee.asp?bodyid=<n>&bodytitle=<title>
* allBodyMeetings.asp?bodyid=<n>&bodytitle=<t>&MeetingYear=<yyyy> lists a body's meetings that year:
  Agenda.asp?meetingid=<id>, with the date (dd/mm/yyyy) as the link text
* Agenda.asp?meetingid=<id> links the meeting's papers, viewPack.asp?c=<code> ("Public Minutes(0.11MB)",
  "Public Agenda(2.7MB)"), and each viewPack page frames the PDF itself, viewSelectedPack.asp?c=<code>.
  A viewPack page answers an error page unless it is opened from its agenda: the agenda is sent as the Referer.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass
from urllib.parse import quote_plus, urljoin

_A = re.compile(r'<a[^>]*href="([^"]*)"[^>]*>(.*?)</a>', re.I | re.S)


def _text(label):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", label)).split())


@dataclass
class Body:
    id: int
    title: str


@dataclass
class MeetingRef:
    id: int
    date: str           # YYYY-MM-DD


def bodies_url(base):
    return urljoin(base, "allCommittees.asp?sort=1&page=0&rec=500")   # every body on one page


def meetings_url(base, body, year):
    return urljoin(base, "allBodyMeetings.asp?bodyid=%d&bodytitle=%s&MeetingYear=%d" % (
        body.id, quote_plus(body.title), year))


def agenda_url(base, meeting_id):
    return urljoin(base, "Agenda.asp?meetingid=%d" % meeting_id)


def parse_bodies(page):
    out, seen = [], set()
    for href, label in _A.findall(page):
        m = re.search(r"committee\.asp\?bodyid=(\d+)", html.unescape(href), re.I)
        if m and int(m.group(1)) not in seen:
            seen.add(int(m.group(1)))
            out.append(Body(int(m.group(1)), _text(label)))
    return out


def parse_meetings(page):
    out = []
    for href, label in _A.findall(page):
        m = re.search(r"Agenda\.asp\?meetingid=(\d+)", html.unescape(href), re.I)
        d = re.match(r"(\d\d)/(\d\d)/(\d{4})$", _text(label))
        if m and d:
            out.append(MeetingRef(int(m.group(1)), "%s-%s-%s" % (d.group(3), d.group(2), d.group(1))))
    return out


def parse_papers(page, base):
    """[(title, viewPack url)], the size suffix taken off the title."""
    out = []
    for href, label in _A.findall(page):
        if re.search(r"viewPack\.asp\?c=", href, re.I):
            title = re.sub(r"\s*\([\d.]+\s*[KM]B\)\s*$", "", _text(label), flags=re.I)
            out.append((title, urljoin(base, html.unescape(href))))
    return out


def framed_pdf(page, base):
    """The PDF a viewPack page frames (viewSelectedPack.asp?c=...)."""
    m = re.search(r'<iframe[^>]*src="([^"]*viewSelected[^"]*)"', page, re.I)
    return urljoin(base, html.unescape(m.group(1))) if m else None
