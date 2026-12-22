"""UK councils with no committee system, only web pages: a list of meetings, each meeting's page with its papers
(22 December 2026). Causeway Coast and Glens first.

Each council is described in config/uk_councils_overrides.yaml (platform: pages):

    causeway-coast-and-glens:
      platform: pages
      pages_list: ['https://causewaycoastandglens.gov.uk/council/minutes']    # where the meetings are listed
      pages_meeting: '/council/minutes/[^/"?#]+$'                             # a meeting page's address (regex)
      pages_skip: 'legacy'                                                    # list links that are not meetings
      pages_more: '?page={n}'        # optional: the list's further pages, read until older than the window
                                     # ({n} counts from 1 for the second page; {n1} from 2)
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
from urllib.parse import quote, unquote, urljoin

_A = re.compile(r'<a[^>]*href="([^"]*)"[^>]*>(.*?)</a>', re.I | re.S)
_MONTHS = {m.lower(): i for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
     "November", "December"], 1)}
_DATE = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?[\s-]+(%s),?[\s-]+(\d{4})\b" % "|".join(_MONTHS), re.I)
_TRAIL = re.compile(r"\s*\b(?:agenda|minutes|audio|video|view details|webcast|papers)\b.*$", re.I)
_WRAPPED = re.compile(r"^https?://docs\.east-ayrshire\.gov\.uk/r\?f=https?://(docs\.east-ayrshire\.gov\.uk/.+)$", re.I)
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


_ISO = re.compile(r"\b(20\d\d)-(\d\d)-(\d\d)\b")


def uk_date(text):
    i = _ISO.search(text or "")
    if i:
        try:
            return datetime.date(int(i.group(1)), int(i.group(2)), int(i.group(3))).isoformat()
        except ValueError:
            return None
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


def parse_list(page, base, meeting_re, skip_re=None, near=0, yymmdd=False):
    """near: when the link names no date, look for one in the next `near` characters of the page
    (Inverclyde lists the committee as the link and the date in a row below it)."""
    out, seen = [], set()
    for a in _A.finditer(page):
        href, label = a.group(1), a.group(2)
        url = urljoin(base, html.unescape(href)).split("#")[0]
        if not re.search(meeting_re, url) or (skip_re and re.search(skip_re, url, re.I)) or url in seen:
            continue
        text = _text(label)
        day = uk_date(text) or uk_date(url.rsplit("/", 1)[-1])
        if not day and yymmdd:
            # Vale of Glamorgan: ".../cabinet/2026/26-07-09.aspx", the links all "View Agenda and Minutes"
            d = re.search(r"/(\d\d)-(\d\d)-(\d\d)\.aspx$", url, re.I)
            day = uk_date("20%s-%s-%s" % d.groups()) if d else None
        if not day and near:
            day = uk_date(_text(page[a.end():a.end() + near].split("<a ", 1)[0]))
        if not day:
            continue
        seen.add(url)
        # East Cambridgeshire's link text carries a stray attribute tail ('Full Council 21/05/2026 "> 6:00 pm')
        clean = _NUMERIC.sub(" ", re.sub(r'"\s*>.*$', "", text)) if '">' in text else text
        title = _TRAIL.sub("", _DATE.sub(" ", clean)).strip(" -–,:") or text
        out.append(Meeting(meeting_id(url), day, " ".join(title.split()), url))
    return out


def doc_link_title(label):
    """The committee in a link that is itself a minutes file: "Minutes - Cabinet 12 November 2026 (pdf 123kb)"
    -> "Cabinet" (Stafford)."""
    t = re.sub(r"^\s*minutes\s*[-:\u2013]\s*|\s*\((?:pdf|docx?)\b[^)]*\)", "", label, flags=re.I)
    t = " ".join(_DATE.sub(" ", t).split()).strip(" -\u2013,:")
    return t or label


def parse_papers(page, base, doc_re=None, skip_re=None):
    """[(title, url)] of the meeting's PDFs that are minutes, motions or questions. doc_re: addresses that are
    documents without ending in .pdf (Highland's "/download/meetings/id/88011/Download the Minutes")."""
    out, seen = [], set()
    # single-quoted links (Wyre Forest's HREF='../docs/...')
    page = re.sub(r"""\bhref='([^'"]*)'""", r'href="\1"', page, flags=re.I)
    # East Riding's download button carries the file in data-asset-directory-download, its href a dead page
    page = re.sub(r'(<a\b[^>]*?)href="[^"]*"([^>]*?)data-asset-directory-download="([^"]+)"',
                  r'\1href="\3"\2', page)
    for href, label in _A.findall(page):
        # spaces in the address (Inverclyde's "/meetings/documents/20569/Complete PUBLIC Minute Book.pdf")
        href = html.unescape(href)
        wrapped = _WRAPPED.match(href)
        if wrapped:
            # East Ayrshire's papers go through its own redirect, docs.east-ayrshire.gov.uk/r?f=<the file>: the
            # file itself, asked over https
            href = "https://" + wrapped.group(1)
        url = quote(urljoin(base, href), safe=":/?=&%#;~+,@!$'()*[]")
        name = unquote(unquote(url.split("?")[0].rsplit("/", 1)[-1]))
        is_doc = name.lower().endswith((".pdf", ".docx")) or bool(doc_re and re.search(doc_re, url))
        if not is_doc or url in seen:
            continue
        text = _text(label)
        if skip_re and (re.search(skip_re, text, re.I) or re.search(skip_re, name, re.I)):
            # an earlier meeting's minutes put up for approval (East Lothian): read at their own meeting instead
            continue
        if not (_DOCWORD.search(text) or _DOCWORD.search(name)) or re.search(r"agenda", name, re.I) and not \
                _DOCWORD.search(name):
            continue
        seen.add(url)
        title = re.sub(r"[-_]+", " ", re.sub(r"\.(?:pdf|docx)$", "", name, flags=re.I))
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


_FILE_DATE = re.compile(r"(20\d\d)[-_.](\d\d)[-_.](\d\d)")
_FILE_COMPACT = re.compile(r"_(20\d\d)(\d\d)(\d\d)_")  # Wyre Forest: doc61358_20260325_audit_committee_minute.pdf


def docx_text(raw):
    """Text of a Word document (Ards and North Down's minutes), one paragraph per block; "" if it is not one."""
    import io
    import zipfile
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            xml = z.read("word/document.xml").decode("utf-8", "replace")
    except (zipfile.BadZipFile, KeyError, OSError):
        return ""
    paras = []
    for p in re.findall(r"<w:p[ >].*?</w:p>", xml, re.S):
        t = html.unescape("".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", p))).strip()
        if t:
            paras.append(t)
    return "\n\n".join(paras)


def parse_coded(page, base, codes):
    """One page of every committee's minutes, told apart by a code before or after the date in the file name
    (Ards and North Down: "C_2026.01.28_MinutesPM.docx" is Council, "2026.02.05_PP_Minutes_PM.docx" Place and
    Prosperity). codes: {code: committee}; other codes are left. [(Meeting, [(title, url)])]."""
    by = {}
    for name, url in parse_papers(page, base):
        found = None
        # the folder names carry the code cleanly ("/media/3691/C-2026.01.28-MinutesPM/doc/glC_2026..."); the
        # file name's own prefix can have letters glued on, so it is tried last
        for seg in [s for s in unquote(url.split("?")[0]).split("/") if _FILE_DATE.search(s)]:
            m = _FILE_DATE.search(seg)
            for code in (re.search(r"(?:^|[-_ ])([A-Za-z]+)[-_ ]*$", seg[:m.start()]),
                         re.match(r"[-_ ]*([A-Za-z]+)", seg[m.end():])):
                if code and code.group(1) in codes:
                    found = ("%s-%s-%s" % m.groups(), code.group(1))
                    break
            if found:
                break
        if found:
            by.setdefault(found, []).append((name, url))
    out = []
    for (day, code), docs in sorted(by.items(), reverse=True):
        key = "%s#%s-%s" % (base.split("#")[0], day, code)
        out.append((Meeting(meeting_id(key), day, codes[code], key), docs))
    return out


_SHORT_YEAR = re.compile(r"^\s*(\d{1,2})\s+([A-Za-z]{3,9})\s+(\d\d)\s*$")


def short_year_date(text):
    """"26 Nov 26" (East Ayrshire's meeting tables): the date; a year more than one ahead is last century's."""
    m = _SHORT_YEAR.match(text or "")
    month = [n for k, n in _MONTHS.items() if m and k.startswith(m.group(2).lower())] if m else []
    if len(month) != 1:
        return None
    try:
        year = 2000 + int(m.group(3))
        if year > datetime.date.today().year + 1:
            year -= 100   # "18 Apr 95"
        return datetime.date(year, month[0], int(m.group(1))).isoformat()
    except ValueError:
        return None


def parse_rows(page, base, doc_re=None, committee=None):
    """One table of past meetings, a row each: date, committee (in <strong>), time, papers (Mid and East Antrim's
    /Past-Meetings): [(Meeting, [(title, url)])], the meeting's address the page plus "#<date>-<committee>".
    committee: one committee's table, its name from the config, the row's first cell the date alone ("26 Nov 26")
    and the rest its papers (East Ayrshire)."""
    out = []
    for row in re.findall(r"(?is)<tr\b.*?</tr>", page):
        cells = re.findall(r"(?is)<td\b[^>]*>(.*?)</td>", row)
        if len(cells) < 2:
            continue
        day = uk_date(_text(cells[0])) or (short_year_date(_text(cells[0])) if committee else None)
        title = committee or " ".join(_text(cells[1]).split())
        if not day or not title:
            continue
        docs = parse_papers(row, base, doc_re)
        if not docs:
            continue
        url = "%s#%s-%s" % (base.split("#")[0], day, re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-"))
        out.append((Meeting(meeting_id(url), day, title, url), docs))
    return out


def parse_headings(page, base, doc_re=None, level="h4"):
    """One page listing every meeting under its own heading, "Full Council 14th December 2026 - 2.00pm", its
    papers linked below it until the next heading (Stratford-on-Avon's council-meetings page, which shows the
    current months only): [(Meeting, [(title, url)])], the meeting's address the page plus "#<date>-<name>"."""
    out = []
    parts = re.split(r"(?is)<{0}\b[^>]*>(.*?)</{0}>".format(level), page)
    for i in range(1, len(parts) - 1, 2):
        heading = _text(parts[i])
        day = uk_date(heading)
        if not day:
            continue
        title = " ".join(_DATE.split(heading.replace("-", " "))[0].split()).strip(" ,") \
            if _DATE.search(heading.replace("-", " ")) else heading
        title = re.sub(r"^extraordinary meeting,?\s*", "", title, flags=re.I) or heading
        docs = parse_papers(parts[i + 1], base, doc_re)
        if not docs:
            continue
        url = "%s#%s-%s" % (base.split("#")[0], day, re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-"))
        out.append((Meeting(meeting_id(url), day, title, url), docs))
    return out


_ENTRY = re.compile(r"[?&]entry=([A-Za-z0-9_.-]+)")
_ENTRY_MIN = re.compile(r"^(.*?)[_-]*minutes[_-]*(.+)$", re.I)


def parse_entries(page, base):
    """A directory page naming every committee document by an entry ("the_cabinet_minutes_-_15_july_2025", East
    Riding): a Meeting for each set of minutes with a four-figure year, its committee the name's first part and
    its address the document's own page (which links the PDF)."""
    out, seen = [], set()
    for href in re.findall(r'href="([^"]*[?&]entry=[^"]+)"', page):
        href = html.unescape(href)
        entry = _ENTRY.search(href).group(1)
        m = _ENTRY_MIN.match(entry)
        if not m or entry in seen:
            continue
        day = uk_date(m.group(2).replace("_", " ").replace("-", " "))
        if not day:
            continue
        seen.add(entry)
        words = m.group(1).replace("_", " ").replace("-", " ").split()
        title = " ".join(w.upper() if w in ("sacre", "osc", "cyp") else
                         w if w in ("and", "of", "the") and i else w.capitalize() for i, w in enumerate(words))
        url = urljoin(base, href)
        out.append(Meeting(meeting_id(url), day, title, url))
    return out


def tribe_events(raw):
    """One page of a WordPress Events Calendar council's meetings (North East Lincolnshire): the JSON of
    /wp-json/tribe/events/v1/events. Returns (meetings with their minutes, next page or None). Cancelled
    meetings are left out. A meeting page lists the minutes of earlier meetings too, so only a minutes file
    whose name carries this meeting's date is kept."""
    import json
    data = json.loads(raw or "{}") or {}
    out = []
    for ev in data.get("events") or []:
        title = _text(ev.get("title") or "")
        day = (ev.get("start_date") or "")[:10]
        if not day or re.search(r"cancel", title, re.I):
            continue
        docs = []
        for href, label in re.findall(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', ev.get("description") or "", re.S):
            name = unquote(href.rsplit("/", 1)[-1])
            if re.search(r"minute", name + " " + label, re.I) and uk_date(name.replace("-", " ")) == day:
                docs.append((_text(label) or name, quote(html.unescape(href), safe=":/?=&%#;~+,@!$'()*[]")))
        url = ev.get("url") or ""
        out.append((Meeting(meeting_id(url), day, title, url), docs))
    nxt = data.get("next_rest_url")
    return out, nxt


_SITEMAP_SLUG = re.compile(r"/([a-z0-9-]+?)(?:-(\d{1,2}))?-(%s)-(20\d\d)/?$" % "|".join(_MONTHS), re.I)


def sitemap_meetings(raw, meeting_re):
    """Meetings from a sitemap (Chelmsford: /sitemap/ lists every /committee-meetings/<committee>-<month>-<year>/
    page, the meetings list itself only the coming ones). The address gives the committee and the month; the date
    is a placeholder, the month's first day (or the day the address names), until the page is read
    (meeting_page_date). Cancelled meetings are left out."""
    out, seen = [], set()
    for loc in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", raw or ""):
        loc = html.unescape(loc)
        if loc in seen or not re.search(meeting_re, loc) or re.search(r"cancel", loc, re.I):
            continue
        m = _SITEMAP_SLUG.search(loc)
        if not m:
            continue
        seen.add(loc)
        try:
            day = datetime.date(int(m.group(4)), _MONTHS[m.group(3).lower()], int(m.group(2) or 1)).isoformat()
        except ValueError:
            continue
        title = " ".join(w.capitalize() if w not in ("and", "of", "the", "for") else w
                         for w in m.group(1).split("-"))
        out.append(Meeting(meeting_id(loc), day, title[:1].upper() + title[1:], loc))
    return out


def meeting_page_date(page, label):
    """The meeting's date from its own page, the text after `label` ("Date 13 October 2026", Chelmsford)."""
    text = " ".join(re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", page or "")).split())
    m = re.search(r"\b%s\b\W{0,3}(.{0,40})" % re.escape(label), text)
    return uk_date(m.group(1)) if m else None


def ical_events(raw, title=None):
    """A council's meetings from an iCalendar feed (Orkney: one feed per committee,
    /actions/_orkney/calendar/ical-feed?calendars=<id>). Each event with a URL is a meeting on its start day;
    title (the committee's name from the config) wins over the event's summary. Cancelled ones are left out."""
    text = re.sub(r"\r?\n[ \t]", "", (raw or "").replace("\r\n", "\n"))
    out = []
    for ev in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", text, re.S):
        start = re.search(r"^DTSTART[^:\n]*:(\d{4})(\d\d)(\d\d)", ev, re.M)
        url = re.search(r"^URL[^:\n]*:(\S+)", ev, re.M)
        summary = re.search(r"^SUMMARY[^:\n]*:(.*)$", ev, re.M)
        name = (summary.group(1) if summary else "").replace("\\,", ",").strip()
        if not start or not url or re.search(r"cancel", name, re.I) or re.search(r"^STATUS:CANCELLED", ev, re.M):
            continue
        out.append(Meeting(meeting_id(url.group(1)), "%s-%s-%s" % start.groups(), title or name, url.group(1)))
    return out


def qualigraf_list(raw, host):
    """One month of a Qualigraf council's meetings (Canterbury): the JSON of
    /vji/public/agenda/agendaview/action=datalist/yr=Y/mn=M. Cancelled meetings are left out; each meeting's
    address is its public page, /app/public/agenda/<hexkey>."""
    import json
    out = []
    for row in json.loads(raw or "[]") or []:
        if row.get("cancelled") or not row.get("hexkey"):
            continue
        d = re.match(r"(\d\d)-(\d\d)-(\d{4})", row.get("datum") or "")
        if not d:
            continue
        url = "%s/app/public/agenda/%s" % (host.rstrip("/"), row["hexkey"])
        out.append(Meeting(meeting_id(url), "%s-%s-%s" % (d.group(3), d.group(2), d.group(1)),
                           " ".join((row.get("title") or "").split()), url))
    return out


def qualigraf_text(raw):
    """The minutes of one Qualigraf meeting, from its detaildata JSON: each item's title, then what its minutes
    say, one paragraph per block; "" when no item has minutes yet."""
    import json
    parts = []
    for point in (json.loads(raw or "{}") or {}).get("points") or []:
        said = page_text(point.get("minutes") or "")
        if said:
            parts.append(" ".join((point.get("title") or "").split()) + "\n\n" + said)
    return "\n\n".join(parts)


def parse_flat(page, base, title, doc_re=None):
    """A committee's one page holding every meeting's papers (Newry, Mourne and Down): [(Meeting, [(title, url)])],
    the meeting's date from its minutes' file name ("council_minutes_2026-06-01.pdf", or Antrim and
    Newtownabbey's "06-Minutes-Full-Council-29-June-2026.pdf.aspx")."""
    by_day = {}
    for name, url in parse_papers(page, base, doc_re):
        m = (_FILE_DATE.search(name.replace(" ", "_")) or _FILE_DATE.search(unquote(url))
             or _FILE_COMPACT.search(unquote(url)))
        day = "%s-%s-%s" % m.groups() if m else uk_date(name.replace("_", " "))
        if day:
            by_day.setdefault(day, []).append((name, url))
    return [(Meeting(meeting_id("%s#%s" % (base, day)), day, title, "%s#%s" % (base.split("#")[0], day)), docs)
            for day, docs in sorted(by_day.items(), reverse=True)]
