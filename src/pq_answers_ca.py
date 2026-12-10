"""Canada: the government's response to a House of Commons written question (19 October 2026).

src/pq_answers.py is the design; this is the House of Commons' source and
identifiers. The questions themselves are collected by tools/ca_chamber.py
(ca_questions), which reads the same pages and hands each question on our
ground to pq_answers.process, so the weekly read makes no second fetch;
fetch() here re-reads a stored question's page (an unanswered one every
pq_answers.RECHECK_DAYS, a backlog question once).

THE SOURCE. The House's Written Questions site (www.ourcommons.ca/
written-questions/, launched 29 October 2025; robots.txt read for every URL
through src/robots_guard: it disallows /Search/, /PublicationSearch/,
/Embed/ and /ParlDataWidgets/, not /written-questions/). Since the 45th
Parliament the Hansard no longer prints the questions and responses under
"Questions on the Order Paper"; it says "For text of questions and
responses, see Written Questions website". One server-rendered page per
question, /written-questions/<parl>-<session>/q-<n>, carries:

    the number (Q-1200), the asker with the House's PersonId in the member
    link (/Members/en/heather-mcpherson(105689): the id ca_members keys
    on), the date asked, the status ('Answered' with its date, 'Awaiting
    response' with the date the response is due, 'Withdrawn'), who
    responded ('Department of National Defence', or '32 federal
    institutions' when the question went to every one), the question's
    full text, the House's topic index, and each response's sessional paper
    number (8555-451-800).

THE RESPONSE'S TEXT IS NOT READ. The page loads it after the fact from
/written-questions/<..>/ajax/<response id>/<section>/file-content, which
answers 400 Bad Request unless the request carries the page's
anti-forgery token (RequestVerificationToken, a value embedded in the
page's own code). Lifting a token out of site code to call an
undocumented endpoint is what the standing rules forbid, so the store
holds the status, the date, the responding institution and the sessional
paper number, and the edition says "Answered on <date> by <institution>."
with the link; no key line. Asking the House for a documented route (an
export, or written permission for the file-content requests) is drafted
in the report of 19 October 2026; nothing is sent. (Superseded by Chris's
choice of 10 December 2026, below.)

12 November 2026: the answered pages checked from the Mini carry no token
form; the "Response" link goes to the Library of Parliament's catalogue
(Primo), whose robots.txt disallows its search and API, so the text is not
read there either. An answer given in the House is printed in full in the
Hansard, and tools/ca_openparliament.py fills this row's empty text from
openparliament.ca's copy, keeping the House's status, date, institution and
sessional paper number.

10 December 2026 (Chris chose "Both" on the gaps card: read returns "using
the page's own token, as a browser does"): A RETURN'S TEXT IS READ. The
question page names each response (data-government-response-id); its viewer
/written-questions/<parl-sess>/q-<n>/<response id>?section=all carries the
token in <meta name="request-verification-token"> and sets cookies, and
/written-questions/<..>/<response id>/ajax/file-content?section=all, asked
with those cookies and the token in a RequestVerificationToken header,
answers newline-delimited {"key", "content"} objects whose content is the
return's HTML, one div per section (data-section-code: "cov" the House's
cover page, then one per institution, "GAC", "JUS"...). The cover page is
dropped; each institution's reply is kept under its heading. Only questions
on our ground are read (candidates()), three requests each.

THE LINK is the House's own: session and question number (the key,
'45-1/q-1200', is the page's path); the sessional paper number is kept in
refs. Never a title.

STATUS: 'Answered' -> answered (the answered date as printed; no text);
'Awaiting response' -> unanswered, due = the printed date (the House's 45
calendar days); 'Withdrawn' -> withdrawn.
"""

from __future__ import annotations

import datetime
import html as htmlmod
import json
import re

from src import pq_answers
from src.http import FetchError

