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
  * UNTITLED CARDS (23 December 2026). Most cards of 2010-11 and 2014-15
    (and of the 2000s) have an asker, a date and the question's document but
    no subject line (lblopisPitanjaValue empty; id 6000, 15 April 2015).
    parse_question returns them with title None and untitled True, never
    None, so the collector can read the question's own text: a written
    card's PDF (PitanjeFonogram, a DocumentView entid; id 144) or an oral
    card's per-question transcript (PitanjeFonogram, ZastupnickoPitanjeView;
    id 6000). question_body and untitled_title cut that text to the question
    itself. A card withheld (no asker, or the "nije javno dostupno" note)
    is still None. Measured on the Mini's archive of 15,275 cards: 2,582
    untitled with a PDF, 1,546 with a transcript or nothing, 2,822 withheld.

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

ORAL QUESTIONS, READ SINCE 20 OCTOBER 2026 (branch gaps-europe). The oral
card's "Fonogram zastupničkog pitanja" (id ctl00_ContentPlaceHolder_
PitanjeFonogram) links Views/ZastupnickoPitanjeView.aspx?id=<the same id>:
the aktualno prijepodne transcript CUT TO THAT ONE QUESTION by e-Doc itself
(the parser above expected a DocumentView entid there and so found none,
which is why every oral question came back 'none'). Its header names the
asker, saziv and sitting ("Zmajlović, Mihael, saziv: XI, sjednica: 12"),
which must name the card's asker; a hidden field gives the day; each turn
is a speaker heading ("Ćorić, Tomislav") and its paragraphs. The answer is
every turn of the official the card says the question was put to; when none
of the turns is theirs (another member of the government answered), only
the one turn after the question that is neither the asker's nor the
chair's, and refs say so. The points of order that follow an exchange
(povreda Poslovnika) are never taken. Measured: 5 of 5 sampled (12th
sitting, 15 September 2026).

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
_FONOGRAM = re.compile(r'(?is)id="ctl00_ContentPlaceHolder_PitanjeFonogram"[^>]*'
                       r'href="[^"]*ZastupnickoPitanjeView\.aspx\?id=(\d+)"')
FONO = "https://edoc.sabor.hr/Views/ZastupnickoPitanjeView.aspx?id={0}"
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


WITHHELD = "nije javno dostupno"


