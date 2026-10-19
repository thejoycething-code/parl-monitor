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


class BelgiumReader(pq_answers.Reader):
    cc, table, key_col = "be", "be_questions", "question_id"
    member_table, member_key = "be_members", "member_key"
    language = "nl"
    version = "1"

    def __init__(self, client):
        self.client = client
        try:
            client.set_host_throttle("www.lachambre.be", CRAWL_DELAY_S)
        except AttributeError:                          # a test's stub client
            pass

    def candidates(self, conn):
        return pq_answers.on_ground_rows(
            conn, "SELECT question_id AS key, date, title, text, areas, url FROM be_questions")

    def _page(self, url, key, lang):
        raw = self.client.get_bytes(url, FEED, "qrva-{0}-{1}".format(key, lang), archive=False)
        return parse_page(raw)

    def fetch(self, row):
        key, url = str(row["key"]), row.get("url")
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
        return answer_from(page, key, url, lang)


def make_reader(client):
    return BelgiumReader(client)
