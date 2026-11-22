"""Argentina: the Executive's reply to a Senate pedido de informes (25 October 2026).

src/pq_answers.py is the design; this is the Senado de la Nación's source and
identifiers (25 October 2026: Chris, "fix the 13 readers that stored nothing").

THE GAP. tools/ar_chamber.py stores the Senate's pedidos de informes on our
ground in ar_questions (281 on store a394fe87a876, 2010 to 2026) with
answered = 'untracked': its docstring said the Senate does not publish the
replies against the expediente. pq_answers held no 'ar' row, so the written
questions cell, the key questions block and the Q&A page had nothing.

THE SOURCE. The Senate does publish them, on each pedido's own expediente page
(the URL ar_chamber stores: www.senado.gob.ar/parlamentario/comisiones/verExp/
<n>.<yy>/S/<PC|PR>), read through the guarded client (robots.txt on
www.senado.gob.ar shuts out only the archive crawlers). Measured on 25 October
2026 on S-372/24 (Blanco, the BP TAI AN's catch of Merluza Negra):

  * the page's table "PRESIDENCIA/OFICIALES VARIOS" lists what came back:
    ORIGEN PE (Poder Ejecutivo; OV, Oficiales Varios), TIPO RP (respuesta),
    NUMERO 138/25, FECHA 16-10-2025. A pedido with no reply has no such table
    (S-532/26).
  * the reply is an expediente of its own, at verExp/138.25/PE/RP ("Poder
    Ejecutivo Nacional / Respuesta De Presidencia / JEFATURA DE GABINETE:
    REMITE RESPUESTA SOBRE ... (REF.S.372/24)"), whose "Texto Original" is the
    reply's PDF (/parlamentario/parlamentaria/491890/downloadPdf): the
    Jefatura de Gabinete's covering note and the ministry's report, a SCAN with
    no text layer (2.4 MB). It is read through src/pq_scan.pdf_text, in
    Spanish: OCR (Tesseract, on the Mac Mini since X7) when the layer is empty.
  * a reply sent since about 2018 is a covering note with the ministry's own
    reply EMBEDDED as an attached PDF (P.E. 468/18 for S-1801/17: "se adjunta
    como archivo embebido la respuesta emitida por el Ministerio de Educación"):
    the attachments are read too, after the note (attachments()).
  * the Asuntos Entrados list the same replies as they enter ("JEFATURA DE
    GABINETE: Remite respuesta sobre: ... P.E. 138/25.- Ref. S. 372/24.-",
    sitting of 18 March 2026), which is how the link was found; the page is
    the per-pedido route.

THE LINK, by the Senate's own identifiers only: the reply is a row of the
pedido's own page, and the reply's page is reached by that row's ORIGEN, TIPO
and NUMERO; never by title. Only TIPO RP rows are answers; any other row
(a note from Presidencia, a committee's communication) is listed in refs and
not counted.

THE TEXTS. The question is the pedido's "Texto Original" (its own PDF, with a
text layer: "(S-0372/2024) PROYECTO DE COMUNICACIÓN El Senado de la Nación
Vería con agrado que el Poder Ejecutivo ... informe ..."), read only when a
reply exists (the page's extracto otherwise). The answer is every RP reply's
PDF, joined, newest date as `answered` (the row's FECHA, the day the reply
entered the Senate). A reply PDF that cannot be turned into text (OCR not on
this machine, or OCR read nothing) leaves the question ANSWERED with no text
and the reason in refs; pq_answers re-checks an answer with no text after
RECHECK_DAYS, so the words come when they can be read.

THE MINISTRY is the reply's extracto before its first colon ("JEFATURA DE
GABINETE"). THE ASKER is ar_chamber's (the senators named in the Asuntos
Entrados), not linked to ar_members (the stored name is a surname).

UNANSWERED: the page lists no RP row. The Senate prints no due date (the
reglamento sets none for a comunicación), so `due` stays empty.
"""

from __future__ import annotations

import html
import re

from src import pq_answers

