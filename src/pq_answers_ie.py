"""Ireland: the Minister's answer to a Dáil question (19 October 2026).

src/pq_answers.py is the design; this is the Oireachtas's source and
identifiers.

THE GAP. tools/ie_questions.py already reads every Dáil question a week at
a time from the Oireachtas Open Data API with show_answers=true, and keeps
the ones on our ground in ie_questions: the question cut at 600 characters,
ONE sentence of the answer (answer_takeaway) with its shape, and who gave
it. The full question and the full answer were read every week and thrown
away, so a question re-tagged on its own words, or a campaigner asking what
the Minister actually said, had to go back to the web page.

THE SOURCE. The Oireachtas Open Data API (api.oireachtas.ie/v1/, keyless,
documented with a Swagger file at /v1/swagger.json, in
robots_guard.DOCUMENTED_APIS like the collector's own reads). The weekly
read is the collector's: tools/ie_questions.pull hands each question on our
ground to pq_answers.process with the record it already holds, so the
weekly makes NO second fetch. fetch() is for the backlog (a question stored
before this module, or one whose answer was missing): ONE request by the
question's own URI, the API's documented question_id parameter
(/questions?question_id=https://data.oireachtas.ie/ie/oireachtas/question/
<date>/pq_<n>&show_answers=true; measured 19 October 2026: exactly one
record back). A run over the backlog reads a sitting DAY at a time instead
(date_start=date_end=<date>, the collector's own query narrowed to one day)
and picks each question out of it by its URI: one request for a day's few
hundred questions (a request takes about four seconds; one per question
read 76 in five minutes).

THE LINK is the question's URI (the key, '<date>/pq_<n>', is its path; the
numbers restart daily) and its printed reference ('[70836/26]'), both the
API's own. Never a title.

WHAT IS STORED:
  * question_text: the question as printed (showAs), whole, with its
    reference; the 600-character cut stays in ie_questions.
  * answer_text: the record's answerText, whole, from the Minister's first
    turn (its label struck, answer_part). A written answer is that one
    turn; an oral answer is the exchange on the floor that follows, the
    asker's supplementaries and the replies, as the Official Report prints
    it (the asker's opening, which restates the question, is left out).
  * answered: the record's date. A written answer is published under the
    date it is given; an oral one is given that day.
  * ministry / answered_by: from the answering turn's label ('Minister for
    Health (Deputy Jennifer Carroll MacNeill)' -> 'Minister for Health',
    'Jennifer Carroll MacNeill'); a bare office label is the ministry with
    no name; with no label, the office the question was put to.
  * asker / asker_id: by.showAs and by.memberCode, which joins ie_members.
  * status: 'answered' when the record carries an answer, else
    'unanswered' (the API publishes no due date: a Dáil written question is
    answered on the day it is down for, or not printed).

RAW ARCHIVE. Not archived, as the collector's weekly read is not: the same
record is re-fetchable from the same URL (tools/ie_questions.py).

THE TAXONOMY is the collector's: config/taxonomy.yaml, no watchlist words
(the Irish watchlist is applied by key), and the Minister's office struck
first (tools/ie_rollcalls.strip_offices: 'Minister for Justice, Home Affairs
and Migration' would otherwise file every justice question under
migration).

THE EDITION (tools/ie_monitor.question_lines) already shows the answer's
takeaway and who gave it from ie_questions, refreshed by the same weekly
read; the stored key line would say the same thing again, so the Irish
edition is left as it is. pq_answers holds the full texts for the re-tag,
the review and the profiles.
"""

from __future__ import annotations

import os
import re
import sys
from urllib.parse import quote, urlencode

from src import pq_answers

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://api.oireachtas.ie/v1/"
URI = "https://data.oireachtas.ie/ie/oireachtas/question/{0}"
WEB = "https://www.oireachtas.ie/en/debates/question/{0}/{1}/"
FEED = "ie-pq-answers"
PAGE = 1000
REF = re.compile(r"\[(\d+/\d+)\]\s*$")
# 'Minister for Health (Deputy Jennifer Carroll MacNeill)' -> office, name
NAMED = re.compile(r"^(?P<office>.*?)\s*\((?:Deputy|Senator)\s+(?P<name>[^)]+)\)\s*$")


def _tools(name):
    """A module of tools/ (the collector: tools/ie_questions.py, tools/ie_rollcalls.py)."""
    tools = os.path.join(ROOT, "tools")
    if tools not in sys.path:
        sys.path.insert(0, tools)
    return __import__(name)


def split_label(label):
    """(ministry, minister) from an answering turn's label."""
    label = " ".join((label or "").split())
    if not label:
        return None, None
    hit = NAMED.match(label)
    if hit:
        return hit.group("office").strip() or None, hit.group("name").strip()
    return label, None


