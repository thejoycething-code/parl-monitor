"""Switzerland: the Bundesgericht's newly published judgments, from its
daily lists (parity package 6, 21 October 2026).

Switzerland has no constitutional court that can strike down a federal Act
(article 190 of the Federal Constitution binds the courts to them), but
the Federal Supreme Court rules on cantonal law, on the Constitution's
rights and on the Convention, so it is the court to watch.

THE SOURCE: the Court's own "Neu aufgenommene Entscheide" lists on
search.bger.ch, one page per publication day,

    https://search.bger.ch/ext/eurospider/live/de/php/aza/http/index_aza.php
        ?date=YYYYMMDD&lang=de&mode=news

(robots.txt allows /ext/eurospider/; it disallows /php/azabvger, /php/taf
and /php/jurivoc, never fetched, and sets Crawl-delay: 2, which the guard
applies). ISO-8859-1. Each judgment is two table rows: the decision date,
the case number linked to the judgment, a star column (the decisions
"für die Publikation vorgesehen", the coming leading decisions), the
subject area (<CITE>), then the subject ("Gegenstand") on its own row. 8 to
52 a day, about 150 a week: one request per working day in the window,
nothing else. The judgments themselves are not fetched.

THE LEADING-DECISION FEED IS NOT READ: relevancy.bger.ch/feeds/atf_de.rss
is the entire BGE corpus in one 15 MB file with no headnotes, for ten to
twenty decisions a month that the daily lists already carry (starred).

WHAT IS CLASSIFIED: the subject ("Gegenstand") alone, in the language of
the case (German, French or Italian), with the German and French lists of
the Swiss edition. The subject area (the Court's filing label) is shown
with the ruling but not classified. An Italian-language case is matched by neither and is
stored unclassified: a known gap, said in the edition's coverage note.
"""

from __future__ import annotations

import datetime
import html as htmllib
import re

from src.http import FetchError

COURT = "Bundesgericht"
SOURCE = "search.bger.ch (neu aufgenommene Entscheide)"
HOST = "search.bger.ch"
THROTTLE = {HOST: 2.0}
LIST = ("https://search.bger.ch/ext/eurospider/live/de/php/aza/http/index_aza.php"
        "?date={0}&lang=de&mode=news")
ROW = re.compile(r"<TR[^>]*>(.*?)</TR>", re.S | re.I)
CELL = re.compile(r"<TD[^>]*>(.*?)</TD>", re.S | re.I)
CASE = re.compile(r'<A HREF="([^"]+)">\s*(\d+[A-Z]_\d+/\d{4})\s*</A>', re.I)


def _plain(fragment):
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", fragment or ""))).strip()


def parse_day(page_html):
    """[row] for one day's list."""
    rows = []
    current = None
    for tr in ROW.findall(page_html or ""):
        cells = CELL.findall(tr)
        if len(cells) < 5:
            continue
        case = CASE.search(cells[2])
        if case:
            d = re.match(r"(\d{2})\.(\d{2})\.(\d{4})", _plain(cells[1]))
            starred = bool(re.search(r"<img|\*|stern", cells[3], re.I))
            current = {
                "ruling_key": "ch:" + case.group(2),
                "kind": "ruling",
                "case_no": case.group(2),
                "date": "{0}-{1}-{2}".format(d.group(3), d.group(2), d.group(1)) if d else None,
                "_area": _plain(cells[4]),
                "_subject": "",
                "formation": "zur Publikation vorgesehen" if starred else None,
                "url": htmllib.unescape(case.group(1)),
                "decision": None,
            }
            rows.append(current)
        elif current is not None and not any(_plain(c) for c in cells[:4]):
            current["_subject"] = _plain(cells[4]).rstrip(",")
            current = None
    for r in rows:
        area, subject = r.pop("_area"), r.pop("_subject")
        # The subject area is the Court's filing label ("Droit de la
        # famille", "Migrationsrecht"), the same for every case in it: it is
        # shown (formation) but not classified, or every maintenance and
        # custody appeal would be "on our ground" (75 in four months,
        # measured 21 October 2026).
        r["formation"] = "; ".join(x for x in (area, r["formation"]) if x) or None
        r["summary"] = subject or None
        r["title"] = "{0}: {1}".format(r["case_no"], subject or area)
    return rows


def days(since, today):
    d = datetime.date.fromisoformat(today)
    stop = datetime.date.fromisoformat(since)
    out = []
    while d >= stop:
        if d.weekday() < 5:
            out.append(d)
        d -= datetime.timedelta(days=1)
    return out


def read(client, since, today, log=print, out_of_time=lambda: False):
    rows, gaps = {}, []
    failed = 0
    for d in days(since, today):
        if out_of_time():
            gaps.append("budget spent at the list of {0}; earlier days wait for the next run".format(d))
            break
        try:
            raw = client.get_bytes(LIST.format(d.strftime("%Y%m%d")), "ch-courts",
                                   "aza-news-" + d.isoformat(), archive=False)
        except FetchError as exc:
            failed += 1
            if failed <= 3:
                gaps.append("the list of {0} was unreadable: {1}".format(d, str(exc)[:120]))
            continue
        for r in parse_day(raw.decode("cp1252", "replace")):
            if r["date"]:
                rows[r["ruling_key"]] = r
    if failed > 3:
        gaps.append("{0} daily lists unreadable in all".format(failed))
    return list(rows.values()), gaps
