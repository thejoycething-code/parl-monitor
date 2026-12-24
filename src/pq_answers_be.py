"""Belgium: the minister's answer to a written question in the Chamber (19 October 2026).

src/pq_answers.py is the design; this is the Chamber's source and identifiers.

THE QUESTIONS are collected by tools/be_chamber.py (the "questions" feed,
built the same day): the Chamber's own search lists every written question
deposited since a date, with its dossier id, author (member key), minister
asked, title, deposit and due dates; the questions on our ground by their
Dutch and French titles go to be_questions, keyed
"<legislature>-<department>-<number>" ("56-1454-0196"). Why not
data.lachambre.be: tools/be_chamber.py's docstring (empty for legislature
56 on 19 October 2026).

THE SOURCE of the text: the question's own page on www.lachambre.be
(/kvvcr/showpage.cfm?section=qrva&cfm=qrvaXml.cfm?legislat=56&dossierID=
<id>.xml), the page the site's search and the Bulletin des Questions et
Reponses ecrites link to. robots.txt allows it; its "Crawl-delay: 5" is kept
(the client's host throttle, as tools/be_rollcalls.py sets it). A labelled
table, in French or Dutch as asked: Auteur, Departement, Titre, Date de
depot, Langue (F or N: the language the member wrote in), Statut question,
Date de delai, Question, then for each answer Statut, Publication reponse
(the bulletin, "B054"), Date publication and Reponse. MEASURED 19 October
2026: the bulletin part of the dossier id is ignored by the page ("Bxxx"
and "b054" give the same question once printed), so the stored URL stays
good after the question is printed.

THE LINK is the Chamber's own: the dossier id the search printed, stored as
be_questions.url. Never a title.

THE TEXTS are read in the member's own language (Langue): the page the
collector stored is read first, and the other language's page when the
question was written in it (a second request, five seconds later), so the
question and the answer are the Chamber's original words, never its
translation. language is 'nl' or 'fr' accordingly.

EARLIER LEGISLATURES (13 November 2026): THE CHAMBER'S OPEN DATA. The
history backfill's questions of the 52nd to 55th come from
data.lachambre.be/v0/qrva (tools/be_chamber.py), whose record of one
question (/v0/qrva/<SDOCNAME>, XML) holds the question's texts and every
answer in both languages: LANG, DEPOTDAT, DELAIDAT, DEPTN/DEPTF, AUT,
TEXTQN/TEXTQF, and per answer n (NUMAn > 0) PUBLICAn ("B103, , 14/02/2023,
20222023": the bulletin and its date), STATUSAn, CASAn and TEXTAnN/TEXTAnF.
The collector hands that record to od_answer() and so to pq_answers.process
as it reads it, and keeps the open-data id (SDOCNAME) among the answer's
refs ("od:<SDOCNAME>"). A later read of such a question (an unanswered one, re-checked) asks
the open data again by that id, never www.lachambre.be: the Chamber's
firewall refused our crawl of the old legislatures' pages on 13 November
2026. The id is only that, the Chamber's own: it cannot be derived from the
page's dossier id (it carries DEPTPRES, the department's order in the
government, where the page carries DEPTNUM).

STATUS. A Reponse: 'answered', dated by its Date publication (the bulletin
that printed it: the Chamber publishes no date of the answer itself). An
answer sent straight to the member because of its size ("reponse directe
(depot greffe)") prints only the registry's note that it was sent; that
note is stored as the answer's text, so the edition says so, verbatim. No
answer: 'unanswered', with the due date (Date de delai). A question the
page marks withdrawn (retiree / ingetrokken): 'withdrawn'. The ministry is
the Departement as printed (the minister asked, who answers); no minister's
name is printed. The asker's member key is be_members.member_key.
"""

from __future__ import annotations

import html as htmlmod
import re
import unicodedata

from src import pq_answers

HOST = "https://www.lachambre.be"
FEED = "be-pq-answers"
CRAWL_DELAY_S = 5.0          # www.lachambre.be's robots.txt (tools/be_rollcalls.py)

