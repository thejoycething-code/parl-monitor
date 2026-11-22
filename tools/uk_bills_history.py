#!/usr/bin/env python3
"""UK Parliament bills of earlier sessions on our ground (the history
backfill, 23 October 2026: Chris, "backfill everyone back to 2010").

    python3 tools/uk_bills_history.py --session 24          # 2010-12
    python3 tools/uk_bills_history.py --session 24 --dry-run

The weekly's bills are a BOARD of live bills (src/board.py, bills_board):
the edition and the tracker render it, so a 2011 Act must never appear on it.
Earlier sessions' bills go to their own table, uk_bills_history, one row per
bill on our ground, keyed on billId (never the title).

SOURCE. bills-api.parliament.uk (keyless, the weekly's): GET
/api/v1/Bills?Session=<id>&Take=50&Skip=<n>, every bill introduced in or
carried into the session. Asked live on 23 October 2026: Session=24 is
2010-12 (313 bills, 'Scotland Act 2012'); 'SessionId' is ignored by the API
and lists every bill. Classified on the short title (and the former short
title) with the English taxonomy, tier 1 or a watchlist name, as the weekly's
bill search is precision-gated. Stages are not read (one request a bill):
the row keeps whether it became an Act, was defeated or withdrawn, and the
stage it last reached.

Exit 0, 3 (stored with gaps), 1 (nothing read).
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.ingest.bills import BILLS_API, bill_page_url  # noqa: E402

FEED = "uk-bills-history"
PAGE = 50
MAX_PAGES = 40

# The table: uk_bills_history, created by src/db.init_db.


def classify(tax, wl, item):
    """(FilterResult, on our ground?) on the short and former titles."""
    r = filt.filter_item(tax, wl, item.get("shortTitle") or "", item.get("formerShortTitle") or "")
    return r, bool(r.matched() and (r.tier == 1 or r.watchlist_hits))


def store(conn, item, session, r, today):
    stage = (item.get("currentStage") or {}).get("description")
    conn.execute(
        "INSERT INTO uk_bills_history (bill_id, session_id, introduced_session_id, title, "
        "former_title, originating_house, current_house, stage, is_act, is_defeated, withdrawn, "
        "last_update, areas, matched_terms, tier, url, first_seen, last_seen) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(bill_id) DO UPDATE SET "
        "title=excluded.title, former_title=excluded.former_title, "
        "current_house=excluded.current_house, stage=excluded.stage, is_act=excluded.is_act, "
        "is_defeated=excluded.is_defeated, withdrawn=excluded.withdrawn, "
        "last_update=excluded.last_update, areas=excluded.areas, "
        "matched_terms=excluded.matched_terms, tier=excluded.tier, last_seen=excluded.last_seen",
        (item["billId"], session, item.get("introducedSessionId"), item.get("shortTitle"),
         item.get("formerShortTitle"), item.get("originatingHouse"), item.get("currentHouse"),
         stage, 1 if item.get("isAct") else 0, 1 if item.get("isDefeated") else 0,
         item.get("billWithdrawn"), (item.get("lastUpdate") or "")[:10],
         json.dumps(sorted(r.issue_areas or [])), json.dumps(r.matched_terms + r.watchlist_hits),
         r.tier, bill_page_url(item["billId"]), today, today))


def pull(conn, client, session, tax, wl, today, dry_run=False, log=print):
    """(listed, kept, gaps)."""
    listed = kept = gaps = 0
    for page in range(MAX_PAGES):
        url = "{0}/Bills?Session={1}&Take={2}&Skip={3}".format(BILLS_API, session, PAGE, page * PAGE)
        try:
            got = client.get_json(url, FEED, "session-{0}-p{1}".format(session, page))
        except (FetchError, ValueError) as exc:
            log("  [gap] {0}: session {1} page {2}: {3}".format(FEED, session, page, str(exc)[:120]))
            gaps += 1
            break
        items = got.get("items") or []
        for item in items:
            if not item.get("billId"):
                continue
            listed += 1
            r, ok = classify(tax, wl, item)
            if ok:
                kept += 1
                if not dry_run:
                    store(conn, item, session, r, today)
        if not dry_run:
            conn.commit()
        total = got.get("totalResults") or 0
        if len(items) < PAGE or (page + 1) * PAGE >= total:
            break
    else:
        log("  [gap] {0}: session {1} capped at {2} pages".format(FEED, session, MAX_PAGES))
        gaps += 1
    return listed, kept, gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--session", type=int, required=True, help="the Bills API's session id")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    today = datetime.date.today().isoformat()
    listed, kept, gaps = pull(conn, client, args.session, tax, wl, today, args.dry_run)
    print("uk-bills-history: session {0}: {1} bill(s) listed, {2} on our ground{3}; {4} gap(s)"
          .format(args.session, listed, kept, " (dry run)" if args.dry_run else "", gaps))
    conn.close()
    if gaps:
        return 3 if listed else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
