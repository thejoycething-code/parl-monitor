"""El Salvador: the Diario Oficial (decrees, acuerdos and resoluciones of the
Órganos Ejecutivo, Legislativo and Judicial as published).

Probed 20 October 2026 (branch gaps-latam). www.diariooficial.gob.sv's
robots.txt allows everything ("Disallow:" with nothing after it). The site's
own page (dist/js/diario.js) lists a month's issues by POSTing the form
year=<YYYY>&month=<M> to /api/v1/diarios-disponibles, a JSON list:

    [{"Id": "31859", "FechaInicio": "2026-10-01", "NombreArchivo": "01-10-2026.pdf"}, ...]

and serves each issue's PDF at /seleccion/<Id> (1.7 to 6 MB). The PDF's
first pages are the SUMARIO: the Órgano, the issuing body in capitals, then
one line per instrument, "Decreto No. 3.- Reforma a la Prohibición de la
Práctica de Quema Agrícola ...", until "SECCION CARTELES". The reader takes
this month's and the previous month's lists (two requests) and reads the
issues of the window.

THREE THINGS TO KNOW.
  * The list API needs TLS 1.3: the laptop's Python 3.9 (LibreSSL 2.8.3)
    is refused at the handshake; the Mini's runner Python (3.14, OpenSSL
    3.5) and GitHub's are not. A refused handshake is a [gap] line.
  * The PDFs are AES-encrypted with an empty user password (they open for
    anyone): pypdf needs the `cryptography` package to read them (the
    Mini's runner venv has it; the workflow installs it).
  * The free archive runs about three weeks behind: on 20 October 2026 the
    newest issue listed was that of 1 October (Imprenta Nacional's own
    "último Diario Oficial" page said the same). The coverage line's dates
    say so; nothing is guessed.

doc_type: a Ley, Decreto Legislativo or decree of the Órgano Legislativo
(the Asamblea's decrees are its laws) 'law'; an aviso, edicto or
certification 'publication'; every other instrument 'regulation'.
"""

from __future__ import annotations

import datetime
import io
import json
import re

from src import gov_docs as G

CC = "sv"
TAXONOMIES = (("taxonomy-es.yaml", "sv"),)
BASE = "https://www.diariooficial.gob.sv"
LIST = BASE + "/api/v1/diarios-disponibles"
PDF = BASE + "/seleccion/{0}"
DAYS = 35                    # the archive runs about three weeks late
MAX_ISSUES = 25
PDF_TIMEOUT = 120
SMALL = {"de", "la", "del", "los", "las", "y", "e", "en", "para", "por", "el", "a", "al"}
ENTRY = re.compile(r"^((?:Decreto|Acuerdo|Resoluci[oó]n|Ordenanza|Reglamento|Ley|Estatutos?|"
                   r"Convenio|Tratado|Instructivo|Norma|Acta)s?\b[^.]*?(?:Nos?\.?\s*)?)"
                   r"([\w\-/, y]+?)\.-\s*(.*)$")
STOP = re.compile(r"^SECCI[OÓ]N CARTELES")


def nice(name):
    words = G.one_line(name).lower().split()
    return " ".join(w if (i and w in SMALL) else w[:1].upper() + w[1:] for i, w in enumerate(words))


def kind(type_word):
    t = (type_word or "").upper()
    if re.match(r"(LEY|C[OÓ]DIGO|DECRETO LEGISLATIVO)", t):
        return "law"
    if re.match(r"(AVISO|EXTRACTO|EDICTO|FE DE ERRATAS|SENTENCIA|CERTIFICACI)", t):
        return "publication"
    return "regulation"


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", G.one_line(s).lower()).strip("-")[:80]


def parse_list(raw):
    """[{'id', 'date', 'url'}] from a diarios-disponibles reply."""
    rows = raw.decode("utf-8") if isinstance(raw, bytes) else raw
    # The reply has come back as a bare list, and (25 October 2026: "'str'
    # object has no attribute 'get'" for September and October) as something
    # else: a JSON string holding the list, or an object wrapping it.
    for _ in range(3):
        if isinstance(rows, str):
            rows = json.loads(rows) if rows.strip() else []
        elif isinstance(rows, dict):
            rows = next((v for v in rows.values() if isinstance(v, (list, str))), [])
        else:
            break
    return [{"id": str(r["Id"]), "date": G.iso(r.get("FechaInicio")), "url": PDF.format(r["Id"])}
            for r in rows or [] if isinstance(r, dict) and r.get("Id")]


