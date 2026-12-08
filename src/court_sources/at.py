"""Austria: the Verfassungsgerichtshof's decisions, from the RIS OGD API
(parity package 6, 21 October 2026).

THE SOURCE: the Rechtsinformationssystem's documented open-data API,

    https://data.bka.gv.at/ris/api/v2.6/Judikatur?Applikation=Vfgh
        &EntscheidungsdatumVon=<from>&EntscheidungsdatumBis=<to>
        &DokumenteProSeite=OneHundred&Seitennummer=<n>

(documented in data.bka.gv.at/ris/ogd/v2.6/Documents/Dokumentation_OGD-RIS_API.pdf).

ROBOTS, AND WHY THIS IS ASKED EVERY RUN. Until October 2026 data.bka.gv.at's
robots.txt read "User-agent: * / Disallow: /", so the Austrian collectors left
RIS alone (src/gov_doc_sources/at.py, src/atl_store.RIS_BLOCKED,
docs/robots-runtime.md). Read again on 20 October 2026 (Last-Modified that
day, 20:00 GMT) it holds only "User-agent: DG_JUSTICE_CRAWLER" and Sitemap
lines: no group for '*' and no Disallow at all, which RFC 9309 reads as
allowed for us. The host is NOT added to robots_guard.DOCUMENTED_APIS: the
guard reads robots.txt on every run, so the day the file says Disallow again
this reader stops with a gap and asks nothing else. www.ris.bka.gv.at, the
website, still answers a WAF "Security Check" and is never fetched; its
document links are stored for readers, not followed.

RIS-IT SUPPORT'S CONDITIONS (23 October 2026: RIS-IT Support / Cámara Unidad de Informática
replies). The written permission (src/robots_guard.PERMISSIONS) now covers
this API, and every request goes through src/ris_ogd.RisClient: only Vienna
20:00 to 05:00, weekends or Austrian public holidays, at least 2 s apart,
one at a time, from the Mini only. Outside that window RIS is not asked: the
gap is recorded and the Court's own press feed (not RIS) is read instead.

WHAT IS READ: the Rechtssätze (the court's own headnotes) of each decision:
Geschaeftszahl, Entscheidungsdatum, Entscheidungsart (Erkenntnis,
Beschluss), Schlagworte (keywords), Leitsatz, Normen (the provisions in
issue) and Indizes (subject index). A decision with several Rechtssätze is
one row: keyed by its ECLI, their keywords joined. 22 Rechtssätze for 1
September to 20 October 2026: one or two requests a week.

WHAT IS CLASSIFIED: the keywords, the Leitsatz, the norms and the index;
never the decision's text. "Auswertung in Arbeit" (headnote not written
yet) is dropped; such a row is reclassified when it is read again.
"""

from __future__ import annotations

import datetime
import re

from src import courts
from src import ris_ogd
from src.http import FetchError

COURT = "Verfassungsgerichtshof"
SOURCE = "data.bka.gv.at (RIS OGD API, Vfgh)"
API = ("https://data.bka.gv.at/ris/api/v2.6/Judikatur?Applikation=Vfgh"
       "&EntscheidungsdatumVon={0}&EntscheidungsdatumBis={1}&DokumenteProSeite=OneHundred"
       "&Seitennummer={2}")
WEB = "https://www.ris.bka.gv.at/Dokument.wxe?Abfrage=Vfgh&Dokumentnummer={0}"
MAX_PAGES = 10
# The Court's headnotes reach RIS weeks after the decision (the 29 September
# 2026 decisions were first seen on 24 October), and RIS can only be asked by
# decision date. A four-week window therefore missed every headnote written
# late and read nothing at all between sessions (0 read from 31 October to
# 5 December 2026), so the weekly read reaches back LATE_DAYS (120 days):
# one page of about 100 Rechtssätze, re-reading what is kept.
LOOKBACK_DAYS = courts.LATE_DAYS
PLACEHOLDER = ("auswertung in arbeit",)


def _list(x):
    if x is None:
        return []
    if isinstance(x, dict) and "item" in x:
        x = x["item"]
    return x if isinstance(x, list) else [x]


def _text(x):
    return "; ".join(str(v).strip() for v in _list(x) if str(v).strip())


def _short(text, n=160):
    t = " ".join(str(text).split())
    return t if len(t) <= n else t[:n].rsplit(",", 1)[0] + " ..."


