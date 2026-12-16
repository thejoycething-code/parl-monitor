"""Hungary: the Alkotmánybíróság's latest decisions, from its own site
(parity package 6, 21 October 2026).

THE SOURCE: https://alkotmanybirosag.hu/a-legfrissebb-dontesek/ ("the
latest decisions"). The site is Next.js; the page's <script
id="__NEXT_DATA__"> carries props.pageProps.decisions, the Court's own
posts (29 of them, 29 September to 20 October 2026, newest first, no
pagination), so one request a week reads everything published since the
last. robots.txt: none (the path answers 404 with the site's error page);
www. redirects to the apex. No RSS and no sitemap exist.

Per decision: acf.decision_number ('III/1111/2026'), date (when it was
posted: acf.decision_date was empty in every sample), title.rendered (the
decision's kind and outcome: "AB határozat ... alaptörvény-ellenességének
megállapításáról és megsemmisítéséről"), acf.postmeta_info (the subject:
the act or judgment challenged), acf.lead (the Court's summary of what it
decided), decision_category (2 határozat, a decision on the merits; 3
végzés, mostly a refusal to admit a complaint), slug (the public page,
/a-legfrissebb-dontesek/<slug>/). The PDF and document links in the payload
point at internal hosts (an IP address, public.mkab.hu) and are never
followed.

A posting window, not a decision window: the date stored is the posting
date, so the edition's late-ruling rule keys on it as well.

WHAT IS CLASSIFIED: the subject line and the lead. Every row is stored;
the végzések (refusals) mostly match nothing.

EARLIER YEARS (15 December 2026): the posts above start on 29 September
2026, so a deeper --since reads the Court's own case database, the one its
case search (/ugykereso/) queries: CASE_DB/Talalat?OpenAgent=&hatarozat_evszam=
YEAR answers every decision of that year in one small XML list (331 in 2010,
438 in 2012), no paging, no challenge. Per decision: sor1 the number and kind
('45/2012. (XII. 29.) AB határozat'), sor2 the case ('II/02559/2012. számú AB
ügy', keyed without the zero padding, as the posts are), sor3 the subject,
sor4 where it was published, sor5 'Határozat kelte: 2012.12.28' (the decision
date). The link is the site's own case page (/ugyadatlap/?id=<doc id>). A case
the posts already hold is skipped (`known`), so the posting date the
late-ruling rule keys on is never replaced.
"""

from __future__ import annotations

import json
import re

from src import courts
from src.http import FetchError

