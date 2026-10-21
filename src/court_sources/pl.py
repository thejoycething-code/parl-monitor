"""Poland: the Trybunał Konstytucyjny's judgments (wyroki), from its own
list (parity package 6, 21 October 2026).

THE SOURCE: https://trybunal.gov.pl/postepowanie-i-orzeczenia/wyroki
(robots.txt: "Disallow: /typo3/ /typo3conf/ ... Allow: /"). Ten judgments a
page, newest first, each an <li class="article-item sentence"> whose
<p class="meta"> carries the signature and the date in the Tribunal's form
("K 21/26, 22 IX 2026") and whose <h2> is the Tribunal's own subject line
("Status sędziego"; "Zmiana rozporządzenia Ministra Cyfryzacji w zakresie,
w jakim wprowadza wzory dokumentów ... odpisów aktów małżeństwa dotyczących
małżeństw zawartych za granicą"). Older pages are linked from the page
itself (?tx_ttnews[pointer]=N with the site's cHash), and are followed from
those links only, while the window reaches back. A few judgments a month:
one request a week.

NOT READ: the page's RSS (/wyroki/rss.xml) is an empty channel; the case
database ipo.trybunal.gov.pl did not answer for robots.txt on 20 or 21
October 2026, which the guard reads as Disallow: / for the host; SAOS
(saos.org.pl), which mirrors the Tribunal's rulings, disallows /api/ in its
robots.txt.

WHAT IS CLASSIFIED: the subject line. No verdict on the Tribunal's
composition is drawn here; the edition prints its words as published.
"""

from __future__ import annotations

import html as htmllib
import re

from src.http import FetchError

COURT = "Trybunał Konstytucyjny"
SOURCE = "trybunal.gov.pl (wyroki)"
BASE = "https://trybunal.gov.pl"
LIST = BASE + "/postepowanie-i-orzeczenia/wyroki"
ITEM = re.compile(r'<li class="article-item[^"]*">\s*<a href="([^"]+)"[^>]*>\s*<p class="meta">(.*?)</p>\s*'
                  r'<h2>(.*?)</h2>', re.S)
META = re.compile(r"^(.*?),\s*(\d{1,2})\s+([IVX]+)\s+(\d{4})$")
NEXT = re.compile(r'href="(/postepowanie-i-orzeczenia/wyroki\?tx_ttnews%5Bpointer%5D=(\d+)[^"]*)"')
ROMAN = {r: i + 1 for i, r in enumerate(("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X",
                                         "XI", "XII"))}
MAX_PAGES = 6


def _plain(fragment):
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", fragment or ""))).strip()


def parse(page_html):
    rows = []
    for href, meta, subject in ITEM.findall(page_html or ""):
        m = META.match(_plain(meta))
        if not m or m.group(3) not in ROMAN:
            continue
        sig = m.group(1).strip()
        subject = _plain(subject)
        rows.append({
            "ruling_key": "pl:" + sig.replace(" ", ""),
            "kind": "ruling",
            "case_no": sig,
            "date": "{0}-{1:02d}-{2:02d}".format(int(m.group(4)), ROMAN[m.group(3)], int(m.group(2))),
            "title": "Wyrok {0}: {1}".format(sig, subject),
            "summary": subject or None,
            "decision": None,
            "formation": None,
            "url": BASE + htmllib.unescape(href),
        })
    return rows


def pages(page_html):
    """{pointer: url} of the older pages the page links."""
    return {int(n): BASE + htmllib.unescape(u) for u, n in NEXT.findall(page_html or "")}


def read(client, since, today, log=print, out_of_time=lambda: False):
    rows, gaps = {}, []
    url, pointer = LIST, 0
    for _ in range(MAX_PAGES):
        try:
            html = client.get_text(url, "pl-courts", "wyroki-{0}".format(pointer), archive=False)
        except FetchError as exc:
            gaps.append("the judgments list (page {0}) was unreadable: {1}".format(pointer, str(exc)[:140]))
            break
        got = parse(html)
        if not got:
            if pointer == 0:
                gaps.append("the judgments list carried no judgment; its markup may have changed")
            break
        for r in got:
            if since <= r["date"] <= today:
                rows[r["ruling_key"]] = r
        older = pages(html)
        if min(r["date"] for r in got) < since or out_of_time() or (pointer + 1) not in older:
            break
        pointer += 1
        url = older[pointer]
    return list(rows.values()), gaps
