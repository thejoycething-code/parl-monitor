"""Poland: the government's reply to a Sejm interpellation or written question (19 October 2026).

src/pq_answers.py is the design; this is the Sejm's source and identifiers.

THE QUESTIONS. tools/pl_chamber.py stores the term's interpelacje and
zapytania poselskie in pl_questions, keyed 'I 10/<num>' (interpellation) or
'Z 10/<num>' (written question), the key the edition gives the question's
item (src/chamber_store.edition_items). It classifies the title alone; the
question's body and the reply were never read.

THE SOURCE. The Sejm's open API (api.sejm.gov.pl, keyless, documented at
api.sejm.gov.pl and listed in robots_guard.DOCUMENTED_APIS, as the collector
reads it):

    /sejm/term10/interpellations/<num>            (or /writtenQuestions/<num>)
        the question: `from` (API member ids, pl_members.mp_id), `to` (the
        ministers asked), receiptDate, sentDate (passed to the government),
        and `replies`, each with its own `key`, `from` (who signed, "Sekretarz
        stanu Jan Szyszko"), receiptDate, `prolongation` (a DELAY NOTICE, not
        an answer: "podsekretarz stanu ... - Anita Sowińska", with no key and
        no body) and `onlyAttachment` (the text is a PDF)
    .../<num>/body                                the question as HTML
    .../<num>/reply/<key>/body                    one reply as HTML: "Odpowiadający:
                                                  sekretarz stanu w Ministerstwie
                                                  Edukacji Narodowej Katarzyna
                                                  Lubnauer", the date, the letter
    .../attachment/<id>/<name>.pdf                a reply's PDF (same host)

THE LINK is the question's own number and each reply's own key, both from
the API: nothing is matched on a title. Measured 19 October 2026: replies
since mid-2026 mostly carry the letter as HTML; older ones are often "Treść
odpowiedzi znajduje się w załączniku" with the PDF (a ministry's exported
letter, with a text layer: 137 KB, read whole by pypdf). A reply PDF that is
a scan goes to OCR (src/pq_scan.py, 'pol'); without OCR it is a gap.

STATUS.
  * answered: at least one reply that is not a delay notice; the answer is
    every such reply in order, each headed with its date and signatory, and
    `answered` is the latest one's date;
  * partial: the question went to several ministers (`to`) and fewer
    substantive replies than ministers have come (a reply names its
    signatory, not always the ministry asked, so a count is the honest test);
  * unanswered: no substantive reply. `due` is 21 days after the question
    was sent to the government (Regulamin Sejmu art. 192 ust. 1 for an
    interpellation, art. 193 ust. 4 for a written question), except when a
    delay notice has come, which moves the date by a length the API does not
    give: then no due date.

The ministry is the reply's "Odpowiadający" line with the signatory's name
cut off, and from its "w Ministerstwie ..." onward where it has one, its head
noun put back from the locative ("Ministerstwie Finansów" -> "Ministerstwo
Finansów"); else the minister asked. A PDF letter's letterhead (the address,
the case number, the Marshal's name) before its salutation is cut. The asker is the
question's "Zgłaszający" line, the id its first `from`.

tools/pl_chamber.py (19 October 2026) no longer records a delay notice as
the date answered.

A QUESTION LISTED BEFORE ITS BODY (21 October 2026, branch pq-answers-fix):
the API lists an interpellation a day or two before /body is published
(I 10/20480 and I 10/20456 that day: the record, no reply, /body a 404), and
each was a gap. With no reply it is now 'unanswered', its text read on the
next look (refs: "question text not published yet"); a 404 body on a
question that HAS a reply is still a gap. The API's answerDelayedDays is
how late the answer already is (19780: sent 17 September, due 8 October,
13 on 21 October), not an extension, so it moves no due date.
"""

from __future__ import annotations

import datetime
import re

from src import pq_answers, pq_scan
from src.chamber_store import html_text

API = "https://api.sejm.gov.pl/sejm"
FEED = "pl-pq-answers"
TIMEOUT = 150
DUE_DAYS = 21
_KEY = re.compile(r"^([IZ])\s+(\d+)/(\d+)$")
_P_CLASS = re.compile(r'(?is)<p class="(int-recipient|int-title|intAuthor|intDate|intDateTresc)">(.*?)</p>')
_H1 = re.compile(r"(?is)<h1>.*?</h1>|<h2 class=\"attachments\">.*$|<title>.*?</title>")
NOMINATIVE = (("Ministerstwie", "Ministerstwo"), ("Kancelarii", "Kancelaria"), ("Urzędzie", "Urząd"))
# A letter's salutation: what comes before it is letterhead (address, case
# number, "Pan Szymon Hołownia Marszałek Sejmu RP"), cut from a PDF's text.
_SALUTATION = re.compile(r"(?m)^\s*Szanown[ay]\b")
LETTERHEAD_CHARS = 2500
_ONLY_ATTACHMENT = re.compile(r"(?i)treść odpowiedzi znajduje się w załącznik")


