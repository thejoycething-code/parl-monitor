"""Bolivia: the executive's reply to a Senate petición de informe escrito (20 October 2026).

src/pq_answers.py is the design; this is the Cámara de Senadores' source and
identifiers.

THE GAP. tools/bo_questions.py (BO4) stores both chambers' written questions
in bo_questions, classified on the Senate's one-paragraph summary and the
addressee. For the Senate it also records the answer's date and the answer's
PDF (`answer_url`, the API's `doc_archivo_respuesta`), but the PDF was never
read: the edition said "answered on <date>" and nothing of what the minister
said.

THE SOURCE. The PDFs the Senate's own API links (apisi.senado.gob.bo/images/
<uuid>_<stamp>.pdf), read through the guarded client: robots.txt allows
them (docs/robots-runtime.md, bo_questions). Measured on 20 October 2026:
each answer PDF is the scanned bundle the Senate files when the reply comes
back, with an OCR text layer, in this order:

  1. the Senate's own letter transmitting the petición to the President
     (CITE: P.I.E. N° 980/2025-2026, "Señor Presidente: De conformidad a lo
     dispuesto por el numeral 17 ... artículo 158 de la Constitución ..."),
     with the questions;
  2. the Ministerio de la Presidencia's covering note to the President of the
     Senate ("Señor Sen. ... PRESIDENTE DE LA CÁMARA DE SENADORES ...
     cumplo con remitir ...");
  3. the answering ministry's letter and its numbered answers ("RESPUESTA A
     PETICIÓN DE INFORME ESCRITO N° 980/2025-2026 ... Respuesta.- ...").

For a question addressed below the executive (a mayor, a departmental
governor), step 2 is missing: the office writes to the Senate directly.
Some bundles' question file and answer file are the same scan.

THE LINK, by the Senate's own identifiers only: the stored row's answer_url
(the API's own field for that petición), and the CITE number printed on the
bundle's first page, checked against the row's key ('senado/PIE 980/2025-2026')
before the text is used; a bundle whose first page names another P.I.E. is
unreadable, never filed against the wrong question. A first page with no
legible CITE (OCR noise) is accepted on the API's link alone, and the refs
say so ('cite unread').

THE TEXTS. The question is the Senate's letter (pages before the reply),
else the stored summary. The answer starts at the first page after the first
that is addressed to the President of the Senate or carries "RESPUESTA A
PETICIÓN DE INFORME": the covering note and the ministry's letter and
answers, kept whole (annexes included: the OCR layer of a 40-page annex of
tables is noise, but it is the source's own; TEXT_CHARS guards the size).
No page of reply found: the whole text after page one. The PDFs carry no
text of their own beyond the OCR layer, so a page of OCR noise can be the key
line's neighbour; pq_answers.key_line picks a sentence with a matched term
or the first substantive one.

THE MINISTRY is the API's `tipo_destinatario` as stored in the row's
addressee ("Órgano Ejecutivo / Ministro de Hidrocarburos y Energías").
answered is the row's `answered` (the API's fecha_respuesta). The asker is
every name the collector stored, asker_id the first resolved bo_members key.

THE DIPUTADOS' questions (wp/v2/peticiones-informe) carry no answer field
and the list has not been updated since September 2025: not read here, and
not candidates.

UNANSWERED. A Senate question with no answer_url is 'unanswered'. Its due
date is not computed: the 15 working days of art. 143 of the Senate's rules
run from the President's receipt, which the API does not record.
"""

from __future__ import annotations

import io
import json
import re

from src import pq_answers

FEED = "bo-pq-answers"
FILES = "https://apisi.senado.gob.bo/"
_KEY = re.compile(r"^senado/PIE\s+(\d+)/(\d{4}-\d{4})$")
_OLD_KEY = re.compile(r"^senado/id\s+\d+$")       # a 2024 record the API gave no P.I.E. number
_WORD = re.compile(r"[A-Za-zÁÉÍÓÚÑáéíóúñü]{3,}")
# 'CITE: P.l.E. NO 980/2025-2026' (OCR reads I as l, N° as NO / N' / Nº)
_CITE = re.compile(r"P\s*\.?\s*[IlL1]\s*\.?\s*E\s*\.?\s*(?:N\s*[°ºO'’o.]*|No\.?)?\s*(\d{1,5})\s*/\s*(\d{4})\s*-\s*(\d{4})")
_REPLY = re.compile(r"(?is)presidente\s+de\s+la\s+c[áa]mara\s+de\s+senadores|"
                    r"respuesta\s+a\s+(?:la\s+)?petici[óo]n\s+de\s+informe|"
                    r"ref\.?\s*:\s*(?:remite\s+)?respuesta")


def pdf_pages(data):
    """The text of each page of a PDF, or [] (never raises). pypdf, as
    src/pq_answers_br.py."""
    try:
        import logging
        import pypdf
        logging.getLogger("pypdf").setLevel(logging.CRITICAL)
        reader = pypdf.PdfReader(io.BytesIO(data))
        return [(p.extract_text() or "") for p in reader.pages]
    except Exception:                                   # noqa: BLE001 - [] is the failure
        return []


