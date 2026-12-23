"""Ireland: judgments of the Supreme Court, the Court of Appeal and (since 23
December 2026) the High Court.

THE HIGH COURT (23 December 2026, Chris: "What can we do to solve the Bailii
gap"): BAILII's list has stalled since mid-October, and Irish Legal News is
the one current source left. Of its last 75 case reports (20 July to 21
December 2026) 35 were "High Court:" and 5 had no colon at all ("Supreme
Court opines on ..."); the reader kept neither. It now keeps both, and
BAILII's High Court rows too when its list moves again. MAX_DETAIL rose
from 8 to 20 to match.

BAILII WAS NEVER STALLED (23 December 2026): its list was current all along
(updated that day, Supreme Court to 1 December, High Court to 14 December).
From mid-October its rows stopped carrying "(Approved)", which BAILII_TAIL
required, so every newer row lost its date and was dropped, and the stale
warning blamed the Courts Service. The tag is optional now, and a row
without a readable date is reported as a gap.

WHY NOT courts.ie (3 November 2026): the Courts Service replaced its
Judgments and Determinations site with https://judgments.courts.ie/ on 28
October 2026 (judgments were taken down on 21 October); www.courts.ie/
judgments now answers a 301 there, and that host's robots.txt (Last-Modified
2 November) is "User-agent: * Disallow: /" with "X-Robots-Tag: noindex,
nofollow, noarchive". Conor O'Reilly (Courts Service, Org ICT) told Chris
on 30 October that an API is planned (no date) and that they are reviewing
how to support automated access; on 3 November we asked him for the API
and for written permission. Until one arrives this reader does not touch
judgments.courts.ie, nor its other hosts (www2, ww2, highcourtsearch):
going round the block is out of bounds. When the API or a permission
comes, it replaces read() below; ruling keys ('ie:2026_IESC_44') stay.
23 December 2026: that reader is built, switched off, in ie_official.py
(tools/ie_judgments.py, daily); this one keeps running as it is and leaves
alone any row the court's own site has given.

THE INTERIM SOURCES (probed 3 November 2026 from Chris's MacBook, honest UA):

  * BAILII's "Recent Decisions (Ireland)",
    https://www.bailii.org/recent-decisions-ie.html (robots.txt disallows
    /ie, never asked; this page sits at the root and is allowed): twenty
    rows a court, newest first, each "Title (Approved) [2026] IESC 44 (20
    October 2026)". The complete list, but fed by the Courts Service, so it
    stops when they stop: on 3 November its newest was 20 October. A list
    whose newest Supreme Court or Court of Appeal row is older than
    STALE_DAYS is reported as a gap, the sign that courts.ie is still not
    publishing. Rows link to BAILII's judgment page, for people; the reader
    never fetches it (robots.txt).
  * Irish Legal News case reports,
    https://www.irishlegal.com/category/case-reports (robots.txt allows
    everything; no feed): about one report a working day across the Irish
    courts, a selection, not every judgment. The reader keeps the headlines
    that begin "Supreme Court", "Court of Appeal" or "High Court", reads each report (at
    most MAX_DETAIL a run, THROTTLE apart) for its "About this case" box
    (Citation, Court, Judge) and its standfirst and opening paragraphs, which
    are the text classified (never shown in an edition). The box's judgment
    link points at www2.courts.ie and is never followed.

A judgment in both is one row, keyed on its neutral citation, with BAILII's
title, date and link and the report's text. A report alone gives the
report's date (the judgment's own date replaces it when BAILII lists it)
and links to the report. A report without a citation (a determination on
leave to appeal, usually) is keyed on its slug.

WHAT IS CLASSIFIED: the case title, the report's text, and the result where
known; with the English list, as the Irish edition.
"""

from __future__ import annotations

import datetime
import html as htmllib
import re

from src import courts
from src.http import FetchError
from src.court_sources.ie_official import SOURCE as OFFICIAL_SOURCE

COURT = "Supreme Court, Court of Appeal and High Court of Ireland"
SOURCE = "BAILII recent decisions (Ireland); Irish Legal News case reports"
BAILII = "https://www.bailii.org"
BAILII_LIST = BAILII + "/recent-decisions-ie.html"
IL_LIST = "https://www.irishlegal.com/category/case-reports"
THROTTLE = {"www.bailii.org": 5.0, "www.irishlegal.com": 5.0}
COURTS = {"IESC": "Supreme Court", "IECA": "Court of Appeal", "IEHC": "High Court"}
IL_PREFIXES = ("Supreme Court", "Court of Appeal", "High Court")
MAX_DETAIL = 20
MAX_IL_PAGES = 3
STALE_DAYS = 21
OPENING_CHARS = 2500
MONTHS = {m: i for i, m in enumerate(("january february march april may june july august "
                                      "september october november december").split(), 1)}
