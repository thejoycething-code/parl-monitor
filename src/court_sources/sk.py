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
# The case number and the date are not always printed (21 December 2026):
# before 2012 the title reads "Nález ... z 18. mája 2010 vo veci ...", and in
# 2015-18 most read "Nález ... vo veci ..." with neither, so 2016-17 held
# nothing. Both are optional; "Čiastočný nález" and "Opravné uznesenie"
# count. The plenary's changes to its own rules of procedure ("Spravovací a
# rokovací poriadok") are not rulings and are skipped (ADMIN).
TITLE = re.compile(r"^((?:Čiastočný\s+)?nález|(?:Opravné\s+)?uznesenie|Rozhodnutie)\s+"
                   r"Ústavného súdu Slovenskej republiky\s*"
                   r"(?:(?:sp\.\s*zn\.|č\.\s*k\.)\s*(PL\.\s*ÚS\s*[\d/\-]+?)\s*)?"
                   r"(?:zo?\s+(\d{1,2})\.\s*(\w+)\s+(\d{4}))?", re.S | re.I)
ADMIN = re.compile(r"rokovac[ií]\s+poriad|Rozhodnutie\s+pléna", re.I)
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
        if not m or ADMIN.search(title):
            continue
        month = MONTHS.get((m.group(4) or "").lower())
        date = "{0}-{1:02d}-{2:02d}".format(int(m.group(5)), month, int(m.group(3))) if month else None
        case = re.sub(r"\s+", " ", m.group(2) or "").strip()
        rows.append({
            "ruling_key": "sk:{0}/{1}".format(num, year),
            "kind": "ruling",
            "case_no": ("{0}, ".format(case) if case else "") + "{0}/{1} Z. z.".format(num, year),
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


APPROVED = re.compile(r"Dátum schválenia:\s*(\d{1,2})\.(\d{1,2})\.(\d{4})")
CASE_IN_TEXT = re.compile(r"(?:sp\.\s*zn\.|č\.\s*k\.)\s*(PL\.\s*ÚS\s*\d+/\d{4})")


def fill_from_text(row, page_html):
    """The date and case a register title left out, from the published text
    ("Dátum schválenia: 16.03.2016", "sp. zn. PL. ÚS 31/2015")."""
    flat = courts.flat(page_html)
    if not row.get("date"):
        m = APPROVED.search(flat)
        if m:
            row["date"] = "{0}-{1:02d}-{2:02d}".format(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    if not row["case_no"].startswith("PL"):
        m = CASE_IN_TEXT.search(flat)
        if m:
            case = re.sub(r"\s+", " ", m.group(1)).strip()
            row["case_no"] = case + ", " + row["case_no"]
            row["formation"] = "Plénum"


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
                # read before: its stored text stands, and so does the date
                # it took from that text when the title gives none
                if not r["date"] and isinstance(known, dict):
                    r["date"] = known.get(r["ruling_key"])
            elif details < MAX_DETAIL and not out_of_time():
                try:
                    page = client.get_text(r["url"], "sk-courts", r["ruling_key"].replace("/", "-"),
                                           archive=False)
                    op = operative(page)
                    fill_from_text(r, page)
                    details += 1
                    if op:
                        r["decision"] = op
                        r["summary"] = r["title"] + " | " + op
                except FetchError as exc:
                    gaps.append("{0} unreadable: {1}".format(r["url"], str(exc)[:100]))
            rows[r["ruling_key"]] = r
    return list(rows.values()), gaps
