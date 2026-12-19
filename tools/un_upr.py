#!/usr/bin/env python3
"""Universal Periodic Review recommendations on our ground, 2010 on
(18 December 2026; src/ingest/un_upr.py says what and why).

    python3 tools/un_upr.py                       # Human Rights Council sessions 13 to 63
    python3 tools/un_upr.py --sessions 63 --dry-run

Walks A/HRC/<session>/<n> on docs.un.org (the Working Group's reports are
the first twenty or so of a session), reads each that is a Working Group
report, and keeps the recommendations with a tier-1 term of our taxonomy
outside migration alone (as the UN speeches do). Re-running is safe
(upserts). ONE WRITER AT A TIME.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import courts, db, filter as filt  # noqa: E402
from pypdf.errors import PyPdfError  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.ingest import un_docs, un_upr  # noqa: E402

FEED = "un-upr"
MAX_N = 30
MISSES = 6


def sessions_arg(text):
    out = []
    for part in text.split(","):
        a, _, b = part.partition("-")
        out += list(range(int(a), int(b or a) + 1))
    return out


def store_report(conn, symbol, session, text, today, tax, wl):
    reviewed = un_upr.reviewed_state(text)
    if not reviewed:
        return None
    date = un_upr.report_date(text)
    kept = 0
    for number, words, states, status in un_upr.recommendations(text):
        res = filt.filter_item(tax, wl, words)
        areas = res.issue_areas or []
        if res.tier != 1 or not courts.on_ground(areas):
            continue
        conn.execute(
            "INSERT INTO un_upr_recs (rec_id, symbol, session, date, reviewed, number, words, by_states, status,"
            " areas, matched_terms, tier, url, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"
            " ON CONFLICT(rec_id) DO UPDATE SET date=excluded.date, reviewed=excluded.reviewed,"
            " words=excluded.words, by_states=excluded.by_states, status=excluded.status, areas=excluded.areas,"
            " matched_terms=excluded.matched_terms, tier=excluded.tier, last_seen=excluded.last_seen",
            ("{0}#{1}".format(symbol, number), symbol, session, date, reviewed, number, words,
             json.dumps(states, ensure_ascii=False), status, json.dumps(areas),
             json.dumps(res.matched_terms or []), res.tier, un_docs.doc_url(symbol), today, today))
        kept += 1
    return kept


def add_answers(conn, symbol, text_of):
    """Since 2017 a report prints every recommendation as 'examined'; the
    state's answer is in the addendum. Fill it in where the addendum has the
    position table (un_upr.answers)."""
    waiting = conn.execute("SELECT COUNT(*) FROM un_upr_recs WHERE symbol=? AND status='examined'",
                           (symbol,)).fetchone()[0]
    if not waiting:
        return 0
    try:
        number = conn.execute("SELECT number FROM un_upr_recs WHERE symbol=? LIMIT 1", (symbol,)).fetchone()
        prefix = number[0].split(".")[0] if number else None
        text = text_of(symbol + "/Add.1")
        found = un_upr.answers(text, prefix=prefix)
    except (FetchError, ValueError, PyPdfError):
        return 0
    n = 0
    for number, status in found.items():
        n += conn.execute("UPDATE un_upr_recs SET status=? WHERE rec_id=? AND status='examined'",
                          (status, "{0}#{1}".format(symbol, number))).rowcount
    rest = un_upr.unlisted_status(text, found, prefix) if prefix else None
    if rest:                  # proven by the addendum's own count of noted recommendations
        n += conn.execute("UPDATE un_upr_recs SET status=? WHERE symbol=? AND status='examined'",
                          (rest, symbol)).rowcount
    return n


def run(conn, client, sessions, today, dry_run=False, log=print, text_of=None):
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    text_of = text_of or (lambda symbol: un_docs.document_text(client, symbol))
    reviews = kept = 0
    gaps = []
    for session in sessions:
        misses = s_reviews = s_kept = 0
        for n in range(1, MAX_N + 1):
            symbol = "A/HRC/{0}/{1}".format(session, n)
            try:
                text = text_of(symbol)
            except (FetchError, ValueError, PyPdfError) as exc:      # a damaged PDF too
                gaps.append("{0}: {1}".format(symbol, str(getattr(exc, "cause", exc))[:80]))
                text = None
            if not text:
                misses += 1
                if misses >= MISSES:
                    break
                continue
            misses = 0
            got = store_report(conn, symbol, session, text, today, tax, wl)
            if got is None:
                continue
            if got:
                add_answers(conn, symbol, text_of)
            s_reviews += 1
            s_kept += got
            if not dry_run:
                conn.commit()
        log("  session {0}: {1} review(s), {2} recommendation(s) on our ground".format(session, s_reviews, s_kept))
        reviews += s_reviews
        kept += s_kept
    if dry_run:
        conn.rollback()
    else:
        for g in gaps:
            db.record_gap(conn, FEED, g, today)
        conn.commit()
    return reviews, kept, gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--sessions", default="13-63")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=2.0, max_retries=2)
    today = datetime.date.today().isoformat()
    reviews, kept, gaps = run(conn, client, sessions_arg(args.sessions), today, dry_run=args.dry_run)
    print("un-upr: {0} review(s) read, {1} recommendation(s) on our ground {2}; {3} gap(s).".format(
        reviews, kept, "found (dry run)" if args.dry_run else "stored", len(gaps)))
    for g in gaps[:20]:
        print("  [gap] " + g)
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