BAILII_ROW = re.compile(r'<li><a href="(/ie/cases/(IESC|IECA|IEHC)/(\d{4})/\d{4}(?:IESC|IECA|IEHC)(\d+)[^"]*)">'
                        r'(.*?)</a></li>', re.S)
BAILII_TAIL = re.compile(r"\s*(?:\((Approved|Unapproved)\)\s*)?\[\d{4}\]\s*IE(?:SC|CA|HC)\s*\d+\s*"
                         r"\((\d{1,2}) (\w+) (\d{4})\)\s*$")
IL_ROW = re.compile(r'<div class="sfn-news-box__content">.*?<time datetime="(\d{4}-\d{2}-\d{2})"'
                    r'.*?<h3>\s*<a href="(https://www\.irishlegal\.com/articles/[^"]+)">(.*?)</a>', re.S)
IL_FIELD = re.compile(r'<li><span class="text-uppercase">([^<:]+):?</span><div>(.*?)</div></li>', re.S)
CITATION = re.compile(r"\[(\d{4})\]\s*(IESC|IECA|IEHC)\s*(\d+)")


def _plain(fragment):
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", fragment or ""))).strip()


def _key(year, court, num):
    return "ie:{0}_{1}_{2}".format(year, court, int(num))


def parse_bailii(page_html):
    """BAILII's recent Irish list -> rows for the Supreme Court and the Court of
    Appeal, one per citation (a case with a judgment per judge is listed once
    per judge). The citation comes from the link, not the text, which has
    typos ('2026IESC32.html ... [2026] IESC 33')."""
    rows = {}
    for href, court, year, num, text in BAILII_ROW.findall(page_html or ""):
        text = _plain(text)
        tail = BAILII_TAIL.search(text)
        title = text[:tail.start()].strip() if tail else text
        date = None
        if tail and tail.group(3).lower() in MONTHS:
            date = "{0}-{1:02d}-{2:02d}".format(tail.group(4), MONTHS[tail.group(3).lower()],
                                                 int(tail.group(2)))
        key = _key(year, court, num)
        if key in rows:
            continue
        rows[key] = {
            "ruling_key": key,
            "kind": "ruling",
            "case_no": "[{0}] {1} {2}".format(year, court, int(num)),
            "date": date,
            "title": title,
            "summary": None,
            "decision": None,
            "formation": COURTS[court],
            "url": BAILII + href,
            "_status": tail.group(1) if tail else None,
        }
    return list(rows.values())


def parse_il_list(page_html):
    """Irish Legal News case reports -> [(date, url, headline)] for the
    Supreme Court and the Court of Appeal, newest first, and the oldest date
    on the page (to know whether the next page is needed)."""
    got, dates = [], []
    for date, url, headline in IL_ROW.findall(page_html or ""):
        headline = _plain(headline)
        dates.append(date)
        court = headline.split(":", 1)[0].strip()
        if ":" in headline and court in IL_PREFIXES:
            got.append((date, url, headline))
            continue
        # "Supreme Court opines on causation ..." (23 December 2026: 5 of 75
        # reports had no colon); "NI High Court: ..." never matches.
        lead = next((c for c in IL_PREFIXES if headline.startswith(c + " ")), None)
        if lead:
            got.append((date, url, "{0}: {1}".format(lead, headline)))
    return got, (min(dates) if dates else None)


def parse_il_article(page_html):
    """A report -> ({field: value} from "About this case", text to classify)."""
    page_html = page_html or ""
    fields = {_plain(k).title(): _plain(v) for k, v in IL_FIELD.findall(page_html)}
    desc = re.search(r'<meta name="description" content="([^"]*)"', page_html)
    lead = _plain(htmllib.unescape(desc.group(1))) if desc else ""
    box = page_html.find("About this case")
    body = page_html[box:] if box >= 0 else ""
    paras = [_plain(p) for p in re.findall(r"<p>(.*?)</p>", body, re.S)[:6]]
    text = " ".join([lead] + [p for p in paras if p])
    return fields, courts.clip(text.strip(), OPENING_CHARS)


