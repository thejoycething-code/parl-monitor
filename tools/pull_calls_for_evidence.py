#!/usr/bin/env python3
"""Westminster select committees' open calls for evidence on our issues ->
committee_calls (26 October 2026, for the consultations page,
src/consultations_page.py).

    python3 tools/pull_calls_for_evidence.py              # the Sunday pull
    python3 tools/pull_calls_for_evidence.py --if-empty   # the deploy: only if the store has none yet

Source: the Committees API (committees-api.parliament.uk, keyless, Open
Parliament Licence; swagger at /index.html, read 26 October 2026). Its host
has no robots.txt (404, so no rules); every request still asks
(src/robots_guard.guard). The committees website (committees.parliament.uk)
sits behind a Cloudflare challenge and is never fetched: it is only linked.

  * GET /api/CommitteeBusiness?CurrentlyAcceptingEvidence=true lists what is
    open now (15 items on 26 October 2026);
  * GET /api/CommitteeBusiness/{id} adds the scope (HTML), which is matched
    with the title against the taxonomy (src/filter.py);
  * GET /api/Committees?CommitteeBusinessId={id} names the committee, asked
    for the matched items only.

The closing date is the earliest end of the open submission periods; a call
with none (rolling, or oral evidence only) has no closing date, and the page
says so. A call that is no longer listed keeps its row: last_seen then trails
the run, which is how the page knows it has closed. If the listing fails,
nothing is written and the run exits 1.

Free API, no key, no AI.
"""

from __future__ import annotations

import argparse
import datetime
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

API = "https://committees-api.parliament.uk/api"
FEED = "committee"
TAKE = 100
SCOPE_CHARS = 600


def _date(value):
    return (value or "")[:10] or None


def plain(text):
    """The scope's HTML as one line of text."""
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def dates(value):
    """(opened, closes) from a CommitteeBusiness item."""
    periods = value.get("openSubmissionPeriods") or []
    starts = sorted(_date(p.get("startDate")) for p in periods if p.get("startDate"))
    ends = sorted(_date(p.get("endDate")) for p in periods if p.get("endDate"))
    return (starts[0] if starts else _date(value.get("openDate"))), (ends[0] if ends else None)


def listing(client):
    """Every item of business accepting evidence now, across pages."""
    out, skip = [], 0
    while True:
        payload = client.get_json("{0}/CommitteeBusiness?CurrentlyAcceptingEvidence=true&Skip={1}&Take={2}".format(
            API, skip, TAKE), FEED, "calls-for-evidence-{0}".format(skip))
        items = [(i.get("value") or i) for i in payload.get("items") or []]
        out.extend(items)
        skip += TAKE
        if not items or skip >= (payload.get("totalResults") or 0):
            return out


def collect(client, tax, wl, log=print):
    """[row dict] for the open calls the taxonomy matches; failed detail
    reads are logged as gaps and the call is matched on its title alone."""
    rows = []
    for value in listing(client):
        bid = value.get("id")
        if not bid:
            continue
        try:
            detail = client.get_json("{0}/CommitteeBusiness/{1}".format(API, bid), FEED, "business-{0}".format(bid))
        except FetchError as exc:
            log("  [gap] committee business {0}: {1}".format(bid, exc))
            detail = {}
        title = value.get("title") or ""
        scope = plain(detail.get("scope"))
        r = filt.filter_item(tax, wl, title, scope)
        if not r.matched():
            continue
        try:
            got = client.get_json("{0}/Committees?CommitteeBusinessId={1}&Take=5".format(API, bid), FEED,
                                  "committees-for-{0}".format(bid))
            committees = [(c.get("value") or c) for c in got.get("items") or []]
        except FetchError as exc:
            log("  [gap] committee for business {0}: {1}".format(bid, exc))
            committees = []
        opened, closes = dates(value)
        rows.append({
            "id": bid, "title": title, "business_type": (value.get("type") or {}).get("name") or "Inquiry",
            "committees": "; ".join(c.get("name") or "" for c in committees if c.get("name")),
            "house": "; ".join(sorted({c.get("house") for c in committees if c.get("house")})),
            "opened": opened, "closes": closes,
            "scope": (scope[:SCOPE_CHARS - 1] + "…") if len(scope) > SCOPE_CHARS else scope,
            "areas": json.dumps(r.issue_areas), "matched_terms": json.dumps(r.matched_terms + r.watchlist_hits),
            "tier": r.tier, "url": "https://committees.parliament.uk/work/{0}/".format(bid)})
    return rows


def store(conn, rows, today, log=print):
    """Upsert the rows in one short write, retried while another writer holds
    the store (src/db.write_retry)."""
    db.write_retry(conn, lambda: _write(conn, rows, today.isoformat()), attempts=6, log=log)


def _write(conn, rows, stamp):
    for r in rows:
        conn.execute(
            "INSERT INTO committee_calls (id, title, business_type, committees, house, opened, closes, scope, areas, "
            "matched_terms, tier, url, first_seen, last_seen) VALUES (:id,:title,:business_type,:committees,:house,"
            ":opened,:closes,:scope,:areas,:matched_terms,:tier,:url,:stamp,:stamp) "
            "ON CONFLICT(id) DO UPDATE SET title=excluded.title, business_type=excluded.business_type, "
            "committees=excluded.committees, house=excluded.house, opened=excluded.opened, closes=excluded.closes, "
            "scope=excluded.scope, areas=excluded.areas, matched_terms=excluded.matched_terms, tier=excluded.tier, "
            "url=excluded.url, last_seen=excluded.last_seen", dict(r, stamp=stamp))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--if-empty", action="store_true", help="do nothing if committee_calls already has rows (the deploy)")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))   # committee_calls is in src/db.py's schema
    if args.if_empty and conn.execute("SELECT 1 FROM committee_calls LIMIT 1").fetchone():
        print("calls for evidence: already in the store; nothing to do")
        return 0
    from src.robots_guard import guard
    client = guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), FEED)
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    try:
        rows = collect(client, tax, wl)
    except FetchError as exc:
        print("  [gap] committee calls for evidence: {0}".format(exc))
        print("calls for evidence: listing failed; nothing written")
        return 1
    store(conn, rows, datetime.date.today())
    print("calls for evidence: {0} open call(s) on our issues, {1} with a closing date; {2} stored in all".format(
        len(rows), sum(1 for r in rows if r["closes"]), conn.execute("SELECT COUNT(*) FROM committee_calls").fetchone()[0]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