TERMS = (7, 8, 9, 10)


def parse_key(key):
    """('interpellations' | 'writtenQuestions', term, num) or None."""
    m = _KEY.match((key or "").strip())
    if not m:
        return None
    return ("interpellations" if m.group(1) == "I" else "writtenQuestions", int(m.group(2)),
            int(m.group(3)))


def body_parts(page):
    """({header class: plain text}, the body's own words) from a question's or
    a reply's HTML."""
    head = {}
    for cls, frag in _P_CLASS.findall(page or ""):
        head.setdefault(cls, " ".join(html_text(frag).split()))
    rest = _P_CLASS.sub(" ", page or "")
    rest = _H1.sub(" ", rest)
    return head, html_text(rest).strip()


def signatory_name(sender):
    """'Sekretarz stanu Jan Szyszko' -> 'Jan Szyszko'; the words after the
    last lowercase one (the office), or after ' - '."""
    s = " ".join((sender or "").split())
    if " - " in s:
        return s.rsplit(" - ", 1)[1].strip() or None
    words = s.split(" ")
    last_lower = max([i for i, w in enumerate(words) if i > 0 and w[:1].islower()] or [0])
    name = " ".join(words[last_lower + 1:]) if last_lower else " ".join(words[2:])
    if re.search(r"\b(?:Ministerstw|Kancelari|Urzęd|Urząd)", name):
        name = " ".join(words[-2:])          # the office ran into the name: its last two words
    return name or None


def ministry_of(responding, name):
    """The answering office from the reply's 'Odpowiadający' line."""
    s = " ".join((responding or "").split())
    if not s:
        return None
    if name and s.endswith(name):
        s = s[:-len(name)].rstrip(" ,-")
    m = re.search(r"\bw\s+((?:Ministerstwie|Kancelarii|Urzędzie)\b.*)$", s)
    if not m:
        return s or None
    office = m.group(1)
    # The head noun back from the locative ("w Ministerstwie Finansów") to the
    # name as the office prints it ("Ministerstwo Finansów"); the rest is
    # genitive already.
    for loc, nom in NOMINATIVE:
        if office.startswith(loc + " "):
            return nom + office[len(loc):]
    return office


def drop_letterhead(text):
    """A reply letter from its salutation on, when the salutation comes within
    its opening LETTERHEAD_CHARS; else the text as read."""
    m = _SALUTATION.search(text or "")
    return text[m.start():].strip() if m and m.start() <= LETTERHEAD_CHARS else (text or "")


def iso(d):
    return (d or "")[:10] or None


def plus_days(d, n):
    try:
        return (datetime.date.fromisoformat(d[:10]) + datetime.timedelta(days=n)).isoformat()
    except (TypeError, ValueError):
        return None


