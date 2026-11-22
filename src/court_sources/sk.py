"""Slovakia: the Ústavný súd's plenary rulings on laws, from the Collection
of Laws on Slov-Lex (parity package 6, 21 October 2026).

THE COURT'S OWN SEARCH IS NOT READ: www.ustavnysud.sk's decisions search
(zoznam-rozhodnuti) is a JavaScript application gated by Google reCAPTCHA,
which is not passed. Its decisions Atom feed (/o/v1/dms/rss/decisions)
carries only the decision's type, with no case number and no subject, so
it says nothing about what was decided.

THE SOURCE: the Court's plenary findings (nálezy) and resolutions that
strike down or suspend a law are published in the Zbierka zákonov, and the
Ministry of Justice's Slov-Lex publishes the Collection as static pages
(robots.txt: static.slov-lex.sk none, 404; www.slov-lex.sk "Disallow:"
with nothing after it):

  * the year's register, https://static.slov-lex.sk/static/SK/ZZ/<year>/
    (one table, about 100 KB): each row a number ('13/2026 Z. z.') and a
    title. The Court's rows read "Nález Ústavného súdu Slovenskej
    republiky sp. zn. PL. ÚS 11/2025 zo 17. decembra 2025 vo veci
    vyslovenia nesúladu zákona č. 109/2025 Z. z. ...": the case, the date
    and the law in issue. Nine in 2026 to October;
  * for a ruling not yet stored, its published text,
    /static/SK/ZZ/<year>/<n>/vyhlasene_znenie.html, for the operative
    part ("takto rozhodol: ..." to the reasoning or the Poučenie).

So these are the rulings that change the law, about one a month; the
Court's many decisions on individual complaints are not covered (no
legitimate source names them).

WHAT IS CLASSIFIED: the title (it names the law in issue) and the operative
part.
"""

from __future__ import annotations

import re

from src import courts
from src.http import FetchError

COURT = "Ústavný súd Slovenskej republiky"
SOURCE = "static.slov-lex.sk (Zbierka zákonov)"
BASE = "https://static.slov-lex.sk/static/SK/ZZ/{0}/"
ROW = re.compile(r'<td>(\d+)/(\d{4})&nbsp;Z\.&nbsp;z\.</td>\s*<td><a href="(\d+)/">(.*?)</a>', re.S)
TITLE = re.compile(r"^(Nález|Uznesenie|Rozhodnutie)\s+Ústavného súdu Slovenskej republiky\s+"
                   r"(?:sp\.\s*zn\.|č\.\s*k\.)\s*(PL\.\s*ÚS\s*[\d/\-]+?)\s+zo?\s+(\d{1,2})\.\s*(\w+)\s+(\d{4})", re.S)
MONTHS = {m: i + 1 for i, m in enumerate(
    ("januára", "februára", "marca", "apríla", "mája", "júna", "júla", "augusta",
     "septembra", "októbra", "novembra", "decembra"))}
OPERATIVE = re.compile(r"takto\s+rozhodol\s*:\s*(.+?)\s*(?:Odôvodnenie|Poučenie|O d ô v o d n e n i e)", re.S)
MAX_DETAIL = 12


def parse_register(page_html):
    """[row] for the Court's entries in a year's register (no operative part)."""
    rows = []
    for num, year, href, raw in ROW.findall(page_html or ""):
        title = courts.flat(raw)
        m = TITLE.match(title)
        if not m:
            continue
        month = MONTHS.get(m.group(4).lower())
        date = "{0}-{1:02d}-{2:02d}".format(int(m.group(5)), month, int(m.group(3))) if month else None
        case = re.sub(r"\s+", " ", m.group(2)).strip()
        rows.append({
            "ruling_key": "sk:{0}/{1}".format(num, year),
            "kind": "ruling",
            "case_no": "{0}, {1}/{2} Z. z.".format(case, num, year),
            "date": date,
            "title": title,
            # Set when the published text is read (a row with a summary is
            # "known" to tools/country_courts.py and not read again).
            "summary": None,
            "decision": None,
            "formation": "Plénum" if case.startswith("PL") else None,
            "url": BASE.format(year) + "{0}/vyhlasene_znenie.html".format(href),
        })
    return rows


def operative(page_html):
    m = OPERATIVE.search(courts.flat(page_html))
    return courts.clip(m.group(1), 1500) if m else ""


def read(client, since, today, log=print, out_of_time=lambda: False, known=()):
    rows, gaps = {}, []
    details = 0
    for year in range(int(since[:4]), int(today[:4]) + 1):
        try:
            page = client.get_text(BASE.format(year), "sk-courts", "zz-{0}".format(year), archive=False)
        except FetchError as exc:
            gaps.append("the Zbierka zákonov register for {0} was unreadable: {1}".format(year, str(exc)[:140]))
            continue
        if "YearTable" not in page and "Z.&nbsp;z." not in page:
            gaps.append("the register for {0} has no table; its markup may have changed".format(year))
            continue
        for r in parse_register(page):
            if r["ruling_key"] in known:
                pass                         # read before: its stored text stands
            elif details < MAX_DETAIL and not out_of_time():
                try:
                    op = operative(client.get_text(r["url"], "sk-courts", r["ruling_key"].replace("/", "-"),
                                                   archive=False))
                    details += 1
                    if op:
                        r["decision"] = op
                        r["summary"] = r["title"] + " | " + op
                except FetchError as exc:
                    gaps.append("{0} unreadable: {1}".format(r["url"], str(exc)[:100]))
            rows[r["ruling_key"]] = r
    return list(rows.values()), gaps
