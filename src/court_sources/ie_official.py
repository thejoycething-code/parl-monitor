"""Ireland: the Courts Service's own judgments site, judgments.courts.ie.

SWITCHED OFF (23 December 2026). Conor O'Reilly (Courts Service, Org ICT)
wrote on 23 December 2026: "If you could hold off until I confirm in
writing, I'd appreciate it", and our reply that day promised not to start
without his written yes. Until it arrives nothing here makes a request:

  * ENABLED below is 0, and read() returns before building a URL;
  * src/robots_guard.OWNER_SCOPES holds every courts.ie host to no path at
    all, so no guarded client in the project can ask one, this reader
    included, whatever ENABLED says.

Both change in one commit when the written yes comes, with his words in the
scope's condition (docs/ie-judgments-reader.md, "Switching it on").

THE ACCESS DESCRIBED TO CONOR, and the limits this reader keeps to:

  * once a day (ONCE_A_DAY: a second run on the same day reads nothing);
  * the list of new judgments of the Supreme Court, the Court of Appeal and
    the High Court (one listing page per court, LIST_URLS), and each NEW
    judgment's page and its summary (never one already stored);
  * ten seconds between requests (THROTTLE);
  * from the Mac Mini only (31.51.160.217): read() refuses unless
    tools/mini_run.sh started the run (MINI_JOB is set), so a laptop, a
    cloud session or a GitHub runner never asks;
  * as "CitizenGO-ParlMonitor/1.0 (contact: cjoyce@citizengo.net)"
    (USER_AGENT, checked against the client's before the first request);
  * only URLs on judgments.courts.ie whose path the reader expects
    (in_scope): no search, no full-text PDF, no other host.

NOT VERIFIED. Nobody on the project has seen this site's markup: it
launched on 28 October 2026 behind "Disallow: /" and we have not fetched it.
The listing URLs and the parsers below are written to be tolerant (they key
on the neutral citation, "[2026] IESC 44", wherever it appears, and read the
page's <h1>, <time>, labelled fields and meta tags), and are tested on
SYNTHETIC fixtures (tests/fixtures/ie_official_*_SYNTHETIC.html). Pages
Chris saves by hand from a browser, or the API Conor plans, replace those
fixtures and settle LIST_URLS before switch-on.

Ruling keys are the interim reader's ('ie:2026_IESC_44', src/court_sources/
ie.py), so a judgment the stopgap stored is the same row, now with the
court's own title, date, link and summary.
"""

from __future__ import annotations

import html as htmllib
import os
import re
from urllib.parse import urljoin, urlsplit

from src import courts
from src.http import FetchError

# Flip to 1 only in the commit that records Conor's written yes.
ENABLED = 0

HOST = "judgments.courts.ie"
BASE = "https://" + HOST
SOURCE = "Courts Service of Ireland, judgments.courts.ie"
THROTTLE = {HOST: 10.0}
USER_AGENT = "CitizenGO-ParlMonitor/1.0 (contact: cjoyce@citizengo.net)"
# UNVERIFIED guesses at the per-court listings, newest first. Settle them from
# the real site (saved pages or Conor) before switch-on.
LIST_URLS = {
    "IESC": BASE + "/judgments?court=Supreme%20Court",
    "IECA": BASE + "/judgments?court=Court%20of%20Appeal",
    "IEHC": BASE + "/judgments?court=High%20Court",
}
COURTS = {"IESC": "Supreme Court", "IECA": "Court of Appeal", "IEHC": "High Court"}
# A day's new judgments across the three courts is rarely over twenty; a
# larger list (the first run, a backlog) is read over the following days.
MAX_DETAIL = 40
SUMMARY_CHARS = 4000
# Paths the reader may ask, beyond LIST_URLS: a judgment's page and its
# summary (HTML or PDF). Anything else on the host, and any other host, is
# out of scope and never requested.
ALLOWED_PATH = re.compile(r"^/(?:judgments?|summar(?:y|ies)|documents?|api)/", re.I)
FULL_TEXT = re.compile(r"(?:full[-_ ]?text|judgment\.pdf|/download/judgment)", re.I)

CITATION = re.compile(r"\[(\d{4})\]\s*(IESC|IECA|IEHC)\s*(\d+)")
ANCHOR = re.compile(r'<a\b[^>]*href="([^"#]+)"[^>]*>(.*?)</a>', re.S | re.I)
MONTHS = {m: i for i, m in enumerate(("january february march april may june july august "
                                      "september october november december").split(), 1)}
DATE_TEXT = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+)\s+(\d{4})\b")
DATE_ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
DATE_DMY = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")


class OffSwitch(Exception):
    """Why the reader made no request this run."""


def _plain(fragment):
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", fragment or ""))).strip()


def _key(year, court, num):
    return "ie:{0}_{1}_{2}".format(year, court, int(num))


