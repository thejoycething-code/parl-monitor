"""The Netherlands: the Hoge Raad's judgments, from Rechtspraak Open Data
(parity package 6, 21 October 2026).

The Netherlands has no constitutional court (article 120 of the Grondwet
forbids the courts to test an Act of Parliament against the Constitution),
so the court that matters here is the Hoge Raad, the supreme court in civil,
criminal and tax cases: it rules on what the euthanasia law permits (the
2020 dementia judgment), on parentage and on speech.

THE SOURCE: the judiciary's documented open-data API,

    https://data.rechtspraak.nl/uitspraken/zoeken?creator=<the Hoge Raad's OWMS IRI>
        &date=<from>&date=<to>&max=1000&return=DOC&sort=DESC

(documented at www.rechtspraak.nl/Uitspraken/Paginas/Open-Data.aspx;
robots.txt asked every run). An Atom feed: one entry per published
judgment, with the ECLI as id, a title "ECLI:NL:HR:2026:1579, Hoge Raad,
16-10-2026, 25/01950" (court, decision date, case number) and the
inhoudsindicatie as summary, the court's own one-paragraph headnote. 132
entries for 1 to 20 October 2026: one request a week reads them all.
`return=DOC` keeps the conclusions of the Procureur-Generaal (a separate
creator anyway) and the bare metadata records out.

WHAT IS CLASSIFIED: the inhoudsindicatie alone. Many say only "HR verklaart
het beroep in cassatie ongegrond" (article 81 RO, no reasons given): they
match nothing and are stored for the record.
"""

from __future__ import annotations

import html as htmllib
import re

from src.http import FetchError

COURT = "Hoge Raad der Nederlanden"
SOURCE = "data.rechtspraak.nl (Rechtspraak Open Data)"
# The court's OWMS identifier, an IRI the API takes as a query value (never
# fetched), percent-encoded as a query value should be.
CREATOR = "http%3A%2F%2Fstandaarden.overheid.nl%2Fowms%2Fterms%2FHoge_Raad_der_Nederlanden"
API = ("https://data.rechtspraak.nl/uitspraken/zoeken?creator={0}&date={1}&date={2}"
       "&max=1000&return=DOC&sort=DESC")
ENTRY = re.compile(r"<entry>(.*?)</entry>", re.S)
TITLE = re.compile(r"^(ECLI:[^,]+),\s*([^,]+),\s*(\d{2})-(\d{2})-(\d{4})(?:,\s*(.*))?$")


def _tag(block, tag):
    m = re.search(r"<{0}[^>]*>(.*?)</{0}>".format(tag), block, re.S)
    return re.sub(r"\s+", " ", htmllib.unescape(m.group(1))).strip() if m else ""


def _opening(summary, n=180):
    s = summary.strip()
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + " ..."


def parse(feed_xml):
    rows = []
    for block in ENTRY.findall(feed_xml or ""):
        ecli = _tag(block, "id")
        title = _tag(block, "title")
        m = TITLE.match(title)
        if not ecli or not m:
            continue
        summary = _tag(block, "summary")
        if summary in ("-", ""):
            summary = None
        link = re.search(r'<link[^>]*href="([^"]+)"', block)
        rows.append({
            "ruling_key": ecli,
            "kind": "ruling",
            "case_no": "{0}{1}".format(ecli, ", " + m.group(6) if m.group(6) else ""),
            "date": "{0}-{1}-{2}".format(m.group(5), m.group(4), m.group(3)),
            # The feed's title is only "ECLI, Hoge Raad, date, case": the
            # edition's line takes the headnote's opening as well.
            "title": "{0}{1}".format(title, ": " + _opening(summary) if summary else ""),
            "summary": summary,
            "decision": None,
            "formation": None,
            "url": htmllib.unescape(link.group(1)) if link else
            "https://uitspraken.rechtspraak.nl/details?id=" + ecli,
        })
    return rows


def read(client, since, today, log=print, out_of_time=lambda: False):
    try:
        xml = client.get_text(API.format(CREATOR, since, today), "nl-courts", "hr-" + today)
    except FetchError as exc:
        return [], ["Rechtspraak Open Data unreadable: {0}".format(str(exc)[:160])]
    rows = parse(xml)
    gaps = []
    if not rows and "<feed" not in (xml or ""):
        gaps.append("Rechtspraak Open Data answered something other than an Atom feed")
    if len(rows) >= 1000:
        gaps.append("the window held 1,000 judgments or more (the API's page); older ones were not read")
    return rows, gaps