BASE = "https://www.ourcommons.ca"
PAGE = BASE + "/written-questions/{0}"
FEED = "ca-pq-answers"
KEY = re.compile(r"^\d{2}-\d/q-\d+$")
MONTHS = {m: i for i, m in enumerate(
    ("january", "february", "march", "april", "may", "june", "july", "august", "september",
     "october", "november", "december"), 1)}


def iso_date(text):
    """'September 21, 2026' -> '2026-09-21'; None when it is not a date."""
    hit = re.match(r"^\s*([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})\s*$", text or "")
    if not hit or hit.group(1).lower() not in MONTHS:
        return None
    try:
        return datetime.date(int(hit.group(3)), MONTHS[hit.group(1).lower()],
                             int(hit.group(2))).isoformat()
    except ValueError:
        return None


def _flat(markup):
    return " ".join(htmlmod.unescape(re.sub(r"<[^>]+>", " ", markup or "")).split())


def _attribute(page, ident):
    """(label, value) of one attribute block ('attribute-status', ...)."""
    hit = re.search(r'id="{0}".*?<div class="label">(.*?)</div>\s*<div class="value">(.*?)</div>'
                    .format(ident), page, re.S)
    return (_flat(hit.group(1)), _flat(hit.group(2))) if hit else (None, None)


def parse_page(page, key):
    """A written question's page -> dict, or None when it is not one."""
    if 'id="written-question-profile"' not in (page or ""):
        return None
    num = re.search(r'<span class="question-number">\s*(Q-\d+)\s*</span>', page)
    asker = re.search(r'id="attribute-asked-by".*?<a href="[^"]*/Members/en/[^"(]*\((\d+)\)"[^>]*>'
                      r'(.*?)</a>', page, re.S)
    _, asked = _attribute(page, "attribute-date-asked")
    status, when = _attribute(page, "attribute-status")
    _, responder = _attribute(page, "attribute-response")
    text = re.search(r'<div class="question-text">.*?<div class="text">(.*?)</div>', page, re.S)
    topics = [_flat(t) for t in re.findall(r'<a class="topic"[^>]*>(.*?)</a>', page, re.S)]
    papers = list(dict.fromkeys(re.findall(r'sessional-paper-number="?(?:&quot;)?([\d-]+)', page)))
    return {"key": key, "number": num.group(1) if num else None,
            "asker": _flat(asker.group(2)) if asker else None,
            "asker_id": asker.group(1) if asker else None,
            "asked": iso_date(asked), "status": (status or "").lower(), "status_date": iso_date(when),
            "responder": responder or None, "text": _flat(text.group(1)) if text else "",
            "topics": [t for t in topics if t], "papers": papers,
            "url": PAGE.format(key)}


def title_of(text, limit=200):
    """The question's opening clause ('With regard to ...:'), its title in
    the edition: the House gives no title of its own."""
    text = " ".join((text or "").split())
    head = re.split(r":\s*(?=\(a\))|:\s", text, maxsplit=1)[0]
    if len(head) > limit:
        head = head[:limit - 3].rsplit(" ", 1)[0] + "..."
    return head


def to_answer(q):
    """Answer from parse_page()'s dict."""
    if not q or not q.get("text"):
        return pq_answers.unreadable("no question text on the page")
    refs = [x for x in [q.get("number")] + list(q.get("papers") or []) if x]
    common = dict(question_text=q["text"], asker=q.get("asker"), asker_id=q.get("asker_id"),
                  url=q["url"], refs=refs, language="en")
    status = q.get("status") or ""
    if status.startswith("answered"):
        if not q.get("status_date"):
            return pq_answers.unreadable("answered, with no date printed")
        return pq_answers.Answer("answered", answered=q["status_date"],
                                 ministry=q.get("responder"), **common)
    if status.startswith("awaiting"):
        return pq_answers.Answer("unanswered", due=q.get("status_date"), **common)
    if status.startswith("withdrawn"):
        return pq_answers.Answer("withdrawn", **common)
    return pq_answers.unreadable("status not recognised: {0!r}".format(status[:60]), refs)


