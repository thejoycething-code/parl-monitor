"""Spain: the Government's answer to a written question (pregunta al Gobierno
con respuesta escrita, expediente 184/...) (23 October 2026: Chris, 'Do
whatever else is possible for parity').

src/pq_answers.py is the design; this is the Congreso's source and identifiers.

THE QUESTIONS are tools/es_history.py's (es_hist_questions): the XV
legislature's written questions read from the Congreso's own search, kept on
our ground by their titles, keyed '<legislature>/<expediente>' ('XV/184/041880').

THE SOURCE. Each question's own record page on www.congreso.es (the
iniciativas portlet in mostrarDetalle mode, by legislature and expediente;
robots.txt allows it and the PDFs below, asked through the guard, paced at
ES_PACE_S, 3 s, a request). The page carries:

  * "Documentos": the question as registered ("Pregunta") and the
    Government's reply as registered ("Contestación"), each a PDF under
    /l15p/ named by its registry number (e_0128484_n_000.pdf is núm. reg.
    128484);
  * "Boletines": the BOCG Serie D issues that published the question
    ("Iniciativa") and the answer ("Contestación del Gobierno"), with their
    number and date (D-596 of 5 October 2026);
  * "Resultado tramitación" and the stages followed ("Gobierno Contestación
    desde 28/07/2026 hasta 23/09/2026").

THE LINK, by the Congreso's own identifiers only: the record page is the
question's expediente; the answer is the record's own "Contestación" document,
which is the text the BOCG Serie D issue lists for that expediente ("184/041880
Autor: Gobierno ... (núm. reg. 128484) ... Texto"). The Serie D issue itself
(a 2 MB PDF of several hundred answers) is not downloaded: its number, date
and link are kept in refs and url, the answer's words are read from the
registered document it points at. Never matched by title.

THE TEXTS are the PDFs, through pypdf: the "Pregunta" (the question as asked;
else the stored title) and the "Contestación" (the Secretaría de Estado de
Relaciones con las Cortes' cover, then "RESPUESTA:" and the reply, dated
"Madrid, 23 de septiembre de 2026"); the reply is kept from "RESPUESTA:" on.
A reply PDF with no text layer is unreadable, never 'unanswered'.

STATUS. A "Contestación" document: answered (several, as an answer and its
supplement, joined; the reply's own date, else the end of the Government's
stage, else the bulletin's date). None yet: unanswered (the Congreso
publishes no due date). Withdrawn ("Retirad..." in the result): withdrawn.
A question the record shows concluded with no reply document is answered
without words (the BOCG has it; a re-check reads it again next run).

THE ASKER is the record's authors as printed ('Cavacasillas Rodríguez, Antonio
(GP)'), asker_id the first author's name without the group, which is the key
of es_members (legislature, name). Measured on 23 October 2026: 184/041880
(presented 14 July 2026) answered 23 September, published in D-596.
"""

from __future__ import annotations

import html as _html
import io
import re

from src import pq_answers

FEED = "es-pq-answers"
HOST = "https://www.congreso.es"
RECORD = (HOST + "/es/busqueda-de-iniciativas?p_p_id=iniciativas&p_p_lifecycle=0&p_p_state=normal"
          "&p_p_mode=view&_iniciativas_mode=mostrarDetalle&_iniciativas_legislatura={0}"
          "&_iniciativas_id={1}")
ES_PACE_S = 3.0
MONTHS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7,
          "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11,
          "diciembre": 12}


def record_url(legislature, expediente):
    return RECORD.format(legislature, (expediente or "").replace("/", "%2F"))


def _text(fragment):
    t = re.sub(r"<[^>]+>", " ", fragment or "")
    return " ".join(_html.unescape(t).split())


def _abs(href):
    href = _html.unescape(href or "").strip()
    return href if href.startswith("http") else HOST + (href if href.startswith("/") else "/" + href)


def iso(dmy):
    m = re.match(r"\s*(\d{1,2})/(\d{1,2})/(\d{4})", dmy or "")
    return "{0}-{1:02d}-{2:02d}".format(m.group(3), int(m.group(2)), int(m.group(1))) if m else None


