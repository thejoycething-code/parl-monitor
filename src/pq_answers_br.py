"""Brazil: the minister's reply to a Câmara request for information (19 October 2026).

src/pq_answers.py is the design; this is the Câmara dos Deputados' source
and identifiers.

THE GAP. A deputy's written question to a minister is a Requerimento de
Informação (RIC). tools/br_chamber.py stores the ones on our ground in
br_questions, keyed 'RIC <numero>/<ano>', classified on the ementa alone,
with `answered` 'untracked': whether the minister replied, and what he
said, was never read.

THE SOURCE. The Câmara's documented open-data API
(dadosabertos.camara.leg.br/api/v2, keyless, in robots_guard.DOCUMENTED_APIS,
the source the collector and tools/br_rollcalls.py read), and the Câmara's
own document server for the PDFs the API links
(www.camara.leg.br/proposicoesWeb/prop_mostrarintegra?codteor=N, asked of
robots.txt through the guard like any other page):

    /proposicoes/<id>                the request: urlInteiroTeor, its PDF
    /proposicoes/<id>/autores        the signatories, with the deputy's id
    /proposicoes/<id>/tramitacoes    every step, each with its own document

THE LINK, by the Câmara's own identifiers only: the proposição id from the
stored row's URL (fichadetramitacao?idProposicao=<id>), checked against the
record's own siglaTipo/numero/ano before anything is read; then the
request's tramitações. The reply is the step "Recebimento de Resposta"
(codTipoTramitacao 162: "Recebimento de resposta conforme Ofício nº
730/2026/ASPAR/MS, de 2026, do Ministério da Saúde."), whose `url` is the
minister's Ofício as received. One Ofício often answers several requests
(the Ministry of Health's 730/2026 answers fifteen RICs from one deputy):
it is linked to each because each request's own tramitação lists it, never
because of what the Ofício says. Measured on 30 RICs presented 1 to 5
September 2025: every one had exactly one step 162 with a document.

THE DUE DATE, as the Câmara records it: the step "Abertura de Prazo"
(code 350, "Prazo para Resposta Externas (de 25/06/2026 a 24/07/2026)")
gives the last day; this is the Constitution's thirty days (art. 50 para.
2) counted by the Câmara from the sending. Where that step is missing but
the request was sent ("Remessa a Ministério", code 138), the due date is the
sending date plus 30 days, derived here. A request not yet sent (still with
the Mesa) is unanswered with no due date. A request withdrawn by its author
("Retirada" in the step) before any reply is 'withdrawn'; one archived
without ever being sent (refused by the Mesa) has nothing to answer and is
'none' (the edition says nothing more than the collector did).

THE TEXTS are the PDFs, through pypdf (already pinned for Germany, Peru
and Canada; src/de_btp.py). The Câmara's stamp lines (the signature check
URL, "Apresentação: ...", the barcode code) are cut. A reply received under
seal has no document in the tramitação: it is answered, with no text. A PDF
that gives no text (a scan) is unreadable, with the reason, never
'unanswered'. answered_by is the electronic signature line Brazil's SEI
prints on every Ofício ("Documento assinado eletronicamente por <Nome>,
Ministro de Estado da Saúde, em 24/07/2026", the civil-name clause cut),
else none. The letter's head (letterhead, the First Secretary's address,
the "Referência" list of RIC numbers) is cut: the stored answer starts at
the salutation ("Senhor Primeiro-Secretário,"), so the key line falls in
what the minister wrote; a reply with no salutation is kept whole.

THE ASKER is every signatory as printed, joined by '; '; asker_id the first
signatory's 'camara-<id>', br_members' member_key.
"""

from __future__ import annotations

import datetime
import io
import re

from src import pq_answers

API = "https://dadosabertos.camara.leg.br/api/v2"
FEED = "br-pq-answers"
PAGE_URL = "https://www.camara.leg.br/proposicoesWeb/fichadetramitacao?idProposicao={0}"
DUE_DAYS = 30                          # Constitution art. 50 para. 2

