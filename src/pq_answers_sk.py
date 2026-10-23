"""Slovakia: the government's answer to a Národná rada interpellation (19 October 2026).

src/pq_answers.py is the design; this is the Národná rada's source and
identifiers.

THE QUESTIONS. tools/sk_rollcalls.py stores the term's interpellations in
sk_interpellations from the open data (Interpellation/Interpellations,
keyed by the open data's own `id`), classified on the subject line ("vo
veci ..."); the edition's item key is 'int:<id>' (src/editions/sk.py,
interpellations()). Neither the interpellation's text nor the answer was
read.

THE SOURCE, measured 19 October 2026:

  * the open data (www.nrsr.sk/opendata/1/sk/..., robots_guard.DOCUMENTED_APIS
    as the collector reads it): Interpellation/Interpellations?termNr=9, one
    call for the term (366 records), gives each interpellation's
    questionerPersonKey ('Zuzana.Mesterova'), the respondent's name and post
    ('minister vnútra SR'), the dates (submission, expedition to the
    government, answer delivered) and the state; MP/MembersOfParliament
    gives each member's personKey beside their mpId (sk_members.mp_id). So
    the asker joins the member table by the parliament's own two keys, never
    by name. Both lists are read once per run.
  * the interpellation's web page (www.nrsr.sk/web/Default.aspx?sid=
    schodze/interpelacia&ID=<id>, a plain GET; www.nrsr.sk has no robots.txt,
    asked every run by the guard) lists the attached documents by their own
    DocID with their kind in the link: "Interpelácia č. 53 Tlač č. 1410
    (Interpelácia)" and "... (Odpoveď na interpeláciu)", each downloaded from
    Dynamic/Download.aspx?DocID=<n>.

THE DOCUMENTS ARE SCANS. Every one sampled (interpellations 2669 of 2023
and 4016 of 2026, question and answer: 4 PDFs) is one image a page with no
text layer, so they are read by OCR (src/pq_scan.py, Tesseract 'slk', the
Mini's X7 approval). Where OCR is not installed (it was on neither machine
on 19 October 2026) an answered interpellation is a gap, "could not read the
answer (scanned PDF with no text layer; OCR not available here ...)", never
"unanswered". An unanswered one is stored as unanswered with its due date
even when its own scan cannot be read (the open data's state and dates say
so; refs records why the question text is missing).

OPEN DATA ONLY (21 October 2026). Since 20 October www.nrsr.sk answers
programs with a BunkerWeb bot check, and on 21 October the Kancelária NR SR
let programs read /opendata/ only (robots_guard.OWNER_SCOPES). The
interpellation pages and the scans are outside that, so the reader no
longer asks for them (on 21 October each one came back as the bot check's
page, read as "no answer document": a gap that blamed the wrong thing).
It answers from the open data alone (from_open_data): answered, with the
date, the ministry and the minister, or unanswered with the due date; no
question or answer text, and refs say why. The open data's record also
names the answer's print (answerBillNr), the sitting that debated it and
the vote on it; Bill/Documents?id=<print's open-data id> lists that print's
documents by name, but the open data serves no file.

STATUS. answered: the open data gives answerDeliveryDate, and the page lists
the answer document. unanswered: no answer date; due 30 days after the
interpellation was sent to the government (Ústava SR čl. 80 ods. 1;
expeditionDateInt, else the submission date). An answer date with no
document on the page is a gap. The ministry is respondentPostName and the
minister respondentPersonName, as the open data prints them.
"""

from __future__ import annotations

import datetime
import html as htmlmod
import re

from src import amendtext, pq_answers, pq_scan

OPENDATA = "https://www.nrsr.sk/opendata/1/sk/"
WEB = "https://www.nrsr.sk/web/Default.aspx?sid=schodze/interpelacia&ID={0}"
DOWNLOAD = "https://www.nrsr.sk/web/Dynamic/Download.aspx?DocID={0}"
FEED = "sk-pq-answers"
TERM = 9
TIMEOUT = 120
DUE_DAYS = 30
_DOC = re.compile(r"(?is)Download\.aspx\?DocID=(\d+)['\"][^>]*>\s*<img[^>]*alt=\"([^\"]*)\"")


def documents(page):
    """[(DocID, kind, label)] from an interpellation's page: kind 'question'
    or 'answer' by the link's own '(Interpelácia)' / '(Odpoveď na
    interpeláciu)', else 'other'."""
    out = []
    for doc_id, alt in _DOC.findall(page or ""):
        label = htmlmod.unescape(alt).strip()
        low = label.lower()
        if low.endswith("(odpoveď na interpeláciu)"):
            kind = "answer"
        elif low.endswith("(interpelácia)"):
            kind = "question"
        else:
            kind = "other"
        out.append((int(doc_id), kind, label))
    return out


def iso(d):
    return (d or "")[:10] or None


def plus_days(d, n):
    try:
        return (datetime.date.fromisoformat(d[:10]) + datetime.timedelta(days=n)).isoformat()
    except (TypeError, ValueError):
        return None


