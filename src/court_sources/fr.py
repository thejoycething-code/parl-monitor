"""France: the Conseil constitutionnel's decisions, from the DILA's CONSTIT
open data (parity package 6, 21 October 2026).

THE SOURCE: https://echanges.dila.gouv.fr/OPENDATA/CONSTIT/, the Direction
de l'information légale et administrative's bulk open data of every decision
(Licence Ouverte; DILA_CONSTIT_Presentation_20170824.pdf in the same
directory documents the XML). Its robots.txt allows us. The directory lists
a full dump (Freemium_constit_global_*, 13.5 MB, read only after a re-dump: below) and an
incremental archive each time decisions are added, CONSTIT_YYYYMMDD-HHMMSS
.tar.gz: 23 between July 2025 and October 2026, 6 KB to 750 KB each, a
fortnight or so after the decisions they carry (the 19 October 2026 file
holds the QPC decisions of 8 and 16 October). So the reader lists the
directory and reads every increment dated on or after `since`: one listing
and at most a handful of small archives a week. Archives are read in memory
(never unpacked to disk), XML members only.

A FULL RE-DUMP (22 November 2026). On 8 November 2026 the DILA published a
new Freemium_constit_global_20261108-140000.tar.gz and removed every
increment, so the listing held the full dump and no increment at all, and
the reader reported "layout may have changed" two weeks running. Nothing was
missed (the dump ends at the decisions of 16 October 2026, all stored on 21
October), but a re-dump can carry decisions whose increment was never
listed. So when the newest full dump is dated inside the window and no
increment is newer, the reader reads it (13.5 MB, about 7 s, in memory) and
keeps the decisions dated GLOBAL_LOOKBACK_DAYS before `since` or later;
stored decisions are upserted, so re-reading them changes nothing. The gap
is reserved for a listing with neither increments nor a full dump.

ONE DECISION PER XML (TEXTE_JURI_CONSTIT): NUMERO ('2026-1224'), NATURE
('QPC', 'DC', 'L', 'LP', 'ORGA', 'AN' ...), DATE_DEC, TITRE (the parties or
the law, then the subject in brackets), SOLUTION ('Conformité - réserve',
'Non conformité partielle'), URL_CC (the decision on the Conseil's own site)
and CONTENU, the decision's text.

WHAT IS CLASSIFIED: the TITRE (for a DC decision it is the law's own title:
'Loi relative à l'aide à mourir'), the saisine (the opening paragraph: who
referred which provision of which law) and the dispositif ('LE CONSEIL
CONSTITUTIONNEL DÉCIDE :' to 'Jugé par'). Never the reasoning, which cites
every precedent it leans on. ORGA decisions (the Conseil's own appointments)
are not stored.
"""

from __future__ import annotations

import datetime
import io
import re
import tarfile

from src import courts
from src.http import FetchError

COURT = "Conseil constitutionnel"
SOURCE = "echanges.dila.gouv.fr (DILA CONSTIT)"
BASE = "https://echanges.dila.gouv.fr/OPENDATA/CONSTIT/"
INCREMENT = re.compile(r'href="(CONSTIT_(\d{4})(\d{2})(\d{2})-\d{6}\.tar\.gz)"')
GLOBAL = re.compile(r'href="(Freemium_constit_global_(\d{4})(\d{2})(\d{2})-\d{6}\.tar\.gz)"')
GLOBAL_LOOKBACK_DAYS = 60
MAX_ARCHIVE_BYTES = 20 * 1024 * 1024
# A window starting this long before the newest full dump is a backfill: read the dump.
DEEP_DAYS = 365
SKIP_NATURES = ("ORGA",)
SAISINE_CHARS = 1500
DISPOSITIF = re.compile(r"(?:LE CONSEIL CONSTITUTIONNEL|le Conseil constitutionnel)\s+D[ÉE]CIDE\s*:", re.I)
JUGE = re.compile(r"\bJug[ée] par le Conseil constitutionnel|\bD[ée]lib[ée]r[ée] par le Conseil constitutionnel")


def increments(listing_html):
    """[(iso date, file name)] of the incremental archives, oldest first."""
    out = {name: "{0}-{1}-{2}".format(y, m, d) for name, y, m, d in INCREMENT.findall(listing_html or "")}
    return sorted(((d, n) for n, d in out.items()))


def full_dumps(listing_html):
    """[(iso date, file name)] of the full dumps, oldest first."""
    out = {name: "{0}-{1}-{2}".format(y, m, d) for name, y, m, d in GLOBAL.findall(listing_html or "")}
    return sorted(((d, n) for n, d in out.items()))