REPLY = "162"                          # Recebimento de Resposta
DEADLINE = "350"                       # Abertura de Prazo
SENT = "138"                           # Remessa a Ministério

_ID = re.compile(r"idProposicao=(\d+)")
_KEY = re.compile(r"^RIC\s+(\d+)/(\d{4})$")
_PRAZO = re.compile(r"\bde\s+(\d{2})/(\d{2})/(\d{4})\s+a\s+(\d{2})/(\d{2})/(\d{4})")
# "... conforme Ofício nº 730/2026/ASPAR/MS, de 2026, do Ministério da Saúde."
_FROM = re.compile(r",\s+d[oa]s?\s+((?:Minist|Secretar|Gabinete|Casa Civil|Controlador|Advoca|"
                   r"Comando|Banco|Presid)[^.;]*)", re.I)
_OFICIO = re.compile(r"Of[íi]cio\s+(?:n[º°o.]*\s*)?([\w./ -]{3,60}?)(?:,|\s+do\b|\s+da\b|$)", re.I)
_SIGNED = re.compile(r"assinado\s+eletronicamente\s+por\s+([^,\n]{5,90}?)"
                     r"(?:\s+registrad[oa](?:\(a\))?\s+civilmente\s+como\s+[^,]{3,90})?,\s*"
                     r"((?:Ministr[oa]|Secret[áa]ri[oa]|Chefe|Advogad[oa]|Controlador|"
                     r"Presidente|Comandante)[^,\n]{0,120})", re.I)
# The letter's salutation: the answer starts here, the letterhead, the
# addressee's block and the references above it are not the answer.
SALUTATION = re.compile(r"^\s*(?:Senhor|Senhora|Excelent[íi]ssim[oa]|Exm[oa]\.?|Prezad[oa])"
                        r"[^\n.]{0,80},\s*$", re.M)
# The Câmara's stamp on every page of a document it holds.
_STAMP = re.compile(r"^\s*(?:\*CD\d+\*.*|Apresenta[çc][ãa]o:\s*\d{2}/\d{2}/\d{4}.*|"
                    r"Assinado eletronicamente pelo\(a\).*|Para verificar a assinatura.*|"
                    r".*infoleg-autenticidade-assinatura.*|Autenticado eletronicamente.*)$", re.I)
# A word broken at a line end is rejoined; a hyphen before a clitic pronoun
# ("encarrega-\nme", "sirvo-\nme") is Portuguese spelling and is kept.
_CLITIC = re.compile(r"([a-zà-ÿ])-\s*\n\s*((?:me|te|se|lhes?|nos|vos|[ln]?[oa]s?)\b)")
_HYPHEN = re.compile(r"([a-zà-ÿ])-\n([a-zà-ÿ])")


# A PDF over BIG_PDF bytes is archived only when it gives under MIN_TEXT
# characters of text, or more than the store keeps (pq_answers.TEXT_CHARS:
# the stored text is then cut), see _pdf.
BIG_PDF = 5 * 1000 * 1000
MIN_TEXT = 1000
MIN_SCAN = 80               # fewer characters than this in the whole PDF: pictures of pages, read by OCR


def pdf_text(data):
    """The words of a PDF, or '' (never raises). pypdf, as src/de_btp.py."""
    try:
        import logging
        import pypdf
        logging.getLogger("pypdf").setLevel(logging.CRITICAL)
        reader = pypdf.PdfReader(io.BytesIO(data))
        text = "\n".join((p.extract_text() or "") for p in reader.pages)
    except Exception:                                   # noqa: BLE001 - '' is the failure
        return ""
    return _HYPHEN.sub(r"\1\2", _CLITIC.sub(r"\1-\2", text))


def clean(text):
    """A Câmara-held document's text with the stamp lines cut, lines kept."""
    lines = [ln.rstrip() for ln in (text or "").splitlines() if not _STAMP.match(ln)]
    out = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", out).strip()


def letter_body(text):
    """The reply from its salutation ('Senhor Primeiro-Secretário,') on;
    the whole text when there is none (a note, a table)."""
    m = SALUTATION.search(text or "")
    return text[m.start():].strip() if m and m.start() < 3000 else text