def read(client, since, today, log=print, out_of_time=lambda: False, known=None, sources=None):
    known = known or {}
    # A judgment judgments.courts.ie has given (src/court_sources/ie_official.py,
    # read daily once the Courts Service says yes) keeps the court's own title,
    # date and link: the stopgap does not write over it.
    official = {k for k, s in (sources or {}).items() if s == OFFICIAL_SOURCE}
    rows, gaps = {}, []
    # 1. BAILII: the complete list, while the Courts Service feeds it.
    try:
        # BAILII declares UTF-8 and serves Windows-1252 (the "O'" of a name).
        listed = parse_bailii(client.get_text(BAILII_LIST, "ie-courts", "bailii-recent-" + today,
                                              archive=False, fallback_encoding="cp1252"))
    except FetchError as exc:
        listed = []
        gaps.append("BAILII's recent Irish decisions unreadable: {0}".format(str(exc)[:140]))
    else:
        undated = [r["case_no"] for r in listed if not r["date"]]
        if undated:
            # 23 December 2026: from mid-October BAILII dropped "(Approved)"
            # from its rows; the tail no longer matched, every newer row lost
            # its date and was dropped, and the list looked stalled at 13
            # October for two months. A row without a date is a gap, never silence.
            gaps.append("BAILII's recent Irish decisions: {0} row(s) without a readable date "
                        "(its markup changed?), e.g. {1}".format(len(undated), undated[0]))
        if not listed:
            gaps.append("BAILII's recent Irish decisions: no Supreme Court or Court of Appeal "
                        "row (its markup changed?)")
        else:
            newest = max(r["date"] or "" for r in listed)
            limit = (datetime.date.fromisoformat(today)
                     - datetime.timedelta(days=STALE_DAYS)).isoformat()
            if newest < limit:
                gaps.append("BAILII's Irish list has nothing newer than {0}: the Courts Service "
                            "is not publishing to it (judgments.courts.ie); Irish Legal News "
                            "reports only".format(newest))
    for r in listed:
        r.pop("_status", None)
        if r["date"] and since <= r["date"] <= today:
            rows[r["ruling_key"]] = r
    # 2. Irish Legal News: the text for those it reports, and the judgments
    # BAILII does not have yet.
    reports, page = [], 0
    while page < MAX_IL_PAGES:
        # "?page=1" is the first page again; the second is "?page=2".
        url = IL_LIST if page == 0 else "{0}?page={1}".format(IL_LIST, page + 1)
        try:
            got, oldest = parse_il_list(client.get_text(url, "ie-courts",
                                                        "il-case-reports-{0}-{1}".format(today, page),
                                                        archive=False))
        except FetchError as exc:
            gaps.append("Irish Legal News case reports unreadable: {0}".format(str(exc)[:140]))
            break
        if oldest is None:
            if page == 0:
                gaps.append("Irish Legal News case reports: no report on the page (its markup "
                            "changed?)")
            break
        reports += [g for g in got if since <= g[0] <= today]
        if oldest < since or out_of_time():
            break
        page += 1
    details = 0
    for date, url, headline in reports:
        if details >= MAX_DETAIL or out_of_time():
            gaps.append("Irish Legal News: {0} report(s) left for the next run".format(
                len(reports) - details))
            break
        try:
            fields, text = parse_il_article(client.get_text(url, "ie-courts",
                                                            "il-" + url.rsplit("/", 1)[-1][:60],
                                                            archive=False))
        except FetchError as exc:
            gaps.append("{0} unreadable: {1}".format(url, str(exc)[:100]))
            continue
        details += 1
        court, title = [x.strip() for x in headline.split(":", 1)]
        cit = CITATION.search(fields.get("Citation", ""))
        key = _key(*cit.groups()) if cit else "ie:il-" + url.rsplit("/", 1)[-1][:60]
        row = rows.get(key)
        if row is None:
            row = rows[key] = {
                "ruling_key": key,
                "kind": "ruling",
                "case_no": "[{0}] {1} {2}".format(cit.group(1), cit.group(2), int(cit.group(3)))
                if cit else None,
                "date": known.get(key) or date,
                "title": title,
                "summary": None,
                "decision": None,
                "formation": fields.get("Court") or court,
                "url": url,
            }
        judge = fields.get("Judge")
        row["summary"] = text + (" (Judgment by {0}.)".format(judge) if judge else "") \
            if text else row["summary"]
    return [r for r in rows.values() if r["ruling_key"] not in official], gaps
