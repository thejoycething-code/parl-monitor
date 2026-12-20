"""Croatia: the Ustavni sud's decisions published in the Narodne novine
(parity package 6, 21 October 2026).

THE COURT'S CASE-LAW DATABASE IS NOT READ: every decision link on
www.usud.hr points at sljeme.usud.hr, whose robots.txt is "User-agent: * /
Disallow: /". The court's own RSS (www.usud.hr/rss.xml) carries events
only.

THE SOURCE: the official gazette, Narodne novine (narodne-novine.nn.hr;
its robots.txt disallows a list of named articles and the advertisements
part, not the official part read here; its data-access page asks for at
most three requests a second). Every decision the Court orders published,
the rulings on laws (U-I) and many constitutional complaints (U-III),
appears in the official part with the Court's own title, "Odluka Ustavnog
suda Republike Hrvatske broj: U-IIIA-79/2025 od 9. rujna 2026.":

  * an issue's acts, one search page per issue,
        /search.aspx?sortiraj=4&kategorija=1&godina=<year>&broj=<n>&rpp=200&qtype=1&pretraga=da
    (the page's free-text filter is ignored by the site, so the reader
    filters the titles itself). The newest issue's number is read from the
    first issue page of the year sorted newest first; the reader walks
    back issue by issue until an issue is older than `since`, at most
    MAX_ISSUES a run;
  * for a decision not yet stored, its article, /clanci/sluzbeni/<..>.html,
    for the operative part ("donio je ODLUKU ..." to "Obrazloženje").

Two or three issues a week, two to six Court decisions; each issue page is
about 600 KB, not archived.

WHAT IS CLASSIFIED: the title and the operative part. The Court's titles
carry no subject, so a decision on our ground is found by its operative
part (the act it annuls) or not at all.
"""

from __future__ import annotations

import os
import re

from src import courts
from src.http import FetchError

COURT = "Ustavni sud Republike Hrvatske"
SOURCE = "narodne-novine.nn.hr (službeni dio)"
HOST = "narodne-novine.nn.hr"
THROTTLE = {HOST: 1.0}
BASE = "https://narodne-novine.nn.hr"
ISSUE = BASE + "/search.aspx?sortiraj=4&kategorija=1&godina={0}&broj={1}&rpp=200&qtype=1&pretraga=da"
LATEST = BASE + "/search.aspx?sortiraj=4&kategorija=1&godina={0}&rpp=20&qtype=1&pretraga=da"
MAX_ISSUES = 45
# A past year's whole run of issues (15 December 2026: the backfill walks a year
# at a time with --until; Narodne novine prints about 130-150 issues a year).
MAX_ISSUES = int(os.environ.get("HR_COURTS_MAX_ISSUES") or MAX_ISSUES)
MAX_DETAIL = 20
BLOCK = re.compile(r'<div class="searchListItem">')
LINK = re.compile(r'class="resultTitle">.*?<a href="(/clanci/sluzbeni/[^"]+)"[^>]*>\s*(.*?)<span', re.S)
NUMDATE = re.compile(r'class="official-number-and-date">\s*NN\s*(\d+)/(\d{4}),\s*\((\d+)\),\s*([^,]*),\s*'
                     r'(\d{1,2})\.(\d{1,2})\.(\d{4})')
TITLE = re.compile(r"^(.*?)\s+Ustavnog suda Republike Hrvatske\s+broj:\s*(.+?)\s+od\s+(\d{1,2})\.\s*(\w+)\s+(\d{4})")
MONTHS = {"siječnja": 1, "veljače": 2, "ožujka": 3, "travnja": 4, "svibnja": 5, "lipnja": 6,
          "srpnja": 7, "kolovoza": 8, "rujna": 9, "listopada": 10, "studenoga": 11,
          "studenog": 11, "prosinca": 12}
OPERATIVE = re.compile(r"(?:donio|donijela|donosi)\s+(?:je\s+)?(?:sljedeću\s+|sljedeće\s+)?"
                       r"((?:ODLUKU|RJEŠENJE).+?)\s+Obrazloženje", re.S)