ROW = re.compile(r"(?is)<tr>\s*<td[^>]*>\s*(?:<i>)?([^<]{2,40}?)(?:</i>)?\s*</td>\s*<td[^>]*>(.*?)</td>\s*</tr>")
AUTHOR = re.compile(r"^(.*?),\s*([^,()]*?)\s*\((\w{5})\)\s*$")
DMY = re.compile(r"(\d{2})/(\d{2})/(\d{4})")
WITHDRAWN = re.compile(r"retir|ingetrokken|vervallen|caduc", re.I)
LANG = {"f": "fr", "n": "nl", "d": "de"}

# Labels, accent- and case-free, in both languages.
LABELS = {
    "auteur": "author", "departement": "department", "titre": "title", "titel": "title",
    "date de depot": "date", "datum indiening": "date", "langue": "language", "taal": "language",
    "statut question": "q_status", "status vraag": "q_status",
    "date de delai": "due", "termijndatum": "due", "question": "question", "vraag": "question",
    "statut": "a_status", "status": "a_status", "publication reponse": "bulletin",
    "publicatie antwoord": "bulletin", "date publication": "published",
    "publicatiedatum": "published", "reponse": "answer", "antwoord": "answer",
}


def _fold(text):
    text = unicodedata.normalize("NFKD", text or "")
    return " ".join("".join(c for c in text if not unicodedata.combining(c)).lower().split())


def _decode(raw):
    if isinstance(raw, str):
        return raw
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def _text(markup):
    """Paragraphs of an HTML fragment as lines."""
    s = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", markup or "")
    s = re.sub(r"(?i)<br\s*/?>|</p>|<p\b[^>]*>|</li>|</div>", "\n", s)
    s = htmlmod.unescape(re.sub(r"<[^>]+>", " ", s)).replace("\xa0", " ")
    lines = [" ".join(ln.split()) for ln in s.split("\n")]
    return "\n".join(ln for ln in lines if ln).strip()


def _iso(dmy):
    m = DMY.search(dmy or "")
    return "{0}-{1}-{2}".format(m.group(3), m.group(2), m.group(1)) if m else None


def parse_page(raw):
    """{field: [value text, ...]} of a question's page, in page order."""
    out = {}
    for label, value in ROW.findall(_decode(raw)):
        field = LABELS.get(_fold(htmlmod.unescape(label)))
        if field:
            out.setdefault(field, []).append(_text(value))
    return out


def page_url(url, lang):
    return re.sub(r"language=(?:fr|nl)", "language={0}".format(lang), url, count=1)


def dossier_id(url):
    m = re.search(r"dossierID=([\w-]+?)(?:\.xml)?(?:&|$)", url or "")
    return m.group(1) if m else None


def answer_from(page, key, url, lang):
    """The Answer a parsed page holds."""
    def one(field):
        vals = page.get(field) or []
        return vals[0] if vals else None
    if not page.get("question") and not page.get("title"):
        return pq_answers.unreadable("the page of question {0} has no question table".format(key),
                                     [key])
    refs = [key] + ([dossier_id(url)] if dossier_id(url) else []) + \
        [b for b in page.get("bulletin") or [] if b]
    a = pq_answers.Answer("unanswered", question_text=one("question"), ministry=one("department"),
                          url=url, refs=refs, language=lang)
    au = AUTHOR.match(" ".join((one("author") or "").split()))
    if au:
        a.asker, a.asker_id = " ".join(au.group(1).split()), au.group(3)
    else:
        a.asker = one("author")
    answers = [x for x in page.get("answer") or [] if x]
    if answers:
        a.status, a.answer_text = "answered", "\n\n".join(answers)
        dates = sorted(d for d in (_iso(x) for x in page.get("published") or []) if d)
        a.answered = dates[-1] if dates else None
        return a
    statuses = " ".join((page.get("q_status") or []) + (page.get("a_status") or []))
    if WITHDRAWN.search(statuses):
        a.status = "withdrawn"
        return a
    a.due = _iso(one("due"))
    return a


OD_HOST = "data.lachambre.be"
OD_DOC = "https://data.lachambre.be/v0/qrva/{0}"
# 14 November 2026: the open data answers in the first type the request's
# Accept names, and our client's default puts JSON first; every reader here
# parses XML (Content-Type application/xml when asked for it, probed from the
# Mini). Every open-data request sends this.
OD_ACCEPT = {"Accept": "application/xml, text/xml;q=0.9"}
OD_THROTTLE_S = 5.0          # no robots.txt (404); the main site's crawl delay, kept
# The open-data id kept among an answer's refs, marked so it is never taken
# for the main site's dossier id (which the www reader keeps there too).
OD_REF = re.compile(r"^od:(\d{2}-(?:B\d{3})?-\d+-\d+-\d{10,})$")
OD_PUBLICA = re.compile(r"(B\d{3})?[^/]*?(\d{2}/\d{2}/\d{4})")


