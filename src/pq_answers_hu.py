"""Hungary (Országgyűlés): the government's answer to a question, an
interpellation or an urgent question (23 October 2026: Chris, "source the
data where we are short").

src/pq_answers.py is the design; this is the Országgyűlés's source and
identifiers.

THE GAP. Hungary's questions are papers of the term (hu_papers, from the
W-API's irományok: kind K, a question answered in writing or in the sitting;
I, an interpellation; A, an urgent question), classified on their titles,
with the record's events (hu_paper_events). Nothing read the answer: the
questions page showed none, and until 23 October 2026 the papers did not
reach it at all (src/country_home.own_questions).

THE RECORD SAYS HOW EACH WAS ANSWERED (hu_paper_events, the W-API's own
words, read offline):
  * "kérdés írásban megválaszolva" (answered in writing), with the date and
    the answering office (`related`: "miniszter", "politikai államtitkár");
  * "kérdés megválaszolva", "interpelláció szóban megválaszolva" (answered
    in the sitting), with the speech number ('37/104': sitting day 37,
    speech 104);
  * "visszavontnak tekintendő" (deemed withdrawn).

THE TEXTS, by the House's own identifiers only:
  * WRITTEN: the answer is the paper's first sub-document, a PDF beside the
    paper's own (https://www.parlament.hu/irom43/00389/00389-0001.pdf, the
    link pattern src/amendtext_hu.py reads for amendments). It is taken only
    when its own "Iromány száma: K/389/1." line names this paper; a scan
    whose number the text layer garbles is a gap, never a guess.
    www.parlament.hu's robots.txt disallows nothing (read from the Mini, 20
    October 2026) and the PDFs answer the Mini without the CAPTCHA (the
    Office's IP exception of 14 October 2026); from anywhere else the
    CAPTCHA page is a gap, never worked around. Through the guarded client.
  * IN THE SITTING: the minister's reply is the speech the event names, as
    stored by the speeches step (hu_speeches, '43/37#104'); the speeches step
    keeps only speeches on our ground, so an answer it did not keep has no
    words here: the question is answered, with its date and office, and no
    text (said so on the page).
The question's own text is its title (the paper's PDF is the question as
tabled; it is not read: the title is the question).

THE ASKER: the paper's submitters, as printed. THE MINISTRY: the paper's
addressee (the minister it is put to).
"""

from __future__ import annotations

import json
import re

from src import pq_answers

FEED = "hu-pq-answers"
HOST_THROTTLE_S = 1.0
TERM = 43
TERM_DIR = "https://www.parlament.hu/irom{0}/{1:0>5}/{1:0>5}"
QUESTION_KINDS = ("K", "I", "A")
WRITTEN = "kérdés írásban megválaszolva"
ORAL = ("kérdés megválaszolva", "interpelláció szóban megválaszolva")
WITHDRAWN = ("visszavontnak tekintendő",)
WITHDRAWN_STATUS = ("visszavonva",)

_NUMBER = re.compile(r"Iromány\s*száma\s*:\s*([A-Z])\s*/\s*(\d+)\s*/\s*(\d+)", re.I)
_KEY = re.compile(r"^([KIA])/(\d+)$")


def answer_pdf_url(paper_key, sub=1, term=TERM):
    """'K/389' -> https://www.parlament.hu/irom43/00389/00389-0001.pdf."""
    m = _KEY.match(paper_key or "")
    if not m:
        return None
    return TERM_DIR.format(term, m.group(2)) + "-{0:04d}.pdf".format(sub)


def own_number(text):
    """('K', '389', '1') from the PDF's own 'Iromány száma' line, or None."""
    m = _NUMBER.search(text or "")
    return (m.group(1).upper(), m.group(2), m.group(3)) if m else None


def answer_body(text):
    """The answer from after its 'Iromány száma' header block: the text from
    the first line that is not a header field ('Iromány száma:',
    'Benyújtás dátuma:', 'Parlament.hu' furniture) on. Kept whole: the
    minister's letter is the answer."""
    lines = [ln.strip() for ln in (text or "").split("\n")]
    out, started = [], False
    for ln in lines:
        if not ln:
            continue
        if not started and (re.match(r"(?i)^(iromány\s*száma|benyújtás\s*dátuma|parlament\.hu|"
                                     r"=====PAGE)", ln) or len(ln) < 3):
            continue
        if ln.startswith("=====PAGE"):
            continue
        started = True
        out.append(ln)
    return "\n".join(out).strip()


def events_of(conn, paper_key):
    try:
        rows = conn.execute("SELECT seq, date, description, related, speech FROM hu_paper_events "
                            "WHERE paper_key=? ORDER BY seq", (paper_key,)).fetchall()
    except Exception:                                   # noqa: BLE001 - table not in this store
        return []
    return [dict(zip(("seq", "date", "description", "related", "speech"), r)) for r in rows]