def parse_question(page, qid):
    """One e-Doc question card as a record, or None when the card is empty (an
    id never used, or a question withheld for personal or classified data).
    A card with an asker but no subject line comes back with title None and
    untitled True (the module docstring, UNTITLED CARDS).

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
    if not asked_by or (not title and WITHHELD in (page or "")):
        return None
    m = _ASKER.match(asked_by)
    asker, party = (m.group("name").strip(), m.group("party").strip()) if m else (asked_by, None)
    how = (f.get("lblnacinPostavljanjaValue") or "").strip()
    kind = "written" if "pisanom" in how else ("oral" if how else None)
    docs = dict(_DOCS.findall(page or ""))
    answered = _date(f.get("lbldatumOdgovoraValue"))
    if not answered and kind == "oral" and not docs.get("OdgovorFonogram"):
        answered = "untracked"
    return {"question_id": str(qid), "kind": kind, "untitled": not title,
            "date": _date(f.get("lbldatumPostavljanjaValue")), "title": title or None, "text": None,
            "asker": asker, "party": party, "addressee": _list(f.get("hledokumentiPitanja")),
            "answered": answered, "subject": _list(f.get("lblpodrucjeValue")),
            "signature": (f.get("lblsignaturaValue") or "").strip() or None,
            "session": how if kind == "oral" else None,
            "question_doc": docs.get("PitanjeFonogram"), "answer_doc": docs.get("OdgovorFonogram"),
            "fonogram": (_FONOGRAM.search(page or "") or [None, None])[1],
            "answered_by": _list(f.get("hledokumentiOdgovora")), "url": VIEW.format(qid)}


# -- untitled cards: the question's own text (23 December 2026) --------------------

_HEADING = re.compile(r"(?im)^[ \t]*Z\s*A\s*S\s*T\s*U\s*P\s*N\s*I\s*[ČC]\s*K\s*O\s+"
                      r"P\s*I\s*T\s*A\s*N\s*J\s*E[ \t]*:?[ \t]*$")
_SENTENCE = re.compile(r"(.+?[.?!])(?=\s|$)", re.S)
CLASSIFY_CHARS = 1500
TITLE_CHARS = 300


def question_body(text):
    """The question itself out of its document's text: a written question's
    PDF opens with the Sabor's covering letter to the minister and the
    member's letter head (id 144: "U prilogu upućujem zastupničko pitanje
    ..."), and the question follows its own heading "ZASTUPNIČKO PITANJE".
    The text after the last such heading; the whole text when there is none."""
    text = text or ""
    heads = list(_HEADING.finditer(text))
    body = text[heads[-1].end():] if heads else text
    return "\n".join(" ".join(ln.split()) for ln in body.splitlines() if ln.strip())


def untitled_title(body):
    """A title for an untitled card: the first sentence of the question's own
    text of at least eight words (an oral question opens "Hvala lijepo
    gospodine potpredsjedniče."), clipped to TITLE_CHARS; None for no text."""
    flat = " ".join((body or "").split())
    if not flat:
        return None
    sentences = [s.strip() for s in _SENTENCE.findall(flat)] or [flat]
    pick = next((s for s in sentences if len(s.split()) >= 8), sentences[0])
    return pick if len(pick) <= TITLE_CHARS else pick[:TITLE_CHARS - 1].rstrip() + "…"


def fonogram_question(page, asker):
    """The asker's own words in an oral question's per-question transcript
    (their turns, joined), or None when the transcript is another member's or
    has none of theirs."""
    head, _date_, ts = fonogram_turns(page)
    if not ts or not head or not asker or _f(asker) not in _f(head):
        return None
    mine = [t["text"] for t in ts if _f(t["speaker"]) == _f(asker) and t["text"]]
    return "\n".join(mine) or None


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
            if not q.get("fonogram"):
                return pq_answers.Answer("none", refs=refs)
            try:
                page = self.client.get_text(FONO.format(q["fonogram"]), FEED, "fonogram-{0}".format(qid),
                                            timeout=TIMEOUT)
            except Exception as exc:                    # noqa: BLE001 - fail loud
                return pq_answers.unreadable("the fonogram of oral question {0}: {1}".format(
                    qid, str(exc)[:120]), refs)
            got = oral_answer(page, q["asker"], q["addressee"])
            if got.get("why"):
                return pq_answers.unreadable("oral question {0}: {1}".format(qid, got["why"]), refs)
            who, office = split_official(q["addressee"])
            a.status, a.question_text, a.answer_text = "answered", got["question_text"], got["answer_text"]
            a.answered, a.answered_by = got["answered"], got["answerer"]
            a.ministry = office
            a.refs = refs + got["refs"]
            a.url = FONO.format(q["fonogram"])
            return a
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


# -- oral questions: e-Doc's per-question transcript (fonogram) ----------------------

_TURN = re.compile(r'(?is)<div class="contentHeader speaker">\s*(?:<[^>]+>\s*)*?<h2>(.*?)</h2>(.*?)'
                   r'(?=<div class="contentHeader speaker">|<div id="ctl00_ContentPlaceHolder_rptMain_ctl\d+_divTileShape|$)')
_DD = re.compile(r'(?is)<dd class="textColor">(.*?)</dd>')
_FHEAD = re.compile(r'(?is)id="ctl00_ContentPlaceHolder_lblZastupnikSazivSjednicaDatum">(.*?)</span>')
_DATUM = re.compile(r'hdnDatum" value="(\d{1,2})\.(\d{1,2})\.(\d{4})\.')
_UPADICA = re.compile(r"…?\s*/\s*Upadica\b[^/]*/\s*…?")
_SPEAKER = re.compile(r"^(?P<name>[^()]+?)\s*(?:\((?P<party>[^()]*)\))?\s*$")


def _lines(fragment):
    t = re.sub(r"(?i)<br\s*/?>", "\n", fragment or "")
    t = htmlmod.unescape(re.sub(r"<[^>]+>", " ", t)).replace("\xa0", " ")
    return "\n".join(" ".join(ln.split()) for ln in t.splitlines() if ln.strip())


def _f(name):
    return " ".join((name or "").lower().replace(",", " ").split())


def fonogram_turns(page):
    """(header, ISO date, [{speaker, party, text}]) of one question's transcript."""
    head = _FHEAD.search(page or "")
    d = _DATUM.search(page or "")
    date = "{0}-{1:02d}-{2:02d}".format(int(d.group(3)), int(d.group(2)), int(d.group(1))) if d else None
    out = []
    for h2, body in _TURN.findall(page or ""):
        m = _SPEAKER.match(_lines(h2))
        text = _UPADICA.sub(" ", "\n".join(_lines(x) for x in _DD.findall(body)))
        text = "\n".join(" ".join(ln.split()) for ln in text.splitlines() if ln.strip())
        out.append({"speaker": m.group("name").strip() if m else _lines(h2),
                    "party": (m.group("party") or None) if m else None, "text": text})
    return (_lines(head.group(1)) if head else None), date, out


def oral_answer(page, asker, addressee):
    """{question_text, answer_text, answered, answerer, refs} or {why}."""
    head, date, ts = fonogram_turns(page)
    if not ts:
        return {"why": "no transcript turns under the question's fonogram"}
    if not head or not asker or _f(asker) not in _f(head):
        return {"why": "the fonogram is {0!r}, not {1}'s".format(head, asker)}
    who = [_f(p.split(" / ")[0]) for p in (addressee or "").split(";") if p.strip()]
    chair = _f(ts[0]["speaker"]) if _f(ts[0]["speaker"]) != _f(asker) else None
    gov = [t for t in ts if _f(t["speaker"]) in who]
    refs = [head, "aktualno prijepodne {0}".format(date)]
    if not gov:
        asked = [i for i, t in enumerate(ts) if _f(t["speaker"]) == _f(asker)]
        gov = [t for t in ts[asked[0] + 1:] if _f(t["speaker"]) not in (_f(asker), chair)][:1] if asked else []
        refs.append("answered by {0}, not the addressee".format(gov[0]["speaker"] if gov else "nobody"))
    if not gov:
        return {"why": "no answering turn in the fonogram"}
    q = [t["text"] for t in ts if _f(t["speaker"]) == _f(asker)]
    return {"question_text": q[0] if q else None, "answer_text": "\n\n".join(t["text"] for t in gov),
            "answered": date, "answerer": gov[0]["speaker"],
            "refs": refs + ["{0} answering turn(s), answered orally".format(len(gov))]}


def make_reader(client):
    return CroatiaReader(client)
