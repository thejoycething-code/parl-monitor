"""Portugal: the Government's reply to an Assembleia question or request (19 October 2026).

src/pq_answers.py is the design; this is the Assembleia da República's
source and identifiers.

THE GAP. tools/pt_chamber.py stores the written questions (perguntas) and
requests (requerimentos) on our ground in pt_questions, keyed on
legislature, session, type and number ('XVII/2/P/17'), classified on the
Assunto alone, with the first reply's date. The question's own text and
the reply's were never read.

THE SOURCE. The Assembleia's open data, the same file the collector reads:
PerguntasRequerimentos for the legislature (RequerimentosXVII_json.txt,
found through the dataset page by tools/pt_rollcalls.fetch_dataset; about
8 MB, read ONCE per run and held). Each record carries the question's PDF
(Ficheiro), the authors with the Assembleia's person id (Autores:
idCadastro, nome, GP), and each addressee (Destinatarios: nomeEntidade,
dataEnvio, retirado, devolvido, prorrogado, prazoProrrogacao) with the
replies received (respostas: dataResposta, entidade, ficheiroComTipo: the
'Resposta' document and any 'Anexo'). The documents are served from
app.parlamento.pt/webutils/docs/doc.pdf, asked of robots.txt through the
guard; the file prints them as http:// and they are read over https.
Measured 19 October 2026: 4,076 records, 2,609 with at least one reply,
2,184 reply documents and 312 annexes; 219 replies list no document; 578
records have no question PDF; 36 addressees withdrawn, 10 returned; one
record has two addressees.

THE LINK, by the Assembleia's own identifiers only: the record Id from the
stored row's URL (DetalhePerguntaRequerimento.aspx?BID=<Id>), checked
against the record's own key (Legislatura/Sessao/P|R/Nr); else the record
whose key is the row's key.

STATUS, per addressee: an addressee withdrawn ('retirado') or returned
('devolvido') is owed nothing. 'answered' when every addressee still owed
a reply has one; 'partial' when some have; 'withdrawn' when every
addressee was withdrawn before any reply; otherwise 'unanswered'.

THE DUE DATE is DERIVED, not published: the Assembleia's Regimento gives
the Government thirty days to reply to a pergunta or requerimento, so it
is the latest send date (dataReenvio when resent, else dataEnvio) of an
addressee still unanswered plus 30 days, plus prazoProrrogacao days when
the record says the term was extended. The file holds no due date of its
own.

THE TEXTS. The question is its PDF where the record has one, else the
Assunto and Fundamentacao (the source publishes no document: not a
failure). The answer is every 'Resposta' document, in order, through pypdf
(src/pq_answers_br.pdf_text), each from the paragraph after its
ASSUNTO block (the letterhead, the addressee and the references above it
are not the answer; a reply without one is kept whole); annexes are listed in refs, not read (they
are data tables and scans). A reply listed with no document is answered
with no text. A PDF that gives no text is unreadable, never 'unanswered'.

SCANNED REPLIES (21 October 2026, branch pq-answers-fix). Of six replies
sampled from June to August 2026, two (P/2490, P/2462) were scans with no
text layer, and so a gap every week. A PDF whose own layer holds next to
nothing now goes to OCR in Portuguese (src/pq_scan.py, Tesseract 'por', as
Poland's and Croatia's do), the refs saying "ocr:tesseract"; where OCR is
not installed the gap says so, still never 'unanswered'.
ministry is each reply's entidade as printed; answered_by is not printed
in a form a rule can read reliably (the letters are signed by a chief of
staff on the minister's behalf), so it is left empty.

THE ASKER is every author as printed, joined by '; '; asker_id the first
author's idCadastro, pt_members' cad_id.
"""

from __future__ import annotations

import datetime
import os
import re
import sys

from src import pq_answers, pq_scan
from src.pq_answers_br import SALUTATION, pdf_text

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEED = "pt-pq-answers"
DATASET = ("/Cidadania/Paginas/DAPerguntasRequerimentos.aspx", "Requerimentos")
DETAIL = ("https://www.parlamento.pt/ActividadeParlamentar/Paginas/"
          "DetalhePerguntaRequerimento.aspx?BID={0}")
CODES = {"Pergunta": "P", "Requerimento": "R"}
DUE_DAYS = 30
OCR_LANG = "por"

