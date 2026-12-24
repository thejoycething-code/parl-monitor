#!/usr/bin/env python3
"""The Camera's questions from the Allegato B of its sitting records
(src/it_allegato_b.py, 13 December 2026), while dati.camera.it is down and for
the years it never gave us.

    python3 tools/it_allegato_b.py --legislature 19 [--from N] [--to N]
                                   [--budget-seconds 3000] [--db PATH]

One page a sitting, in order, so a question keeps the date it was first
printed. A sitting read is recorded in it_record_reads ('aicb:19/0740') and
not asked for again; one that answered 404 is asked again only near the end of
the current legislature. Only questions on our ground are stored, under the
SPARQL collector's keys ('19/4/09554'). A question already stored keeps its
row: the SPARQL's also gives the signatory's group. What a page adds to a
stored row is the day a written answer was printed.

Exit 0 all read; 3 stored what it could (budget spent, or gaps); 1 nothing.
A refusal from documenti.camera.it ends the run: not again the same day.
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import it_chamber as ic  # noqa: E402
import it_rollcalls as rc  # noqa: E402
from src import chamber_store as cs, db, drain, it_allegato_b as ab  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

FEED = "it-allegato-b"
READS = "allegato-b"
# The last sitting of each past legislature, by the Camera's own lists.
LAST = {16: 739, 17: 905, 18: 758}
CURRENT = 19
ERROR_STOP = 5     # failed pages in a row end the run: the site is down
EMPTY_STOP = 3     # absent pages in a row, past the newest known, end the current legislature
LOG_EVERY = 25


def doc_id(leg, sitting):
    return "aicb:{0}/{1:04d}".format(leg, sitting)


def known(conn, leg):
    """{sitting: status} of the pages already asked for."""
    out = {}
    for key, status in conn.execute("SELECT doc_id, status FROM it_record_reads WHERE feed=? AND doc_id LIKE ?",
                                    (READS, "aicb:{0}/%".format(leg))):
        out[int(key.rsplit("/", 1)[1])] = status
    return out


def record(q, leg, date):
    """The row store_question writes, shaped as tools/it_chamber.parse_act's."""
    number = q["number"].replace("-", "/", 1)
    opening = re.sub(r"^(?:Per sapere|per sapere)\s*[–-]?\s*(?:premesso che:?)?\s*", "", q["text"])
    return {"question_id": "{0}/{1}".format(leg, number), "kind": q["kind"], "date": date,
            "title": "{0}: {1}".format(ic.kind_label(q["label"], number), ic.cs_clip(opening, 220)),
            "asker": q["asker"], "party": None, "addressee": q["addressee"], "answered": None,
            "url": ic.ACT.format(leg, number), "text": q["text"][:ic.QUESTION_WORDS]}


def sitting_date(conn, leg, sitting):
    """The sitting's day from its stenographic record (tools/it_chamber.py
    reads, feed 'speeches'), for the 16 pages of the 16th legislature whose
    Allegato B heading prints none (24 December 2026)."""
    row = conn.execute("SELECT date FROM it_record_reads WHERE feed='speeches' AND doc_id=? AND date IS NOT NULL",
                       ("{0}/{1:04d}".format(leg, sitting),)).fetchone()
    return row[0] if row else None


def store_page(conn, taxes, leg, sitting, page, today):
    """(questions, on our ground and new, answers dated) of one page."""
    date, questions, answered = ab.read(page)
    date = date or sitting_date(conn, leg, sitting)
    if not date:
        raise ValueError("no date in the heading")
    new = 0
    matched = 0
    for q in questions:
        rec = record(q, leg, date)
        m = cs.classify_question(taxes, rec["title"], rec["text"])
        if not m:
            continue
        matched += 1
        if not conn.execute("SELECT 1 FROM it_questions WHERE question_id=?", (rec["question_id"],)).fetchone():
            cs.store_question(conn, "it", rec, m, today)
            new += 1
    dated = 0
    for number in answered:
        dated += conn.execute("UPDATE it_questions SET answered=? WHERE question_id=? AND answered IS NULL",
                              (date, "{0}/{1}".format(leg, number.replace("-", "/", 1)))).rowcount
    cs.mark_read(conn, "it", doc_id(leg, sitting), READS, date, None, len(questions), matched, len(page), today)
    return len(questions), new, dated


