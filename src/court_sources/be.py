"""Belgium: the Cour constitutionnelle's judgments, from its own judgments
page (parity package 6, 21 October 2026).

THE COURT'S API IS NOT USED. The Court documents JSON endpoints on its /apis
page (api/v2/juris/judgments and others), but its language hosts'
robots.txt say "Disallow: /api/" and the page itself forbids mass
downloading. Reaching the same paths through www.const-court.be, whose
robots.txt does not list /api/, would be a way round a refusal, so it is
not done.

THE SOURCE: https://fr.const-court.be/judgments (robots.txt: "Allow:
/public/f/ ... Disallow: /api/ ... Disallow: /*?*term=*"; the page and its
?year= form are allowed). It is server-rendered by Nuxt, and the page
carries every judgment of the year (118 for 2026 to 1 October; 177 for
2025) in its <script id="__NUXT_DATA__"> payload, a "devalue" array in
which a number inside an object or a list is the index of the value. One
request a week (about 250 KB); in a window that reaches into last year,
also ?year=<last year>.

Per judgment: nr ('118/2026'), judgmentDateISO, courtVerdict (the
procedure: 'Recours en annulation', 'Question préjudicielle', 'Demande de
suspension'), description (the act challenged, in the Court's words),
availablePart (the operative outcome: 'Rejet du recours', 'Annule ...'),
keywords (the Court's own subject keywords) and filePath (the judgment's
PDF, /public/f/YYYY/YYYY-NNNf.pdf, linked, not fetched).

WHAT IS CLASSIFIED: the act challenged and the keywords, with both of
Belgium's lists (taxonomy-fr and taxonomy-nl, as the edition): the page is
read in French, and the act's title, named in French, is what is matched.
"""

from __future__ import annotations

import json
import re

from src import courts
from src.http import FetchError

COURT = "Cour constitutionnelle"
SOURCE = "fr.const-court.be/judgments"
BASE = "https://fr.const-court.be"
PAGE = BASE + "/judgments"
NUXT = re.compile(r'<script[^>]*id="__NUXT_DATA__"[^>]*>(.*?)</script>', re.S)
WRAPPERS = ("Reactive", "ShallowReactive", "Ref", "ShallowRef", "EmptyRef", "EmptyShallowRef")


def decode(payload):
    """The judgment records of a Nuxt devalue payload, as plain dicts."""
    data = json.loads(payload)

    def value(i, depth=0):
        if not isinstance(i, int) or i < 0 or i >= len(data) or depth > 8:
            return None
        x = data[i]
        if isinstance(x, dict):
            return {k: value(v, depth + 1) for k, v in x.items()}
        if isinstance(x, list):
            if x and isinstance(x[0], str) and x[0] in WRAPPERS:
                return value(x[1], depth + 1) if len(x) > 1 else None
            return [value(v, depth + 1) for v in x]
        return x

    return [value(i) for i, x in enumerate(data)
            if isinstance(x, dict) and "courtVerdict" in x and "nr" in x]


def _text(x):
    if isinstance(x, list):
        x = "; ".join(str(v) for v in x if v)
    return courts.flat(str(x or "").replace("<br>", "; ").replace("<br/>", "; "))


def parse(page_html):
    m = NUXT.search(page_html or "")
    if not m:
        return []
    rows = []
    for r in decode(m.group(1)):
        nr = _text(r.get("nr"))
        date = _text(r.get("judgmentDateISO"))[:10]
        if not nr or not date:
            continue
        verdict = _text(r.get("courtVerdict"))
        desc = _text(r.get("description"))
        keywords = _text(r.get("keywords"))
        path = _text(r.get("filePath"))
        rows.append({
            "ruling_key": "be:" + nr,
            "kind": "ruling",
            "case_no": "Arrêt n° {0}".format(nr),
            "date": date,
            "title": "Arrêt n° {0}{1}".format(nr, ": " + desc if desc else ""),
            "summary": " | ".join(x for x in (verdict, desc, keywords) if x) or None,
            "decision": _text(r.get("availablePart")) or None,
            "formation": verdict or None,
            "url": BASE + path if path.startswith("/") else "{0}/{1}.pdf".format(BASE, nr),
        })
    return rows


def read(client, since, today, log=print, out_of_time=lambda: False):
    rows, gaps = {}, []
    urls = [(PAGE, "judgments-" + today)]
    for y in range(int(since[:4]), int(today[:4])):
        urls.append(("{0}?year={1}".format(PAGE, y), "judgments-{0}".format(y)))
    for url, slug in urls:
        try:
            page = client.get_text(url, "be-courts", slug, archive=False)
        except FetchError as exc:
            gaps.append("the judgments page {0} was unreadable: {1}".format(url, str(exc)[:140]))
            continue
        got = parse(page)
        if not got:
            gaps.append("the judgments page {0} carried no judgment; its markup may have "
                        "changed".format(url))
        for r in got:
            if since <= r["date"] <= today:
                rows[r["ruling_key"]] = r
    return list(rows.values()), gaps
