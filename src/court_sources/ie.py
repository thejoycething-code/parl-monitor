"""Ireland: judgments of the Supreme Court and the Court of Appeal, from
courts.ie (parity package 6, 21 October 2026).

PAUSED SINCE 28 OCTOBER 2026: the Courts Service replaced the old
Judgments and Determinations site with https://judgments.courts.ie/ ; the
old URLs no longer work, and www.courts.ie/judgments now answers a 301 to
judgments.courts.ie/judgments. That host's robots.txt (probed 3 November
2026 from Chris's MacBook; Last-Modified 2 November) is "User-agent: *
Disallow: /" with "X-Robots-Tag: noindex, nofollow, noarchive", so the
guard refuses every page and read() records one gap naming the move. No
judgment has been stored since 21 October. Conor of the Courts Service
(reply to Chris, forwarded 3 November) says they are "reviewing how best
to support automated access" and plan an API giving judgment details and
document links, with no date yet. The way back is one of: (1) that API, as
a new read() here; (2) written permission for judgments.courts.ie, a grant
in docs/robots-runtime.md and new parsers for the new pages; (3) robots.txt
opening up (it changed on 2 November; worth re-asking). parse_list and
parse_detail below parse the OLD site's pages and are kept only for their
tests; nothing calls them while the source is paused.

THE OLD SITE, as read until 28 October 2026:

THE SOURCE: the Courts Service's "Recently Uploaded Judgments",
https://www.courts.ie/judgments (robots.txt: Crawl-delay 10, which the
guard applies; /docs/, /search/ and the like disallowed; /judgments,
/view/judgments and the /acc/alfresco/ files allowed). Fifty rows across
every court, newest first, about four weeks. But any query string (?page=1, a court filter) is answered by a
"Proceed with caution!" interstitial pointing at www2.courts.ie, a
separate system whose lists are ordered differently (probed 21 October
2026), so the reader reads the first page only: about four weeks, the
weekly window. A run missed for more than four weeks loses what scrolled
off. The court filter is a POST form, so the reader keeps the Supreme
Court and Court of Appeal rows itself. Each row: date delivered, the case
title linked to its view page, the court, the judge.

For a judgment not yet read (at most MAX_DETAIL a run, ten seconds apart):

  * its view page, /view/judgments/<id>/<id>/<file>/pdf: Neutral
    Citation ('[2026] IESC 44'), Record Number, Result and Overall Result
    ('Dismiss Appeal'), Composition of the Court;
  * the text to classify: for a Supreme Court judgment, the Court's own
    plain-language summary when it publishes one (an "Associated document"
    named *_summary.pdf); otherwise the first two pages of the judgment
    itself (its introduction: who appeals what, and the issue). Never the
    whole judgment, which cites everything it leans on (the Canadian
    lesson, tools/ca_courts.py).

A judgment whose detail could not be read this run is stored from its row
and read next week.

THE PDFs ARE REFUSED (21 October 2026): /acc/alfresco/ on www.courts.ie is
allowed, but every PDF redirects to www2.courts.ie, whose robots.txt
allows /judgments, /view/judgments and a few other listings and then says
"Disallow: /"; the guard asks every hop, so no summary and no judgment
text is read, and a judgment is classified on its title and its Result
alone. That is thin (a case title rarely names the issue): a written
permission for www2.courts.ie/acc/alfresco/ would open the plain-language
summaries the Supreme Court publishes for its judgments. One to two Supreme Court and one to three Court of
Appeal judgments a week.

WHAT IS CLASSIFIED: the case title, the summary or opening pages, and the
result; with the English list, as the Irish edition.
"""

from __future__ import annotations

import html as htmllib
import re
from urllib.parse import quote

from src import courts
from src.http import FetchError

COURT = "Supreme Court and Court of Appeal of Ireland"
SOURCE = "courts.ie (Recently Uploaded Judgments)"
BASE = "https://www.courts.ie"
LIST = BASE + "/judgments"          # now a 301 to judgments.courts.ie/judgments
NEW_HOST = "judgments.courts.ie"
MOVED = ("the Courts Service moved judgments to https://judgments.courts.ie/ on 28 October "
         "2026 and its robots.txt disallows all crawling; paused until written permission "
         "or the planned API (src/court_sources/ie.py)")
COURTS = ("Supreme Court", "Court of Appeal")
MAX_DETAIL = 8
OPENING_CHARS = 2500
ROW = re.compile(r"<tr>\s*<td>(\d{2})/(\d{2})/(\d{4})</td>\s*<td><a href='([^']+)'>(.*?)</a></td>"
                 r".*?<td>(Supreme Court|Court of Appeal|[^<]{3,60})</td>\s*<td>(.*?)</td>", re.S)