class PolandReader(pq_answers.Reader):
    cc = "pl"
    version = "2"         # 2: no heading of ours in the text; letterhead cut; nominative ministry
    table = "pl_questions"
    key_col = "question_id"
    member_table = "pl_members"
    member_key = "mp_id"
    language = "pl"

    def __init__(self, client):
        self.client = client

    def candidates(self, conn):
        return pq_answers.on_ground_rows(
            conn, "SELECT question_id AS key, kind, date, title, areas, url, answered "
                  "FROM pl_questions")

    def _get(self, url, slug, kind="json"):
        if kind == "json":
            return self.client.get_json(url, FEED, slug, timeout=TIMEOUT)
        if kind == "text":
            return self.client.get_text(url, FEED, slug, timeout=TIMEOUT)
        return self.client.get_bytes(url, FEED, slug, timeout=TIMEOUT)

    def reply_text(self, path, num, rep, term=10):
        """(text, Odpowiadający line, method) of one substantive reply."""
        page = self._get("{0}/term{4}/{1}/{2}/reply/{3}/body".format(API, path, num, rep["key"], term),
                         "{0}-{1}-reply-{2}".format(path, num, rep["key"]), "text")
        head, words = body_parts(page)
        responding = re.sub(r"^Odpowiadając[ya]:\s*", "", head.get("intAuthor") or "")
        method = "html"
        if rep.get("onlyAttachment") or _ONLY_ATTACHMENT.search(words) or len(words) < 40:
            texts = []
            for att in rep.get("attachments") or []:
                url = att.get("URL") or ""
                if not url.lower().endswith(".pdf"):
                    continue
                raw = self._get(url, "{0}-{1}-att-{2}".format(path, num, att.get("name")), "bytes")
                text, method = pq_scan.pdf_text(raw, "pol")
                texts.append(drop_letterhead(text))
            if texts:
                words = "\n\n".join(texts)
            elif rep.get("onlyAttachment"):
                raise pq_scan.Unreadable("reply {0}: text is in an attachment, none listed".format(
                    rep["key"]))
        return words, responding, method

    def fetch(self, row):
        parsed = parse_key(row["key"])
        if not parsed:
            return pq_answers.unreadable("not a Sejm question key: {0}".format(row["key"]))
        path, term, num = parsed
        # Earlier terms since the history backfill (23 October 2026: Chris,
        # "backfill everyone back to 2010"): the 7th on (the 6th has no list).
        if term not in TERMS:
            return pq_answers.unreadable("term {0} is not read (terms {1}-{2})".format(
                term, min(TERMS), max(TERMS)))
        tag = "" if term == 10 else "t{0}-".format(term)
        rec = self._get("{0}/term{3}/{1}/{2}".format(API, path, num, term),
                        "{0}{1}-{2}".format(tag, path, num))
        if not isinstance(rec, dict) or rec.get("num") is None:
            return pq_answers.unreadable("the API returned no question {0}".format(row["key"]))
        replies = sorted(rec.get("replies") or [], key=lambda r: r.get("receiptDate") or "")
        try:
            qpage = self._get("{0}/term{3}/{1}/{2}/body".format(API, path, num, term),
                              "{0}{1}-{2}-body".format(tag, path, num), "text")
        except Exception as exc:                        # noqa: BLE001 - FetchError, or a stub's
            # A question is listed a day or two before its body is published
            # (I 10/20480 and 20456 on 21 October 2026: the record, no reply,
            # /body a 404). With no reply it is unanswered and its text is
            # read on the next look; with a reply, a missing body is a gap.
            from src.chamber_store import not_found
            if not not_found(exc) or replies:
                raise
            qpage = ""
        qhead, qwords = body_parts(qpage)
        asker = re.sub(r"^Zgłaszając[ya]:\s*", "", qhead.get("intAuthor") or "") or None
        signers = [str(x) for x in rec.get("from") or []]
        to = [t for t in rec.get("to") or [] if t]
        question = "\n".join(x for x in (qhead.get("int-recipient"), qhead.get("int-title"), qwords)
                             if x) or None
        web = next((l.get("href") for l in rec.get("links") or []
                    if l.get("rel") == "web-description"), row.get("url"))
        delays = [r for r in replies if r.get("prolongation")]
        real = [r for r in replies if not r.get("prolongation") and r.get("key")]
        refs = [row["key"]] + ["reply:" + r["key"] for r in real]
        if not qpage:
            refs.append("question text not published yet")
        a = pq_answers.Answer("unanswered", question_text=question, asker=asker,
                              asker_id=signers[0] if signers else None, url=web, refs=refs,
                              language="pl")
        if not real:
            if not delays:
                a.due = plus_days(rec.get("sentDate") or rec.get("receiptDate"), DUE_DAYS)
            if delays:
                a.refs.append("delay notice {0}".format(iso(delays[-1].get("receiptDate"))))
            return a
        parts, ministries, by, methods = [], [], None, set()
        for rep in real:
            try:
                text, responding, method = self.reply_text(path, num, rep, term)
            except pq_scan.Unreadable as exc:
                return pq_answers.unreadable("reply {0}: {1}".format(rep["key"], exc), refs)
            methods.add(method)
            name = signatory_name(rep.get("from"))
            by = name or by
            ministry = ministry_of(responding, name)
            if ministry and ministry not in ministries:
                ministries.append(ministry)
            # Replies joined in order, with no heading of ours: the key line is
            # chosen from the answer's own sentences (dates and signatories are
            # in `answered`, `answered_by`, `ministry` and refs).
            parts.append(text)
        if not "".join(parts).strip():
            return pq_answers.unreadable("replies listed but empty", refs)
        if "ocr" in methods:
            a.refs.append("ocr:tesseract")
        a.status = "partial" if len(to) > 1 and len(real) < len(to) else "answered"
        a.answer_text = "\n\n".join(parts)
        a.answered = iso(real[-1].get("receiptDate"))
        a.ministry = "; ".join(ministries) or "; ".join(to) or None
        a.answered_by = by
        link = next((l.get("href") for l in real[-1].get("links") or []
                     if l.get("rel") == "web-body"), None)
        a.url = link or web
        return a


def make_reader(client):
    return PolandReader(client)