def _tag(xml, tag):
    m = re.search(r"<{0}>(.*?)</{0}>".format(tag), xml, re.S)
    return courts.flat(m.group(1)) if m else ""


def parse_decision(xml):
    """One CONSTIT XML document to a row, or None (no number, or ORGA)."""
    num = _tag(xml, "NUMERO")
    nature = _tag(xml, "NATURE")
    if not num or nature in SKIP_NATURES:
        return None
    m = re.search(r"<CONTENU>(.*?)</CONTENU>", xml, re.S)
    text = courts.flat((m.group(1) if m else "").replace("<br/>", "\n"))
    stop = re.search(r"\bAu vu (?:des textes|de la Constitution)", text)
    saisine = courts.clip(text[:stop.start()] if stop else text, SAISINE_CHARS)
    disp = ""
    d = DISPOSITIF.search(text)
    if d:
        tail = text[d.start():]
        j = JUGE.search(tail)
        disp = tail[:j.start()] if j else tail
    title = _tag(xml, "TITRE")
    solution = _tag(xml, "SOLUTION")
    case_no = "{0} {1}".format(num, nature).strip()
    return {
        "ruling_key": "fr:{0}".format(case_no.replace(" ", "")),
        "kind": "ruling",
        "case_no": case_no,
        "date": _tag(xml, "DATE_DEC")[:10] or None,
        "title": "Décision n° {0}: {1}".format(case_no, title) if title else "Décision n° " + case_no,
        "summary": saisine or None,
        "decision": "; ".join(x for x in (solution, courts.clip(disp, 500)) if x) or None,
        "formation": None,                 # the nature is in case_no already
        "url": _tag(xml, "URL_CC") or None,
    }


def parse_archive(data):
    """Rows from one incremental archive's bytes, read in memory."""
    rows = []
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        for member in tar.getmembers():
            if not member.isfile() or not member.name.endswith(".xml") or member.size > 5_000_000:
                continue
            fh = tar.extractfile(member)
            if fh is None:
                continue
            row = parse_decision(fh.read().decode("utf-8", "replace"))
            if row:
                rows.append(row)
    return rows


def read(client, since, today, log=print, out_of_time=lambda: False):
    try:
        listing = client.get_text(BASE, "fr-courts", "constit-listing")
    except FetchError as exc:
        return [], ["the CONSTIT directory was unreadable: {0}".format(str(exc)[:160])]
    incs, dumps = increments(listing), full_dumps(listing)
    if not incs and not dumps:
        return [], ["the CONSTIT directory listed neither an incremental archive nor a full dump; "
                    "its layout may have changed"]
    files = [(d, n) for d, n in incs if since <= d <= today]
    keep_from = None
    if dumps:
        dump_date, dump_name = dumps[-1]
        if since <= dump_date <= today and not any(d > dump_date for d, _ in incs):
            # A re-dump newer than every increment: read it, after the increments.
            files.append((dump_date, dump_name))
            keep_from = (datetime.date.fromisoformat(since)
                         - datetime.timedelta(days=GLOBAL_LOOKBACK_DAYS)).isoformat()
            log("  fr-courts: full dump {0} is newer than every increment; reading it for "
                "decisions from {1}".format(dump_name, keep_from))
        elif since < (datetime.date.fromisoformat(dump_date)
                      - datetime.timedelta(days=DEEP_DAYS)).isoformat():
            # A deep read (15 December 2026: the backfill from 2010): the increments
            # start after the dump, so decisions before them are only in the dump.
            # A weekly window never reaches back this far.
            files.insert(0, (dump_date, dump_name))
            keep_from = since
            log("  fr-courts: reading the full dump {0} for decisions from {1}".format(
                dump_name, since))
    rows, gaps = {}, []
    for d, name in files:
        is_dump = name.startswith("Freemium_")
        if out_of_time():
            gaps.append("budget spent before {0}; the next run reads it".format(name))
            break
        try:
            data = client.get_bytes(BASE + name, "fr-courts", name, archive=False)
        except FetchError as exc:
            gaps.append("{0} unreadable: {1}".format(name, str(exc)[:140]))
            continue
        if len(data) > MAX_ARCHIVE_BYTES:
            gaps.append("{0} is {1} bytes, over the cap; not read".format(name, len(data)))
            continue
        try:
            for r in parse_archive(data):
                if is_dump and (r["date"] or "") < keep_from:
                    continue
                rows[r["ruling_key"]] = r
        except (tarfile.TarError, OSError, EOFError) as exc:
            gaps.append("{0} is not a readable archive: {1}".format(name, str(exc)[:120]))
    return list(rows.values()), gaps