def how_answered(events):
    """('written'|'oral'|'withdrawn'|None, date, office, speech) from the record."""
    for e in events:
        d = (e["description"] or "").strip()
        if d == WRITTEN:
            return "written", e["date"], e["related"], None
        if d in ORAL:
            return "oral", e["date"], e["related"], e["speech"]
        if d in WITHDRAWN:
            return "withdrawn", e["date"], None, None
    return None, None, None, None


def speech_text(conn, speech, term=TERM):
    """The stored speech '37/104' -> hu_speeches '43/37#104' text, or None."""
    m = re.match(r"^(\d+)/(\d+)$", (speech or "").strip())
    if not m:
        return None
    try:
        r = conn.execute("SELECT text, speaker, role FROM hu_speeches WHERE speech_id=?",
                         ("{0}/{1}#{2}".format(term, m.group(1), m.group(2)),)).fetchone()
    except Exception:                                   # noqa: BLE001
        return None
    return (r[0], r[1], r[2]) if r and r[0] else None


def _names(raw):
    try:
        got = json.loads(raw or "[]")
    except (TypeError, ValueError):
        got = [raw]
    return "; ".join(str(x) for x in (got if isinstance(got, list) else [got]) if x) or None


class HungaryPQReader(pq_answers.Reader):
    cc = "hu"
    version = "1"
    table, key_col = "hu_papers", "paper_key"
    language = "hu"

    def __init__(self, client, conn=None):
        self.client = client
        self.conn = conn

    def taxonomy(self):
        from src import filter as filt, hu_store
        return ([hu_store.load_taxonomy()], filt.Watchlist(entities=[], bill_titles=[], act_shorts=[]), None)

    def candidates(self, conn):
        self.conn = conn
        marks = ",".join("?" * len(QUESTION_KINDS))
        return pq_answers.on_ground_rows(
            conn, "SELECT paper_key AS key, submitted_on AS date, title, areas, kind, status, "
                  "submitters, addressee, url, page_url FROM hu_papers WHERE kind IN ({0})".format(marks),
            QUESTION_KINDS)

    def fetch(self, row):
        key = str(row["key"])
        refs = [key]
        asker, ministry = _names(row.get("submitters")), row.get("addressee") or None
        if (row.get("status") or "") in WITHDRAWN_STATUS:
            return pq_answers.Answer("withdrawn", question_text=row.get("title"), asker=asker,
                                     ministry=ministry, url=row.get("page_url") or row.get("url"),
                                     refs=refs, language="hu")
        how, date, office, speech = how_answered(events_of(self.conn, key) if self.conn else [])
        base = dict(question_text=row.get("title"), asker=asker, ministry=ministry, refs=refs,
                    language="hu", url=row.get("page_url") or row.get("url"))
        if how == "withdrawn":
            return pq_answers.Answer("withdrawn", **base)
        if how == "oral":
            got = speech_text(self.conn, speech) if self.conn else None
            if got:
                text, speaker, role = got
                return pq_answers.Answer("answered", answer_text=text, answered=date,
                                         answered_by=", ".join(x for x in (speaker, role) if x) or office,
                                         **dict(base, refs=refs + ["speech " + speech]))
            return pq_answers.Answer("answered", answered=date, answered_by=office, **base)
        if how != "written":
            return pq_answers.Answer("unanswered", **base)
        url = answer_pdf_url(key)
        if not url:
            return pq_answers.unreadable("not a question paper key: {0}".format(key), refs)
        try:
            raw = self.client.get_bytes(url, FEED, "irom{0}-{1}-answer".format(TERM, key.replace("/", "-")),
                                        archive=False)
        except Exception as exc:                        # noqa: BLE001 - a gap, never fatal
            return pq_answers.unreadable("{0}: {1}".format(url, str(getattr(exc, "cause", exc))[:120]), refs)
        if raw[:5] != b"%PDF-":
            head = raw.lstrip()[:2048].lower()
            what = "a CAPTCHA page" if b"captcha" in head else "not a PDF"
            return pq_answers.unreadable("{0}: {1} ({2} bytes)".format(url, what, len(raw)), refs)
        from src.prov_fetch import pdf_text
        try:
            text = pdf_text(raw, joiner="\n")
        except Exception as exc:                        # noqa: BLE001
            return pq_answers.unreadable("{0}: {1}".format(url, str(exc)[:120]), refs)
        letter, num = key.split("/")
        own = own_number(text)
        if own is None or (own[0], own[1], own[2]) != (letter, num, "1"):
            return pq_answers.unreadable("{0} {1}".format(url, "names itself {0}/{1}/{2}".format(*own) if own
                                                          else "has no readable 'Iromány száma' line (a scan?)"),
                                         refs)
        body = answer_body(text)
        if len(re.sub(r"\s+", "", body)) < 40:
            return pq_answers.unreadable("{0}: no answer text after the header".format(url), refs)
        return pq_answers.Answer("answered", answer_text=body, answered=date, answered_by=office,
                                 **dict(base, url=url, refs=refs + ["{0}/1".format(key)]))


def make_reader(client):
    if hasattr(client, "set_host_throttle"):
        client.set_host_throttle("www.parlament.hu", HOST_THROTTLE_S)
    return HungaryPQReader(client)