FEED = "ar-pq-answers"
SENADO = "https://www.senado.gob.ar"
HOST_THROTTLE_S = 2.0
_URL = re.compile(r"^https://www\.senado\.gob\.ar/parlamentario/comisiones/verExp/[\d.]+/S/[A-Z]+$")
_TABLE = re.compile(r'(?is)<table[^>]*summary="PRESIDENCIA/OFICIALES VARIOS"[^>]*>(.*?)</table>')
_ROW = re.compile(r"(?is)<tr[^>]*>(.*?)</tr>")
_CELL = re.compile(r"(?is)<td[^>]*>(.*?)</td>")
_ORIGINAL = re.compile(r'(?is)id="textoOriginal".*?href="(/parlamentario/parlamentaria/\d+/downloadPdf)"')
_NUMBER = re.compile(r"^\s*(\d+)\s*/\s*(\d{2})\s*$")
_DMY = re.compile(r"^\s*(\d{1,2})-(\d{1,2})-(\d{4})\s*$")
ANSWER_TYPES = ("RP",)


def clean(fragment):
    return " ".join(html.unescape(re.sub(r"(?s)<[^>]+>", " ", fragment or "")).split())


def iso(dmy):
    m = _DMY.match(dmy or "")
    return "{0}-{1:02d}-{2:02d}".format(m.group(3), int(m.group(2)), int(m.group(1))) if m else None


def replies(page):
    """[{'origin', 'type', 'number', 'date'}] from the page's PRESIDENCIA/OFICIALES
    VARIOS table; [] when it has none."""
    m = _TABLE.search(page or "")
    if not m:
        return []
    out = []
    for row in _ROW.findall(m.group(1)):
        cells = [clean(c) for c in _CELL.findall(row)]
        if len(cells) < 4 or not _NUMBER.match(cells[2]):
            continue
        out.append({"origin": cells[0].upper(), "type": cells[1].upper(),
                    "number": cells[2].replace(" ", ""), "date": iso(cells[3])})
    return out


def extracto(page):
    """The expediente's own summary: the fourth cell (N°, Origen, Tipo, Extracto) of
    the table headed "Número de Expediente". The page leaves those cells unclosed
    ("<td>   Poder Ejecutivo Nacional   <td> ..."), so it splits on the openings."""
    m = re.search(r'(?is)<table[^>]*summary="N[^"]*mero de Expediente[^"]*"[^>]*>.*?<tbody[^>]*>(.*?)'
                  r'</tbody>', page or "")
    if not m:
        return None
    cells = [clean(c) for c in re.split(r"(?i)<td[^>]*>", m.group(1))[1:]]
    return cells[3] if len(cells) >= 4 and cells[3] else None


def original_pdf(page):
    m = _ORIGINAL.search(page or "")
    return SENADO + m.group(1) if m else None


def attachments(raw):
    """The PDFs embedded in a PDF, in order. The Jefatura de Gabinete's covering
    note ("se adjunta como archivo embebido la respuesta emitida por el
    Ministerio ...", P.E. 468/18 for S-1801/17) carries the ministry's reply as an
    attached file ("S-1801-17.pdf"); never raises."""
    import io
    try:
        import logging
        import pypdf
        logging.getLogger("pypdf").setLevel(logging.CRITICAL)
        found = pypdf.PdfReader(io.BytesIO(raw)).attachments
    except Exception:                                   # noqa: BLE001
        return []
    out = []
    for name in sorted(found or {}):
        for data in found[name] or []:
            if data and data[:5] == b"%PDF-":
                out.append(data)
    return out


def reply_url(r):
    n, yy = _NUMBER.match(r["number"]).groups()
    return "{0}/parlamentario/comisiones/verExp/{1}.{2}/{3}/{4}".format(
        SENADO, n, yy, r["origin"], r["type"])


def ministry_of(summary):
    head = (summary or "").split(":", 1)
    return head[0].strip().title() if len(head) == 2 and len(head[0]) <= 80 else None


