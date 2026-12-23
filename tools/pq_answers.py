#!/usr/bin/env python3
"""Read the government's answers to a country's parliamentary questions on our
ground, re-tag the question on its own words (gated), and store both texts.

    python3 tools/pq_answers.py --cc nl                       # the weekly step
    python3 tools/pq_answers.py --cc nl --budget-seconds 600
    python3 tools/pq_answers.py --cc nl --report              # offline: what the store holds
    python3 tools/pq_answers.py --cc de --limit 20 --samples 5 --db /tmp/scratch.db
    python3 tools/pq_answers.py --list                        # the countries with a reader

The country analogue of the UK's written-question text and answer
(tools/backfill_pq_text.py); the design is src/pq_answers.py, each country's
source and identifiers are in src/pq_answers_<cc>.py. Every fetch goes
through src/robots_guard.guard (robots.txt asked for every URL and every
redirect hop; documented APIs exempt).

A run: every question the country's collector stored ON OUR GROUND, newest
first. A question already read is re-matched from the store with no network
(an answered one is never fetched again; an unanswered one is asked again
after src/pq_answers.RECHECK_DAYS); the rest are fetched while
--budget-seconds and --limit allow, and the log says how many wait for next
week. The question's full text and the answer's are stored whole
(pq_answers), the asker linked to the country's member table, and the
question row takes the areas whose tier-1 term is in the question's own
words (src/amendtext.gated); what the answer matched beyond them is review
only.

Writes pq_answers, the question rows' areas/matched_terms/tier (union only)
and gaps. ONE WRITER AT A TIME on the store: run it from the country's
weekly, after the collector, never beside a Mini job. Exit 0, or 3 when it
recorded gaps (the weekly still publishes).
"""

from __future__ import annotations

import argparse
import glob
import importlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, pq_answers  # noqa: E402


def countries():
    """The codes with a reader: src/pq_answers_<cc>.py."""
    out = []
    for path in glob.glob(os.path.join(ROOT, "src", "pq_answers_*.py")):
        cc = os.path.basename(path)[len("pq_answers_"):-3]
        if cc.isalpha() and len(cc) <= 3:
            out.append(cc)
    return sorted(out)


def make_reader(cc, client=None, log=print):
    mod = importlib.import_module("src.pq_answers_{0}".format(cc))
    if client is None:
        from src.http import HttpClient
        from src import robots_guard
        raw = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
        client = robots_guard.guard(raw, "{0}-pq-answers".format(cc), log=log)
    return mod.make_reader(client)


def area_names():
    try:
        from src.digest import AREA_NAMES
        return dict(AREA_NAMES)
    except Exception:                                   # noqa: BLE001 - names are cosmetic
        return {}


def report(outcomes, cc, names=None, samples=0, out=sys.stdout):
    names = names or {}
    p = lambda *a: print(*a, file=out)  # noqa: E731
    got = [o for o in outcomes if o.status not in ("skipped", "unreadable", "none")]
    answered = [o for o in got if o.status in ("answered", "partial")]
    unanswered = [o for o in got if o.status == "unanswered"]
    gaps = [o for o in outcomes if o.gap]
    gained = [o for o in got if not set(o.applied) <= set(o.before)]
    linked = [o for o in got if o.asker_linked == 1]
    unlinked = [o for o in got if o.asker_linked == 0]
    review = [o for o in got if o.answer_only]

    def an(areas):
        return ", ".join(names.get(a, str(a)) for a in areas) or "none"
    p("{0}: {1} question(s) on our ground; {2} read ({3} fetched this run, {4} from the store), "
      "{5} could not be read, {6} left for later, {7} with nothing at the source".format(
          cc.upper(), len(outcomes), len(got), sum(1 for o in got if o.fetched),
          sum(1 for o in got if not o.fetched), sum(1 for o in outcomes if o.status == "unreadable"),
          sum(1 for o in outcomes if o.status == "skipped"),
          sum(1 for o in outcomes if o.status == "none")))
    p("  {0} answered ({1} with a due date among the {2} unanswered); question text {3} chars, "
      "answers {4} chars in all".format(
          len(answered), sum(1 for o in unanswered if o.due), len(unanswered),
          sum(o.q_chars for o in got), sum(o.a_chars for o in got)))
    p("  askers linked to the member table: {0}; not linked: {1}; no id from the source: {2}".format(
        len(linked), len(unlinked), len(got) - len(linked) - len(unlinked)))
    p("  re-tag: {0} question(s) gained an area from their own words; {1} answer(s) matched an "
      "area the question did not (review only, never placed)".format(len(gained), len(review)))
    for o in gained[:20]:
        p("    + {0} {1}: {2} (before: {3}) | {4}".format(o.key, o.date, an(o.applied), an(o.before),
                                                        ", ".join(o.applied_terms[:6])))
    for o in review[:10]:
        p("    review {0} {1}: answer only {2}".format(o.key, o.date, an(o.answer_only)))
    if gaps:
        p("  COULD NOT READ ({0}):".format(len(gaps)))
        for o in gaps[:20]:
            p("    {0} {1} {2}: {3}".format(o.key, o.date, (o.title or "")[:60], o.gap))
    if samples:
        p("  SAMPLES (newest first):")
        for o in [x for x in got if x.status in ("answered", "partial")][:samples] + unanswered[:2]:
            p("    {0} {1} [{2}] {3}".format(o.key, o.date, o.status, (o.title or "")[:100]))
            p("      asked by {0} (linked: {1}); answered {2} by {3}{4}".format(
                o.asker, o.asker_linked, o.answered or "-", o.ministry or "-",
                "; due {0}".format(o.due) if o.due else ""))
            if o.key_line:
                p("      key line: {0}".format(o.key_line))
            if o.url:
                p("      {0}".format(o.url))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cc")
    ap.add_argument("--list", action="store_true", help="the countries with a reader")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--budget-seconds", type=float, default=None)
    ap.add_argument("--limit", type=int, default=None, help="questions fetched at most this run")
    ap.add_argument("--no-apply", action="store_true", help="store and match, leave question rows alone")
    ap.add_argument("--report", action="store_true", help="offline: re-match the store, fetch nothing")
    ap.add_argument("--samples", type=int, default=0, help="print this many answered questions")
    ap.add_argument("--json", help="write the outcomes here as JSON")
    args = ap.parse_args(argv)
    if args.list:
        print(" ".join(countries()))
        return 0
    if args.cc not in countries():
        ap.error("--cc must be one of: {0}".format(", ".join(countries())))

    conn = db.connect(args.db)
    db.init_db(conn)
    reader = make_reader(args.cc)
    outcomes = pq_answers.run(conn, reader, budget_seconds=args.budget_seconds, limit=args.limit,
                              apply=not args.no_apply, record_gaps=not args.report,
                              offline=args.report)
    report(outcomes, args.cc, area_names(), args.samples)
    if args.json:
        with open(args.json, "w") as fh:
            json.dump([o.__dict__ for o in outcomes], fh, ensure_ascii=False, indent=1)
    conn.close()
    gaps = [o for o in outcomes if o.gap]
    if gaps and not args.report and not any(o.status == "skipped" for o in outcomes) and all(
            reader.permanent(o) for o in gaps):
        from src import history_backfill
        print(history_backfill.permanent_line(len(gaps), "answers the source never published"))
    return 3 if gaps and not args.report else 0


if __name__ == "__main__":
    sys.exit(main())