def parse(doc, rows):
    """Merge one page of the API's answer into rows {key: row}. Returns the
    total hit count the API reports."""
    res = ((doc or {}).get("OgdSearchResult") or {}).get("OgdDocumentResults") or {}
    hits = res.get("Hits") or {}
    total = int(hits.get("#text") or 0) if isinstance(hits, dict) else 0
    for ref in _list(res.get("OgdDocumentReference")):
        meta = ((ref.get("Data") or {}).get("Metadaten") or {})
        j = meta.get("Judikatur") or {}
        v = j.get("Vfgh") or {}
        gz = _text(j.get("Geschaeftszahl"))
        date = (j.get("Entscheidungsdatum") or "")[:10]
        if not gz or not date:
            continue
        ecli = j.get("EuropeanCaseLawIdentifier") or ""
        key = "at:" + (ecli or gz)
        leitsatz = (v.get("Leitsatz") or "").strip()
        if leitsatz.lower().strip(" .") in PLACEHOLDER:
            leitsatz = ""
        bits = [j.get("Schlagworte") or "", leitsatz, _text(j.get("Normen")), _text(v.get("Indizes"))]
        summary = " | ".join(b.strip() for b in bits if b and b.strip())
        texts = _list(v.get("Entscheidungstexte"))
        docnum = (texts[0].get("Dokumentnummer") if texts and isinstance(texts[0], dict) else None) \
            or (meta.get("Technisch") or {}).get("ID")
        art = v.get("Entscheidungsart") or ""
        row = rows.get(key)
        if row:
            if summary and summary not in (row["summary"] or ""):
                row["summary"] = ((row["summary"] or "") + " || " + summary).strip(" |")
            continue
        rows[key] = {
            "ruling_key": key, "kind": "ruling", "case_no": gz, "date": date,
            "title": "{0} {1} vom {2}{3}".format(
                art or "Entscheidung", gz, ".".join(reversed(date.split("-"))),
                ": " + _short(j.get("Schlagworte")) if j.get("Schlagworte") else ""),
            "summary": summary or None, "decision": None, "formation": art or None,
            "url": WEB.format(docnum) if docnum else None,
        }
    return total


PRESS = "https://www.vfgh.gv.at/rss/rss_Feed.de.xml"
ITEM = re.compile(r"<item>(.*?)</item>", re.S)
CASES = re.compile(r"\(((?:[A-Z]{1,2}(?:-[IVX]+)?\s?\d+/\d{4}(?:,\s*)?)+)\)\s*$")
RFC_MONTHS = {m: i + 1 for i, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug",
                                              "Sep", "Oct", "Nov", "Dec"))}


def _tag(block, tag):
    m = re.search(r"<{0}>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</{0}>".format(tag), block, re.S)
    return courts.flat(m.group(1)) if m else ""


def parse_press(feed_xml):
    """Rows from the Court's press feed: only items whose text ends in case
    numbers ("(G 99/2024, V 56/2024)"); an open day or a visit has none."""
    rows = []
    for block in ITEM.findall(feed_xml or ""):
        desc = _tag(block, "description")
        m = CASES.search(desc)
        d = re.search(r"(\d{1,2})\s+(\w{3})\s+(\d{4})", _tag(block, "pubDate"))
        if not m or not d or d.group(2) not in RFC_MONTHS:
            continue
        cases = re.sub(r"\s+", " ", m.group(1)).strip()
        rows.append({
            "ruling_key": "at:press:" + cases.split(",")[0].replace(" ", ""),
            "kind": "ruling", "case_no": cases,
            "date": "{0}-{1:02d}-{2:02d}".format(int(d.group(3)), RFC_MONTHS[d.group(2)], int(d.group(1))),
            "title": _tag(block, "title"), "summary": desc, "decision": None,
            "formation": "Presseinformation", "url": _tag(block, "link") or None,
        })
    return rows


def read_press(client, since, today):
    try:
        feed = client.get_text(PRESS, "at-courts", "vfgh-press-" + today, archive=False)
    except FetchError as exc:
        return [], ["the VfGH press feed was unreadable too: {0}".format(str(exc)[:140])]
    return [r for r in parse_press(feed) if since <= r["date"] <= today], []


def read(client, since, today, log=print, out_of_time=lambda: False):
    rows, gaps = {}, []
    ris = ris_ogd.wrap(client)
    plain = ris._client                   # the press feed is not RIS
    closed = ris.refusal()
    if closed:
        # Not RIS's hours (or not the Mini): the press feed only.
        more, more_gaps = read_press(plain, since, today)
        return more, ["RIS OGD (Vfgh) not asked: " + closed] + more_gaps
    client = ris
    since = min(since, (datetime.date.fromisoformat(today)
                        - datetime.timedelta(days=LOOKBACK_DAYS)).isoformat())
    for page in range(1, MAX_PAGES + 1):
        if out_of_time():
            gaps.append("budget spent at page {0}; the next run reads the rest".format(page))
            break
        try:
            doc = client.get_json(API.format(since, today, page), "at-courts",
                                  "vfgh-{0}-p{1}".format(today, page))
        except (FetchError, ris_ogd.RisClosed) as exc:
            gaps.append("RIS OGD (Vfgh) unreadable: {0}".format(str(exc)[:160]))
            if page == 1:
                # RIS refused or down: the Court's own press feed instead.
                more, more_gaps = read_press(plain, since, today)
                for r in more:
                    rows.setdefault(r["ruling_key"], r)
                gaps += more_gaps
            break
        total = parse(doc, rows)
        if page * 100 >= total:
            break
    else:
        gaps.append("more than {0} pages of Rechtssätze in the window; the rest wait".format(MAX_PAGES))
    return list(rows.values()), gaps