class ArgentinaReader(pq_answers.Reader):
    cc = "ar"
    version = "1"
    table, key_col = "ar_questions", "question_id"
    language = "es"

    def __init__(self, client):
        self.client = client

    def candidates(self, conn):
        return pq_answers.on_ground_rows(
            conn, "SELECT question_id AS key, date, title, text, asker, addressee, url, areas "
                  "FROM ar_questions WHERE COALESCE(kind, '') <> 'jgm-informe'")
        # The Jefe de Gabinete's informes (tools/ar_jgm_informes.py, 13 November
        # 2026) carry their answers in the informe itself and have no Senate page.

    def _page(self, url, slug):
        raw = self.client.get_bytes(url, FEED, slug, archive=False)
        return (raw or b"").decode("utf-8", "replace")

    def _pdf(self, url, slug, ocr=True):
        """(text, method) of a PDF on the Senate's host; raises pq_scan.Unreadable."""
        from src import pq_scan
        raw = self.client.get_bytes(url, FEED, slug, archive=False)
        if not ocr:
            from src import prov_fetch
            raw = pq_scan.ungzip(raw)
            if not raw or raw[:5] != b"%PDF-":
                raise pq_scan.Unreadable("not a PDF")
            return prov_fetch.pdf_text(raw, joiner="\n").strip(), "text"
        parts, methods, why = [], set(), None
        try:
            text, method = pq_scan.pdf_text(raw, "spa")
            parts.append(text)
            methods.add(method)
        except pq_scan.Unreadable as exc:
            # A covering note scanned with no text layer can still carry the
            # ministry's reply as a readable attachment.
            why = exc
        for data in attachments(pq_scan.ungzip(raw)):
            try:
                t, m = pq_scan.pdf_text(data, "spa")
            except pq_scan.Unreadable:
                continue
            parts.append(t)
            methods.add(m)
        if not parts:
            raise why or pq_scan.Unreadable("no text")
        return "\n\n".join(p for p in parts if p), ("ocr" if "ocr" in methods else "text")

    def fetch(self, row):
        key, url = str(row["key"]), row.get("url") or ""
        if not _URL.match(url):
            return pq_answers.unreadable("question {0} has no Senate expediente page stored".format(key),
                                         [key])
        slug = re.sub(r"\W+", "-", key).strip("-")
        page = self._page(url, "exp-" + slug)
        if "Datos del Expediente" not in page:
            return pq_answers.unreadable("the expediente page of {0} has no 'Datos del Expediente' "
                                         "({1})".format(key, url), [key])
        rows = replies(page)
        answers = [r for r in rows if r["type"] in ANSWER_TYPES]
        refs = [key] + ["{0} {1} {2}".format(r["origin"], r["type"], r["number"]) for r in rows]
        base = dict(question_text=extracto(page) or row.get("title"), asker=row.get("asker") or None,
                    language="es")
        if not answers:
            return pq_answers.Answer("unanswered", url=url, refs=refs, **base)
        from src import pq_scan
        q_pdf = original_pdf(page)
        if q_pdf:
            try:
                text, _m = self._pdf(q_pdf, "texto-" + slug, ocr=False)
                if pq_scan.substantive(text):
                    base["question_text"] = text
            except Exception:                           # noqa: BLE001 - the extracto stands
                pass
        texts, ministries, last_url = [], [], None
        for r in answers:
            rurl = reply_url(r)
            rslug = "respuesta-{0}-{1}".format(r["origin"].lower(), r["number"].replace("/", "-"))
            rpage = self._page(rurl, rslug)
            ministry = ministry_of(extracto(rpage))
            if ministry and ministry not in ministries:
                ministries.append(ministry)
            pdf = original_pdf(rpage)
            if not pdf:
                refs.append("{0} {1}: no reply PDF on its page".format(r["origin"], r["number"]))
                continue
            try:
                text, method = self._pdf(pdf, rslug + "-pdf")
            except pq_scan.Unreadable as exc:
                refs.append("{0} {1}: reply PDF unread ({2})".format(r["origin"], r["number"],
                                                                     str(exc)[:120]))
                last_url = last_url or pdf
                continue
            texts.append(text)
            last_url = pdf
            refs.append(pdf + (" ocr:tesseract" if method == "ocr" else ""))
        answered = max([r["date"] for r in answers if r["date"]] or [None])
        return pq_answers.Answer("answered", answer_text="\n\n".join(texts) or None, answered=answered,
                                 ministry="; ".join(ministries) or None, url=last_url or url,
                                 refs=refs, **base)


def make_reader(client):
    if hasattr(client, "set_host_throttle"):
        client.set_host_throttle("www.senado.gob.ar", HOST_THROTTLE_S)
    return ArgentinaReader(client)
