"""UK councils with no committee system, only web pages: a list of meetings, each meeting's page with its papers
(22 December 2026). Causeway Coast and Glens first.

Each council is described in config/uk_councils_overrides.yaml (platform: pages):

    causeway-coast-and-glens:
      platform: pages
      pages_list: ['https://causewaycoastandglens.gov.uk/council/minutes']    # where the meetings are listed
      pages_meeting: '/council/minutes/[^/"?#]+$'                             # a meeting page's address (regex)
      pages_skip: 'legacy'                                                    # list links that are not meetings
      pages_more: '?page={n}'        # optional: the list's further pages, read until older than the window
      pages_doc: '/download/meetings/id/'   # optional: document addresses that do not end in .pdf
      pages_self: true               # optional: the meeting's page is itself the minutes (Dundee)
      pages_titles: {url: title}     # optional: the committee's name, where a list's links are bare dates

A meeting's date and name come from its link text ("3 November 2026 The Council Meeting Agenda Minutes Audio"),
or from its address when the text has no date. On a meeting's page, the papers read are the PDF links whose text
or address names minutes, motions or questions (src/ingest/uk_councils_cmis.py READ_DOC).
"""

from __future__ import annotations

import datetime
import html
import re
import zlib
from dataclasses import dataclass
from urllib.parse import unquote, urljoin

_A = re.compile(r'<a[^>]*href="([^"]*)"[^>]*>(.*?)</a>', re.I | re.S)
_MONTHS = {m.lower(): i for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
     "November", "December"], 1)}
_DATE = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?[\s-]+(%s)[\s-]+(\d{4})\b" % "|".join(_MONTHS), re.I)
_TRAIL = re.compile(r"\s*\b(?:agenda|minutes|audio|video|view details|webcast|papers)\b.*$", re.I)
_DOCWORD = re.compile(r"minute|motion|question", re.I)


def _text(label):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", label)).split())


@dataclass
class Meeting:
    id: int
    date: str
    title: str
    url: str


_NUMERIC = re.compile(r"\b(\d{1,2})/(\d{1,2})/(20\d\d)\b")


def uk_date(text):
    n = _NUMERIC.search(text or "")
    if n:
        try:
            return datetime.date(int(n.group(3)), int(n.group(2)), int(n.group(1))).isoformat()
        except ValueError:
            return None
    m = _DATE.search((text or "").replace("-", " "))
    if not m:
        return None
    try:
        return datetime.date(int(m.group(3)), _MONTHS[m.group(2).lower()], int(m.group(1))).isoformat()
    except ValueError:
        return None


def meeting_id(url):
    """A stable number for a meeting known only by its address."""
    return zlib.crc32(url.rstrip("/").lower().encode("utf-8"))


def parse_list(page, base, meeting_re, skip_re=None):
    out, seen = [], set()
    for href, label in _A.findall(page):
        url = urljoin(base, html.unescape(href)).split("#")[0]
        if not re.search(meeting_re, url) or (skip_re and re.search(skip_re, url, re.I)) or url in seen:
            continue
        text = _text(label)
        day = uk_date(text) or uk_date(url.rsplit("/", 1)[-1])
        if not day:
            continue
        seen.add(url)
        title = _TRAIL.sub("", _DATE.sub(" ", text)).strip(" -–,:") or text
        out.append(Meeting(meeting_id(url), day, " ".join(title.split()), url))
    return out


def parse_papers(page, base, doc_re=None):
    """[(title, url)] of the meeting's PDFs that are minutes, motions or questions. doc_re: addresses that are
    documents without ending in .pdf (Highland's "/download/meetings/id/88011/Download the Minutes")."""
    out, seen = [], set()
    for href, label in _A.findall(page):
        url = urljoin(base, html.unescape(href))
        name = unquote(unquote(url.rsplit("/", 1)[-1]))
        is_doc = name.lower().endswith(".pdf") or bool(doc_re and re.search(doc_re, url))
        if not is_doc or url in seen:
            continue
        text = _text(label)
        if not (_DOCWORD.search(text) or _DOCWORD.search(name)) or re.search(r"agenda", name, re.I) and not \
                _DOCWORD.search(name):
            continue
        seen.add(url)
        title = re.sub(r"[-_]+", " ", re.sub(r"\.pdf$", "", name, flags=re.I))
        out.append((title, url))
    return out


def page_text(page):
    """A meeting page that is itself the minutes (Dundee's /minutes/fulltext): its text, one paragraph per block."""
    page = re.sub(r"(?is)<(script|style|nav|header|footer)\b.*?</\1>", " ", page)
    page = re.sub(r"(?i)<br\s*/?>", "\n", page)
    page = re.sub(r"(?i)</(p|div|li|tr|h[1-6]|table)>", "\n\n", page)
    text = html.unescape(re.sub(r"<[^>]+>", " ", page))
    text = re.sub(r"[ \t\r]+", " ", text)
    return re.sub(r"\n\s*\n(\s*\n)+", "\n\n", text).strip()


_FILE_DATE = re.compile(r"(20\d\d)[-_](\d\d)[-_](\d\d)")


def parse_flat(page, base, title):
    """A committee's one page holding every meeting's papers (Newry, Mourne and Down): [(Meeting, [(title, url)])],
    the meeting's date from its minutes' file name ("council_minutes_2026-06-01.pdf")."""
    by_day = {}
    for name, url in parse_papers(page, base):
        m = _FILE_DATE.search(name.replace(" ", "_")) or _FILE_DATE.search(unquote(url))
        if m:
            by_day.setdefault("%s-%s-%s" % m.groups(), []).append((name, url))
    return [(Meeting(meeting_id("%s#%s" % (base, day)), day, title, "%s#%s" % (base.split("#")[0], day)), docs)
            for day, docs in sorted(by_day.items(), reverse=True)]
