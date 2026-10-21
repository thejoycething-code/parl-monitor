"""Italy: the Corte costituzionale's sentenze and ordinanze, from the
Gazzetta Ufficiale's 1a Serie Speciale (parity package 6, 21 October 2026).

THE COURT'S OWN SITE IS NOT READ: www.cortecostituzionale.it served its
home page once and then answered every decision page with a "Radware
Captcha Page" (probed 20 October 2026), a bot wall that is not passed. Its
open-data portal (dati.cortecostituzionale.it, CC BY-SA, robots.txt empty)
offers only whole-archive ZIPs since 2001, too large to read weekly; it is
the fallback for a one-off backfill, not built here.

THE SOURCE: every decision is published in the Gazzetta Ufficiale, 1a Serie
Speciale "Corte costituzionale", one issue each Wednesday (robots.txt: none,
404). The reader walks

  * the year's issue index,
        /ricercaArchivioCompleto/corte_costituzionale/<year>
    (41 issues to 14 October 2026), keeping the issues published on or
    after `since`;
  * each issue's summary,
        /gazzetta/corte_costituzionale/caricaDettaglio/home
            ?dataPubblicazioneGazzetta=<date>&numeroGazzetta=<n>
    whose "SENTENZE ED ORDINANZE DELLA CORTE" entries carry the decision's
    number, kind and dates ("n. 163 SENTENZA 8 luglio - 8 ottobre 2026":
    decided, then deposited) and the first 400 characters of its massima;
    entries coded T-YYNNNN are decisions, the rest (C-coded) are the
    referrals and appeals that start a case, and are skipped;
  * each new decision's page, for the WHOLE massima (h3.consultazione):
    one subject chain per question, each ending in the outcome
    ("- Illegittimita' costituzionale.", "- Non fondatezza della
    questione."), then the provisions in issue. At most MAX_DETAIL a run;
    a decision past that cap is stored with its truncated massima and
    completed the next week. A decision already stored in full (`known`,
    passed by tools/country_courts.py) is not read again.

About eight decisions a week, so a weekly run is the index, one or two
issues and eight decision pages, two seconds apart.

WHAT IS CLASSIFIED: the massima alone, which names the subject and the
outcome; never the reasoning.
"""

from __future__ import annotations

import datetime
import html as htmllib
import re

from src import courts
from src.http import FetchError

COURT = "Corte costituzionale"
SOURCE = "gazzettaufficiale.it (1a Serie Speciale)"
HOST = "www.gazzettaufficiale.it"
THROTTLE = {HOST: 2.0}
BASE = "https://www.gazzettaufficiale.it"
INDEX = BASE + "/ricercaArchivioCompleto/corte_costituzionale/{0}"
ISSUE = BASE + "/gazzetta/corte_costituzionale/caricaDettaglio/home?dataPubblicazioneGazzetta={0}&numeroGazzetta={1}"
DETAIL = (BASE + "/atto/corte_costituzionale/caricaDettaglioAtto/originario"
          "?atto.dataPubblicazioneGazzetta={0}&atto.codiceRedazionale={1}")
MAX_DETAIL = 25
MONTHS = {m: i + 1 for i, m in enumerate(
    ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
     "settembre", "ottobre", "novembre", "dicembre"))}
ISSUE_LINK = re.compile(r"caricaDettaglio\?dataPubblicazioneGazzetta=(\d{4}-\d{2}-\d{2})&(?:amp;)?numeroGazzetta=(\d+)")
CODE = re.compile(r"codiceRedazionale=(T-\d{6})")
HEAD = re.compile(r"n\.\s*(\d+)\s+(SENTENZA|ORDINANZA)\s+(.+?)$", re.S | re.I)
DATE = re.compile(r"(\d{1,2})\s+([a-z]+)(?:\s+(\d{4}))?", re.I)


def _plain(fragment):
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", fragment or ""))).strip()


def _opening(massima, n=200):
    """The massima's first subject chain, for the edition's line."""
    s = re.sub(r"^Giudizio[^.]*\.\s*", "", massima.replace(" ...", "")).strip()
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + " ..."


def issues(index_html):
    """[(iso date, number)] of the issues the index lists."""
    return sorted(set(ISSUE_LINK.findall(index_html or "")))