def is_json(raw):
    """True for a JSON reply (the open data's answer to a JSON-first Accept)."""
    return _decode(raw or b"").lstrip()[:1] in ("{", "[")


def od_fields(raw):
    """{TAG: text} of the one QRVADOC (or QRVADOCSUMMARY) record in an open-data reply."""
    t = _decode(raw)
    rec = re.search(r"(?s)<(QRVADOC(?:SUMMARY)?)>(.*)</\1>", t)
    t = rec.group(2) if rec else t
    out = {}
    for tag, val in re.findall(r"(?s)<([A-Z][A-Z0-9_]*)>(.*?)</\1>", t):
        out.setdefault(tag, " ".join(htmlmod.unescape(val).split()))
    return out


def od_records(raw, tag="QRVADOCSUMMARY"):
    """[{TAG: text}] of each record of a list reply."""
    return [od_fields(m) for m in re.findall(r"(?s)<{0}>.*?</{0}>".format(tag), _decode(raw))]


def od_key(doc):
    """'<legislature>-<DEPTNUM>-<QUESTNUM>', the key the main site's dossier id
    gives (tools/be_chamber.question_key: '56-1454-0196'), or None."""
    leg, dept, num = doc.get("LEGISL"), doc.get("DEPTNUM"), doc.get("QUESTNUM")
    if not (leg and dept and num and dept.isdigit() and num.isdigit()):
        return None
    return "{0}-{1}-{2}".format(leg, dept.zfill(4), num.zfill(4))


def same_question_moved(doc, od_id, key, date):
    """Whether a record whose department number differs from the key's is
    still the question: its own id is the one stored for it, and its
    legislature, number and deposit date are the question's. 23 December
    2026: 117 questions of early 2019 (Michel I to Michel II) re-read with a
    department number other than the one they were filed under, so every
    re-check was refused as another question."""
    leg, _, num = (key.split("-") + ["", "", ""])[:3]
    return bool(doc.get("SDOCNAME") == od_id and doc.get("LEGISL") == leg
                and (doc.get("QUESTNUM") or "").zfill(4) == num
                and date and _iso8(doc.get("DEPOTDAT")) == str(date)[:10])


def od_page_id(doc):
    """The main site's dossier id for the question's page: '<leg>-<bulletin or
    Bxxx>-<DEPTNUM>-<QUESTNUM>-<DOCNAME>' (the page ignores the bulletin part)."""
    key = od_key(doc)
    if not key or not doc.get("DOCNAME"):
        return None
    bul = re.match(r"^\d+-(B\d{3})-", doc.get("SDOCNAME") or "")
    leg, dept, num = key.split("-")
    return "{0}-{1}-{2}-{3}-{4}".format(leg, bul.group(1) if bul else "Bxxx", dept, num,
                                        doc["DOCNAME"])


def _iso8(ymd):
    ymd = (ymd or "").strip()
    return "{0}-{1}-{2}".format(ymd[:4], ymd[4:6], ymd[6:8]) if re.match(r"^\d{8}$", ymd) else None


