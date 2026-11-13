"""Dominican Republic: the Cámara de Diputados' order of the day (orden del
día) in the shared agenda table (src/agenda.py). Added 23 October 2026
(Chris, 'source the data where we are short'): the country had no forward
agenda in the store; the Latam monitor's countdown (src/latam_countdown.py)
reads the shared agenda for any Latam country with a module here.

THE SOURCE (docs/dominican-republic-scope.md, phase 2 "the week ahead from
sesion/ordenes"). The Chamber's Sistema de Información Legislativa, the
same keyless JSON API tools/do_rollcalls.py reads (www.diputadosrd.gob.do/
sil/api/, robots.txt a 404: no rules):

  * sesion/ordenes?page=1 lists the order of the day of the coming sittings,
    posted the afternoon before: 'SESIÓN ORDINARIA NO.00016, MIÉRCOLES 21 DE
    OCTUBRE DE 2026, 10.00 AM', with the document's id;
  * the PDF is served by the SIL's document host
    (s-sil.camaradediputados.gob.do:8095/ReportesGenerales/VerDocumento?
    documentoId=<id>, robots.txt a 404; the host src/amendtext_do.py reads),
    a text layer, ten-odd pages.

One list request and one PDF a sitting (at most MAX_PDFS), dated from
LOOKBACK_DAYS before today to the horizon: the order of the day carries the
business pending from sitting to sitting, so the last sitting's order is what
the next takes up, and the countdown shows only points dated ahead.

WHAT A POINT IS. Every initiative the order lists ends with its own number
('»Número de Iniciativa: 06467-2024-2028-CD'), the do_bills key: one point
per initiative, its title the order's own words up to the proponents
('Proyecto de ley de protección y fomento apícola.'), its detail the order's
procedural trail (deposited, taken up, sent to committee, report received),
the section it sits under ('9.3 Iniciativas para única o primera
discusión ...') as its status. Matched to do_bills by key, never by title.
The order's fixed headings with nothing under them ('No hay Iniciativas a
tratar en esta categoría') are not points.

THE LIST EMPTIES (25 October 2026: Chris, "fix the 13 readers that stored
nothing"). sesion/ordenes holds only the orders not yet filed with their
sitting: on 21 October it listed the 20th's and 21st's, on Sunday 25
October it answered total 0, so the DO weekly (Sundays) read no order at all
and stored nothing, though the 21st's order was still published. When the
list holds no order in the window, the sittings themselves are read
instead: sesion/sesiones (the current period, newest first, one request)
gives the sittings held from LOOKBACK_DAYS before today, and each one's
sesion/documentos (one request a sitting) carries the order of the day
presented for it (tipoAgenda 1, 'Orden del día presentado para la sesión
...', the same document id the list gave: 265520 for the 21st). The PDF is
then read as before.

NOT READ: the Senate (www.senadord.gob.do publishes its order of the day as
a news post; not probed for this pass); committee agendas.
"""

from __future__ import annotations

import datetime
import io
import json
import re

from src import agenda
from src.http import FetchError

CC = "do"
SOURCE = "the Cámara de Diputados' order of the day (SIL sesion/ordenes)"
BILLS = ("do_bills", "bill_key", "title", "tier")
FEED = "do-agenda"
API = "https://www.diputadosrd.gob.do/sil/api/"
ORDERS = API + "sesion/ordenes?page=1"
# The current period's sittings, newest first, and one sitting's documents
# (25 October 2026: the fallback when the order list is empty). 2761 is the
# SIL's 2024-2028 period (tools/do_rollcalls.py PERIODS).
PERIOD_ID = 2761
SESSIONS = API + "sesion/sesiones?page=1&keyword=&periodoId={0}".format(PERIOD_ID)
DOCUMENTS = API + "sesion/documentos?page=1&id={0}"
DOC = "https://s-sil.camaradediputados.gob.do:8095/ReportesGenerales/VerDocumento?documentoId={0}"
BODY = "Pleno de la Cámara de Diputados"
LOOKBACK_DAYS = 7
MAX_PDFS = 4
DETAIL_MAX = 900

MONTHS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7,
          "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11,
          "diciembre": 12}