def parse_issue(page_html):
    """(rows, [(issue, iso date)]) for one search page: the Court's decisions
    and every issue the page shows."""
    rows, issues = [], set()
    for block in BLOCK.split(page_html or "")[1:]:
        # One act per block, searched block by block: one pattern over the
        # whole 600 KB page backtracked for minutes (21 October 2026).
        link, nd = LINK.search(block), NUMDATE.search(block)
        if not link or not nd:
            continue
        href, raw = link.groups()
        num, year, act, _kind, d, m, y = nd.groups()
        pub = "{0}-{1:02d}-{2:02d}".format(y, int(m), int(d))
        issues.add((int(num), pub))
        title = courts.flat(raw)
        t = TITLE.match(title)
        if not t:
            continue
        month = MONTHS.get(t.group(4).lower())
        date = "{0}-{1:02d}-{2:02d}".format(int(t.group(5)), month, int(t.group(3))) if month else pub
        case = t.group(2).strip().rstrip(".")
        # A decision dated before its own case was filed, or after the
        # gazette printed it, is a misprint (U-III-350/2007 "od 9. ožujka
        # 2001", NN 36/2011): the gazette's date stands in.
        filed = re.search(r"/(\d{4})\b", case)
        if date > pub or (filed and date[:4] < filed.group(1)):
            date = pub
        rows.append({
            "ruling_key": "hr:NN{0}/{1}-{2}".format(num, year, act),
            "kind": "ruling",
            "case_no": "{0} (NN {1}/{2}, {3})".format(case, num, year, act),
            "date": date,
            "title": title.rstrip("."),
            "summary": None,
            "decision": None,
            "formation": t.group(1).strip() or None,
            "url": BASE + href,
            "_pub": pub,
        })
    return rows, sorted(issues)


def operative(page_html):
    m = OPERATIVE.search(courts.flat(page_html))
    return courts.clip(m.group(1), 1500) if m else ""


def read(client, since, today, log=print, out_of_time=lambda: False, known=()):
    year = int(today[:4])
    gaps, rows = [], {}
    try:
        first = client.get_text(LATEST.format(year), "hr-courts", "nn-latest-" + today, archive=False)
    except FetchError as exc:
        return [], ["the Narodne novine search was unreadable: {0}".format(str(exc)[:160])]
    _r, issues = parse_issue(first)
    if not issues:
        return [], ["the Narodne novine search listed no act; its markup may have changed"]
    latest = max(n for n, _d in issues)
    details = 0
    n = latest
    read_issues = 0
    while n >= 1:
        if out_of_time() or read_issues >= MAX_ISSUES:
            gaps.append("stopped at NN {0}/{1} (budget or the {2}-issue cap); older issues in the "
                        "window were not read".format(n, year, MAX_ISSUES))
            break
        try:
            page = client.get_text(ISSUE.format(year, n), "hr-courts", "nn-{0}-{1}".format(year, n),
                                   archive=False)
        except FetchError as exc:
            gaps.append("NN {0}/{1} unreadable: {2}".format(n, year, str(exc)[:120]))
            n -= 1
            continue
        read_issues += 1
        got, shown = parse_issue(page)
        pub = max((d for _n, d in shown), default=None)
        for r in got:
            r.pop("_pub", None)
            if r["ruling_key"] not in known and details < MAX_DETAIL and not out_of_time():
                try:
                    op = operative(client.get_text(r["url"], "hr-courts", r["ruling_key"][3:],
                                                   archive=False))
                    details += 1
                    if op:
                        r["decision"] = op
                        r["summary"] = op
                except FetchError as exc:
                    gaps.append("{0} unreadable: {1}".format(r["url"], str(exc)[:100]))
            rows[r["ruling_key"]] = r
        if pub and pub < since:
            break
        n -= 1
    return list(rows.values()), gaps
