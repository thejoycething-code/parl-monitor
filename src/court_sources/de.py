"""Germany: the Bundesverfassungsgericht's decisions, from the federal
government's open data of court decisions, "Rechtsprechung im Internet"
(22 December 2026, thread "Close and merge more data gaps").

WHY: the German monitor held only the Court's list of cases it plans to
decide (tools/de_courts.py, de_judgments: undated, forward-looking). What the
Court decided, on abortion, religious freedom, marriage, speech, was never
stored.

THE SOURCE: the Federal Ministry of Justice's open data,

    https://www.rechtsprechung-im-internet.de/rii-toc.xml

one table of contents of every published decision of the federal courts
since 2010 (85,489 on 22 December 2026, about 24 MB; BVerfG 5,831, from
5 January 2010), each item: gericht ('BVerfG 2. Senat 2. Kammer'),
entsch-datum (YYYYMMDD), aktenzeichen, link (a zip holding one XML document,
DTD rii-dok.dtd), modified. The document carries ecli, spruchkoerper, doktyp
('Ablehnung einstweilige Anordnung', 'Urteil', ...), norm, titelzeile (the
documentation's one-line subject), leitsatz (headnotes, Senate decisions),
tenor and the reasons. Probed from the Mac Mini 22 December 2026 with our
User-Agent; the cloud container's proxy cannot reach the host.

WHAT IS READ: BVerfG items decided in the window, newest first, at most
MAX_DETAIL documents a run (a weekly reads a handful; COURTS_PAGE_CAP lifts
it for the backfill); a document already held is not fetched again.

WHAT IS CLASSIFIED: the title line and the headnotes (the narrowest text
that says what was decided), never the reasons. The tenor is kept as the
decision. Key 'de:<doknr>' (the documentation's own number, KVRE...).
"""

from __future__ import annotations

import datetime
import glob
import gzip
import io
import os
import re
import xml.etree.ElementTree as ET
import zipfile

from src import courts
from src.http import FetchError

COURT = "Bundesverfassungsgericht"
SOURCE = "rechtsprechung-im-internet.de (BMJ open data)"
TOC = "https://www.rechtsprechung-im-internet.de/rii-toc.xml"
WEB = ("https://www.rechtsprechung-im-internet.de/jportal/?quelle=jlink&docid={0}"
       "&psml=bsjrsprod.psml&max=true")
FEED = "de-courts"
MAX_DETAIL = 60
# A gentle pace (22 December 2026): the first backfill read 215 decisions in
# about four minutes, then the host (and its sister gesetze-im-internet.de)
# stopped answering our address. Six seconds a decision is ~10 an hour per
# minute of patience: the full 5,800 back to 2010 over two nights.
THROTTLE = {"www.rechtsprechung-im-internet.de": 6.0}
DOKNR = re.compile(r"jb-([A-Z0-9]+)\.zip$")


def _iso(yyyymmdd):
    s = (yyyymmdd or "").strip()
    try:
        return datetime.date(int(s[:4]), int(s[4:6]), int(s[6:8])).isoformat()
    except (ValueError, IndexError):
        return None


def toc_items(raw, since, until):
    """BVerfG items decided in [since, until], newest first:
    (doknr, date, gericht, aktenzeichen, https link)."""
    out = []
    for _ev, el in ET.iterparse(io.BytesIO(raw)):
        if el.tag != "item":
            continue
        ger = (el.findtext("gericht") or "").strip()
        if ger.startswith("BVerfG"):
            date = _iso(el.findtext("entsch-datum"))
            link = (el.findtext("link") or "").strip()
            m = DOKNR.search(link)
            if date and m and since <= date <= until:
                out.append((m.group(1), date, ger, (el.findtext("aktenzeichen") or "").strip(),
                            re.sub(r"^http://", "https://", link)))
        el.clear()
    out.sort(key=lambda t: (t[1], t[0]), reverse=True)
    return out


def _text(node):
    if node is None:
        return ""
    return re.sub(r"\s+", " ", " ".join(t for t in node.itertext())).strip()


def parse_doc(xml_bytes):
    """The fields we keep from one rii-dok document."""
    # The DOCTYPE names an external DTD; ElementTree does not fetch it.
    root = ET.fromstring(xml_bytes)
    get = lambda tag: _text(root.find(tag))  # noqa: E731
    return {"doknr": get("doknr"), "ecli": get("ecli"), "spruchkoerper": get("spruchkoerper"),
            "date": _iso(get("entsch-datum")), "aktenzeichen": get("aktenzeichen"),
            "doktyp": get("doktyp"), "norm": get("norm"), "titelzeile": get("titelzeile"),
            "leitsatz": get("leitsatz"), "tenor": get("tenor")}