_RESPONSE_ID = re.compile(r'data-government-response-id="(\d+)"')
_TOKEN = re.compile(r'<meta\s+name="request-verification-token"\s+content="([^"]+)"')
_SECTION = re.compile(r'<div class="section-content" data-section-code="([^"]*)">')
RETURN_VIEW = BASE + "/written-questions/{0}/{1}?section=all"
RETURN_TEXT = BASE + "/written-questions/{0}/{1}/ajax/file-content?section=all"


def response_ids(page):
    """The question page's government responses, in order, once each."""
    return list(dict.fromkeys(_RESPONSE_ID.findall(page or "")))


def cookie_header(set_cookies):
    """'a=1; b=2' from a reply's Set-Cookie lines (name=value only)."""
    pairs = [c.split(";", 1)[0].strip() for c in set_cookies or []]
    return "; ".join(p for p in pairs if "=" in p)


def return_text(ndjson):
    """The file-content reply -> the return's text without the House's
    cover page, or "" when it holds none. Each institution's reply keeps
    its own heading ("Global Affairs Canada")."""
    html = []
    for line in (ndjson or "").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if isinstance(obj, dict):
            html.append(str(obj.get("content") or ""))
    markup = "".join(html)
    parts = _SECTION.split(markup)
    out = []
    # split() gives [before, code1, body1, code2, body2, ...]
    for code, body in zip(parts[1::2], parts[2::2]):
        if code.lower() == "cov":
            continue
        body = re.sub(r"(?i)<(?:/p|br\s*/?|/h\d|/li|/tr)>", "\n", body)
        text = "\n".join(" ".join(htmlmod.unescape(re.sub(r"<[^>]+>", " ", ln)).split())
                          for ln in body.split("\n"))
        text = re.sub(r"\n{2,}", "\n", text).strip()
        if text:
            out.append(text)
    return "\n\n".join(out)


class CanadaReader(pq_answers.Reader):
    cc = "ca"
    version = "2"   # 10 December 2026: a return's text is read
    table = "ca_questions"
    key_col = "question_id"
    member_table = "ca_members"
    member_key = "person_id"
    language = "en"

    def __init__(self, client):
        self.client = client

    def candidates(self, conn):
        return pq_answers.on_ground_rows(
            conn, "SELECT question_id AS key, date, title, areas, url FROM ca_questions")

    def fetch(self, row):
        key = str(row["key"])
        if not KEY.match(key):
            return pq_answers.unreadable("not a written question key: {0}".format(key))
        page = self.client.get_text(PAGE.format(key), FEED, "q-{0}".format(key.replace("/", "-")))
        q = parse_page(page, key)
        if q is None:
            return pq_answers.unreadable("the page is not a written question's")
        a = to_answer(q)
        if a.status == "answered" and not a.answer_text:
            texts = [t for t in (self.read_return(key, rid) for rid in response_ids(page)) if t]
            if texts:
                a.answer_text = "\n\n".join(texts)
        return a

    def read_return(self, key, rid):
        """One response's text through the House's viewer, or None."""
        slug = "ret-{0}-{1}".format(key.replace("/", "-"), rid)
        try:
            view = self.client.get_text(RETURN_VIEW.format(key, rid), FEED, slug + "-view")
            token = _TOKEN.search(view or "")
            if not token:
                return None
            headers = {"RequestVerificationToken": htmlmod.unescape(token.group(1)),
                       "Referer": RETURN_VIEW.format(key, rid)}
            cookies = cookie_header(getattr(self.client, "last_set_cookies", None))
            if cookies:
                headers["Cookie"] = cookies
            body = self.client.get_text(RETURN_TEXT.format(key, rid), FEED, slug, headers=headers)
        except FetchError:
            return None
        return return_text(body) or None


def make_reader(client):
    return CanadaReader(client)
