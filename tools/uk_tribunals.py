#!/usr/bin/env python3
"""Employment Tribunal and Employment Appeal Tribunal decisions -> uk_court_rulings
(src/ingest/uk_tribunals.py; 22 December 2026, Chris: "no records ... for
employment tribunals, which is where people sacked for their beliefs usually
end up").

    python3 tools/uk_tribunals.py                      # the weekly: published in the last 3 weeks
    python3 tools/uk_tribunals.py --since 2016-01-01   # the back-fill (jobs/uk-tribunals-backfill.sh)
    python3 tools/uk_tribunals.py --only eat --since 2017-01-01

Each lane (a tribunal category, or a phrase for GOV.UK's full-text search) is
listed newest first by publication and read until a whole page is older than
--since. Every decision listed is stored once with its words matched through
the courts' gate (src/court_gate.py), areas '[]' when off our ground, so a
re-run reads only what is new. Exit 3 when a lane could not be read to the end
(a gap, not a failure); --gaps-ok exits 0 instead, for the Sunday pull.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import court_gate, db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.ingest import uk_tribunals as ut  # noqa: E402

FEED = "uk-tribunals"
LOOK_BACK_DAYS = 21
# Terms an employment case cannot rest on (22 December 2026, the held matches
# read by hand): the Tavistock as an employer's name, a vet's euthanasia, a
# nursery worker's smacking, a sick-note form (IHR), an agency's list of
# crimes (organ harvesting).
DROP = ("tavistock", "euthanasia", "smacking", "ihr", "organ harvesting")
FIRST = "2016-01-01"            # GOV.UK's Employment Tribunal decisions start in February 2017; the Upper
                                # Tribunal's (utaac) in 2016 (229 published before 2017)


def held(conn):
    return {r[0] for r in conn.execute(
        "SELECT key FROM uk_court_rulings WHERE key LIKE 'et:%' OR key LIKE 'eat:%' OR key LIKE 'utaac:%'")}


def store(conn, d, tax, wl, now):
    hit = court_gate.classify(filt, tax, wl, d.title, d.text, drop=DROP)
    if hit:
        res, terms, excerpt = hit
        areas, tier = res.issue_areas, res.tier
    else:
        areas, terms, excerpt, tier = [], [], None, None
    conn.execute(
        "INSERT INTO uk_court_rulings (key, jurisdiction, court, title, ncn, judges, decided, url, pdf_url, "
        "areas, matched_terms, tier, excerpt, read, first_seen, last_seen) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(key) DO UPDATE SET "
        "court=excluded.court, title=excluded.title, ncn=excluded.ncn, decided=excluded.decided, "
        "url=excluded.url, areas=excluded.areas, matched_terms=excluded.matched_terms, tier=excluded.tier, "
        "excerpt=excluded.excerpt, read=excluded.read, last_seen=excluded.last_seen",
        (d.key, d.jurisdiction, d.court, d.title, d.case_no, "[]", d.decided, d.url, None,
         json.dumps(areas), json.dumps(terms[:8]), tier, (excerpt or "")[:400] or None,
         "read" if d.text else "title", now, now))
    return bool(hit)


def pull_lane(conn, client, tax, wl, lane, since, until, now, gaps, deadline, have, stats):
    code, kind, value = lane
    start = 0
    while True:
        if time.time() > deadline:
            gaps.append("{0} {1} {2}: time budget spent at {3}".format(code, kind, value, start))
            return
        try:
            reply = client.get_text(ut.search_url(code, kind, value, start), FEED,
                                    "{0}-{1}-{2}".format(code, kind, start), archive=(start == 0), timeout=120)
        except FetchError as exc:
            gaps.append("{0} {1} {2}: listing at {3} not read ({4})".format(code, kind, value, start, exc.cause))
            return
        decisions, total = ut.parse(reply, code)
        if not decisions:
            return
        older = 0
        for d in decisions:
            if d.published and d.published < since:
                older += 1
                continue
            if d.published and d.published > until:
                continue
            stats["listed"] += 1
            if d.key in have:
                continue
            have.add(d.key)
            stats["read"] += 1
            stats["ours"] += store(conn, d, tax, wl, now)
            if stats["read"] % 50 == 0:
                conn.commit()
                print("  ...{0} read, {1} on our ground (lane {2} {3}, at {4})".format(
                    stats["read"], stats["ours"], code, value, d.published), flush=True)
        conn.commit()
        if older == len(decisions):
            return
        start += len(decisions)
        if start >= total:
            return


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=tuple(ut.FORMATS))
    ap.add_argument("--since", help="published on or after (default: three weeks back)")
    ap.add_argument("--until", default=datetime.date.today().isoformat())
    ap.add_argument("--budget-seconds", type=int, default=3000)
    ap.add_argument("--gaps-ok", action="store_true",
                    help="exit 0 with gaps (recorded in the gaps table): the Sunday pull's step")
    ap.add_argument("--regate", action="store_true", help="only narrow the held decisions by their stored terms")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    now = datetime.datetime.now().isoformat(timespec="seconds")
    since = max(args.since or (datetime.date.today() - datetime.timedelta(days=LOOK_BACK_DAYS)).isoformat(), FIRST)
    conn = db.init_db(db.connect(args.db))
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    if args.regate:
        for prefix in ("et:", "eat:", "utaac:"):
            held_ours, off = court_gate.regate_held(conn, prefix, tax, wl, DROP)
            print("{0} re-gate: {1} held on our ground, {2} now off".format(prefix, held_ours, off))
        conn.commit()
        return 0
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    deadline = time.time() + args.budget_seconds
    have, gaps = held(conn), []
    stats = {"listed": 0, "read": 0, "ours": 0}
    for lane in ut.lanes((args.only,) if args.only else tuple(ut.FORMATS)):
        pull_lane(conn, client, tax, wl, lane, since, args.until, now, gaps, deadline, have, stats)
    print("employment tribunals {0}..{1}: {2} listed, {3} read, {4} on our ground".format(
        since, args.until, stats["listed"], stats["read"], stats["ours"]))
    if gaps:
        db.record_gaps(conn, FEED, gaps)
    conn.commit()
    conn.close()
    return 3 if gaps and not args.gaps_ok else 0


if __name__ == "__main__":
    sys.exit(main())
