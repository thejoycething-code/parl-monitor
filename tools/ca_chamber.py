#!/usr/bin/env python3
"""Canada: House of Commons written questions on our ground.

    python3 tools/ca_chamber.py                      # questions asked in the last three weeks
    python3 tools/ca_chamber.py --since 2025-05-26   # the whole 45th Parliament, 1st session
    python3 tools/ca_chamber.py --dry-run
    python3 tools/ca_chamber.py --reclassify

Built 19 October 2026 on the shared chamber layer (src/chamber_store.py:
ca_questions, ca_record_reads, the 'CA chamber' heartbeat). Questions only:
Canada's speeches are tools/ca_hansard.py's.

THE SOURCE. The House's Written Questions site (www.ourcommons.ca/
written-questions/, robots.txt read through src/robots_guard; it disallows
/Search/ and a few widget paths, not this site). Since the 45th Parliament
the Hansard prints no written questions or responses: "For text of
questions and responses, see Written Questions website".

  1. The list, newest number first (/written-questions/questions?
     parlsession=45-1&sortby=question-number-desc&page=<n>, 20 a page,
     server-rendered), read page by page until a page holds nothing asked
     after --since. The tile gives the number and the date asked.
  2. Each question asked after --since and not read before: its page
     (/written-questions/45-1/q-<n>), with the full text, the asker and
     their House PersonId, the status and its date, the responding
     institution and the topic index (src/pq_answers_ca.parse_page). One
     ca_record_reads row per question page read, so a question is fetched
     once whatever its ground.

CLASSIFIED on the question's own words: its opening clause (the title the
edition shows; the House gives none) and its text up to
chamber_store.QUESTION_TEXT_CAP, what --reclassify reads again
(src/chamber_store.classify_question). A long question's later sub-parts
do not decide its ground: Q-1553, on arms exports to Sudan, names
"gender-based violence" at character 2,314 of 8,478 as one risk an
assessment might weigh. Kept only when on our ground.
The government's response is never read for areas.

THE ANSWER. Each question kept goes straight to src/pq_answers.process
with what its page says (status, date, responding institution, due date),
so the weekly read makes no second fetch; tools/pq_answers.py --cc ca then
re-reads the unanswered ones every few days. The response's own text is
not read (src/pq_answers_ca.py says why).
"""

from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs, pq_answers, pq_answers_ca as pqa  # noqa: E402
from src.http import FetchError  # noqa: E402

CC = "ca"
SESSION = "45-1"
LIST = ("https://www.ourcommons.ca/written-questions/questions?parlsession={0}"
        "&sortby=question-number-desc&page={1}")
MAX_PAGES = 120             # 45-1 had 79 pages on 19 October 2026
TILE = re.compile(r'<a class="question-tile-container" href="/written-questions/(\d{2}-\d)/(q-\d+)">'
                  r'.*?<div class="label">Date asked</div>\s*<div class="value">([^<]+)</div>', re.S)


def tiles(page):
    """[(key, ISO date asked)] from one list page, in its order."""
    out = []
    for sess, q, asked in TILE.findall(page or ""):
        key = "{0}/{1}".format(sess, q)
        if key not in [k for k, _ in out]:
            out.append((key, pqa.iso_date(asked)))
    return out


def question_record(q):
    """The ca_questions row from parse_page()'s dict."""
    status = q.get("status") or ""
    return {"question_id": q["key"], "kind": "written", "date": q.get("asked"),
            "title": pqa.title_of(q.get("text")), "text": q.get("text"), "asker": q.get("asker"),
            "party": None, "addressee": q.get("responder"),
            "answered": q.get("status_date") if status.startswith("answered") else None,
            "url": q["url"]}


def questions(run, session=SESSION):
    reader = pqa.make_reader(run.client)
    taxes, wl, mask = reader.taxonomy()
    listed = read = matched = 0
    for n in range(1, MAX_PAGES + 1):
        if run.out_of_time("written question pages", read):
            return
        try:
            page = run.client.get_text(LIST.format(session, n), "ca-chamber",
                                       "wq-list-{0}-{1}".format(session, n), archive=False)
        except FetchError as exc:
            run.gap("written questions list page {0}: {1}".format(n, str(exc)[:120]))
            return
        got = tiles(page)
        if not got:
            break
        fresh = [(k, d) for k, d in got if d and d > run.since]
        listed += len(fresh)
        for key, asked in fresh:
            if cs.read_state(run.conn, CC, key)[1] == "read":
                continue
            if run.out_of_time("written question pages", read):
                return
            try:
                html = run.client.get_text(pqa.PAGE.format(key), "ca-chamber",
                                           "wq-{0}".format(key.replace("/", "-")))
            except FetchError as exc:
                run.gap("written question {0}: {1}".format(key, str(exc)[:120]))
                continue
            q = pqa.parse_page(html, key)
            if q is None or not q.get("text"):
                run.gap("written question {0}: the page carries no question".format(key))
                continue
            read += 1
            rec = question_record(q)
            # The title and the text as stored (QUESTION_TEXT_CAP), so
            # --reclassify reads exactly what this did.
            m = cs.classify_question(run.taxes, rec["title"], q["text"][:cs.QUESTION_TEXT_CAP])
            if m:
                matched += 1
                run.question(rec, m)
                if not run.dry_run:
                    keep_answer(run, reader, rec, q, m, taxes, wl, mask)
            run.read(key, "questions", rec["date"], q.get("status"), 1, 1 if m else 0,
                     len(q["text"]))
        if len(fresh) < len(got):
            break                   # the list reached questions asked before --since
    run.log("  [written questions] {0} asked since {1} listed, {2} page(s) read, {3} on our "
            "ground".format(listed, run.since, read, matched))


def keep_answer(run, reader, rec, q, m, taxes, wl, mask):
    a = pqa.to_answer(q)
    row = {"key": rec["question_id"], "date": rec["date"], "title": rec["title"],
           "areas": cs.dumps(m.areas)}
    o = pq_answers.process(run.conn, reader, row, a, taxes, wl, mask, apply=True,
                           today=run.today)
    if o.gap:
        run.gap("written question {0}: {1}".format(rec["question_id"], o.gap))


if __name__ == "__main__":
    sys.exit(cs.main(CC, {"questions": questions}, doc=__doc__))
