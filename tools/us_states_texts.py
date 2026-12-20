#!/usr/bin/env python3
"""Fill in the printed versions, amendments and digests of the state bills
whose roll calls the judge holds (20 December 2026), then read the texts.

    python3 tools/us_states_texts.py --docs                 # links, from the bulk files
    python3 tools/us_states_texts.py --docs --states ia,co --budget-seconds 1800
    python3 tools/us_states_texts.py --report               # offline: what is linked

tools/us_states.py keeps uss_documents for every bill it reads from a bulk
file from now on, but the bills read before 20 December 2026 have none. This
re-reads, once, the bulk file of every session holding a bill on our ground
with a roll call, and stores ONLY those bills' document links: no bill, vote
or position is touched. Sessions with the most held votes go first; a
session already filled is skipped (--again re-reads it). One bulk file is
2 to 170 MB, so it runs on the Mac Mini (jobs/us-states-texts-backfill.sh),
never as a GitHub dispatch. The texts themselves are read by
tools/amendment_text.py --cc uss (src/amendtext_uss.py), in the same job and
in the weekly.
"""

from __future__ import annotations

import argparse
import io
import os
import sys
import time
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, us_states_texts as ust  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
import us_states  # noqa: E402

FEED = "us-states-texts"


def sessions_to_fill(conn, states=None, again=False):
    """[(state, session, zip_url, held votes, bill ids)] most held votes first."""
    rows = conn.execute(
        "SELECT b.state, b.session, s.zip_url, b.bill_id, "
        "(SELECT COUNT(*) FROM uss_votes v LEFT JOIN vote_verdicts vv ON vv.cc='uss' "
        " AND vv.division_key=v.vote_id WHERE v.bill_id=b.bill_id "
        " AND (vv.division_key IS NULL OR vv.with_us_side IS NULL)), "
        "EXISTS (SELECT 1 FROM uss_documents d WHERE d.bill_id = b.bill_id) "
        "FROM uss_bills b JOIN uss_sessions s ON s.state=b.state AND s.session=b.session "
        "WHERE b.triage_score >= 2 AND EXISTS (SELECT 1 FROM uss_votes v WHERE v.bill_id=b.bill_id)").fetchall()
    out = {}
    for st, sess, url, bid, held, has in rows:
        if states and st not in states:
            continue
        e = out.setdefault((st, sess), [st, sess, url, 0, set(), 0])
        e[3] += held
        e[4].add(bid)
        e[5] += 1 if has else 0
    todo = [e for e in out.values() if e[2] and (again or e[5] < len(e[4]))]
    todo.sort(key=lambda e: (-e[3], e[0], e[1]))
    return [tuple(e[:5]) for e in todo]


def fill(conn, client, states=None, again=False, budget_seconds=None, log=print, clock=time.monotonic):
    """Store the document links of each session's bills. Returns (sessions, bills, links)."""
    start = clock()
    done = bills = links = 0
    todo = sessions_to_fill(conn, states, again)
    log("us-states texts: {0} session(s) to fill".format(len(todo)))
    for st, sess, url, held, ids in todo:
        if budget_seconds is not None and clock() - start > budget_seconds:
            log("  budget spent: {0} session(s) left for the next run".format(len(todo) - done))
            break
        try:
            raw = client.get_bytes(us_states.bulk_url(url), FEED, "bulk-{0}-{1}".format(st, sess),
                                   timeout=us_states.BULK_TIMEOUT, archive=False)
            got = us_states.documents_from_zip(zipfile.ZipFile(io.BytesIO(raw)), ids)
        except (FetchError, zipfile.BadZipFile, KeyError, ValueError) as exc:
            log("  [gap] {0} {1}: bulk file not read ({2})".format(st.upper(), sess, type(exc).__name__))
            db.record_gap(conn, FEED, "{0} {1}: bulk file not read for document links".format(st.upper(), sess))
            done += 1
            continue
        for bid, docs in got.items():
            us_states.store_documents(conn, bid, docs)
            links += len(docs)
        bills += len(got)
        done += 1
        conn.commit()
        log("  {0} {1}: {2} of {3} bill(s), {4} link(s) ({5} held vote(s))".format(
            st.upper(), sess, len(got), len(ids), sum(len(d) for d in got.values()), held))
    return done, bills, links


def report(conn, log=print):
    rows = conn.execute(
        "SELECT v.state, COUNT(*), SUM(a.division_key IS NOT NULL), "
        "SUM(EXISTS (SELECT 1 FROM uss_documents d WHERE d.bill_id=v.bill_id)) "
        "FROM uss_votes v JOIN uss_bills b ON b.bill_id=v.bill_id "
        "LEFT JOIN vote_verdicts vv ON vv.cc='uss' AND vv.division_key=v.vote_id "
        "LEFT JOIN amendment_text a ON a.cc='uss' AND a.division_key=v.vote_id "
        "WHERE b.triage_score >= 2 AND v.positions_ok IN (1,2,3) "
        "AND (vv.division_key IS NULL OR vv.with_us_side IS NULL) GROUP BY 1 ORDER BY 2 DESC").fetchall()
    log("state  held  with-links  with-text")
    for st, n, texts, linked in rows:
        log("{0:5} {1:5} {2:11} {3:10}".format(st.upper(), n, linked or 0, texts or 0))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--docs", action="store_true", help="fill the document links from the bulk files")
    ap.add_argument("--states", default="", help="postal codes, comma-separated (default: all)")
    ap.add_argument("--again", action="store_true", help="re-read sessions already filled")
    ap.add_argument("--budget-seconds", type=float)
    ap.add_argument("--report", action="store_true")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    states = {s.strip().lower() for s in args.states.split(",") if s.strip()} or None
    if args.docs:
        done, bills, links = fill(conn, HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), states,
                                  args.again, args.budget_seconds)
        print("us-states texts: {0} session(s) read, {1} bill(s), {2} document link(s)".format(done, bills, links))
    if args.report or not args.docs:
        report(conn)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