CELL = re.compile(r'<span class="cell-title">(.*?)</span>(.*?)</div>', re.S)
CITATION = re.compile(r"\[?(\d{4})\]?[_ ](IESC|IECA)[_ ](\d+)")


def _plain(fragment):
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", fragment or ""))).strip()


def parse_list(page_html):
    rows = []
    for d, m, y, href, title, court, judge in ROW.findall(page_html or ""):
        court = _plain(court)
        if court not in COURTS:
            continue
        cit = CITATION.search(href)
        key = "ie:{0}_{1}_{2}".format(*cit.groups()) if cit else "ie:" + href.split("/")[3][:36]
        rows.append({
            "ruling_key": key,
            "kind": "ruling",
            "case_no": "[{0}] {1} {2}".format(*cit.groups()) if cit else None,
            "date": "{0}-{1}-{2}".format(y, m, d),
            "title": _plain(title),
            "summary": None,
            "decision": None,
            "formation": court,
            # File names may carry spaces and brackets ("[2026] IESC 43 signed
            # judgment.pdf"): quoted, or urllib refuses the URL.
            "url": BASE + quote(htmllib.unescape(href), safe="/:%"),
            "_judge": _plain(judge),
        })
    return rows


def parse_detail(page_html):
    """({label: value}, summary-pdf path or None, judgment-pdf path or None)."""
    fields = {_plain(k): _plain(v) for k, v in CELL.findall(page_html or "")}
    summ = re.search(r'href="(/acc/alfresco/[^"#]*_summary\.pdf[^"#]*)', page_html or "")
    pdfs = re.findall(r'(/acc/alfresco/[^"#\s<]*?\.pdf/pdf)', page_html or "")
    full = [p for p in pdfs if "_summary" not in p and "_memo" not in p]
    return fields, (summ.group(1) if summ else None), (full[0] if full else None)


def _pdf_text(client, path, slug, pages=None):
    from src import prov_fetch
    raw = client.get_bytes(BASE + quote(htmllib.unescape(path), safe="/:%"), "ie-courts", slug,
                           archive=False)
    try:
        return re.sub(r"\s+", " ", prov_fetch.pdf_text(raw, pages=pages)).strip()
    except prov_fetch.Unreadable:
        return ""


def read(client, since, today, log=print, out_of_time=lambda: False, known=None):
    known = known or {}
    rows, gaps = {}, []
    try:
        html = client.get_text(LIST, "ie-courts", "judgments-" + today, archive=False)
    except FetchError as exc:
        if NEW_HOST in str(exc) and "robots.txt" in str(exc):
            return [], [MOVED]
        return [], ["courts.ie judgments page unreadable: {0}".format(str(exc)[:140])]
    if "<tbody>" not in html:
        return [], ["courts.ie's judgments page has no table (an interstitial, or its markup "
                    "changed)"]
    for r in parse_list(html):
        if since <= r["date"] <= today:
            rows.setdefault(r["ruling_key"], r)
    details = 0
    pdf_refused = None
    for r in sorted(rows.values(), key=lambda r: r["date"], reverse=True):
        judge = r.pop("_judge", "")
        if r["ruling_key"] in known:
            continue                          # read before: its stored text stands
        if details >= MAX_DETAIL or out_of_time():
            continue
        try:
            fields, summ, full = parse_detail(client.get_text(r["url"], "ie-courts",
                                                              r["ruling_key"][3:], archive=False))
        except (FetchError, ValueError) as exc:
            gaps.append("{0} unreadable: {1}".format(r["url"], str(exc)[:100]))
            continue
        details += 1
        text = ""
        if pdf_refused is None and (summ or full):
            try:
                if summ:
                    text = _pdf_text(client, summ, r["ruling_key"][3:] + "-summary")
                else:
                    text = _pdf_text(client, full, r["ruling_key"][3:] + "-judgment", pages=[0, 1])
            except (FetchError, ValueError) as exc:
                # The PDFs redirect to www2.courts.ie, whose robots.txt allows
                # only its listings: one refusal stands for every PDF this run.
                pdf_refused = str(exc)[:160]
        result = fields.get("Overall Result") or fields.get("Result")
        r["case_no"] = fields.get("Neutral Citation") or r["case_no"]
        r["decision"] = result or None
        r["summary"] = courts.clip(text, OPENING_CHARS) or "(judgment by {0}; result: {1}; no text " \
            "read)".format(fields.get("Judgment By") or judge or "?", result or "not given")
    if pdf_refused:
        gaps.append("judgment PDFs not read (classified on title and result only): " + pdf_refused)
    return list(rows.values()), gaps