def _date(text):
    """The first date in `text` as ISO, or None (ISO, '20 October 2026', 20/10/2026)."""
    text = text or ""
    m = DATE_ISO.search(text)
    if m:
        return "{0}-{1}-{2}".format(*m.groups())
    m = DATE_TEXT.search(text)
    if m and m.group(2).lower() in MONTHS:
        return "{0}-{1:02d}-{2:02d}".format(m.group(3), MONTHS[m.group(2).lower()], int(m.group(1)))
    m = DATE_DMY.search(text)
    if m:
        return "{0}-{1:02d}-{2:02d}".format(m.group(3), int(m.group(2)), int(m.group(1)))
    return None


def in_scope(url):
    """True only for a listing in LIST_URLS, or a judgment page or summary on
    judgments.courts.ie; never a full-text download, never another host."""
    if url in LIST_URLS.values():
        return True
    parts = urlsplit(url)
    if parts.scheme != "https" or (parts.hostname or "").lower() != HOST:
        return False
    if FULL_TEXT.search(url):
        return False
    return bool(ALLOWED_PATH.match(parts.path or "/"))


def switch(env=None, enabled=None):
    """None when the reader may run, else why not (an OffSwitch message)."""
    env = os.environ if env is None else env
    if not (ENABLED if enabled is None else enabled):
        return ("switched off: waiting for the Courts Service's written yes (Conor O'Reilly, "
                "23 December 2026: \"hold off until I confirm in writing\")")
    if not env.get("MINI_JOB"):
        return "the Mac Mini only (31.51.160.217, the address given to the Courts Service)"
    return None


def parse_list(page_html, court, base=BASE):
    """A listing page -> [{key, case_no, url, title, date}] for `court`
    ('IESC', 'IECA' or 'IEHC'), one per citation, in page order. A row is an
    anchor to a judgment page whose text, or the text up to the next anchor
    to another judgment, carries the neutral citation."""
    page_html = page_html or ""
    anchors = list(ANCHOR.finditer(page_html))
    rows, seen = [], set()
    for i, m in enumerate(anchors):
        href = urljoin(base + "/", htmllib.unescape(m.group(1)))
        if not in_scope(href) or href in LIST_URLS.values():
            continue
        end = anchors[i + 1].start() if i + 1 < len(anchors) else len(page_html)
        context = _plain(page_html[m.start():min(end, m.start() + 1500)])
        cit = CITATION.search(context)
        if not cit or cit.group(2) != court:
            continue
        key = _key(*cit.groups())
        if key in seen:
            continue
        seen.add(key)
        title = _plain(m.group(2))
        if CITATION.search(title) and CITATION.sub("", title).strip(" -|,"):
            title = CITATION.sub("", title).strip(" -|,")
        rows.append({
            "key": key,
            "case_no": "[{0}] {1} {2}".format(cit.group(1), cit.group(2), int(cit.group(3))),
            "url": href,
            "title": title,
            "date": _date(context[len(_plain(m.group(0))):]) or None,
        })
    return rows


def _field(page_html, *labels):
    """The value after a label ('Judge', 'Date of delivery') in a <dt>/<dd>,
    a table row, or 'Label: value' text."""
    for label in labels:
        lab = re.escape(label)
        for pat in (r"<dt[^>]*>\s*" + lab + r"\s*:?\s*</dt>\s*<dd[^>]*>(.*?)</dd>",
                    r"<t[hd][^>]*>\s*" + lab + r"\s*:?\s*</t[hd]>\s*<td[^>]*>(.*?)</td>",
                    r"<(?:span|strong|b|label)[^>]*>\s*" + lab + r"\s*:?\s*</(?:span|strong|b|label)>"
                    r"\s*(.*?)</(?:p|li|div)>"):
            m = re.search(pat, page_html, re.S | re.I)
            if m and _plain(m.group(1)):
                return _plain(m.group(1))
    return None


def parse_judgment(page_html, url):
    """A judgment's page -> (fields, summary_url). fields: title, date,
    judge, citation key and case_no where found, and summary_text when the
    page carries the summary itself."""
    page_html = page_html or ""
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", page_html, re.S | re.I)
    og = re.search(r'<meta\s+property="og:title"\s+content="([^"]*)"', page_html, re.I)
    title = _plain(h1.group(1)) if h1 else (_plain(og.group(1)) if og else None)
    cit = CITATION.search(_field(page_html, "Neutral citation", "Citation") or "") \
        or CITATION.search(_plain(page_html))
    when = _field(page_html, "Date of delivery", "Delivered", "Judgment date", "Date")
    tm = re.search(r'<time[^>]*datetime="([^"]+)"', page_html, re.I)
    fields = {
        "title": CITATION.sub("", title).strip(" -|,") if title else None,
        "date": _date(when) or (_date(tm.group(1)) if tm else None),
        "judge": _field(page_html, "Judge", "Judges", "Judge(s)"),
        "key": _key(*cit.groups()) if cit else None,
        "case_no": "[{0}] {1} {2}".format(cit.group(1), cit.group(2), int(cit.group(3)))
        if cit else None,
        "summary_text": None,
    }
    box = re.search(r'<(section|div)[^>]*(?:id|class)="[^"]*summary[^"]*"[^>]*>(.*?)</\1>',
                    page_html, re.S | re.I)
    if box and len(_plain(box.group(2))) > 80:
        fields["summary_text"] = courts.clip(_plain(box.group(2)), SUMMARY_CHARS)
    summary_url = None
    for href, text in ANCHOR.findall(page_html):
        if "summary" in (_plain(text) + " " + href).lower():
            cand = urljoin(url, htmllib.unescape(href))
            if in_scope(cand):
                summary_url = cand
                break
    return fields, summary_url