def walk(conn, client, taxes, leg, today, budget, first=None, last=None, log=print):
    """Counts of one run over a legislature's sittings not read yet."""
    n = {"read": 0, "questions": 0, "new": 0, "answers": 0, "missing": 0, "gaps": 0, "left": 0}
    seen = known(conn, leg)
    newest = max([s for s, status in seen.items() if status == "read"] or [0])
    last = last or LAST.get(leg)
    sitting, absent, errors = (first or 1) - 1, 0, 0

    def gap(detail):
        n["gaps"] += 1
        cs.gap(conn, FEED, detail, log)
        conn.commit()
    while True:
        sitting += 1
        if last and sitting > last:
            break
        status = seen.get(sitting)
        if status == "read" or (status == "missing" and (last or sitting < newest)):
            absent = 0
            continue
        if budget.exhausted():
            log(budget.disclose("sittings", n["read"]))
            n["left"] = 1
            break
        try:
            page = client.get_text(ab.URL.format(leg, sitting), FEED, "{0}-{1:04d}".format(leg, sitting),
                                   headers=ic.ACCEPT, timeout=ic.TIMEOUT)
        except FetchError as exc:
            code = rc._status(exc)
            if code == 404:
                n["missing"] += 1
                absent += 1
                if last or sitting < newest:
                    cs.mark_read(conn, "it", doc_id(leg, sitting), READS, None, None, 0, 0, 0, today,
                                 status="missing")
                    conn.commit()
                elif absent >= EMPTY_STOP:
                    break
                continue
            gap("{0}/{1}: {2}".format(leg, sitting, str(exc)[:140]))
            if code in rc.REFUSAL_STATUS or getattr(exc, "host_skipped", False):
                log("  documenti.camera.it refused; the run stops here")
                n["left"] = 1
                break
            errors += 1
            if errors >= ERROR_STOP:
                log("  {0} pages failed in a row; the run stops here".format(errors))
                n["left"] = 1
                break
            continue
        absent = errors = 0
        try:
            got, new, dated = store_page(conn, taxes, leg, sitting, page, today)
        except ValueError as exc:
            gap("{0}/{1}: {2}".format(leg, sitting, exc))
            continue
        n["read"] += 1
        n["questions"] += got
        n["new"] += new
        n["answers"] += dated
        # Commit per page: never hold the write lock across a request.
        conn.commit()
        if n["read"] % LOG_EVERY == 0:
            log("  {0}/{1}: {2} page(s) read, {3} question(s), {4} stored".format(
                leg, sitting, n["read"], n["questions"], n["new"]))
    conn.commit()
    return n


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--legislature", type=int, choices=sorted(LAST) + [CURRENT], default=CURRENT)
    ap.add_argument("--from", dest="first", type=int)
    ap.add_argument("--to", dest="last", type=int)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--budget-seconds", type=float, default=3000)
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    client = guard(HttpClient(raw_dir=args.raw_dir), "chamber-store")
    n = walk(conn, client, cs.load_taxonomies("it"), args.legislature, datetime.date.today().isoformat(),
             drain.Budget(args.budget_seconds), args.first, args.last)
    print("it-allegato-b {0}th: {read} sitting(s) read, {questions} question(s), {new} new on our ground, "
          "{answers} answer(s) dated, {missing} sitting(s) with no page, {gaps} gap(s).{1}".format(
              args.legislature, " Some left." if n["left"] else "", **n))
    conn.close()
    return 0 if not (n["gaps"] or n["left"]) else 3 if n["read"] else 1


if __name__ == "__main__":
    sys.exit(main())