def parse_sumario(text, date, url, issue_id):
    """Instruments from the SUMARIO (the first pages' text, up to SECCION CARTELES)."""
    out, issuer, organ, cur, caps = [], None, None, None, []
    for ln in (G.one_line(x) for x in (text or "").split("\n")):
        if not ln:
            continue
        if STOP.match(ln):
            break
        if re.match(r"^\d*DIARIO OFICIAL", ln, re.I) or re.match(r"^R\s?a\s?m\s?o", ln, re.I):
            continue
        if re.match(r"^(ORGANO|ÓRGANO) ", ln):
            organ, caps, cur = ln, [], None
            continue
        m = ENTRY.match(ln)
        if m:
            if caps:
                issuer = " ".join(caps)
            caps = []
            cur = {"type": m.group(1).strip(), "number": m.group(2).strip(), "issuer": issuer,
                   "organ": organ, "title": m.group(3)}
            out.append(cur)
            continue
        letters = re.sub(r"[^A-Za-zÁÉÍÓÚÑáéíóúñ]", "", ln)
        if letters and len(letters) > 5 and sum(ch.isupper() for ch in letters) / len(letters) > 0.8:
            caps.append(ln)
            cur = None
            continue
        if cur is not None:
            cur["title"] += " " + ln
    ents, seen = [], set()
    for c in out:
        title = re.sub(r"\s*\.{3,}.*$", "", c["title"]).strip()
        label = "{0} {1}".format(c["type"], c["number"])
        doc = "{0}:{1}".format(issue_id, slug(label))
        if doc in seen:
            continue
        seen.add(doc)
        dtype = kind(c["type"])
        if dtype == "regulation" and "LEGISLATIVO" in (c["organ"] or "").upper() \
                and c["type"].lower().startswith("decreto"):
            dtype = "law"           # the Asamblea's decrees are its laws (Decreto No. 675 ...)
        ents.append(G.entry("do", doc, "{0}.- {1}".format(label, title)[:300], dtype,
                            body=nice(c["issuer"] or c["organ"] or "") or None, published=date, url=url,
                            status="Diario Oficial" + (", " + nice(c["organ"]) if c["organ"] else ""),
                            refs=[label]))
    return ents


def first_pages(data, pages=2):
    """The SUMARIO pages' text; the PDF is decrypted with its empty password."""
    import logging
    import pypdf
    logging.getLogger("pypdf").setLevel(logging.CRITICAL)
    reader = pypdf.PdfReader(io.BytesIO(data))
    if reader.is_encrypted:
        reader.decrypt("")
    return "\n".join(reader.pages[i].extract_text() or "" for i in range(min(pages, len(reader.pages))))


def months(today):
    d = datetime.date.fromisoformat(today)
    prev = (d.replace(day=1) - datetime.timedelta(days=1))
    return [(d.year, d.month), (prev.year, prev.month)]


# A REFUSAL (22 November 2026, Chris: "Yes, all three"). From 15 November
# the list API answers 403 to the Mini, and GitHub's probe run 45042699593
# got a Cloudflare "Just a moment..." challenge on robots.txt itself: the
# site refuses programs from both. Never worked around. The first list
# request that is refused ends the run as a skip (one request a week, no
# breaker, no fresh gap); the note says why, and the week it answers again
# the reader reads on as before. A timeout or a TLS failure is still a gap.
REFUSED = ("HTTP Error 403", "HTTP Error 429", "Just a moment")


def refused(exc):
    return any(r in str(exc) for r in REFUSED)


def fetch(client, today, log=print):
    start = (datetime.date.fromisoformat(today) - datetime.timedelta(days=DAYS)).isoformat()
    issues, gaps = [], []
    for year, month in months(today):
        try:
            raw = client.post_form(LIST, {"year": str(year), "month": str(month)}, "sv-govdocs",
                                   "list-{0}-{1:02d}".format(year, month))
            issues += parse_list(raw)
        except Exception as exc:                        # noqa: BLE001
            if refused(exc) and not issues:
                return G.fetched([], skipped=True, note=(
                    "refused: www.diariooficial.gob.sv turns programs away (HTTP 403 / Cloudflare "
                    "challenge, the Mini and GitHub's runners, since 15 November 2026); asked "
                    "once a run, never worked around"))
            gaps.append("issue list {0}-{1:02d} unreadable: {2}".format(year, month, str(exc)[:140]))
    issues = sorted({i["id"]: i for i in issues if (i["date"] or "") >= start}.values(),
                    key=lambda i: i["date"], reverse=True)[:MAX_ISSUES]
    entries, read = [], []
    for i in issues:
        try:
            data = client.get_bytes(i["url"], "sv-govdocs", "diario-{0}".format(i["id"]), archive=False,
                                    timeout=PDF_TIMEOUT)
            got = parse_sumario(first_pages(data), i["date"], i["url"], i["id"])
        except Exception as exc:                        # noqa: BLE001
            gaps.append("issue {0} ({1}) unreadable: {2}".format(i["id"], i["date"], str(exc)[:120]))
            continue
        entries += got
        read.append("{0} ({1})".format(i["date"], len(got)))
    newest = max((i["date"] for i in issues), default=None)
    return G.fetched(entries, gaps=gaps, note="issues read: {0}; newest issue in the free archive {1}".format(
        ", ".join(read) or "none", newest or "none in the window"))


SOURCES = (
    G.Source(code="do", name="Diario Oficial (each issue's SUMARIO)", url=BASE + "/", fetch=fetch),
)
