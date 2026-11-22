"""Panama: the Gaceta Oficial (resolutions, decrees and laws as published).

Probed 20 October 2026 (branch gaps-latam). www.gacetaoficial.gob.pa's
robots.txt allows everything ("Disallow:" with nothing after it), but every
HTML page, the search and the listings included, answers an Incapsula bot
challenge: those pages are off limits and the challenge is never worked
around. The issue PDFs are served directly (200 to our honest UA, a real 404
for a miss) at a predictable address:

    /storage/gacetas/<YYYY>/<MM>/<n>[_A]/GacetaNo_<n>[a]_<YYYYMMDD>.pdf

one numbered issue a working day (30598 on 26 August to 30637 on 19 October
2026) plus lettered extras (30634_A), back to at least 2017. Page 1 of each
issue is its CONTENIDO: the issuing body in capitals, then "Resolución N°
MEF-RES-2026-3318", the signing date "(martes 29 de septiembre 2026)" and the
title in capitals, until "AVISOS / EDICTOS".

THE WALK. With no listing to read, the reader keeps the last issue it found
(number and date) in a committed ledger, data/gov-docs-state/pa.json (SEED
the first time), and asks for the next number on each working date from the
last issue's date to today, two kilobytes at a time (a Range request: a 404
costs nothing), then the lettered extras of a hit; it stops at the first
number no date up to today answers. About one to three small requests an
issue plus the issue's PDF (3 to 5 MB); a fortnight is about 15 PDFs. The
PDF is not archived (the text is stored; the URL is the provenance).

doc_type: a Ley, Código or Decreto Legislativo is 'law'; an aviso, edicto,
extracto, fe de erratas, sentencia or convenio 'publication'; every other
instrument (decreto ejecutivo, resolución, acuerdo, reglamento) 'regulation'.

Not used: sistemas.asamblea.gob.pa (robots.txt answers HTTP 500, read as
"Disallow: /"), the Gaceta's search pages (challenge).
"""

from __future__ import annotations

import datetime
import io
import json
import os
import re

from src import gov_docs as G

CC = "pa"
TAXONOMIES = (("taxonomy-es.yaml", "pa"),)
BASE = "https://www.gacetaoficial.gob.pa"
PDF = BASE + "/storage/gacetas/{y}/{m:02d}/{n}{sfx}/GacetaNo_{n}{lsfx}_{ymd}.pdf"
STATE = os.path.join(G.ROOT, "data", "gov-docs-state", "pa.json")
SEED = {"number": 30637, "date": "2026-10-19"}     # the last issue seen when built
MAX_ISSUES = 25              # issues read a run at most (about five weeks)
MAX_PROBES = 120
SUFFIXES = "ABCDEFGHIJ"   # 30637 had A to D on 19 October 2026
PDF_TIMEOUT = 120
MESES = {m: i + 1 for i, m in enumerate("enero febrero marzo abril mayo junio julio agosto septiembre "
                                       "octubre noviembre diciembre".split())}
INSTR = re.compile(r"^([A-ZÁÉÍÓÚ][a-záéíóúñ]+(?:\s+[A-Za-záéíóúñ]+){0,3}?)\s+N[°º]\s*(.+)$")
SIGNED = re.compile(r"^\((?:De\s+)?\w+\s+(\d{1,2})\s+de\s+(\w+)(?:\s+de)?\s+(\d{4})\)$", re.I)
SMALL = {"de", "la", "del", "los", "las", "y", "e", "en", "para", "por", "el", "a", "al"}


def nice(name):
    words = G.one_line(name).lower().split()
    return " ".join(w if (i and w in SMALL) else w[:1].upper() + w[1:] for i, w in enumerate(words))


def kind(type_word):
    t = (type_word or "").upper()
    if re.match(r"(LEY|C[OÓ]DIGO|DECRETO LEGISLATIVO)", t):
        return "law"
    if re.match(r"(AVISO|EXTRACTO|EDICTO|FE DE ERRATAS|SENTENCIA|CONVENIO|CERTIFICACI)", t):
        return "publication"
    return "regulation"


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", G.one_line(s).lower()).strip("-")[:80]


def pdf_url(number, date, suffix=""):
    d = datetime.date.fromisoformat(date)
    return PDF.format(y=d.year, m=d.month, n=number, sfx="_" + suffix.upper() if suffix else "",
                      lsfx=suffix.lower(), ymd=d.strftime("%Y%m%d"))