def from_record(rec, parsed=None):
    """Answer from one /questions record (show_answers=true). `parsed` is
    tools/ie_questions.parse_question(rec) when the caller holds it already
    (the weekly); else it is parsed here, by the collector's own rules."""
    q = (rec or {}).get("question") or rec or {}
    show = " ".join((q.get("showAs") or "").split())
    uri = q.get("uri") or ""
    hit = re.search(r"/question/(\d{4}-\d{2}-\d{2})/pq_(\d+)$", uri)
    if not show or not hit:
        return pq_answers.unreadable("the record carries no question or no question URI")
    if parsed is None:
        parsed = _tools("ie_questions").parse_question(rec)
    date, num = hit.group(1), hit.group(2)
    ref = REF.search(show)
    by = q.get("by") or {}
    answer = answer_part(q, parsed)
    ministry, minister = split_label(parsed.get("answer_by"))
    return pq_answers.Answer(
        "answered" if answer else "unanswered",
        question_text=show, answer_text=answer or None,
        answered=date if answer else None,
        ministry=(ministry or parsed.get("minister")) if answer else None,
        answered_by=minister if answer else None,
        asker=by.get("showAs"), asker_id=by.get("memberCode"),
        url=WEB.format(date, num), refs=[x for x in (ref.group(1) if ref else None, uri) if x],
        language="en")


def answer_part(q, parsed):
    """The answer, whole, from the Minister's first turn: the label struck
    from that turn ('Minister for Health As this is a service matter ...'
    -> 'As this is a service matter ...'), every later turn as printed (an
    oral answer's supplementaries and their replies). With no answering turn
    found, the record's answerText whole."""
    raw = (q.get("answerText") or "").strip()
    if not raw:
        return ""
    iq = _tools("ie_questions")
    offices = iq.with_juniors(iq.SEEN_OFFICES | {
        parsed.get("minister"), "Minister for " + ((q.get("to") or {}).get("showAs") or "?")})
    label, first = iq.answer_turn(raw, (q.get("by") or {}).get("showAs"), offices)
    if not label or not first:
        return raw
    turns = raw.split("\n")
    for i, turn in enumerate(turns):
        t = turn.strip()
        if t.startswith(label.split(" (")[0]) and t.endswith(first):
            return "\n".join([first] + [x for x in turns[i + 1:]]).strip()
    return raw


class IrelandReader(pq_answers.Reader):
    cc = "ie"
    version = "2"
    table = "ie_questions"
    key_col = "question_key"
    member_table = "ie_members"
    member_key = "member_code"
    language = "en"

    def __init__(self, client):
        self.client = client
        self._cache = (None, None)

    def taxonomy(self):
        from src import filter as filt
        roll = _tools("ie_rollcalls")
        return [filt.load_taxonomy(roll.TAXONOMY)], roll.empty_watchlist(), roll.strip_offices

    def candidates(self, conn):
        return pq_answers.on_ground_rows(
            conn, "SELECT question_key AS key, date, heading AS title, areas, ref, qtype "
                  "FROM ie_questions")

    def fetch(self, row):
        key = str(row["key"])
        hit = re.match(r"^(\d{4}-\d{2}-\d{2})/pq_\d+$", key)
        if not hit:
            return pq_answers.unreadable("not an Oireachtas question key: {0}".format(key))
        day = self._day(hit.group(1))
        rec = day.get(URI.format(key)) if day is not None else None
        if rec is None:
            # Not in the day's read (or the day could not be paged): ask for
            # this one question by its URI.
            query = urlencode({"question_id": URI.format(key), "show_answers": "true",
                               "limit": 5}, safe=":/", quote_via=quote)
            data = self.client.get_json("{0}questions?{1}".format(API, query), FEED,
                                        "question-{0}".format(key.replace("/", "-")),
                                        archive=False)
            recs = [r for r in ((data or {}).get("results") or [])
                    if ((r.get("question") or {}).get("uri") or "") == URI.format(key)]
            if len(recs) != 1:
                return pq_answers.unreadable("{0} record(s) for question {1}".format(len(recs),
                                                                                   key))
            rec = recs[0]
        return from_record(rec)

    def _day(self, date):
        """{question URI: record} for one sitting day, read once per run (the
        run goes newest first, so a day's questions come together): one
        request for a day's few hundred questions instead of one each."""
        if self._cache[0] == date:
            return self._cache[1]
        out, skip = {}, 0
        while True:
            query = urlencode({"date_start": date, "date_end": date, "show_answers": "true",
                               "limit": PAGE, "skip": skip}, safe=":/", quote_via=quote)
            data = self.client.get_json("{0}questions?{1}".format(API, query), FEED,
                                        "questions-{0}-{1}".format(date, skip), archive=False)
            page = (data or {}).get("results")
            if not isinstance(page, list):
                out = None
                break
            for r in page:
                uri = (r.get("question") or {}).get("uri")
                if uri:
                    out[uri] = r
            if len(page) < PAGE or skip >= 9000:
                break
            skip += PAGE
        self._cache = (date, out)
        return out


def make_reader(client):
    return IrelandReader(client)