def iso_br(d, m, y):
    return "{0}-{1}-{2}".format(y, m, d)


def proposicao_id(row):
    m = _ID.search(row.get("url") or "")
    return int(m.group(1)) if m else None


def ministry_of(despacho):
    """'Ministério da Saúde' from the reply step's despacho, or None."""
    m = _FROM.search(despacho or "")
    return " ".join(m.group(1).split()).rstrip(" .") if m else None


def oficio_of(despacho):
    m = _OFICIO.search(despacho or "")
    return "Ofício nº " + " ".join(m.group(1).split()) if m else None


def signed_by(text):
    """'<Nome>, <cargo>' from the SEI electronic signature line, or None."""
    m = _SIGNED.search(" ".join((text or "").split(" ")))
    if not m:
        return None
    name = " ".join(m.group(1).split())
    role = " ".join(m.group(2).split())
    return "{0}, {1}".format(name, role)[:160]


def steps(tram):
    """The tramitações in order: by date, then the Câmara's sequence."""
    return sorted(tram or [], key=lambda t: ((t.get("dataHora") or ""), t.get("sequencia") or 0))


def read_steps(tram):
    """What the tramitações say: {'replies': [step], 'due': iso, 'sent': iso,
    'withdrawn': bool, 'archived': bool}."""
    out = {"replies": [], "due": None, "sent": None, "withdrawn": False, "archived": False}
    for t in steps(tram):
        code = str(t.get("codTipoTramitacao") or "")
        desc = (t.get("descricaoTramitacao") or "")
        desp = t.get("despacho") or ""
        day = (t.get("dataHora") or "")[:10] or None
        if code == REPLY or desc.lower().startswith("recebimento de resposta"):
            out["replies"].append(t)
        elif code == DEADLINE:
            m = _PRAZO.search(desp)
            if m:
                out["due"] = iso_br(m.group(4), m.group(5), m.group(6))
        elif code == SENT or desc.lower().startswith("remessa a minist"):
            out["sent"] = out["sent"] or day
        if re.search(r"\bretirad[ao]\b", desc + " " + desp, re.I) and not out["replies"]:
            out["withdrawn"] = True
        if desc.lower().startswith("arquivamento"):
            out["archived"] = True
    if not out["due"] and out["sent"]:
        out["due"] = (datetime.date.fromisoformat(out["sent"]) +
                      datetime.timedelta(days=DUE_DAYS)).isoformat()
    return out


