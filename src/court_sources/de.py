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

WHEN THE TOC DOES NOT ANSWER (25 December 2026): rechtsprechung-im-internet.de
has not answered the Mini since 22 December. Open Legal Data
(de.openlegaldata.io, a free, keyless API built from the same rii documents)
answers it, and holds 4,141 BVerfG decisions from 5 January 2010. Its list
gives date, file number, type and ECLI, 1,000 a page; a decision's own record
gives the text as HTML (Leitsatz, Tenor, Gründe), but no titelzeile. So such a
row is classified on the headnotes, or, for the many Kammer decisions that
have none, on the first paragraph of the reasons (which says what the case is
about), never on the reasons as a whole. Key 'de:ecli:<ECLI>'; its link is the
Court's own page for the decision, built from the ECLI. A decision already
held from rii (same first file number and date) is not stored again, and rii
leaves alone one held from here.
"""

from __future__ import annotations

import datetime
import glob
import gzip
import html as htmllib
import io
import json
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
THROTTLE = {"www.rechtsprechung-im-internet.de": 6.0, "de.openlegaldata.io": 2.0}
OLDP = "https://de.openlegaldata.io/api/cases/"
OLDP_COURT = 3                      # the API's id for the Bundesverfassungsgericht
OLDP_SOURCE = "Open Legal Data (de.openlegaldata.io), from rechtsprechung-im-internet.de"
OLDP_PAGE = 1000
COURT_PAGE = "https://www.bundesverfassungsgericht.de/SharedDocs/Entscheidungen/DE/{0}/{1}/{2}_{3}.html"
_ECLI = re.compile(r"^ECLI:DE:BVerfG:(\d{4}):([a-z]{2}\d{8})\.([0-9a-z]+)$")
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


def first_az(case_no):
    """'2 BvR 2347/15, 2 BvR 651/16' -> '2 BvR 2347/15' (spacing as printed)."""
    return re.sub(r"\s+", " ", (case_no or "").split(",")[0]).strip() or None


def court_page(ecli, date):
    """The Court's own page for a decision, from its ECLI; None if the ECLI
    is not the Court's usual shape."""
    m = _ECLI.match(ecli or "")
    if not m:
        return None
    month = m.group(2)[6:8] if m.group(2)[2:6] == m.group(1) else (date or "")[5:7]
    return COURT_PAGE.format(m.group(1), month, m.group(2), m.group(3)) if month else None


_SECTION = re.compile(r"<h2[^>]*>\s*(Leitsatz|Leitsätze|Tenor|Gründe)\s*</h2>(.*?)"
                      r"(?=<h2[^>]*>\s*(?:Leitsatz|Leitsätze|Tenor|Gründe)\s*</h2>|</section>\s*<section|$)",
                      re.S)


def _flat(fragment):
    fragment = re.sub(r'<a class="border-number-link".*?</a>', " ", fragment or "", flags=re.S)
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def oldp_sections(content):
    """{'leitsatz', 'tenor', 'first'}: the headnotes, the operative part and
    the reasons' first paragraph of 40 characters or more, as text."""
    got = {}
    for name, body in _SECTION.findall(content or ""):
        got.setdefault("leitsatz" if name.startswith("Leits") else name.lower(), body)
    first = ""
    for para in re.findall(r"<p[^>]*>(.*?)</p>", got.get("gründe", ""), re.S):
        text = _flat(para)
        if len(text) >= 40:
            first = text
            break
    return {"leitsatz": _flat(got.get("leitsatz")), "tenor": _flat(got.get("tenor")), "first": first}


def oldp_row(case):
    """A de_rulings row from one Open Legal Data case record (with content)."""
    ecli = (case.get("ecli") or "").strip()
    if not ecli:
        return None
    parts = oldp_sections(case.get("content"))
    az = (case.get("file_number") or "").strip() or None
    kind = (case.get("type") or "").strip()
    date = case.get("date")
    title = "BVerfG, {0} vom {1} - {2}".format(kind or "Entscheidung", date, first_az(az) or "")
    return {
        "ruling_key": "de:ecli:" + ecli, "court": COURT, "kind": "ruling", "case_no": az,
        "date": date, "title": courts.clip(title, 400),
        "summary": courts.clip(parts["leitsatz"] or parts["first"] or title, 4000),
        "decision": courts.clip(parts["tenor"], 600) if parts["tenor"] else None,
        "formation": kind or None,
        "url": court_page(ecli, date) or "https://de.openlegaldata.io/case/" + str(case.get("slug") or ""),
        "source": OLDP_SOURCE,
    }


DUMP_ENV = "DE_OLDP_DUMP"


def dump_cases(path):
    """The BVerfG records of Open Legal Data's own bulk download, as
    tools/de_oldp_dump.py writes them: one JSON record a line, gzipped, each
    with the API record's fields and its content."""
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)


