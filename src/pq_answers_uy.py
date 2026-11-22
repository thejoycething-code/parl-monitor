"""Uruguay: the executive's reply to a Cámara de Representantes pedido de
informes (23 October 2026: Chris, "source the data where we are short").

src/pq_answers.py is the design; this is the Cámara's source and identifiers.

THE GAP. uy_questions (tools/uy_rollcalls.py, the Cámara's open data
DApedidosInformes.json) keeps every pedido de informes (Constitución art.
118) with its Estado (CONTESTADO, SIN CONTESTAR, VENCIDO, NO ENTREGADO) and
the PDF links to the request and the answer, but nothing read the answer:
the questions page showed every pedido as unanswered (51 of the 63 on our
ground were CONTESTADO on 23 October 2026, 45 with an answer PDF).

THE SOURCE. The answer PDF the open data links for that pedido
(`url_respuesta`, https://documentos.diputados.gub.uy/docs/L50/Original/
<n>.pdf), through the guarded client (the host's robots.txt answers 404:
nothing disallowed, 23 October 2026). The PDFs are the scanned reply with a
text layer: the answering office's covering letter ("Montevideo, 18 de
agosto de 2026 ... cumplo en responder al pedido de informes formulado por
...") and its report.

THE LINK is the open data's own: the row's url_respuesta, no title match.
THE STATUS is the open data's Estado: CONTESTADO is answered (with the text
when the PDF is linked and readable, else answered with no text); SIN
CONTESTAR and NO ENTREGADO unanswered; VENCIDO unanswered past its legal
term (the term is not printed as a date, so `due` stays empty and the note
says so).

THE DATE is the reply's own, the first "Montevideo, <d> de <mes> de <yyyy>"
of the PDF; none legible: no date. THE MINISTRY is the row's Organismo, the
ASKER its Autores.
"""

from __future__ import annotations

import re

from src import pq_answers

FEED = "uy-pq-answers"
HOST = "https://documentos.diputados.gub.uy/"
HOST_THROTTLE_S = 3.0
MONTHS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7,
          "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
_DATE = re.compile(r"(?i)Montevideo,?\s*(\d{1,2})\s+de\s+([a-záéíóú]+)\s+(?:de|del)\s+(\d{4})")
ANSWERED = ("CONTESTADO",)
UNANSWERED = ("SIN CONTESTAR", "NO ENTREGADO", "VENCIDO")


def reply_date(text):
    m = _DATE.search(text or "")
    if not m:
        return None
    month = MONTHS.get(m.group(2).lower().replace("í", "i").replace("é", "e"))
    if not month:
        return None
    return "{0}-{1:02d}-{2:02d}".format(int(m.group(3)), month, int(m.group(1)))


def words(text):
    return len(re.findall(r"[A-Za-zÁÉÍÓÚÑáéíóúñ]{3,}", text or ""))


class UruguayReader(pq_answers.Reader):
    cc = "uy"
    version = "1"
    table, key_col = "uy_questions", "question_key"
    language = "es"

    def __init__(self, client):
        self.client = client

    def taxonomy(self):
        from src import courts
        from src import chamber_store as cs
        return [courts.load_taxonomy(self.cc)], cs.empty_watchlist(), None

    def candidates(self, conn):
        return [dict(r, key=r["question_key"], title=r.get("tema")) for r in pq_answers.on_ground_rows(
            conn, "SELECT question_key, date, tema, organismo, autores, estado, url_oficio, url_respuesta, "
                  "areas FROM uy_questions")]

    def fetch(self, row):
        key = str(row["key"])
        refs = [key]
        estado = (row.get("estado") or "").strip().upper()
        base = dict(question_text=row.get("tema"), ministry=row.get("organismo") or None,
                    asker=row.get("autores") or None, language="es")
        if estado in UNANSWERED or not estado:
            return pq_answers.Answer("unanswered", url=row.get("url_oficio"), refs=refs, **base)
        if estado not in ANSWERED:
            return pq_answers.unreadable("unknown Estado {0!r}".format(estado), refs)
        url = row.get("url_respuesta")
        if not url:
            return pq_answers.Answer("answered", url=row.get("url_oficio"), refs=refs + ["no answer PDF linked"],
                                     **base)
        if not url.startswith(HOST):
            return pq_answers.unreadable("answer file not on the Cámara's host: {0}".format(url), refs)
        data = self.client.get_bytes(url, FEED, "respuesta-" + re.sub(r"\W+", "-", key).strip("-"),
                                     archive=False)
        if not data or not data[:5].startswith(b"%PDF"):
            return pq_answers.unreadable("the answer file is not a PDF ({0})".format(url), refs)
        from src.prov_fetch import pdf_text
        try:
            text = pdf_text(data, joiner="\n")
        except Exception as exc:                        # noqa: BLE001 - prov_fetch.Unreadable
            return pq_answers.unreadable("{0}: {1}".format(url, str(exc)[:120]), refs)
        text = text.replace("\n=====PAGE\n", "\n").strip()
        if words(text) < 40:
            return pq_answers.unreadable("the answer PDF has no text layer ({0}; no OCR here)".format(url), refs)
        return pq_answers.Answer("answered", answer_text=text, answered=reply_date(text), url=url,
                                 refs=refs + [url], **base)


def make_reader(client):
    if hasattr(client, "set_host_throttle"):
        client.set_host_throttle("documentos.diputados.gub.uy", HOST_THROTTLE_S)
    return UruguayReader(client)