def summary_text(body):
    """A summary document (bytes) -> plain text, HTML or PDF."""
    if body[:5] == b"%PDF-":
        from src.prov_fetch import pdf_text
        return courts.clip(re.sub(r"\s+", " ", pdf_text(body).replace("=====PAGE", " ")).strip(),
                           SUMMARY_CHARS)
    text = body.decode("utf-8", "replace")
    main = re.search(r"<(main|article)[^>]*>(.*?)</\1>", text, re.S | re.I)
    paras = re.findall(r"<p[^>]*>(.*?)</p>", main.group(2) if main else text, re.S | re.I)
    return courts.clip(" ".join(_plain(p) for p in paras if _plain(p)), SUMMARY_CHARS)


def read(client, since, today, log=print, out_of_time=lambda: False, known=None, env=None,
         enabled=None, read_today=False):
    """New judgments from judgments.courts.ie -> (rows, gaps, asked). rows
    are in the courts shape (src/court_sources/__init__.py); `asked` counts
    the requests made, for the once-a-day record. Makes no request at all
    when switch() says no, or when `read_today` (already read today)."""
    why = switch(env, enabled)
    if why:
        return [], [], 0
    if read_today:
        log("  ie-official: already read today; once a day")
        return [], [], 0
    agent = getattr(client, "user_agent", USER_AGENT)
    if agent != USER_AGENT:
        return [], ["judgments.courts.ie not read: the client's User-Agent is {0!r}, not the "
                    "one given to the Courts Service".format(agent)], 0
    for host, seconds in THROTTLE.items():
        client.set_host_throttle(host, seconds)
    known = known or {}
    rows, gaps, asked = {}, [], 0

    def fetch(url, slug, binary=False):
        nonlocal asked
        if not in_scope(url):
            raise FetchError(url, "ie-courts", slug, 0, "out of the scope given to the Courts "
                                                        "Service; not requested")
        asked += 1
        if binary:
            return client.get_bytes(url, "ie-courts", slug)
        return client.get_text(url, "ie-courts", slug)

    listed = []
    for court, url in LIST_URLS.items():
        if out_of_time():
            gaps.append("judgments.courts.ie: out of time before the {0} list".format(COURTS[court]))
            break
        try:
            got = parse_list(fetch(url, "ie-official-list-{0}-{1}".format(court, today)), court)
        except FetchError as exc:
            gaps.append("judgments.courts.ie {0} list unreadable: {1}".format(COURTS[court],
                                                                             str(exc)[:140]))
            continue
        if not got:
            gaps.append("judgments.courts.ie {0} list: no judgment found (its markup "
                        "changed?)".format(COURTS[court]))
        listed += [(court, r) for r in got]
    new = [(c, r) for c, r in listed
           if r["key"] not in known and (r["date"] is None or since <= r["date"] <= today)]
    for n, (court, r) in enumerate(new):
        if n >= MAX_DETAIL or out_of_time():
            gaps.append("judgments.courts.ie: {0} new judgment(s) left for tomorrow".format(
                len(new) - n))
            break
        try:
            fields, summary_url = parse_judgment(fetch(r["url"], "ie-official-" + r["key"][3:]),
                                                 r["url"])
        except FetchError as exc:
            gaps.append("{0} unreadable: {1}".format(r["url"], str(exc)[:100]))
            continue
        text = fields["summary_text"]
        if text is None and summary_url:
            try:
                text = summary_text(fetch(summary_url, "ie-official-summary-" + r["key"][3:],
                                          binary=True))
            except Exception as exc:                        # noqa: BLE001
                gaps.append("summary of {0} unreadable: {1}".format(r["case_no"], str(exc)[:100]))
        judge = fields["judge"]
        rows[r["key"]] = {
            "ruling_key": r["key"],
            "kind": "ruling",
            "case_no": r["case_no"],
            "date": fields["date"] or r["date"],
            "title": fields["title"] or r["title"],
            "summary": (text + (" (Judgment by {0}.)".format(judge) if judge else "")) if text
            else None,
            "decision": None,
            "formation": COURTS[court],
            "url": r["url"],
            "source": SOURCE,
        }
    return list(rows.values()), gaps, asked


def merge(stopgap, official):
    """The interim rows with the official ones laid over them, on the same
    key: the court's title, date, link and source win; a summary the court
    lacks keeps the report's."""
    out = {r["ruling_key"]: dict(r) for r in stopgap}
    for r in official:
        prev = out.get(r["ruling_key"])
        if prev is None:
            out[r["ruling_key"]] = dict(r)
            continue
        for k, v in r.items():
            if v is not None:
                prev[k] = v
    return list(out.values())