WHEN = re.compile(r"(?i)(\d{1,2})\s+DE\s+([A-ZÁÉÍÓÚ]+)\s+DE\s+(20\d{2})(?:,\s*(\d{1,2})[.:](\d{2})\s*([AP])\.?\s*M)?")
NUMBER = re.compile(r"»\s*N[úu]mero de Iniciativa:\s*(\d{5}-\d{4}-\d{4}-[A-Z]{1,3})")
_HEADER = re.compile(r"(?i)^\s*(orden del d[íi]a de la sesi[óo]n .*|p[áa]gina no\.?\s*\d+\s*|\d{1,3}\s*)$")
_ITEM = re.compile(r"(?m)^\s*(\d{1,3}(?:\.\d{1,3}){0,3})\.?\s+(?=[A-ZÁÉÍÓÚÑ][a-záéíóúñ])")
_HEADING = re.compile(r"(?m)^\s*(\d{1,2}(?:\.\d{1,2}){0,2})\.?\s+([A-ZÁÉÍÓÚÑ][^\n]{6,})$")
_TITLE_END = re.compile(r"\s*(?:\(?Proponente\(s\)|\(?Proponentes?:|Depositado el)")


def sitting(documento):
    """(iso date, 'HH:MM' or None) from the list's own words for the sitting."""
    m = WHEN.search(documento or "")
    if not m or m.group(2).lower() not in MONTHS:
        return None, None
    try:
        dated = datetime.date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1))).isoformat()
    except ValueError:
        return None, None
    clock = None
    if m.group(4):
        h = int(m.group(4)) % 12 + (12 if m.group(6).upper() == "P" else 0)
        clock = "{0:02d}:{1}".format(h, m.group(5))
    return dated, clock


def pdf_text(raw):
    import pypdf
    reader = pypdf.PdfReader(io.BytesIO(raw))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def clean_text(text):
    return "\n".join(line for line in (text or "").splitlines() if not _HEADER.match(line))


def _section(before):
    """The last numbered heading above an item: '9.3. Iniciativas para única
    o primera discusión ...' or an upper-case '14. LECTURA DE LA RELACIÓN'."""
    found = None
    for m in _HEADING.finditer(before):
        head = m.group(2).strip()
        letters = [c for c in head if c.isalpha()]
        upper = letters and sum(c.isupper() for c in letters) / len(letters) > 0.8
        if upper or head.startswith(("Iniciativas", "Proyectos", "Actas", "Lectura")):
            found = "{0} {1}".format(m.group(1), " ".join(head.split()))
    return found


def parse_order(text):
    """[{'key', 'title', 'detail', 'section'}] from one order of the day."""
    text = clean_text(text)
    out, last, seen = [], 0, set()
    for m in NUMBER.finditer(text):
        chunk = text[last:m.start()]
        starts = list(_ITEM.finditer(chunk))
        if not starts:
            last = m.end()
            continue
        st = starts[-1]
        body = " ".join(chunk[st.end():].split())
        cut = _TITLE_END.search(body)
        title = body[:cut.start()].strip() if cut else body[:400]
        detail = body[cut.start():].strip(" .") if cut else None
        key = m.group(1)
        if key not in seen and title:
            seen.add(key)
            out.append({"key": key, "title": title,
                        "detail": (detail[:DETAIL_MAX] if detail else None),
                        "section": _section(text[:last + st.start()])})
        last = m.end()
    return out


def points_for(items, dated, clock, url):
    return [agenda.point("do-{0}-{1}".format(dated, it["key"]), dated, it["title"], body=BODY,
                         kind="plenary", time=clock, detail=it["detail"], refs=[it["key"]],
                         url=url, status=it["section"], text=it["title"])
            for it in items]


def presented_order(documents):
    """The order of the day presented for a sitting from its sesion/documentos
    reply: tipoAgenda 1, or the description's own words when that is unset."""
    for r in (documents or {}).get("results") or []:
        if r.get("tipoAgenda") == 1 or (r.get("descripcion") or "").lower().startswith(
                "orden del día presentado"):
            if r.get("id"):
                return r
    return None


