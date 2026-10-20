"""Dominican Republic: the Gaceta Oficial and the public consultations on
draft regulations, both from the Consultoría Jurídica del Poder Ejecutivo.

Probed 20 October 2026 (branch gaps-latam). www.consultoria.gov.do is a
Next.js site; robots.txt allows / and disallows only /oficina-virtual/dashboard/,
/api/auth/ and /api/admin/. Two of the JSON documents its own pages load are
read (an undocumented backend behind a website: robots.txt is asked, as for
any page):

  * /api/documents: every document the office publishes, 454 of them
    category "gacetas": `title` is the gazette's number ("11264"), `year`
    and `month` the issue's, `fileUrl` "<pdf>|<cover jpg>". `createdAt` is
    the UPLOAD time and is never used as the date: the office uploaded 2015
    issues (10792 to 10805) on 13 October 2026.
  * /uploads/<file>.pdf: the gazette, a text PDF (0.6 to 58 MB). Only its
    first pages are read: the ÍNDICE, one entry per act ("Dec. núm. 683-26
    que designa ...", "Ley núm. 86-26 que regula ...", "Res. núm. 78-26 que
    aprueba ...") under ACTOS DEL PODER LEGISLATIVO / EJECUTIVO, and the
    masthead's date.
  * /api/public-consultations: the drafts of regulations put to public
    consultation, each with its closing date (`endDate`) and status.

Each run reads the newest MAX_GAZETTES gazettes whose year and month fall in
the window (one to three a week; the Gaceta runs about a week behind the
decrees' signature), and every consultation. A gazette PDF of 58 MB takes
about 90 seconds; the source stops at gov_docs.SOURCE_SECONDS.

doc_type: a law ("Ley núm.") and a Congress resolution under ACTOS DEL PODER
LEGISLATIVO (contracts, treaties, loans) are 'law'; a decree or any other act
'regulation'; a consultation 'regulation_draft' with its closing date (a
DEADLINE row in the countdown). The doc_id carries the act's own number
('go:dec-683-26', 'go:ley-86-26'), the key a watchlist entry would use.

Not used: POST /api/consultas/search (the legislation search answers a
Cloudflare challenge: never worked around); datos.gob.do (robots.txt
disallows /api/); the Presidency's decree list (presidencia.gob.do/decretos,
allowed and a week faster, but a selection of decrees, and a second row for
the same decree; a later addition if the week matters).
"""

from __future__ import annotations

import datetime
import io
import json
import re

from src import gov_docs as G

