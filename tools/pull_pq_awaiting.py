#!/usr/bin/env python3
"""Westminster written questions on our issues that are still AWAITING an answer
-> pq_awaiting (Christopher, 24 October 2026: the questions page lists "those
without an answer", selectable but hidden by default).

    python3 tools/pull_pq_awaiting.py              # every sweep term
    python3 tools/pull_pq_awaiting.py --limit 3    # a quick sample

The weekly pull (run_weekly) asks the Written Questions API for ANSWERED
questions only, so nothing tabled-and-waiting was ever stored. This asks the
same sweep terms (settings.pq_sweep_terms) for answered=Unanswered tabled in
the last DAYS days, reads each in full (the search payload cuts the text at
~255 characters, as in the weekly pull) and keeps what the taxonomy matches.

The table is a snapshot of what is waiting now: a question answered since the
last run drops out (the weekly pull stores it as answered). If any term fails,
nothing is dropped this run, so a flaky API never empties the list.

Free API, no key, no AI. Runs in the Sunday pull (jobs/sunday-pull.sh), which
publishes the store after.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt, members  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.ingest import pqs  # noqa: E402

DAYS = 120
TAKE = 50


def _date(value):
    return (value or "")[:10] or None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="sweep terms to ask (0: all)")
    args = ap.parse_args(argv)
    import yaml
    with open(os.path.join(ROOT, "config", "settings.yaml"), encoding="utf-8") as handle:
        terms = (yaml.safe_load(handle) or {}).get("pq_sweep_terms") or []
    if args.limit:
        terms = terms[:args.limit]
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    conn = db.init_db(db.connect(os.path.join(ROOT, "data", "parl-monitor.db")))   # pq_awaiting is in src/db.py's schema
    today = datetime.date.today()
    since = (today - datetime.timedelta(days=DAYS)).isoformat()
    seen, failed, kept = set(), 0, 0
    for term in terms:
        url = "{0}?searchTerm={1}&answered=Unanswered&tabledWhenFrom={2}&take={3}".format(
            pqs.PQ_API, quote(term), since, TAKE)
        try:
            payload = client.get_json(url, "pq", "awaiting-{0}".format(term))
        except FetchError as exc:
            print("  [gap] awaiting questions, term {0!r}: {1}".format(term, exc))
            failed += 1
            continue
        for row in payload.get("results") or []:
            value = row.get("value") or {}
            qid = str(value.get("id") or "")
            if not qid or qid in seen:
                continue
            q = pqs.complete(client, pqs.parse_question(value), log=print)
            r = filt.filter_item(tax, wl, q.heading or "", q.question_text or "", "")
            if not r.matched():
                continue
            seen.add(qid)
            asker = None
            if q.asking_member_id:
                try:
                    asker = members.resolve(conn, client, q.asking_member_id)
                except Exception:                           # noqa: BLE001
                    asker = None
            conn.execute(
                "INSERT OR REPLACE INTO pq_awaiting (id, uin, house, heading, question_text, member_id, member, party, "
                "department, tabled, due, areas, url, seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (qid, q.uin, q.house, q.heading, q.question_text, q.asking_member_id,
                 asker.name if asker else None, asker.party if asker else None, q.answering_body,
                 q.date_tabled.isoformat() if q.date_tabled else None, _date(value.get("dateForAnswer")),
                 json.dumps(r.issue_areas), q.url, today.isoformat()))
            kept += 1
    if not failed and not args.limit:
        gone = conn.execute("DELETE FROM pq_awaiting WHERE seen < ?", (today.isoformat(),)).rowcount
    else:
        gone = 0
    conn.commit()
    print("pq awaiting: {0} question(s) on our issues waiting for an answer; {1} answered or gone since; {2} term(s) failed".format(
        kept, gone, failed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