def od_answer(doc, url=None):
    """The Answer one open-data record holds, in the member's own language."""
    key = od_key(doc)
    if not key:
        return pq_answers.unreadable("open-data record {0} has no department or number".format(
            doc.get("SDOCNAME")), [doc.get("SDOCNAME")] if doc.get("SDOCNAME") else [])
    lang = LANG.get((doc.get("LANG") or "n")[:1].lower(), "nl")
    mine, other = ("F", "N") if lang == "fr" else ("N", "F")
    refs = [key] + (["od:" + doc["SDOCNAME"]] if doc.get("SDOCNAME") else [])
    a = pq_answers.Answer("unanswered", question_text=doc.get("TEXTQ" + mine) or doc.get("TEXTQ" + other),
                          ministry=doc.get("DEPT" + mine) or doc.get("DEPT" + other), url=url,
                          refs=refs, language=lang)
    au = AUTHOR.match(doc.get("AUT") or "")
    if au:
        a.asker, a.asker_id = " ".join(au.group(1).split()), au.group(3)
    else:
        a.asker = doc.get("AUT") or None
    texts, dates = [], []
    n = 0
    while True:                                         # NUMA1, NUMA2, ... while printed
        n += 1
        if "NUMA{0}".format(n) not in doc and "TEXTA{0}{1}".format(n, mine) not in doc:
            break
        text = doc.get("TEXTA{0}{1}".format(n, mine)) or doc.get("TEXTA{0}{1}".format(n, other))
        if not text:
            continue
        texts.append(text)
        pub = OD_PUBLICA.search(doc.get("PUBLICA{0}".format(n)) or "")
        if pub:
            dates.append(_iso(pub.group(2)))
            if pub.group(1) and pub.group(1) not in a.refs:
                a.refs.append(pub.group(1))
    if texts:
        a.status, a.answer_text = "answered", "\n\n".join(texts)
        a.answered = sorted(d for d in dates if d)[-1] if any(dates) else None
        return a
    if WITHDRAWN.search(doc.get("STATUSQ") or "") or re.search(r"withdr", doc.get("STATUSQ") or "", re.I):
        a.status = "withdrawn"
        return a
    a.due = _iso8(doc.get("DELAIDAT"))
    return a


def od_id_of(refs):
    """The open-data id among a stored answer's refs, or None."""
    for r in refs or []:
        m = OD_REF.match(str(r))
        if m:
            return m.group(1)
    return None


FAILED = object()      # a bulletin that could not be fetched this time