class BrazilReader(pq_answers.Reader):
    cc = "br"
    version = "2"
    table = "br_questions"
    key_col = "question_id"
    member_table = "br_members"
    member_key = "member_key"
    language = "pt"

    def __init__(self, client):
        self.client = client

    def candidates(self, conn):
        return [dict(r, key=r["question_id"]) for r in pq_answers.on_ground_rows(
            conn, "SELECT question_id, date, title, areas, url, asker, addressee "
                  "FROM br_questions WHERE question_id LIKE 'RIC %'")]

    def _json(self, path, slug):
        return (self.client.get_json(API + path, FEED, slug) or {}).get("dados")

    def _pdf(self, url, slug, before=0):
        """The PDF's text. Archived as always, except a big PDF whose text we
        read (12 November 2026, Chris: "If we're storing the Brazil text, you
        can delete the RAW files once the text is stored"): reply letters
        reach 76 MB as page scans, 594 MB of the archive in 48 files. A scan
        that gives little or no text, or more than the store keeps, is still
        archived whole, since it is then our only full copy; the store keeps
        every answer's link to the original. `before` is the text already
        read for the same answer: several replies that only TOGETHER pass
        the store's limit are archived too, since the stored answer is cut."""
        data = self.client.get_bytes(url, FEED, slug, archive=False)
        try:
            if not data or not data[:5].startswith(b"%PDF"):
                raise ValueError("not a PDF")
            text = pdf_text(data)
        except Exception:
            if data:
                self.client.archive(data, FEED, slug)
            raise
        n = len((text or "").strip())
        if len(data) <= BIG_PDF or n < MIN_TEXT or before + n >= pq_answers.TEXT_CHARS:
            self.client.archive(data, FEED, slug)
        if n < MIN_SCAN:
            from src import ocr
            scanned = ocr.scan_text(data, "por")
            if len(scanned) > n:
                self.by_ocr = True
                return scanned
        return text

    def fetch(self, row):
        key = str(row["key"])
        pid = proposicao_id(row)
        km = _KEY.match(key)
        if not pid or not km:
            return pq_answers.unreadable("no Câmara id for {0}".format(key), [key])
        refs = [key, "camara:{0}".format(pid)]
        self.by_ocr = False
        rec = self._json("/proposicoes/{0}".format(pid), "ric-{0}".format(pid)) or {}
        if (rec.get("siglaTipo"), str(rec.get("numero")), str(rec.get("ano"))) != (
                "RIC", km.group(1), km.group(2)):
            return pq_answers.unreadable("Câmara id {0} is {1} {2}/{3}, not {4}".format(
                pid, rec.get("siglaTipo"), rec.get("numero"), rec.get("ano"), key), refs)
        page = PAGE_URL.format(pid)

        # The question: the request as presented.
        q_url = rec.get("urlInteiroTeor")
        if not q_url:
            return pq_answers.unreadable("{0} has no inteiro teor".format(key), refs)
        q_text = clean(self._pdf(q_url, "ric-teor-{0}".format(pid)))
        if not q_text:
            return pq_answers.unreadable("the request's PDF gave no text ({0})".format(q_url), refs)

        authors = sorted(self._json("/proposicoes/{0}/autores".format(pid),
                                    "ric-autores-{0}".format(pid)) or [],
                         key=lambda a: a.get("ordemAssinatura") or 99)
        asker = "; ".join(a.get("nome") for a in authors if a.get("nome")) or row.get("asker")
        asker_id = None
        for a in authors:
            uri = a.get("uri") or ""
            if "/deputados/" in uri:
                asker_id = "camara-" + uri.rstrip("/").rsplit("/", 1)[-1]
                break

        tram = read_steps(self._json("/proposicoes/{0}/tramitacoes".format(pid),
                                     "ric-tram-{0}".format(pid)))
        base = dict(question_text=q_text, asker=asker, asker_id=asker_id, language="pt")
        if not tram["replies"]:
            if tram["withdrawn"]:
                return pq_answers.Answer("withdrawn", url=page, refs=refs, **base)
            if tram["archived"] and not tram["sent"]:
                return pq_answers.Answer("none", refs=refs)
            return pq_answers.Answer("unanswered", due=tram["due"], url=page, refs=refs, **base)

        texts, ministries, dates, urls, by = [], [], [], [], None
        for t in tram["replies"]:
            desp = t.get("despacho") or ""
            day = (t.get("dataHora") or "")[:10] or None
            if day:
                dates.append(day)
            m = ministry_of(desp)
            if m and m not in ministries:
                ministries.append(m)
            of = oficio_of(desp)
            if of:
                refs.append(of)
            url = t.get("url")
            if not url:
                continue                    # a reply under seal: answered, no document
            code = re.search(r"codteor=(\d+)", url)
            if code:
                refs.append("codteor:" + code.group(1))
            text = letter_body(clean(self._pdf(url, "ric-resp-{0}-{1}".format(pid, code.group(1) if code
                                                                   else len(urls)),
                                               before=len("\n\n".join(texts)))))
            if not text:
                return pq_answers.unreadable("the reply's PDF gave no text ({0})".format(url), refs)
            urls.append(url)
            texts.append(text)
            if self.by_ocr and "ocr:tesseract" not in refs:
                refs.append("ocr:tesseract")
            by = by or signed_by(text)
        return pq_answers.Answer(
            "answered", answer_text="\n\n".join(texts) or None,
            answered=max(dates) if dates else None, due=tram["due"],
            ministry="; ".join(ministries) or None, answered_by=by,
            url=urls[-1] if urls else page, refs=refs, **base)


def make_reader(client):
    return BrazilReader(client)