def _section(page, heading):
    """The HTML after an <h3> whose text starts with `heading`, up to the next <h3>."""
    m = re.search(r"<h3>\s*" + heading + r".*?</h3>(.*?)(?=<h3>|<script|$)", page, re.S | re.I)
    return m.group(1) if m else ""


def parse_record(page):
    """{documents: [(label, url)], bulletins: [{number, date, label, url}],
    result, stages, authors: [str]} from a record page; {} when the page is
    not a record (no 'Documentos', 'Boletines' or 'Resultado')."""
    page = page or ""
    docs = [(_text(lab), _abs(href)) for href, lab in re.findall(
        r'<a\s+href="([^"]+)"[^>]*>(.*?)</a>', _section(page, "Documentos"), re.S)]
    bulletins = []
    for li in re.findall(r"<li>(.*?)</li>", _section(page, "Boletines"), re.S):
        head = re.search(r"N[úu]m\.\s*(D-\d+)\s+de\s+(\d{1,2}/\d{1,2}/\d{4})(.*?)</div>", li, re.S)
        pdf = re.search(r'href="([^"]+\.PDF)"', li, re.I)
        if head:
            bulletins.append({"number": head.group(1), "date": iso(head.group(2)),
                              "label": _text(head.group(3)), "url": _abs(pdf.group(1)) if pdf else None})
    result = _text(_section(page, "Resultado tramitaci"))
    stages = _text(_section(page, "Tramitaci[oó]n seguida"))
    authors = [_text(a) for a in re.findall(r"<li>\s*<a[^>]*>(.*?)</a>", _section(page, "Autor"), re.S)]
    if not (docs or bulletins or result):
        return {}
    return {"documents": docs, "bulletins": bulletins, "result": result, "stages": stages,
            "authors": [a for a in authors if a]}


def government_stage_end(stages):
    """The end of the Government's stage ('Gobierno Contestación desde .. hasta 23/09/2026')."""
    m = re.search(r"Gobierno\s+Contestaci[oó]n\s+desde\s+\d{1,2}/\d{1,2}/\d{4}\s+hasta\s+(\d{1,2}/\d{1,2}/\d{4})",
                  stages or "")
    return iso(m.group(1)) if m else None


def reply_date(text):
    """The date the reply is signed, 'Madrid, 23 de septiembre de 2026' (the last one)."""
    got = re.findall(r"Madrid,\s*(\d{1,2})\s+de\s+([a-zé]+)\s+de\s+(\d{4})", text or "", re.I)
    for d, mon, y in reversed(got):
        m = MONTHS.get(mon.lower())
        if m:
            return "{0}-{1:02d}-{2:02d}".format(y, m, int(d))
    return None


def reply_body(text):
    """The reply from 'RESPUESTA:' on (the cover and the question's heading
    dropped), and its 'Madrid, <date>' line kept; the whole text when the
    heading is not there."""
    text = re.sub(r"[ \t]+\n", "\n", text or "").strip()
    m = re.search(r"\bRESPUESTA\s*:\s*", text)
    return text[m.end():].strip() if m else text


def question_body(text):
    """The question PDF from its 'TEXTO' / 'PREGUNTA' heading on, when there is one."""
    text = re.sub(r"[ \t]+\n", "\n", text or "").strip()
    m = re.search(r"\b(?:TEXTO|PREGUNTAS?)\s*:\s*", text)
    return text[m.end():].strip() if m else text


def asker_key(author):
    """'Cavacasillas Rodríguez, Antonio (GP)' -> 'Cavacasillas Rodríguez, Antonio' (es_members.name)."""
    return re.sub(r"\s*\([^)]*\)\s*$", "", author or "").strip() or None


