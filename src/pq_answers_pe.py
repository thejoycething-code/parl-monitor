"""Peru: the sector's answer to a pedido de información (20 October 2026, branch gaps-latam).

src/pq_answers.py is the design; this is the Congreso's source and identifiers.

THE QUESTIONS are tools/pe_questions.py's (pe_questions): both chambers'
written requests for information, art. 96 of the Constitution, classified on
the request's sumilla and the body asked.

THE SOURCE. The Congreso's Sistema de gestión de pedidos de información, the
JSON service of its public viewer (api.congreso.gob.pe/visor-pedidos-
informacion-service/reporte-web; robots.txt 404, no rules; asked through the
guard):

    GET <API>/pedidos-<diputado|senador>-web-documentos/<pedidoId>
        every document on the request: "Oficio de Pedido Diputado" (the
        request), "Oficio Reiterativo de Pedido ..." (the Mesa's reminder),
        "Oficio de Respuesta del Sector ..." and "Cargo de Respuesta al
        Congresista" (the answer), each with its number, dates (the request's
        fechaVencimiento: the due date) and `archivos`, a file uuid;
    GET <API>/<uuid>/download    the PDF.

THE LINK, by the system's own identifiers only: the stored row's pedidoId
lists the request's documents; an answer is a document of an answer type on
that list (its own oficio number in refs, e.g. "D001565-2026-MIDAGRI-SG"),
never matched by title. Several answers (two ministries asked in one
request, or an answer and a later supplement) are joined, newest date as
`answered`.

THE TEXTS are the PDFs, through pypdf: the request's oficio (the question
as sent; else the stored sumilla) and the answer(s). An answer PDF with no
text layer is unreadable, never 'unanswered'. A document 'migracion' (the
2021-2024 register) points at pedidos.congreso.gob.pe, which no longer
resolves: unreadable, with that reason.

UNANSWERED: no answer document; the due date is the latest fechaVencimiento
of the request and its reminders, as the system records it. Measured on
20 October 2026: 1 of 18 sampled requests presented 12 August to 10
September had an answer document (00058/2026, answered 24 September).

THE ASKER is the stored author (the main author; a committee's request names
its chair, and the origin says 'Comisión'), asker_id the pe_members key the
collector resolved.
"""

from __future__ import annotations

import io
import json
import re

from src import pq_answers

FEED = "pe-pq-answers"
API = "https://api.congreso.gob.pe/visor-pedidos-informacion-service/reporte-web"
KIND = {"diputados": "diputado", "senado": "senador", "congreso": ""}   # '' : the 2021-2026 Congress


def iso(dmy):
    m = re.match(r"\s*(\d{1,2})/(\d{1,2})/(\d{4})", dmy or "")
    return "{0}-{1:02d}-{2:02d}".format(m.group(3), int(m.group(2)), int(m.group(1))) if m else None


def files_of(d):
    """A document row's PDF URLs; a migrated row's dead host is marked."""
    files = (d.get("archivos") or "").strip()
    if not files:
        return []
    if (d.get("origen") or "").strip().lower() == "migracion":
        return ["migracion:" + files]
    return ["{0}/{1}/download".format(API, u.strip()) for u in files.split(",") if u.strip()]


def documents(reply):
    """{request, reminders, answers}: document dicts (type, number, date, due, urls)."""
    out = {"request": [], "reminders": [], "answers": []}
    for r in (reply or {}).get("result") or []:
        t = (r.get("tipoDocumento") or "").strip()
        item = {"type": t, "number": " ".join((r.get("numeroDocumento") or "").split()) or None,
                "date": iso(r.get("fechaDocumento")), "due": iso(r.get("fechaVencimiento")),
                "urls": files_of(r)}
        if "respuesta" in t.lower():
            out["answers"].append(item)
        elif "reiterativ" in t.lower():
            out["reminders"].append(item)
        else:
            out["request"].append(item)
    return out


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