def parse_contents(text, issue, date, url):
    """Instruments from the CONTENIDO block of an issue's first page(s)."""
    i = (text or "").find("CONTENIDO")
    if i < 0:
        return []
    block = text[i + len("CONTENIDO"):]
    block = re.split(r"AVISOS\s*/\s*EDICTOS|Gaceta Oficial Digital\s*\nPara verificar", block)[0]
    out, issuer, cur, caps = [], None, None, []
    for ln in (G.one_line(x) for x in block.split("\n")):
        if not ln:
            cur, caps = None, []
            continue
        m = INSTR.match(ln)
        if m:
            if caps:
                issuer = " ".join(caps)
            caps = []
            cur = {"type": m.group(1), "number": m.group(2), "issuer": issuer, "signed": None, "title": ""}
            out.append(cur)
            continue
        d = SIGNED.match(ln)
        if d and cur is not None:
            mo = MESES.get(d.group(2).lower())
            if mo:
                cur["signed"] = "{0}-{1:02d}-{2:02d}".format(d.group(3), mo, int(d.group(1)))
            continue
        if cur is not None:
            cur["title"] = (cur["title"] + " " + ln).strip()
        else:
            caps.append(ln)
    ents = []
    for c in out:
        label = "{0} N° {1}".format(c["type"], c["number"])
        title = "{0}: {1}".format(label, c["title"].capitalize())
        ents.append(G.entry("go", "{0}:{1}".format(issue, slug(label)), title[:300], kind(c["type"]),
                            body=nice(c["issuer"]) if c["issuer"] else None, published=date, url=url,
                            summary="Firmado {0}".format(c["signed"]) if c["signed"] else None,
                            status="Gaceta Oficial No. {0}".format(issue), refs=[label]))
    return ents


def first_pages(data, pages=2):
    import logging
    import pypdf
    logging.getLogger("pypdf").setLevel(logging.CRITICAL)
    reader = pypdf.PdfReader(io.BytesIO(data))
    return "\n".join(reader.pages[i].extract_text() or "" for i in range(min(pages, len(reader.pages))))


def load_state(path=STATE):
    try:
        with open(path, encoding="utf-8") as fh:
            got = json.load(fh)
        if int(got.get("number")) and G.iso(got.get("date")):
            return {"number": int(got["number"]), "date": G.iso(got["date"])}
    except (OSError, ValueError, TypeError):
        pass
    return dict(SEED)


def save_state(state, path=STATE):
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(state, fh, indent=1, sort_keys=True)
            fh.write("\n")
    except OSError:
        pass


def exists(client, url, slug_):
    """True when the PDF is there (two kilobytes asked), False on a 404."""
    try:
        head = client.get_bytes(url, "pa-govdocs", slug_, first_bytes=2048, archive=False)
    except Exception as exc:                            # noqa: BLE001
        if "404" in str(exc):
            return False
        raise
    return bool(head) and head[:5] == b"%PDF-"


def working_days(start, today):
    d = datetime.date.fromisoformat(start)
    end = datetime.date.fromisoformat(today)
    while d <= end:
        if d.weekday() < 6:                             # Sundays: no issue measured
            yield d.isoformat()
        d += datetime.timedelta(days=1)


def read_issue(client, number, date, suffix, entries, read):
    url = pdf_url(number, date, suffix)
    data = client.get_bytes(url, "pa-govdocs", "gaceta-{0}{1}".format(number, suffix.lower()),
                            archive=False, timeout=PDF_TIMEOUT)
    issue = "{0}{1}".format(number, suffix.upper())
    got = parse_contents(first_pages(data), issue, date, url)
    entries += got
    read.append("{0} ({1}, {2})".format(issue, date, len(got)))
    return got


def fetch(client, today, log=print, state_path=STATE):
    state = load_state(state_path)
    entries, gaps, read = [], [], []
    probes = 0
    number, last_date = state["number"] + 1, state["date"]
    try:
        while len(read) < MAX_ISSUES and probes < MAX_PROBES:
            hit = None
            for day in working_days(last_date, today):
                probes += 1
                if exists(client, pdf_url(number, day), "probe-{0}-{1}".format(number, day)):
                    hit = day
                    break
                if probes >= MAX_PROBES:
                    break
            if not hit:
                break
            try:
                read_issue(client, number, hit, "", entries, read)
            except Exception as exc:                    # noqa: BLE001
                gaps.append("issue {0} ({1}) unreadable: {2}".format(number, hit, str(exc)[:120]))
            for sfx in SUFFIXES:
                probes += 1
                if not exists(client, pdf_url(number, hit, sfx), "probe-{0}{1}".format(number, sfx)):
                    break
                try:
                    read_issue(client, number, hit, sfx, entries, read)
                except Exception as exc:                # noqa: BLE001
                    gaps.append("issue {0}{1} unreadable: {2}".format(number, sfx, str(exc)[:120]))
            state = {"number": number, "date": hit}
            number, last_date = number + 1, hit
    except Exception as exc:                            # noqa: BLE001
        gaps.append("issue {0} could not be asked for: {1}".format(number, str(exc)[:140]))
    save_state(state, state_path)
    return G.fetched(entries, gaps=gaps, note="issues read: {0}; last issue {1} of {2} ({3} probe(s))".format(
        ", ".join(read) or "none new", state["number"], state["date"], probes))


SOURCES = (
    G.Source(code="go", name="Gaceta Oficial (each issue's CONTENIDO)", url=BASE + "/", fetch=fetch),
)