def from_dump(path, since, until, known, cases):
    """(rows, gaps) from the bulk download: every decision in the window not
    held yet. No request is made; the text is in the record."""
    rows, gaps, bad = [], [], 0
    for c in dump_cases(path):
        d = c.get("date") or ""
        if not (since <= d <= until):
            continue
        ecli = (c.get("ecli") or "").strip()
        if not ecli or "de:ecli:" + ecli in known:
            continue
        if (first_az(c.get("file_number")), d) in cases:
            continue
        r = oldp_row(c)
        if r:
            rows.append(r)
        else:
            bad += 1
    if bad:
        gaps.append("{0} Open Legal Data download record(s) gave no row".format(bad))
    return rows, gaps


def from_oldp(client, since, until, known, cases, log=print, out_of_time=lambda: False):
    """(rows, gaps) from Open Legal Data: the BVerfG's decisions in the window
    not held yet, newest first, at most MAX_DETAIL records a run. With
    DE_OLDP_DUMP naming the bulk download's BVerfG file (Open Legal Data asks
    bulk readers to take its Hugging Face download, not the API), it is read
    first and the API is asked only for what the download does not hold."""
    dump = os.environ.get(DUMP_ENV)
    if dump and os.path.exists(dump):
        rows, gaps = from_dump(dump, since, until, known, cases)
        log("  Open Legal Data download: {0} decision(s) in the window not held".format(len(rows)))
        held = dict(known)
        held.update((r["ruling_key"], 1) for r in rows)
        more, more_gaps = from_oldp_api(client, since, until, held,
                                        cases, log=log, out_of_time=out_of_time)
        return rows + more, gaps + more_gaps
    return from_oldp_api(client, since, until, known, cases, log=log, out_of_time=out_of_time)


def from_oldp_api(client, since, until, known, cases, log=print, out_of_time=lambda: False):
    todo, page, gaps = [], 1, []
    while True:
        url = ("{0}?court={1}&ordering=-date&page_size={2}&page={3}&date_after={4}&date_before={5}"
               .format(OLDP, OLDP_COURT, OLDP_PAGE, page, since, until))
        try:
            listing = json.loads(client.get_bytes(url, FEED, "oldp-list-{0}-{1}".format(since, page),
                                                  timeout=120, archive=False))
        except (FetchError, ValueError) as exc:
            gaps.append("Open Legal Data list page {0} unreadable: {1}".format(page, str(exc)[:120]))
            break
        for c in listing.get("results") or []:
            ecli = (c.get("ecli") or "").strip()
            if not ecli or "de:ecli:" + ecli in known:
                continue
            if (first_az(c.get("file_number")), c.get("date")) in cases:
                continue                                # held from rii
            todo.append(c)
        if not listing.get("next"):
            break
        page += 1
    rows, failed = [], 0
    for n, c in enumerate(todo):
        if n >= MAX_DETAIL:
            gaps.append("{0} decision(s) left for the next run (cap {1})".format(len(todo) - n, MAX_DETAIL))
            break
        if out_of_time():
            gaps.append("budget spent; {0} decision(s) left for the next run".format(len(todo) - n))
            break
        try:
            case = json.loads(client.get_bytes("{0}{1}/".format(OLDP, c["id"]), FEED,
                                               "oldp-{0}".format(c["id"]), timeout=120))
        except (FetchError, ValueError) as exc:
            failed += 1
            if failed <= 3:
                gaps.append("Open Legal Data case {0} ({1}, {2}) unreadable: {3}".format(
                    c.get("id"), c.get("file_number"), c.get("date"), str(exc)[:100]))
            continue
        r = oldp_row(case)
        if r:
            rows.append(r)
    if failed > 3:
        gaps.append("{0} Open Legal Data records unreadable in all".format(failed))
    return rows, gaps


def read(client, since, today, log=print, out_of_time=lambda: False, known=None, cases=None):
    known = known or {}
    cases = cases or set()
    try:
        raw = client.get_bytes(TOC, FEED, "rii-toc", timeout=180, archive=False)
    except FetchError as exc:
        gaps = ["table of contents unreadable: {0}".format(str(exc)[:120])]
        rows = from_archive(getattr(client, "raw_dir", None), since, today, known)
        if rows:
            gaps.append("{0} decision(s) stored from their archived documents instead".format(
                len(rows)))
        held = set(cases) | {(first_az(r["case_no"]), r["date"]) for r in rows}
        more, more_gaps = from_oldp(client, since, today, known, held, log=log, out_of_time=out_of_time)
        if more:
            gaps.append("{0} decision(s) read from Open Legal Data instead".format(len(more)))
        return rows + more, gaps + more_gaps
    items = [it for it in toc_items(raw, since, today) if "de:" + it[0] not in known
             and (first_az(it[3]), it[1]) not in cases]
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