def words(text):
    return len("".join((text or "").split()))


def cite_of(page):
    """(number, 'yyyy-yyyy') printed on the first page, or None."""
    m = _CITE.search(page or "")
    if not m:
        return None
    return int(m.group(1)), "{0}-{1}".format(m.group(2), m.group(3))


def split_bundle(pages):
    """(question pages, answer pages): the answer starts at the first page
    after page one that is addressed to the Senate's President or heads a
    reply; with none found, everything after page one."""
    for i, p in enumerate(pages):
        if i and _REPLY.search(p or ""):
            return pages[:i], pages[i:]
    return pages[:1], pages[1:]


def legible(line):
    """A line of real words, not OCR noise from a stamp or a signature
    ("==/„„„ZL 3;;„,ó„'.„ gb*,„„"): letters making most of what is printed
    (a lone word of four letters or more passes: 'Señor')."""
    words = _WORD.findall(line or "")
    printed = len("".join((line or "").split()))
    if not printed or not words:
        return False
    if len(words) == 1:                 # 'Señor', 'Presente.-'
        return len(words[0]) >= 4 and len(words[0]) >= 0.8 * printed
    return len("".join(words)) >= 0.6 * printed


def join(pages):
    lines = [ln.strip() for p in pages for ln in (p or "").splitlines()]
    out = "\n".join(ln for ln in lines if legible(ln))
    return re.sub(r"\n{3,}", "\n\n", out).strip()


class BoliviaReader(pq_answers.Reader):
    cc = "bo"
    version = "2"         # 2: OCR noise lines dropped; the 2024 'senado/id N' records read
    table = "bo_questions"
    key_col = "question_key"
    member_table = "bo_members"
    member_key = "member_key"
    language = "es"

    def __init__(self, client):
        self.client = client

    def taxonomy(self):
        from src import courts
        from src import chamber_store as cs
        return [courts.load_taxonomy(self.cc)], cs.empty_watchlist(), None

    def candidates(self, conn):
        return [dict(r, key=r["question_key"], title=r.get("summary")) for r in pq_answers.on_ground_rows(
            conn, "SELECT question_key, date, summary, addressee, areas, askers, asker_keys, "
                  "answered, answer_url, doc_url, url FROM bo_questions WHERE chamber = 'senado'")]

    def fetch(self, row):
        key = str(row["key"])
        km = _KEY.match(key)
        if not km and not _OLD_KEY.match(key):
            return pq_answers.unreadable("not a Senate question key: {0}".format(key), [key])
        refs = [key]
        try:
            askers = [a for a in json.loads(row.get("askers") or "[]") if a]
        except (TypeError, ValueError):
            askers = []
        try:
            keys = [k for k in json.loads(row.get("asker_keys") or "[]") if k]
        except (TypeError, ValueError):
            keys = []
        base = dict(asker="; ".join(a for a in askers if not a.startswith("senado/")) or None,
                    asker_id=keys[0] if keys else None, ministry=(row.get("addressee") or None),
                    language="es")
        url = row.get("answer_url")
        if not url:
            return pq_answers.Answer("unanswered", question_text=row.get("summary"),
                                     url=row.get("doc_url") or row.get("url"), refs=refs, **base)
        if not url.startswith(FILES):
            return pq_answers.unreadable("answer file not on the Senate's host: {0}".format(url), refs)
        slug = "pie-resp-{0}".format(re.sub(r"\W+", "-", key.split("/", 1)[1]).strip("-"))
        # Not archived: the bundles run to 14 MB; the text is stored and the URL is
        # the provenance (as gov_docs reads pages).
        data = self.client.get_bytes(url, FEED, slug, archive=False)
        if not data or not data[:5].startswith(b"%PDF"):
            return pq_answers.unreadable("the answer file is not a PDF ({0})".format(url), refs)
        pages = pdf_pages(data)
        if not pages or words(" ".join(pages)) < 200:
            return pq_answers.unreadable("the answer PDF gave no text ({0})".format(url), refs)
        cite = cite_of(pages[0])
        if cite and km and cite != (int(km.group(1)), km.group(2)):
            return pq_answers.unreadable("the answer bundle's first page is P.I.E. {0}/{1}, not {2}".format(
                cite[0], cite[1], key), refs)
        refs.append("cite {0}/{1}".format(*cite) if cite else "cite unread")
        q_pages, a_pages = split_bundle(pages)
        answer = join(a_pages)
        if words(answer) < 100:
            return pq_answers.unreadable("no reply pages found in the bundle ({0})".format(url), refs)
        return pq_answers.Answer("answered", question_text=join(q_pages) or row.get("summary"),
                                 answer_text=answer, answered=row.get("answered"), url=url,
                                 refs=refs, **base)


def make_reader(client):
    return BoliviaReader(client)
