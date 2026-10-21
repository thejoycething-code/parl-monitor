"""France: the Conseil constitutionnel's decisions, from the DILA's CONSTIT
open data (parity package 6, 21 October 2026).

THE SOURCE: https://echanges.dila.gouv.fr/OPENDATA/CONSTIT/, the Direction
de l'information légale et administrative's bulk open data of every decision
(Licence Ouverte; DILA_CONSTIT_Presentation_20170824.pdf in the same
directory documents the XML). Its robots.txt allows us. The directory lists
a full dump (Freemium_constit_global_*, 12 MB, never read here) and an
incremental archive each time decisions are added, CONSTIT_YYYYMMDD-HHMMSS
.tar.gz: 23 between July 2025 and October 2026, 6 KB to 750 KB each, a
fortnight or so after the decisions they carry (the 19 October 2026 file
holds the QPC decisions of 8 and 16 October). So the reader lists the
directory and reads every increment dated on or after `since`: one listing
and at most a handful of small archives a week. Archives are read in memory
(never unpacked to disk), XML members only.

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

import io
import re
import tarfile

from src import courts
from src.http import FetchError

COURT = "Conseil constitutionnel"
SOURCE = "echanges.dila.gouv.fr (DILA CONSTIT)"
BASE = "https://echanges.dila.gouv.fr/OPENDATA/CONSTIT/"
INCREMENT = re.compile(r'href="(CONSTIT_(\d{4})(\d{2})(\d{2})-\d{6}\.tar\.gz)"')
MAX_ARCHIVE_BYTES = 20 * 1024 * 1024
SKIP_NATURES = ("ORGA",)
SAISINE_CHARS = 1500
DISPOSITIF = re.compile(r"(?:LE CONSEIL CONSTITUTIONNEL|le Conseil constitutionnel)\s+D[ÉE]CIDE\s*:", re.I)
JUGE = re.compile(r"\bJug[ée] par le Conseil constitutionnel|\bD[ée]lib[ée]r[ée] par le Conseil constitutionnel")


def increments(listing_html):
    """[(iso date, file name)] of the incremental archives, oldest first."""
    out = {name: "{0}-{1}-{2}".format(y, m, d) for name, y, m, d in INCREMENT.findall(listing_html or "")}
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
    files = [(d, n) for d, n in increments(listing) if since <= d <= today]
    if not increments(listing):
        return [], ["the CONSTIT directory listed no incremental archive; its layout may have changed"]
    rows, gaps = {}, []
    for d, name in files:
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
                rows[r["ruling_key"]] = r
        except (tarfile.TarError, OSError, EOFError) as exc:
            gaps.append("{0} is not a readable archive: {1}".format(name, str(exc)[:120]))
    return list(rows.values()), gaps
