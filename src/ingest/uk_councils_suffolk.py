"""Suffolk County Council's committee papers site (committeeminutes.suffolk.gov.uk), 22 December 2026.

An ASP.NET site with no committee system behind it that we know of: the front page lists the latest meetings as
postback links "(dd-mm-yyyy), Committee"; a meeting's page is a plain address,
DocSetPage.aspx?MeetingTitle=(dd-mm-yyyy), Committee; each paper on it is another postback that answers the PDF.
"""

from __future__ import annotations

import datetime
import html
import re
from dataclasses import dataclass
from urllib.parse import quote

BASE = "https://committeeminutes.suffolk.gov.uk/"
_MEETING = re.compile(r"__doPostBack\(&#39;([^&]+)&#39;,&#39;&#39;\)\">\((\d\d)-(\d\d)-(\d{4})\), ([^<]+)<")
_DOC = re.compile(r"__doPostBack\(&#39;([^&]+)&#39;,&#39;&#39;\)\">([^<]+)<")


@dataclass
class Meeting:
    date: str
    title: str
    url: str


def meeting_url(day, title):
    d = datetime.date.fromisoformat(day)
    return BASE + "DocSetPage.aspx?MeetingTitle=" + quote("({0:%d-%m-%Y}), {1}".format(d, title))


def parse_front(page):
    out, seen = [], set()
    for _target, dd, mm, yyyy, title in _MEETING.findall(page):
        title = " ".join(html.unescape(title).split())
        try:
            day = datetime.date(int(yyyy), int(mm), int(dd)).isoformat()
        except ValueError:
            continue
        if (day, title) not in seen:
            seen.add((day, title))
            out.append(Meeting(day, title, meeting_url(day, title)))
    return out


def parse_docs(page):
    """[(postback target, title)] of the meeting page's papers, each title once."""
    out, seen = [], set()
    for target, title in _DOC.findall(page):
        title = " ".join(html.unescape(title).split())
        if title not in seen:
            seen.add(title)
            out.append((target, title))
    return out
