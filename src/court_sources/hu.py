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


def read(client, since, today, log=print, out_of_time=lambda: False):
    try:
        page = client.get_text(BASE, "hu-courts", "legfrissebb-" + today, archive=False)
    except FetchError as exc:
        return [], ["the latest-decisions page was unreadable: {0}".format(str(exc)[:160])]
    rows = parse(page)
    if rows is None:
        return [], ["the latest-decisions page carried no decision data; its markup may have changed"]
    # The page holds about three weeks and the job is weekly; a missed
    # month would lose decisions, and the weekly heartbeat says so.
    kept = [r for r in rows if since <= r["date"] <= today]
    return kept, []