class SlovakiaReader(pq_answers.Reader):
    cc = "sk"
    version = "1"
    table = "sk_interpellations"
    key_col = "int_id"
    member_table = "sk_members"
    member_key = "mp_id"
    language = "sk"

    def __init__(self, client, ocr_mod=None):
        self.client = client
        self.ocr_mod = ocr_mod
        # Per term (the history backfill reads earlier terms' interpellations,
        # 23 October 2026: Chris, "backfill everyone back to 2010").
        self._records = {}
        self._members = {}

    def candidates(self, conn):
        return pq_answers.on_ground_rows(
            conn, "SELECT 'int:' || int_id AS key, int_id, term, submitted AS date, "
                  "subject AS title, areas, answered, state FROM sk_interpellations")

    def apply(self, conn, row, result):
        return amendtext.apply_columns(conn, self.table, self.key_col, int(row["int_id"]), result)

    def _od(self, path, slug):
        return self.client.get_json(OPENDATA + path, FEED, slug, timeout=TIMEOUT)

    def records(self, term=TERM):
        if term not in self._records:
            got = self._od("Interpellation/Interpellations?termNr={0}".format(term),
                           "interpellations-{0}".format(term))
            self._records[term] = {int(r["id"]): r for r in got or [] if r.get("id") is not None}
        return self._records[term]

    def members(self, term=TERM):
        if term not in self._members:
            got = self._od("MP/MembersOfParliament?termNr={0}".format(term), "members-{0}".format(term))
            self._members[term] = {r["personKey"]: r["mpId"] for r in got or []
                                   if r.get("personKey") and r.get("mpId") is not None}
        return self._members[term]

    def doc_text(self, doc_id):
        raw = self.client.get_bytes(DOWNLOAD.format(doc_id), FEED, "doc-{0}".format(doc_id),
                                    timeout=TIMEOUT)
        return pq_scan.pdf_text(raw, "slk", self.ocr_mod)

    def fetch(self, row):
        iid = int(row["int_id"])
        term = int(row["term"] or TERM) if "term" in row.keys() else TERM
        rec = self.records(term).get(iid)
        if rec is None:
            return pq_answers.unreadable("interpellation {0} is not in the open data of term {1}"
                                         .format(iid, term))
        rec = dict(rec, _term=term)
        url = WEB.format(iid)
        why = self.web_refusal(url)
        if why:
            return self.from_open_data(rec, url, why)
        page = self.client.get_text(url, FEED, "interpelacia-{0}".format(iid), timeout=TIMEOUT)
        docs = documents(page)
        refs = ["int:{0}".format(iid)] + ["doc:{0}".format(d) for d, k, _ in docs if k != "other"]
        if rec.get("registrationNrInt"):
            refs.append(rec["registrationNrInt"])
        mp = self.members(rec.get("_term", TERM)).get(rec.get("questionerPersonKey"))
        a = pq_answers.Answer("unanswered", asker=rec.get("questionerPersonName"),
                              asker_id=None if mp is None else str(mp), url=url, refs=refs,
                              language="sk")
        methods = set()
        qdocs = [d for d, k, _ in docs if k == "question"]
        if qdocs:
            try:
                a.question_text, m = self.doc_text(qdocs[0])
                methods.add(m)
            except pq_scan.Unreadable as exc:
                a.refs.append("question text: {0}".format(str(exc)[:120]))
        answered = iso(rec.get("answerDeliveryDate"))
        adocs = [d for d, k, _ in docs if k == "answer"]
        if not answered and not adocs:
            a.due = plus_days(rec.get("expeditionDateInt") or rec.get("submissionDateInt"), DUE_DAYS)
            return a
        if not adocs:
            return pq_answers.unreadable("answer delivered {0} but no answer document on {1}".format(
                answered, url), refs)
        texts = []
        for d in adocs:
            try:
                t, m = self.doc_text(d)
            except pq_scan.Unreadable as exc:
                return pq_answers.unreadable("answer document {0}: {1}".format(d, exc), refs)
            methods.add(m)
            texts.append(t)
        if "ocr" in methods:
            a.refs.append("ocr:tesseract")
        a.status = "answered"
        a.answer_text = "\n\n".join(texts)
        a.answered = answered
        a.ministry = rec.get("respondentPostName") or rec.get("addresseePostName")
        a.answered_by = rec.get("respondentPersonName")
        return a


    def web_refusal(self, url):
        """Why the owner's scope refuses the interpellation's web page
        (robots_guard.OWNER_SCOPES), or None; a client with no scopes
        refuses nothing."""
        ask = getattr(self.client, "scope_refusal", None)
        return ask(url) if callable(ask) else None

    def from_open_data(self, rec, url, why):
        """The answer as far as the open data alone says (21 October 2026).

        The page and its scans are under www.nrsr.sk/web/, outside what the
        Kancelária NR SR lets programs read, so no text is read. The open
        data still says whether and when the government answered, who
        answered for which ministry, and the answer's own registration
        number and print (answerBillNr), so an answered interpellation is
        stored as answered with no text (pq_answers re-checks such a row
        every week, so its text is read the day a route opens) and an
        unanswered one is unanswered with its due date. The reason the text
        is missing is in refs, never silent."""
        iid = int(rec["id"])
        refs = ["int:{0}".format(iid)]
        for k in ("registrationNrInt", "answerRegNumber"):
            if rec.get(k):
                refs.append(rec[k])
        if rec.get("answerBillNr"):
            refs.append("answer print {0}".format(str(rec["answerBillNr"]).strip()))
        refs.append("text not read: {0}".format(why.split(";")[0]))
        mp = self.members(rec.get("_term", TERM)).get(rec.get("questionerPersonKey"))
        a = pq_answers.Answer("unanswered", asker=rec.get("questionerPersonName"),
                              asker_id=None if mp is None else str(mp), url=url, refs=refs,
                              language="sk")
        answered = iso(rec.get("answerDeliveryDate"))
        if not answered:
            a.due = plus_days(rec.get("expeditionDateInt") or rec.get("submissionDateInt"), DUE_DAYS)
            return a
        a.status = "answered"
        a.answered = answered
        a.ministry = rec.get("respondentPostName") or rec.get("addresseePostName")
        a.answered_by = rec.get("respondentPersonName")
        return a


def make_reader(client):
    return SlovakiaReader(client)