class BelgiumReader(pq_answers.Reader):
    cc, table, key_col = "be", "be_questions", "question_id"
    member_table, member_key = "be_members", "member_key"
    language = "nl"
    version = "1"

    def __init__(self, client):
        self.client = client
        try:
            client.set_host_throttle("www.lachambre.be", CRAWL_DELAY_S)
            client.set_host_throttle(OD_HOST, OD_THROTTLE_S)
        except AttributeError:                          # a test's stub client
            pass

    def candidates(self, conn):
        # The open-data id a question read from data.lachambre.be keeps among
        # its answer's refs (pq_refs), so a re-check asks the open data again.
        rows = pq_answers.on_ground_rows(
            conn, "SELECT q.question_id AS key, q.date, q.title, q.text, q.areas, q.url, "
            "p.refs AS pq_refs FROM be_questions q LEFT JOIN pq_answers p "
            "ON p.cc='be' AND p.question_key=q.question_id")
        from src import qrva_bulletin as qb
        self._anchors = []
        for u, d in conn.execute("SELECT url, date FROM be_questions WHERE url LIKE '%-B___-%'"):
            at = qb.where(dossier_id(u) or "")
            if at and at[1] is not None:
                self._anchors.append((at[0], d, at[1]))
        return rows or pq_answers.on_ground_rows(
            conn, "SELECT question_id AS key, date, title, text, areas, url FROM be_questions")

    def _od(self, row, od_id):
        key = str(row["key"])
        try:
            raw = self.client.get_bytes(OD_DOC.format(od_id), FEED, "qrva-od-{0}".format(key),
                                        archive=False, headers=OD_ACCEPT)
        except Exception as exc:                        # noqa: BLE001 - fail loud
            return pq_answers.unreadable("open-data record of question {0}: {1}".format(
                key, str(exc)[:140]), [key, od_id])
        doc = od_fields(raw or b"")
        if not doc:
            # 23 December 2026: the open data answers 204, no content, for some 45
            # records of the 54th legislature; the question's own page is read instead.
            return None
        if od_key(doc) != key and not same_question_moved(doc, od_id, key, row.get("date")):
            return pq_answers.unreadable("open-data record {0} is not question {1}".format(
                od_id, key), [key, od_id])
        a = od_answer(doc, row.get("url"))
        if a.refs and a.refs[0] != key:
            a.refs = [key] + [r for r in a.refs[1:] if r != key] + [od_key(doc) or ""]
            a.refs = [r for r in a.refs if r]
        return a

    def _page(self, url, key, lang):
        raw = self.client.get_bytes(url, FEED, "qrva-{0}-{1}".format(key, lang), archive=False)
        return parse_page(raw)

    def fetch(self, row):
        key, url = str(row["key"]), row.get("url")
        od_id = od_id_of(pq_answers._jl(row.get("pq_refs")))
        if od_id:
            got = self._od(row, od_id)
            if got is not None or not url:
                return got or pq_answers.unreadable(
                    "the open data holds no record {0} for question {1}".format(od_id, key), [key, od_id])
        if not url or not dossier_id(url):
            return pq_answers.unreadable("question {0} has no page address stored".format(key), [key])
        first = "fr" if "language=fr" in url else "nl"
        try:
            page = self._page(url, key, first)
        except Exception as exc:                        # noqa: BLE001 - fail loud
            return pq_answers.unreadable("page of question {0}: {1}".format(key, str(exc)[:140]),
                                         [key])
        lang = LANG.get(_fold((page.get("language") or [""])[0])[:1], first)
        if lang in ("fr", "nl") and lang != first:
            other = page_url(url, lang)
            try:
                page, url = self._page(other, key, lang), other
            except Exception as exc:                    # noqa: BLE001
                return pq_answers.unreadable("{0} page of question {1}: {2}".format(
                    lang, key, str(exc)[:140]), [key])
        else:
            lang = first
        a = answer_from(page, key, url, lang)
        if a.status == "unreadable" and "no question table" in (a.reason or ""):
            return self._bulletins(key, url, lang, row.get("date")) or a
        return a

    # 24 December 2026: some pages answer the firewall's 'Request Rejected' every
    # time (25 questions of 2014-18); the printed bulletins hold the same question
    # and its answer (src/qrva_bulletin.py).
    BULLETINS_AHEAD = 80

    def _bulletin(self, leg, num):
        """A bulletin's columns; None when the legislature has no such bulletin
        (404, or not a PDF); FAILED when it could not be fetched this time, which
        is never cached and never read as the end of the legislature."""
        cache = self.__dict__.setdefault("_bulletin_cache", {})
        if (leg, num) not in cache:
            from src import qrva_bulletin as qb
            try:
                raw = self.client.get_bytes(qb.PDF.format(leg, num), FEED, "qrva-bulletin-{0}-{1}".format(leg, num),
                                            timeout=300, archive=False)
            except Exception as exc:                    # noqa: BLE001
                if getattr(getattr(exc, "cause", None), "code", None) != 404:
                    return FAILED
                raw = None
            cache[(leg, num)] = qb.columns(qb.boxes(raw)) if raw and raw[:4] == b"%PDF" else None
        return cache[(leg, num)]

    def _bulletins(self, key, url, lang, date=None):
        from src import qrva_bulletin as qb
        at = qb.where(dossier_id(url) or "")
        if not at:
            return None
        leg, first, number = at
        if first is None:                               # 'Bxxx': start near questions of the same days
            first = qb.estimate(getattr(self, "_anchors", []), leg, date or "")
            if first is None:
                return None
        seen, missing, failed = None, 0, []
        for num in range(first, first + self.BULLETINS_AHEAD):
            cols = self._bulletin(leg, num)
            if cols is FAILED:
                failed.append(num)
                continue
            if cols is None:
                missing += 1
                if missing >= 2:                        # the legislature's bulletins have run out
                    break
                continue
            missing = 0
            got = qb.find(cols, number, None, key.rsplit("-", 1)[-1])
            if got and got["answered"]:
                return pq_answers.Answer("answered", question_text=got["question"], answer_text=got["answer"],
                                         answered=got["answered_on"], answered_by=got["minister"],
                                         url=qb.PDF.format(leg, num), language=got["language"],
                                         refs=[key, dossier_id(url), "B{0:03d}".format(num)])
            seen = seen or (got and (got, num))
        if seen:
            got, num = seen
            return pq_answers.Answer("unanswered", question_text=got["question"], url=qb.PDF.format(leg, num),
                                     language=got["language"], refs=[key, dossier_id(url), "B{0:03d}".format(num)])
        if failed:
            return pq_answers.unreadable("bulletin(s) {0} of legislature {1} could not be fetched".format(
                ", ".join("B{0:03d}".format(n) for n in failed[:5]), leg), [key])
        return None


def make_reader(client):
    return BelgiumReader(client)