COURT = "Alkotmánybíróság"
SOURCE = "alkotmanybirosag.hu (a legfrissebb döntések)"
BASE = "https://alkotmanybirosag.hu/a-legfrissebb-dontesek/"
NEXT = re.compile(r'<script[^>]*id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)
CATEGORY = {2: "határozat", 3: "végzés"}
CASE_DB = "https://public.mkab.hu/dev/dontesek.nsf"
CASE_PAGE = "https://alkotmanybirosag.hu/ugyadatlap/?id="
POSTS_FROM = "2026-09-28"        # the posts' first day; earlier comes from CASE_DB
THROTTLE = {"public.mkab.hu": 2.0}
DOC = re.compile(r"<doc>(.*?)</doc>", re.S)


def _r(x):
    if isinstance(x, dict):
        x = x.get("rendered")
    return courts.flat(x or "")


def parse(page_html):
    m = NEXT.search(page_html or "")
    if not m:
        return None
    try:
        data = json.loads(m.group(1))
    except ValueError:
        return None
    decisions = ((data.get("props") or {}).get("pageProps") or {}).get("decisions")
    if decisions is None:
        return None
    rows = []
    for d in decisions:
        acf = d.get("acf") or {}
        num = courts.flat(str(acf.get("decision_number") or ""))
        date = (acf.get("decision_date") or d.get("date") or "")[:10]
        if not num or not date:
            continue
        cats = [CATEGORY.get(c) for c in (d.get("decision_category") or []) if CATEGORY.get(c)]
        subject = courts.flat(acf.get("postmeta_info") or "")
        title = _r(d.get("title"))
        rows.append({
            "ruling_key": "hu:" + num,
            "kind": "ruling",
            "case_no": num,
            "date": date,
            "title": "{0}{1}".format(title or num, ": " + subject if subject else ""),
            "summary": " | ".join(x for x in (subject, courts.flat(acf.get("lead") or "")) if x) or None,
            "decision": title or None,
            "formation": cats[0] if cats else None,
            "url": BASE + d["slug"] + "/" if d.get("slug") else BASE,
        })
    return rows


def _sor(doc, n):
    m = re.search(r"<sor{0}>(.*?)</sor{0}>".format(n), doc, re.S)
    return courts.flat(m.group(1)) if m else ""


def case_key(case):
    """'IV/01451/2014. számú AB ügy' -> 'IV/1451/2014'. Cases filed before
    2012 are numbered the old way, '600/B/2010' (number, the kind's letter,
    year), and keep that form."""
    m = re.match(r"\s*([IVX]+)\s*/\s*0*(\d+)\s*/\s*(\d{4})", case or "")
    if m:
        return "{0}/{1}/{2}".format(*m.groups())
    m = re.match(r"\s*0*(\d+)\s*/\s*([A-Z]{1,2})\s*/\s*(\d{4})", case or "")
    return "{0}/{1}/{2}".format(*m.groups()) if m else None


def parse_case_db(xml):
    """The case database's year list -> rows; None when it is not one."""
    if "<talalat>" not in (xml or ""):
        return None
    rows, seen = [], set()
    for doc in DOC.findall(xml):
        num, case = _sor(doc, 1), case_key(_sor(doc, 2))
        m = re.search(r"(\d{4})\.(\d{2})\.(\d{2})", _sor(doc, 5))
        if not case or not m:
            continue
        key = "hu:" + case
        if key in seen:                     # a second decision in one case
            key = "{0}#{1}".format(key, num.split(".")[0].strip())
        seen.add(key)
        kind = re.search(r"(határozat|végzés|vélemény)\s*$", num, re.I)
        subject = _sor(doc, 3)
        url = re.search(r"/0/([0-9A-F]+)\?OpenDocument", doc)
        rows.append({
            "ruling_key": key,
            "kind": "ruling",
            "case_no": case,
            "date": "-".join(m.groups()),
            "title": "{0}{1}".format(num or case, ": " + subject if subject else ""),
            "summary": " | ".join(x for x in (subject, _sor(doc, 4)) if x) or None,
            "decision": num or None,
            "formation": kind.group(1).lower() if kind else None,
            "url": CASE_PAGE + url.group(1) if url else BASE,
        })
    return rows


def read_case_db(client, since, until, known=(), out_of_time=lambda: False):
    rows, gaps = [], []
    for year in range(int(since[:4]), int(until[:4]) + 1):
        if out_of_time():
            gaps.append("out of time before {0}'s decisions".format(year))
            break
        try:
            xml = client.get_text("{0}/Talalat?OpenAgent=&hatarozat_evszam={1}".format(CASE_DB, year),
                                  "hu-courts", "casedb-{0}".format(year))
        except FetchError as exc:
            gaps.append("the case database's {0} list was unreadable: {1}".format(year, str(exc)[:160]))
            continue
        got = parse_case_db(xml)
        if got is None:
            gaps.append("the case database's {0} list carried no decision list".format(year))
            continue
        rows += [r for r in got if since <= r["date"] <= until and r["ruling_key"] not in known]
    return rows, gaps


def read(client, since, today, log=print, out_of_time=lambda: False, known=None):
    older, older_gaps = [], []
    if since < POSTS_FROM:
        older, older_gaps = read_case_db(client, since, min(today, POSTS_FROM), known or {},
                                         out_of_time)
        log("  hu-courts: the case database gave {0} decision(s) {1} to {2}".format(
            len(older), since, min(today, POSTS_FROM)))
    try:
        page = client.get_text(BASE, "hu-courts", "legfrissebb-" + today, archive=False)
    except FetchError as exc:
        return older, older_gaps + ["the latest-decisions page was unreadable: {0}".format(str(exc)[:160])]
    rows = parse(page)
    if rows is None:
        return older, older_gaps + ["the latest-decisions page carried no decision data; its markup may have changed"]
    # The page holds about three weeks and the job is weekly; a missed
    # month would lose decisions, and the weekly heartbeat says so.
    kept = [r for r in rows if since <= r["date"] <= today]
    posted = {r["ruling_key"] for r in kept}
    return [r for r in older if r["ruling_key"] not in posted] + kept, older_gaps