_BID = re.compile(r"BID=(\d+)")
_ASSUNTO = re.compile(r"^\s*ASSUNTO\s*:", re.M | re.I)
_BLANK = re.compile(r"\n\s*\n")


def https(url):
    return re.sub(r"^http://", "https://", url or "", flags=re.I) or None


def key_of(rec, leg=None):
    return "{0}/{1}/{2}/{3}".format(rec.get("Legislatura") or leg, rec.get("Sessao"),
                                    CODES.get(rec.get("Tipo"), "P"), rec.get("Nr"))


def _yes(v):
    return str(v or "").strip().upper() in ("S", "SIM", "TRUE", "1")


def _days(v):
    try:
        return int(str(v).strip())
    except (TypeError, ValueError):
        return 0


def state(rec):
    """What the record says of its replies: {'status', 'owed', 'replies':
    [(date, entidade, [doc url], [annex url])], 'due'}."""
    owed, answered, replies, withdrawn, pending_sent = 0, 0, [], 0, []
    dests = rec.get("Destinatarios") or []
    for d in dests:
        got = d.get("respostas") or []
        for r in got:
            docs = [https(f.get("url")) for f in r.get("ficheiroComTipo") or []
                    if (f.get("tipo") or "").lower() == "resposta" and f.get("url")]
            if not docs and r.get("ficheiro"):
                docs = [https(r["ficheiro"])]
            annex = [https(f.get("url")) for f in r.get("ficheiroComTipo") or []
                     if (f.get("tipo") or "").lower() != "resposta" and f.get("url")]
            replies.append(((r.get("dataResposta") or "")[:10] or None,
                            r.get("entidade") or d.get("nomeEntidade"), docs, annex))
        if _yes(d.get("retirado")) and not got:
            withdrawn += 1
            continue
        if _yes(d.get("devolvido")) and not got:
            continue
        owed += 1
        if got:
            answered += 1
        else:
            sent = (d.get("dataReenvio") if _yes(d.get("reenviado")) else None) or \
                d.get("dataEnvio") or rec.get("DataEnvio")
            extra = _days(d.get("prazoProrrogacao")) if (_yes(d.get("prorrogado")) or
                                                        d.get("dataProrrogacao")) else 0
            if sent:
                try:
                    pending_sent.append((datetime.date.fromisoformat(sent[:10]) +
                                         datetime.timedelta(days=DUE_DAYS + extra)).isoformat())
                except ValueError:
                    pass
    if owed and answered == owed:
        status = "answered"
    elif answered:
        status = "partial"
    elif dests and withdrawn and not owed:
        status = "withdrawn"
    elif not owed and replies:
        status = "answered"
    else:
        status = "unanswered"
    return {"status": status, "owed": owed, "replies": sorted(replies, key=lambda r: r[0] or ""),
            "due": max(pending_sent) if pending_sent and status in ("unanswered", "partial")
            else None}


def letter_body(text):
    """The reply from the paragraph after its ASSUNTO block (the ministry's
    letters put the letterhead, the addressee and both references above
    it), else from a salutation ending in a comma; else the whole text."""
    text = (text or "").strip()
    m = _ASSUNTO.search(text)
    if m and m.start() < 3000:
        b = _BLANK.search(text, m.end())
        if b and text[b.end():].strip():
            return text[b.end():].strip()
    m = SALUTATION.search(text)
    return text[m.start():].strip() if m and m.start() < 3000 else text