def pdf_text(data):
    """The words of a PDF, or '' (never raises)."""
    try:
        import logging
        import pypdf
        logging.getLogger("pypdf").setLevel(logging.CRITICAL)
        reader = pypdf.PdfReader(io.BytesIO(data))
        text = "\n".join((p.extract_text() or "") for p in reader.pages)
    except Exception:                                   # noqa: BLE001
        return ""
    return re.sub(r"\n{3,}", "\n\n", text).strip()


class SpainReader(pq_answers.Reader):
    cc = "es"
    version = "1"
    table = "es_hist_questions"
    key_col = "question_key"
    member_table = "es_members"
    member_key = "name"
    language = "es"

    def __init__(self, client):
        self.client = client

    def candidates(self, conn):
        return [dict(r, key=r["question_key"])
                for r in pq_answers.on_ground_rows(
                    conn, "SELECT question_key, legislature, expediente, date, title, asker, status, "
                          "areas FROM es_hist_questions")]

    def _get(self, url, slug):
        return self.client.get_text(url, FEED, slug)

    def _pdf(self, url, slug):
        data = self.client.get_bytes(url, FEED, slug, archive=False)
        if not data or not data[:5].startswith(b"%PDF"):
            raise ValueError("not a PDF")
        return pdf_text(data)

    def fetch(self, row):
        key = str(row["key"])
        leg, exp = row.get("legislature"), row.get("expediente")
        if not (leg and exp):
            return pq_answers.unreadable("no legislature or expediente for {0}".format(key), [key])
        url = record_url(leg, exp)
        slug = "record-{0}-{1}".format(leg, exp.replace("/", "-"))
        rec = parse_record(self._get(url, slug))
        if not rec:
            return pq_answers.unreadable("the record page of {0} {1} carried no record".format(leg, exp), [key])
        refs = [key] + ["BOCG {0} ({1}): {2}".format(b["number"], b["date"], b["label"])
                        for b in rec["bulletins"]]
        authors = rec["authors"] or [a for a in re.split(r"\s*<br\s*/?>\s*", row.get("asker") or "") if a]
        question = row.get("title")
        q_docs = [u for lab, u in rec["documents"] if lab.lower().startswith("pregunta")]
        if q_docs:
            try:
                question = question_body(self._pdf(q_docs[0], slug + "-pregunta")) or question
            except Exception:                           # noqa: BLE001 - the title stands
                pass
        base = dict(question_text=question, asker="; ".join(authors) or None,
                    asker_id=asker_key(authors[0]) if authors else None, ministry="Gobierno",
                    language="es")
        replies = [u for lab, u in rec["documents"] if lab.lower().startswith("contestaci")]
        answer_bulletins = [b for b in rec["bulletins"] if "contestaci" in b["label"].lower()]
        refs += [u.rsplit("/", 1)[-1] for u in replies]
        bulletin_url = answer_bulletins[-1]["url"] if answer_bulletins else None
        if "retirad" in (rec["result"] or "").lower() and not replies:
            return pq_answers.Answer("withdrawn", url=url, refs=refs, **base)
        if not replies:
            if answer_bulletins:
                return pq_answers.Answer("answered", answered=government_stage_end(rec["stages"])
                                         or answer_bulletins[-1]["date"], url=bulletin_url or url,
                                         refs=refs, **base)
            return pq_answers.Answer("unanswered", url=url, refs=refs, **base)
        texts, dates = [], []
        for i, u in enumerate(replies):
            raw = self._pdf(u, "{0}-contestacion-{1}".format(slug, i))
            if not raw:
                return pq_answers.unreadable("the reply PDF gave no text ({0})".format(u), refs)
            texts.append(reply_body(raw))
            dates.append(reply_date(raw))
        answered = max([d for d in dates if d] or [None]) or government_stage_end(rec["stages"]) or (
            answer_bulletins[-1]["date"] if answer_bulletins else None)
        return pq_answers.Answer("answered", answer_text="\n\n".join(texts), answered=answered,
                                 url=replies[-1], refs=refs, **base)


def make_reader(client):
    if client is not None and hasattr(client, "set_host_throttle"):
        client.set_host_throttle("www.congreso.es", ES_PACE_S)
    return SpainReader(client)