CC = "do"
TAXONOMIES = (("taxonomy-es.yaml", "do"),)
BASE = "https://www.consultoria.gov.do"
DOCUMENTS = BASE + "/api/documents"
CONSULTATIONS = BASE + "/api/public-consultations"
DAYS = 21
MAX_GAZETTES = 4
INDEX_PAGES = 12
PDF_TIMEOUT = 300            # a 58 MB gazette took 72 to 94 s on 20 October 2026
JSON_TIMEOUT = 90            # the API answered slowly at times (a 35 s read timed out)
MONTHS = {m: i + 1 for i, m in enumerate(
    "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split())}


def spanish_date(text):
    m = re.search(r"(\d{1,2})\s+de\s+([a-záéíóú]+)\s+(?:de|del)\s+(\d{4})", (text or "").lower())
    if not m or m.group(2) not in MONTHS:
        return None
    try:
        return datetime.date(int(m.group(3)), MONTHS[m.group(2)], int(m.group(1))).isoformat()
    except ValueError:
        return None


def month_of(year, month):
    """(year, month number) of a document row, or None."""
    try:
        return int(year), MONTHS[str(month).strip().lower()]
    except (TypeError, ValueError, KeyError):
        return None


def parse_documents(raw):
    """Published gazettes from /api/documents, newest number first."""
    out = []
    for d in json.loads(raw or "[]"):
        if d.get("category") != "gacetas" or d.get("status") != "published":
            continue
        num = str(d.get("title") or "").strip()
        if not num.isdigit():
            continue
        files = [f for f in (d.get("fileUrl") or "").split("|") if f]
        pdf = next((f for f in files if f.lower().endswith(".pdf")), None)
        out.append({"number": int(num), "month": month_of(d.get("year"), d.get("month")),
                    "pdf": BASE + pdf if pdf else None})
    out.sort(key=lambda g: -g["number"])
    return out


ITEM = re.compile(r"^(Dec\.|Ley|Res\.|Reglamento|Resoluci[óo]n|Acuerdo|Contrato)(?=\s)\s*"
                  r"(?:n[úu]m\.?\s*)?([\d\s]+-\s?\d{2})?", re.I)
SECTION = re.compile(r"^\s*ACTOS DEL (PODER [A-ZÁÉÍÓÚ]+|[A-ZÁÉÍÓÚ ]+)\s*$")
PAGE_NO = re.compile(r"^\s*(P[áa]g\.|\d{1,3})\s*$")


def gazette_header(text):
    head = (text or "")[:2500]
    m = re.search(r"A[ÑN]O\s+[CLXVI]+\s+(\d{5})", head)
    i = head.find("Dominicana")
    return {"number": int(m.group(1)) if m else None, "date": spanish_date(head[i:] if i > 0 else head)}


def parse_index(text, pdf_url=None):
    """(masthead, entries) from the ÍNDICE on a gazette's first pages. The
    index ends at the first act's own page (its title ending 'G. O. núm.')."""
    meta = gazette_header(text)
    start = text.find("ÍNDICE")
    if start < 0:
        start = text.find("INDICE")
    if start < 0:
        return meta, []
    stop = text.find("G. O. núm.", start)
    block = text[start:stop if stop > 0 else start + 60000]
    cut = block.rfind("[[page")
    block = block[:cut] if cut > 0 else block
    items, cur, section, fresh = [], None, None, True
    for line in block.split("\n"):
        line = line.strip()
        if PAGE_NO.match(line) and not line.startswith("P"):
            fresh = True                    # a page number closes an entry
            continue
        if not line or PAGE_NO.match(line) or line.startswith("[[page") or re.match(r"^-\s*\d+\s*-$", line):
            continue
        s = SECTION.match(line)
        if s:
            section, fresh = s.group(1).title(), True
            continue
        m = ITEM.match(line) if fresh else None
        if m:
            fresh = False
            cur = {"kind": m.group(1).rstrip(".").lower(), "number": re.sub(r"\s", "", m.group(2) or "") or None,
                   "section": section, "lines": [line]}
            items.append(cur)
        elif cur is not None and line not in ("ÍNDICE", "INDICE"):
            cur["lines"].append(line)
    out, seen = [], set()
    for it in items:
        title = G.one_line(" ".join(it["lines"]))
        kind = it["kind"]
        doc_type = "law" if kind == "ley" else "regulation"
        if kind.startswith("res") and (it["section"] or "").endswith("Legislativo"):
            doc_type = "law"                # Congress resolutions: contracts, treaties, loans
        label = {"dec": "Decreto", "ley": "Ley", "res": "Resolución"}.get(kind, kind.title())
        short = {"Decreto": "dec", "Ley": "ley", "Resolución": "res"}.get(label, kind[:3])
        doc = "{0}-{1}".format(short, it["number"]) if it["number"] else "{0}-{1}".format(
            meta["number"], len(out) + 1)
        if doc in seen:
            continue
        seen.add(doc)
        out.append(G.entry("go", doc, title[:300], doc_type,
                           body="Poder Ejecutivo" if kind == "dec" else (it["section"] or None),
                           published=meta["date"], url=pdf_url, summary=title if len(title) > 300 else None,
                           status="Gaceta Oficial núm. {0}".format(meta["number"]),
                           refs=["{0} núm. {1}".format(label, it["number"])] if it["number"] else ()))
    return meta, out


def parse_consultations(raw):
    out = []
    for c in json.loads(raw or "[]"):
        if not c.get("slug") and not c.get("id"):
            continue
        out.append(G.entry("cp", c.get("slug") or c.get("id"), c.get("title"), "regulation_draft",
                           body="Consultoría Jurídica del Poder Ejecutivo",
                           published=(c.get("publishedAt") or c.get("createdAt") or "")[:10] or None,
                           closing_date=(c.get("endDate") or "")[:10] or None,
                           url=BASE + "/consultas/publicas/" + c["slug"] if c.get("slug") else None,
                           summary=c.get("excerpt") or c.get("summary") or (c.get("content") or "")[:600],
                           status="consulta pública " + ("abierta" if c.get("status") == "active"
                                                         else "cerrada")))
    return out


def index_text(data, pages=INDEX_PAGES):
    """The first pages of a gazette PDF as text, '[[page N]]' between pages."""
    import logging
    import pypdf
    logging.getLogger("pypdf").setLevel(logging.CRITICAL)
    reader = pypdf.PdfReader(io.BytesIO(data))
    return "\n".join("[[page {0}]]\n{1}".format(i + 1, reader.pages[i].extract_text() or "")
                     for i in range(min(pages, len(reader.pages))))


def in_months(month, today, days=DAYS):
    if not month:
        return False
    start = datetime.date.fromisoformat(today) - datetime.timedelta(days=days)
    return month >= (start.year, start.month)


def fetch_gazette(client, today, log=print):
    try:
        listing = parse_documents(client.get_text(DOCUMENTS, "do-govdocs", "cj-documents",
                                                  timeout=JSON_TIMEOUT))
    except Exception as exc:                            # noqa: BLE001
        return G.fetched([], gaps=["the Consultoría's document list unreadable: {0}".format(str(exc)[:140])])
    if not listing:
        return G.fetched([], gaps=["the Consultoría's document list carried no gazette"])
    recent = [g for g in listing if in_months(g["month"], today)][:MAX_GAZETTES]
    entries, gaps, read = [], [], []
    for g in recent:
        if not g["pdf"]:
            gaps.append("gazette {0} has no PDF".format(g["number"]))
            continue
        try:
            data = client.get_bytes(g["pdf"], "do-govdocs", "gaceta-{0}".format(g["number"]),
                                   archive=False, timeout=PDF_TIMEOUT)
            text = index_text(data)
        except Exception as exc:                        # noqa: BLE001
            gaps.append("gazette {0} unreadable: {1}".format(g["number"], str(exc)[:120]))
            continue
        meta, got = parse_index(text, g["pdf"])
        if not got:
            gaps.append("gazette {0}: no índice entry parsed".format(g["number"]))
        entries += got
        read.append("{0} ({1}, {2} acts)".format(g["number"], meta["date"], len(got)))
    return G.fetched(entries, gaps=gaps, note="gazettes read: {0}".format(", ".join(read) or "none in the window"))


def fetch_consultations(client, today, log=print):
    try:
        raw = client.get_text(CONSULTATIONS, "do-govdocs", "cj-consultations", timeout=JSON_TIMEOUT)
    except Exception as exc:                            # noqa: BLE001
        return G.fetched([], gaps=["public consultations unreadable: {0}".format(str(exc)[:140])])
    got = parse_consultations(raw)
    return G.fetched(got, note="{0} consultation(s), {1} open".format(
        len(got), sum(1 for e in got if (e["closing_date"] or "") >= today)))


SOURCES = (
    G.Source(code="go", name="Gaceta Oficial (índice of each gazette)", url=BASE + "/", fetch=fetch_gazette),
    G.Source(code="cp", name="Consultoría Jurídica public consultations on draft regulations",
             url=BASE + "/consultas/publicas", fetch=fetch_consultations),
)