class PortugalReader(pq_answers.Reader):
    cc = "pt"
    version = "2"
    table = "pt_questions"
    key_col = "question_id"
    member_table = "pt_members"
    member_key = "cad_id"
    language = "pt"

    def __init__(self, client):
        self.client = client
        self.ocr_mod = None          # src/ocr.py unless a test passes its stub
        self._ocr = False
        self._files = {}             # legislature -> ({Id: rec}, {key: rec}) or an error string

    def candidates(self, conn):
        return [dict(r, key=r["question_id"]) for r in pq_answers.on_ground_rows(
            conn, "SELECT question_id, kind, date, title, areas, url, asker, addressee "
                  "FROM pt_questions")]

    def records(self, leg):
        """The legislature's file, indexed; read once per run."""
        if leg not in self._files:
            sys.path.insert(0, os.path.join(ROOT, "tools"))
            try:
                import pt_rollcalls as pt
                pt.DATASETS.setdefault("questions", DATASET)
                recs = pt.fetch_dataset(self.client, "questions", leg)
                recs = recs if isinstance(recs, list) else []
                self._files[leg] = ({str(r.get("Id")): r for r in recs},
                                    {key_of(r, leg): r for r in recs})
            except Exception as exc:                    # noqa: BLE001 - one failure per run
                self._files[leg] = "PerguntasRequerimentos {0}: {1}: {2}".format(
                    leg, type(exc).__name__, str(exc)[:120])
        return self._files[leg]

    def _pdf(self, url, slug):
        """The PDF's text: its own layer, else OCR ('por', src/pq_scan.py).
        Raises pq_scan.Unreadable with the reason (a scan where OCR is not
        installed says so)."""
        data = self.client.get_bytes(url, FEED, slug)
        if not data or not data[:5].startswith(b"%PDF"):
            raise ValueError("not a PDF")
        text = pdf_text(data)
        if pq_scan.substantive(text):
            return text
        text, method = pq_scan.pdf_text(data, OCR_LANG, self.ocr_mod)
        if method == "ocr":
            self._ocr = True
        return text

    def fetch(self, row):
        key = str(row["key"])
        leg = key.split("/", 1)[0]
        got = self.records(leg)
        if isinstance(got, str):
            return pq_answers.unreadable(got, [key])
        by_id, by_key = got
        m = _BID.search(row.get("url") or "")
        rec = by_id.get(m.group(1)) if m else None
        if rec is not None and key_of(rec, leg) != key:
            return pq_answers.unreadable("record {0} is {1}, not {2}".format(
                m.group(1), key_of(rec, leg), key), [key])
        rec = rec or by_key.get(key)
        if rec is None:
            return pq_answers.unreadable("{0} not in PerguntasRequerimentos {1}".format(key, leg),
                                         [key])
        rid = str(rec.get("Id"))
        refs = [key, "ar:{0}".format(rid)]
        page = DETAIL.format(rid)

        self._ocr = False
        q_url = https(rec.get("Ficheiro"))
        if q_url:
            try:
                q_text = self._pdf(q_url, "pergunta-{0}".format(rid)).strip()
            except pq_scan.Unreadable as exc:
                return pq_answers.unreadable("the question's PDF ({0}): {1}".format(q_url, exc),
                                             refs)
            if not q_text:
                return pq_answers.unreadable("the question's PDF gave no text ({0})".format(q_url),
                                             refs)
        else:
            q_text = "\n\n".join(x for x in (rec.get("Assunto"), rec.get("Fundamentacao")) if x)

        authors = rec.get("Autores") or []
        asker = "; ".join(a.get("nome") for a in authors if a.get("nome")) or row.get("asker")
        asker_id = next((str(a.get("idCadastro")) for a in authors if a.get("idCadastro")), None)
        st = state(rec)
        base = dict(question_text=q_text or None, asker=asker, asker_id=asker_id, language="pt")
        if st["status"] in ("unanswered", "withdrawn"):
            return pq_answers.Answer(st["status"], due=st["due"], url=page, refs=refs, **base)

        texts, ministries, dates, urls = [], [], [], []
        for i, (day, ent, docs, annex) in enumerate(st["replies"]):
            if day:
                dates.append(day)
            if ent and ent not in ministries:
                ministries.append(ent)
            refs += ["annex:" + a.rsplit("fich=", 1)[-1].split("&", 1)[0] for a in annex]
            for j, url in enumerate(docs):
                refs.append("doc:" + url.rsplit("fich=", 1)[-1].split("&", 1)[0])
                try:
                    text = letter_body(self._pdf(url, "resposta-{0}-{1}-{2}".format(rid, i, j)))
                except pq_scan.Unreadable as exc:
                    return pq_answers.unreadable("the reply's PDF ({0}): {1}".format(url, exc), refs)
                if not text:
                    return pq_answers.unreadable("the reply's PDF gave no text ({0})".format(url),
                                                 refs)
                texts.append(text)
                urls.append(url)
        if self._ocr:
            refs.append("ocr:tesseract")
        return pq_answers.Answer(
            st["status"], answer_text="\n\n".join(texts) or None,
            answered=max(dates) if dates else None, due=st["due"],
            ministry="; ".join(ministries) or None, url=urls[0] if urls else page,
            refs=refs, **base)


def make_reader(client):
    return PortugalReader(client)
