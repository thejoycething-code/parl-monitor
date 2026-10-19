"""Croatia: the government's answer to a Sabor member's question (19 October 2026).

src/pq_answers.py is the design; this is the Sabor's source and identifiers.

THE QUESTIONS were not collected before 19 October 2026. They are now:
tools/hr_chamber.py's `questions` step reads the e-Doc question cards into
hr_questions (src/chamber_store.py, COUNTRIES['hr']), keyed by the card's own
id ('15211'), the key the edition gives the question's item. parse_question
below reads a card; the collector and this reader share it.

THE SOURCE, measured 19 October 2026: the Sabor's e-Doc database,
edoc.sabor.hr (keyless; no robots.txt, a 404, asked every run by the guard;
www.sabor.hr's disallows none of it). There is no open-data route: the
national portal (data.gov.hr, CKAN) holds no Sabor questions dataset (a
search for "sabor" finds election results and budgets only).

  * the card, Views/ZastupnickoPitanjeKarticaView.aspx?id=<n>, a plain GET
    (the server sends it gzip-compressed whether asked or not, so the client
    enables gzip for the host, as the transcripts' reader does): the asker
    and club ("Lugarić, Marija (SDP)"), the subject ("vezano uz ..."), the
    date tabled, how ("u pisanom obliku" = written; "na 10. sjednici" = put
    orally at a sitting), the minister and ministry asked ("Fuchs, Radovan /
    Ministarstvo znanosti, obrazovanja i mladih"), the Sabor's policy fields,
    the signature (XI-391Pd/2025), and, once answered, the official who
    answered, the date, and the two documents by their own entid:
    the question (PitanjeFonogram) and the answer (OdgovorFonogram), each
    DocumentView.aspx?entid=<n>, a PDF.
  * A card withheld for personal or classified data ("Pitanje sadrži osobne
    ili klasificirane podatke ... nije javno dostupno", id 14500) has no
    subject or asker and is skipped.

THE LINK: the card's id, and the answer document the card itself links. No
title is matched to anything.

THE DOCUMENTS ARE SCANS (questions 14800 and 15211: no text layer in any of
the three PDFs). They are read by OCR (src/pq_scan.py, Tesseract 'hrv',
approved for the Mini on 10 October 2026, X7). Without OCR (neither machine
had it on 19 October 2026) an answered question is a gap, never
"unanswered"; an unanswered one is stored as such, its missing question text
noted in refs.

STATUS. answered: the card gives an answer document (and its date).
unanswered: a written question with none (no due date: the card prints
none). An ORAL question put at a sitting is answered on the floor, in the
transcript (tools/hr_chamber.py's speeches), which no identifier links to
the card: 'none' unless the card carries a written answer.

THE ASKER is printed by name only; the card gives no member id. It joins
hr_members (the Sabor's own roster, slug key) when the folded name matches
exactly one member of the 11th Sabor, as tools/hr_chamber.py names
speakers; otherwise it stays unlinked.
"""

from __future__ import annotations

import datetime
import html as htmlmod
import re

from src import pq_answers, pq_scan

HOST = "edoc.sabor.hr"
VIEW = "https://edoc.sabor.hr/Views/ZastupnickoPitanjeKarticaView.aspx?id={0}"
DOC = "https://edoc.sabor.hr/DocumentView.aspx?entid={0}"
FEED = "hr-pq-answers"
TIMEOUT = 90
SAZIV = 11

_SPAN = re.compile(r'(?is)<(?:span|a)[^>]*id="ctl00_ContentPlaceHolder_([A-Za-z_]+)"[^>]*>(.*?)'
                   r'</(?:span|a)>')
_DOCS = re.compile(r'(?is)id="ctl00_ContentPlaceHolder_(PitanjeFonogram|OdgovorFonogram)"[^>]*'
                   r'href="[^"]*DocumentView\.aspx\?entid=(\d+)"')
_ASKER = re.compile(r"^(?P<name>.+?)\s*\((?P<party>[^()]+)\)\s*$")
_DATE = re.compile(r"^(\d{1,2})\.(\d{1,2})\.(\d{4})\.?$")


def _plain(fragment):
    return " ".join(htmlmod.unescape(re.sub(r"<[^>]+>", " ", fragment or "")).split())


def _date(text):
    m = _DATE.match((text or "").strip())
    if not m:
        return None
    try:
        return datetime.date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
    except ValueError:
        return None


def _list(value):
    return "; ".join(x.strip() for x in (value or "").split(";") if x.strip()) or None


