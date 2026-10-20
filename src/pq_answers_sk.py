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
        self._records = None
        self._members = None

    def candidates(self, conn):
        return pq_answers.on_ground_rows(
            conn, "SELECT 'int:' || int_id AS key, int_id, term, submitted AS date, "
                  "subject AS title, areas, answered, state FROM sk_interpellations")

    def apply(self, conn, row, result):
        return amendtext.apply_columns(conn, self.table, self.key_col, int(row["int_id"]), result)

    def _od(self, path, slug):
        return self.client.get_json(OPENDATA + path, FEED, slug, timeout=TIMEOUT)

    def records(self):
        if self._records is None:
            got = self._od("Interpellation/Interpellations?termNr={0}".format(TERM),
                           "interpellations-{0}".format(TERM))
            self._records = {int(r["id"]): r for r in got or [] if r.get("id") is not None}
        return self._records

    def members(self):
        if self._members is None:
            got = self._od("MP/MembersOfParliament?termNr={0}".format(TERM), "members-{0}".format(TERM))
            self._members = {r["personKey"]: r["mpId"] for r in got or []
                             if r.get("personKey") and r.get("mpId") is not None}
        return self._members

    def doc_text(self, doc_id):
        raw = self.client.get_bytes(DOWNLOAD.format(doc_id), FEED, "doc-{0}".format(doc_id),
                                    timeout=TIMEOUT)
        return pq_scan.pdf_text(raw, "slk", self.ocr_mod)

    def fetch(self, row):
        iid = int(row["int_id"])
        rec = self.records().get(iid)
        if rec is None:
            return pq_answers.unreadable("interpellation {0} is not in the open data of term {1}"
                                         .format(iid, TERM))
        url = WEB.format(iid)
        page = self.client.get_text(url, FEED, "interpelacia-{0}".format(iid), timeout=TIMEOUT)
        docs = documents(page)
        refs = ["int:{0}".format(iid)] + ["doc:{0}".format(d) for d, k, _ in docs if k != "other"]
        if rec.get("registrationNrInt"):
            refs.append(rec["registrationNrInt"])
        mp = self.members().get(rec.get("questionerPersonKey"))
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


def make_reader(client):
    return SlovakiaReader(client)