class PeruReader(pq_answers.Reader):
    cc = "pe"
    version = "1"
    table = "pe_questions"
    key_col = "question_key"
    member_table = "pe_members"
    member_key = "member_key"
    language = "es"

    def __init__(self, client):
        self.client = client

    def taxonomy(self):
        from src import courts
        from src import chamber_store as cs
        return [courts.load_taxonomy(self.cc)], cs.empty_watchlist(), None

    def candidates(self, conn):
        return [dict(r, key=r["question_key"], title=r.get("summary"),
                     date=r.get("date") or "{0}-01-01".format(r.get("year") or "2026"))
                for r in pq_answers.on_ground_rows(
                    conn, "SELECT question_key, chamber, source_id, date, year, due, summary, addressee, "
                          "areas, askers, asker_keys, origin FROM pe_questions")]

    def _pdf(self, url, slug):
        data = self.client.get_bytes(url, FEED, slug, archive=False)
        if not data or not data[:5].startswith(b"%PDF"):
            raise ValueError("not a PDF")
        return pdf_text(data)

    def fetch(self, row):
        key = str(row["key"])
        kind = KIND.get(row.get("chamber"))
        if kind is None or not row.get("source_id"):
            return pq_answers.unreadable("no pedidoId for {0}".format(key), [key])
        refs = [key, "pedidoId {0}".format(row["source_id"])]
        reply = self.client.get_json("{0}/{1}-web-documentos/{2}".format(
            API, "pedidos-" + kind if kind else "pedidos", row["source_id"]),
                                     FEED, "docs-{0}".format(row["source_id"]))
        docs = documents(reply)
        if not (docs["request"] or docs["answers"]):
            return pq_answers.Answer("none", refs=refs)
        refs += [d["number"] for d in docs["request"] + docs["reminders"] + docs["answers"] if d["number"]]
        try:
            askers = [a for a in json.loads(row.get("askers") or "[]") if a]
            keys = [k for k in json.loads(row.get("asker_keys") or "[]") if k]
        except (TypeError, ValueError):
            askers, keys = [], []
        question = row.get("summary")
        q_urls = [u for d in docs["request"] for u in d["urls"] if not u.startswith("migracion:")]
        if q_urls:
            try:
                question = self._pdf(q_urls[0], "oficio-{0}".format(row["source_id"])) or question
            except Exception:                           # noqa: BLE001 - the sumilla stands
                pass
        due = max([d["due"] for d in docs["request"] + docs["reminders"] if d["due"]] or [None])
        base = dict(question_text=question, asker="; ".join(askers) or None,
                    asker_id=keys[0] if keys else None, ministry=row.get("addressee"), language="es")
        if not docs["answers"]:
            return pq_answers.Answer("unanswered", due=due or row.get("due"), url=q_urls[0] if q_urls else None,
                                     refs=refs, **base)
        texts, urls = [], []
        for i, a in enumerate(docs["answers"]):
            for u in a["urls"]:
                if u.startswith("migracion:"):
                    return pq_answers.unreadable("the answer {0} sits on pedidos.congreso.gob.pe, which no "
                                                 "longer resolves".format(a["number"] or u[10:]), refs)
                text = self._pdf(u, "respuesta-{0}-{1}".format(row["source_id"], i))
                if not text:
                    return pq_answers.unreadable("the answer PDF gave no text ({0})".format(u), refs)
                texts.append(text)
                urls.append(u)
        if not texts:
            return pq_answers.Answer("answered", answered=max([a["date"] for a in docs["answers"] if a["date"]]
                                                              or [None]), refs=refs, **base)
        return pq_answers.Answer("answered", answer_text="\n\n".join(texts),
                                 answered=max([a["date"] for a in docs["answers"] if a["date"]] or [None]),
                                 url=urls[-1], refs=refs, **base)


def make_reader(client):
    return PeruReader(client)