def parse_question(page, qid):
    """One e-Doc question card as a record, or None when the card is empty (an
    id never used, or a question withheld for personal or classified data).

    Keys: question_id, kind ('written' / 'oral'), date, title, asker, party,
    addressee, answered (ISO date; 'untracked' for an oral question with no
    written answer: answered on the floor, the card does not say), subject
    (the Sabor's policy fields), signature, session, question_doc and
    answer_doc (DocumentView entids), answered_by, url, text (None)."""
    f = {}
    for name, frag in _SPAN.findall(page or ""):
        f.setdefault(name, _plain(frag))
    title = f.get("lblopisPitanjaValue") or ""
    asked_by = f.get("lblzastupnikValue") or ""
    if not title or not asked_by:
        return None
    m = _ASKER.match(asked_by)
    asker, party = (m.group("name").strip(), m.group("party").strip()) if m else (asked_by, None)
    how = (f.get("lblnacinPostavljanjaValue") or "").strip()
    kind = "written" if "pisanom" in how else ("oral" if how else None)
    docs = dict(_DOCS.findall(page or ""))
    answered = _date(f.get("lbldatumOdgovoraValue"))
    if not answered and kind == "oral" and not docs.get("OdgovorFonogram"):
        answered = "untracked"
    return {"question_id": str(qid), "kind": kind,
            "date": _date(f.get("lbldatumPostavljanjaValue")), "title": title, "text": None,
            "asker": asker, "party": party, "addressee": _list(f.get("hledokumentiPitanja")),
            "answered": answered, "subject": _list(f.get("lblpodrucjeValue")),
            "signature": (f.get("lblsignaturaValue") or "").strip() or None,
            "session": how if kind == "oral" else None,
            "question_doc": docs.get("PitanjeFonogram"), "answer_doc": docs.get("OdgovorFonogram"),
            "answered_by": _list(f.get("hledokumentiOdgovora")), "url": VIEW.format(qid)}


def split_official(value):
    """'Fuchs, Radovan / Ministarstvo znanosti, ...' -> ('Fuchs, Radovan',
    'Ministarstvo znanosti, ...'); several joined by '; '."""
    people, offices = [], []
    for part in (value or "").split(";"):
        part = part.strip()
        if not part:
            continue
        who, _, office = part.partition(" / ")
        if who.strip() and who.strip() not in people:
            people.append(who.strip())
        if office.strip() and office.strip() not in offices:
            offices.append(office.strip())
    return "; ".join(people) or None, "; ".join(offices) or None


def fold(text):
    from src.noise import fold as _fold
    return " ".join(_fold(text or "").lower().replace(",", " , ").split())


def roster(conn):
    """{folded 'Surname, Name': slug} of the 11th Sabor; a shared name maps to None."""
    out = {}
    try:
        rows = conn.execute("SELECT slug, name FROM hr_members WHERE saziv = ?", (SAZIV,)).fetchall()
    except Exception:                                   # noqa: BLE001
        return {}
    for slug, name in rows:
        k = fold(name)
        out[k] = None if k in out else slug
    return out


class CroatiaReader(pq_answers.Reader):
    cc = "hr"
    version = "1"
    table = "hr_questions"
    key_col = "question_id"
    member_table = "hr_members"
    member_key = "slug"
    language = "hr"

    def __init__(self, client, ocr_mod=None):
        self.client = client
        self.ocr_mod = ocr_mod
        try:
            client.enable_gzip(HOST)
        except AttributeError:                          # a test's stand-in client
            pass

    def candidates(self, conn):
        rows = pq_answers.on_ground_rows(
            conn, "SELECT question_id AS key, kind, date, title, areas, asker, answered, url "
                  "FROM hr_questions")
        names = roster(conn)
        for r in rows:
            r["asker_id"] = names.get(fold(r.get("asker"))) if r.get("asker") else None
        return rows

    def doc_text(self, entid):
        raw = self.client.get_bytes(DOC.format(entid), FEED, "doc-{0}".format(entid),
                                    timeout=TIMEOUT)
        return pq_scan.pdf_text(raw, "hrv", self.ocr_mod)

    def fetch(self, row):
        qid = str(row["key"])
        url = VIEW.format(qid)
        page = self.client.get_text(url, FEED, "pitanje-{0}".format(qid), timeout=TIMEOUT)
        q = parse_question(page, qid)
        if q is None:
            return pq_answers.unreadable("the card for question {0} is empty or withheld".format(qid))
        refs = [qid] + [x for x in (q["signature"],) if x]
        refs += ["entid:{0}".format(d) for d in (q["question_doc"], q["answer_doc"]) if d]
        asker = "{0} ({1})".format(q["asker"], q["party"]) if q["party"] else q["asker"]
        a = pq_answers.Answer("unanswered", asker=asker, asker_id=row.get("asker_id"), url=url,
                              refs=refs, language="hr")
        if q["kind"] == "oral" and not q["answer_doc"]:
            return pq_answers.Answer("none", refs=refs)
        methods = set()
        if q["question_doc"]:
            try:
                a.question_text, m = self.doc_text(q["question_doc"])
                methods.add(m)
            except pq_scan.Unreadable as exc:
                a.refs.append("question text: {0}".format(str(exc)[:120]))
        if not q["answer_doc"]:
            if q["answered"] and q["answered"] != "untracked":
                return pq_answers.unreadable("answered {0} but the card links no answer "
                                             "document".format(q["answered"]), refs)
            return a
        try:
            text, m = self.doc_text(q["answer_doc"])
        except pq_scan.Unreadable as exc:
            return pq_answers.unreadable("answer document {0}: {1}".format(q["answer_doc"], exc),
                                         refs)
        methods.add(m)
        if "ocr" in methods:
            a.refs.append("ocr:tesseract")
        who, office = split_official(q["answered_by"] or q["addressee"])
        a.status = "answered"
        a.answer_text = text
        a.answered = q["answered"] if q["answered"] != "untracked" else None
        a.ministry = office
        a.answered_by = who
        a.url = DOC.format(q["answer_doc"])
        return a


def make_reader(client):
    return CroatiaReader(client)