def unzip_doc(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        names = [n for n in zf.namelist() if n.lower().endswith(".xml")]
        if not names:
            raise ValueError("zip holds no XML")
        return zf.read(names[0])


def row_of(doc, gericht=None):
    doknr = doc.get("doknr")
    if not doknr:
        return None
    az = doc.get("aktenzeichen") or None
    title = doc.get("titelzeile") or " ".join(x for x in (doc.get("doktyp"), az) if x)
    return {
        "ruling_key": "de:" + doknr, "court": COURT, "kind": "ruling", "case_no": az,
        "date": doc.get("date"),
        "title": courts.clip(title, 400) if title else None,
        # Never empty for a fetched document: an empty summary would be fetched
        # again every run (tools/country_courts.py's `known`).
        "summary": courts.clip(" ".join(x for x in (doc.get("leitsatz"), doc.get("norm")) if x)
                               or title or doknr, 4000),
        "decision": courts.clip(doc.get("tenor"), 600) if doc.get("tenor") else None,
        "formation": doc.get("spruchkoerper") or gericht or None,
        "url": WEB.format(doknr), "source": SOURCE,
    }


def from_archive(raw_dir, since, until, known=None):
    """Rows from decision documents already in the raw archive.

    23 December 2026: the first backfill fetched 215 decisions (archived
    as de-courts_rii-<doknr>.json.gz), then the site stopped answering
    before a row was stored, and the coverage check found de_rulings empty.
    While the table of contents is unreadable, what was fetched is stored."""
    known = known or {}
    if not raw_dir or not os.path.isdir(raw_dir):
        return []
    seen, rows = set(), []
    for path in sorted(glob.glob(os.path.join(raw_dir, "*", FEED + "_rii-*.json.gz")), reverse=True):
        # The archive's slugs are lower case (src/http.slugify): rii-kvre000000002.
        doknr = os.path.basename(path)[len(FEED) + 5:-len(".json.gz")].upper()
        if doknr == "TOC" or doknr in seen or "de:" + doknr in known:
            continue
        seen.add(doknr)
        try:
            with gzip.open(path, "rb") as fh:
                doc = parse_doc(unzip_doc(fh.read()))
        except (OSError, EOFError, ValueError, zipfile.BadZipFile, ET.ParseError):
            continue
        r = row_of(doc)
        if r and r["ruling_key"] in known:
            continue
        if r and r["date"] and since <= r["date"] <= until:
            rows.append(r)
    return rows


def read(client, since, today, log=print, out_of_time=lambda: False, known=None):
    known = known or {}
    try:
        raw = client.get_bytes(TOC, FEED, "rii-toc", timeout=180, archive=False)
    except FetchError as exc:
        gaps = ["table of contents unreadable: {0}".format(str(exc)[:120])]
        rows = from_archive(getattr(client, "raw_dir", None), since, today, known)
        if rows:
            gaps.append("{0} decision(s) stored from their archived documents instead".format(
                len(rows)))
        return rows, gaps
    items = [it for it in toc_items(raw, since, today) if "de:" + it[0] not in known]
    rows, gaps, failed = [], [], 0
    for n, (doknr, date, ger, az, link) in enumerate(items):
        if n >= MAX_DETAIL:
            gaps.append("{0} decision(s) left for the next run (cap {1})".format(
                len(items) - n, MAX_DETAIL))
            break
        if out_of_time():
            gaps.append("budget spent; {0} decision(s) left for the next run".format(len(items) - n))
            break
        try:
            doc = parse_doc(unzip_doc(client.get_bytes(link, FEED, "rii-" + doknr)))
        except (FetchError, ValueError, zipfile.BadZipFile, ET.ParseError) as exc:
            failed += 1
            if failed <= 3:
                gaps.append("{0} ({1}, {2}) unreadable: {3}".format(doknr, az, date, str(exc)[:100]))
            continue
        doc["date"] = doc.get("date") or date
        doc["aktenzeichen"] = doc.get("aktenzeichen") or az
        r = row_of(doc, ger)
        if r:
            rows.append(r)
    if failed > 3:
        gaps.append("{0} decision documents unreadable in all".format(failed))
    return rows, gaps