def orders_from_sessions(client, first, end, log=print):
    """(orders, gaps) from the sittings held in the window, when sesion/ordenes
    lists none: [(date, clock, document id, name)], newest first, at most
    MAX_PDFS sittings."""
    orders, gaps = [], []
    try:
        listed = client.get_json(SESSIONS, FEED, "sesiones")
    except (FetchError, ValueError, json.JSONDecodeError) as exc:
        log("  [gap] do-agenda: the sittings list unreadable: {0}".format(str(exc)[:120]))
        return [], ["sittings list unreadable: {0}".format(str(exc)[:120])]
    held = [r for r in (listed or {}).get("results") or []
            if r.get("sesionId") and first <= (r.get("fecha") or "")[:10] <= end]
    held.sort(key=lambda r: r["fecha"], reverse=True)
    for r in held[:MAX_PDFS]:
        try:
            docs = client.get_json(DOCUMENTS.format(r["sesionId"]), FEED,
                                   "documentos-{0}".format(r["sesionId"]))
        except (FetchError, ValueError, json.JSONDecodeError) as exc:
            gaps.append("documents of sitting {0} unreadable: {1}".format(
                r.get("numeroSesion") or r["sesionId"], str(exc)[:120]))
            continue
        doc = presented_order(docs)
        if not doc:
            continue
        dated, clock = sitting(doc.get("documento"))
        orders.append((dated or r["fecha"][:10], clock, doc["id"], doc.get("documento")))
    return orders, gaps


def fetch(client, today, days, log=print):
    first = (datetime.date.fromisoformat(today) - datetime.timedelta(days=LOOKBACK_DAYS)).isoformat()
    end = (datetime.date.fromisoformat(today) + datetime.timedelta(days=days)).isoformat()
    points, gaps = [], []
    try:
        listed = client.get_json(ORDERS, FEED, "ordenes")
    except (FetchError, ValueError, json.JSONDecodeError) as exc:
        log("  [gap] do-agenda: the order-of-the-day list unreadable: {0}".format(str(exc)[:120]))
        gaps.append("order-of-the-day list unreadable: {0}".format(str(exc)[:120]))
        listed = None
    orders = []
    for r in (listed or {}).get("results") or []:
        dated, clock = sitting(r.get("documento"))
        if dated and first <= dated <= end and r.get("id"):
            orders.append((dated, clock, r["id"], r.get("documento")))
    from_sittings = False
    if not orders:
        # The list empties once the orders are filed with their sittings
        # (module docstring, 25 October 2026): read them from the sittings.
        orders, more = orders_from_sessions(client, first, end, log)
        gaps += more
        from_sittings = bool(orders)
    orders.sort(reverse=True)
    for dated, clock, doc_id, name in orders[:MAX_PDFS]:
        url = DOC.format(doc_id)
        try:
            raw = client.get_bytes(url, FEED, "orden-{0}".format(doc_id), timeout=90)
            # 13 November 2026: the host answered a listed order with a text
            # notice ("Este ...") instead of the PDF, and pypdf's error (not a
            # ValueError) stopped the whole step. A reply that is not a PDF is
            # an order not served yet: skipped, read next run, not a gap.
            if not (raw or b"")[:5].startswith(b"%PDF"):
                log("  do-agenda: {0} is not served as a PDF yet; next run".format(name))
                continue
            items = parse_order(pdf_text(raw))
        except (FetchError, ValueError, ImportError) as exc:
            gaps.append("order of the day {0} unreadable: {1}".format(dated, str(exc)[:120]))
            log("  [gap] do-agenda: {0} unreadable: {1}".format(name, str(exc)[:120]))
            continue
        except Exception as exc:                    # noqa: BLE001 - a broken PDF is a gap
            gaps.append("order of the day {0} unreadable: {1}: {2}".format(
                dated, type(exc).__name__, str(exc)[:100]))
            log("  [gap] do-agenda: {0} unreadable: {1}".format(name, str(exc)[:120]))
            continue
        points += points_for(items, dated, clock, url)
    ahead = sorted({p["date"] for p in points if p["date"] >= today} |
                   {o[0] for o in orders if o[0] >= today})
    note = ("{0} order(s) of the day from {1}{2}".format(
                len(orders), first, " (read from the sittings: the order list was empty)"
                if from_sittings else "") if orders else
            "no order of the day posted from {0} (it is posted the afternoon before a "
            "sitting)".format(first))
    log("do-agenda: {0} point(s) from {1} order(s){2}; sittings ahead: {3}".format(
        len(points), len(orders), " (from the sittings)" if from_sittings else "",
        ", ".join(ahead) or "none"))
    return agenda.fetched(points, next_sitting=ahead[0] if ahead else None, note=note, gaps=gaps)