def decided(dates_text):
    """The decision date of '8 luglio - 8 ottobre 2026' (the first date,
    with the second's year when it has none)."""
    found = DATE.findall(dates_text or "")
    if not found:
        return None
    years = [y for _d, _m, y in found if y]
    d, m, y = found[0]
    y = y or (years[-1] if years else None)
    if not y or m.lower() not in MONTHS:
        return None
    return "{0}-{1:02d}-{2:02d}".format(int(y), MONTHS[m.lower()], int(d))


def parse_issue(page_html, pub_date):
    """Rows (truncated massima) for the decisions in one issue's summary."""
    rows = []
    for block in re.split(r'<span class="risultato">', page_html or "")[1:]:
        code = CODE.search(block)
        if not code:
            continue
        data = re.search(r'<span class="data">(.*?)</span>', block, re.S)
        head = HEAD.search(_plain(data.group(1)) if data else "")
        if not head:
            continue
        links = re.findall(r"<a [^>]*>(.*?)</a>", block, re.S)
        massima = _plain(links[1]) if len(links) > 1 else ""
        massima = re.sub(r"\.{3,}\s*\(T-\d+\)\s*$", " ...", massima).strip()
        num, kind, dates = head.group(1), head.group(2).capitalize(), head.group(3).strip()
        year = code.group(1)[2:4]
        rows.append({
            "ruling_key": "it:{0}/20{1}".format(int(num), year),
            "kind": "ruling",
            "case_no": "{0} n. {1}/20{2}".format(kind, int(num), year),
            "date": decided(dates) or pub_date,
            "title": "{0} n. {1}/20{2} ({3}){4}".format(
                kind, int(num), year, dates, ": " + _opening(massima) if massima else ""),
            "summary": massima or None,
            "decision": None,
            "formation": None,
            "url": DETAIL.format(pub_date, code.group(1)),
            "_code": code.group(1),
            "_pub": pub_date,
        })
    return rows


def parse_detail(page_html):
    """The whole massima of a decision page."""
    m = re.search(r'<h3 class="consultazione"[^>]*>(.*?)(?:<span class="riferimento"|</h3>)',
                  page_html or "", re.S)
    return _plain(m.group(1)) if m else ""


def read(client, since, today, log=print, out_of_time=lambda: False, known=()):
    rows, gaps = {}, []
    years = range(int(since[:4]), int(today[:4]) + 1)
    wanted = []
    for y in years:
        try:
            idx = client.get_text(INDEX.format(y), "it-courts", "gu-index-{0}".format(y))
        except FetchError as exc:
            gaps.append("Gazzetta index {0} unreadable: {1}".format(y, str(exc)[:140]))
            continue
        wanted += [(d, n) for d, n in issues(idx) if since <= d <= today]
    details = 0
    for d, n in sorted(wanted):
        if out_of_time():
            gaps.append("budget spent before the issue of {0}; the next run reads it".format(d))
            break
        try:
            page = client.get_text(ISSUE.format(d, n), "it-courts", "gu-issue-{0}".format(d))
        except FetchError as exc:
            gaps.append("Gazzetta issue {0} ({1}) unreadable: {2}".format(n, d, str(exc)[:120]))
            continue
        got = parse_issue(page, d)
        for r in got:
            if r["ruling_key"] in known:
                # Read in full on an earlier run: keep the stored massima
                # (a None summary leaves it as it is, src/courts.upsert).
                r["summary"] = None
            elif details < MAX_DETAIL and not out_of_time():
                try:
                    full = parse_detail(client.get_text(r["url"], "it-courts", "gu-" + r["_code"],
                                                        archive=False))
                    details += 1
                    if full:
                        r["summary"] = courts.clip(full)
                except FetchError as exc:
                    gaps.append("decision {0} unreadable: {1}".format(r["_code"], str(exc)[:100]))
            r.pop("_code", None)
            r.pop("_pub", None)
            rows[r["ruling_key"]] = r
    if wanted and not rows and not gaps:
        gaps.append("{0} Gazzetta issue(s) read but no decision parsed; the markup may have "
                    "changed".format(len(wanted)))
    return list(rows.values()), gaps
