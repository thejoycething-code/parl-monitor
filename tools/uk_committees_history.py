#!/usr/bin/env python3
"""UK select committee reports and Government responses of past years, on
our ground (the history backfill, 23 October 2026: Chris, "backfill everyone
back to 2010").

    python3 tools/uk_committees_history.py --year 2014

SOURCE. committees-api.parliament.uk (keyless; the weekly's
src/ingest/committee_pubs.fetch_publications): Publications of types 1
(Report), 2 (Government Response) and 12 (Special Report) between two dates,
50 a page. Asked live that day: 235 in 2010, 706 in 2016, so the API keeps
the history. Classified on the description, the business and the committee
with the English taxonomy (tier 1 or a watchlist name, the weekly's gate)
and stored in uk_committee_pubs_history, apart from the weekly's items
(the editorial flow).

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
from src.ingest import committee_pubs  # noqa: E402

MAX_PAGES = 60


def store(conn, p, r, today):
    conn.execute(
        "INSERT INTO uk_committee_pubs_history (publication_id, published, type, committee, house, "
        "description, business, responding_department, response_to, url, areas, matched_terms, "
        "tier, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(publication_id) DO UPDATE SET areas=excluded.areas, "
        "matched_terms=excluded.matched_terms, tier=excluded.tier, last_seen=excluded.last_seen",
        (p.id, p.published.isoformat() if p.published else None, p.type_name, p.committee, p.house,
         p.description, p.business, p.responding_department, p.response_to, p.url,
         json.dumps(sorted(r.issue_areas or [])), json.dumps(r.matched_terms + r.watchlist_hits),
         r.tier, today, today))


def pull(conn, client, year, tax, wl, today):
    """(listed, kept)."""
    pubs = committee_pubs.fetch_publications(client, "{0}-01-01".format(year),
                                             "{0}-12-31".format(year), max_pages=MAX_PAGES)
    kept = 0
    for p in pubs:
        r = filt.filter_item(tax, wl, p.text)
        if r.matched() and (r.tier == 1 or r.watchlist_hits):
            store(conn, p, r, today)
            kept += 1
    conn.commit()
    return len(pubs), kept


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--year", type=int, required=True)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    try:
        listed, kept = pull(conn, client, args.year, tax, wl, datetime.date.today().isoformat())
    except (FetchError, ValueError) as exc:
        print("  [gap] uk-committees-history {0}: {1}".format(args.year, str(exc)[:160]))
        return 1
    print("uk-committees-history: {0}: {1} publication(s), {2} on our ground".format(
        args.year, listed, kept))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
