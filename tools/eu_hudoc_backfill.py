#!/usr/bin/env python3
"""EU: the European Court of Human Rights' judgments since 2010 on the court
watch's search terms, from HUDOC's RSS search feed, into eu_judgments
(16 December 2026).

    python3 tools/eu_hudoc_backfill.py                     # 2010 to this year
    python3 tools/eu_hudoc_backfill.py --since 2016 --until 2016 --dry-run

WHY. eu_judgments held nothing before April 2026: tools/eu_courts.py reads
HUDOC 90 days back. HUDOC's JSON API answers a Cloudflare bot challenge
(never got round); its own RSS search feed answers (tools/eu_courts.py,
hudoc_live), with no conclusion text, 50 items a page, and a kpdate range.

THE READ. For each of the weekly's search terms and each year: the feed's
pages for that term and year, ENGLISH, judgments only (Grand Chamber,
Chamber and Committee judgments; decisions, communicated cases and press
releases are left out), one request every 3 s (eu_courts.HUDOC_SPACING_S).
Classified exactly as the weekly classifies an RSS row: the case name with
the search term, so the term supplies the area, and the stored conclusion
says which term found it. Area 11 alone is not stored. Key: HUDOC's item id,
the weekly's, so the two never double. ONE WRITER AT A TIME. Exit 3 when a
page was unreadable.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import eu_courts as ec  # noqa: E402
from src import courts, db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "eu-hudoc"
PAGE = 50
MAX_PAGES = 10


def feed_url(term, year, start):
    q = ('contentsitename:ECHR AND "{0}" AND ((languageisocode="ENG")) AND (kpdate>="{1}-01-01") '
         'AND (kpdate<="{1}-12-31")').format(term, year)
    return ec.RSS.format(urllib.parse.quote(q, safe="")).replace("start=0", "start={0}".format(start))


def judgment(doctype):
    return "judgment" in (doctype or "").lower()


def run(conn, client, years, today, terms=None, dry_run=False, log=print, sleep=time.sleep):
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    known = {r[0] for r in conn.execute("SELECT item_id FROM eu_judgments")}
    read = stored = 0
    gaps = []
    for term in terms or ec.SEARCH_TERMS:
        for year in years:
            for page in range(MAX_PAGES):
                try:
                    xml = client.get_text(feed_url(term, year, page * PAGE), FEED,
                                          "rss-{0}-{1}-{2}".format(term.replace(" ", "-"), year, page),
                                          archive=False)
                    got = ec.parse_rss(xml)["results"]
                except (FetchError, ValueError) as exc:
                    gaps.append("HUDOC feed '{0}' {1} page {2}: {3}".format(term, year, page + 1,
                                                                           str(exc)[:100]))
                    break
                finally:
                    sleep(ec.HUDOC_SPACING_S)
                for r in got:
                    c = r["columns"]
                    read += 1
                    item = c.get("itemid")
                    if not item or item in known or not judgment(c.get("doctype")):
                        continue
                    res = filt.filter_item(tax, wl, "{0} {1}".format(c.get("docname") or "", term))
                    areas = res.issue_areas or []
                    if not courts.on_ground(areas):
                        continue
                    known.add(item)
                    stored += 1
                    log("  [{0}] {1} {2} ({3})".format(",".join(map(str, areas)), c.get("kpdate"),
                                                       (c.get("docname") or "")[:80], term))
                    if dry_run:
                        continue
                    conn.execute(
                        "INSERT OR IGNORE INTO eu_judgments (item_id, case_name, doc_type, app_no, "
                        "conclusion, date, respondent, url, areas, matched_terms, tier, first_seen, "
                        "last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (item, c.get("docname"), c.get("doctype"), c.get("appno"),
                         "found by search term: " + term, c.get("kpdate"), c.get("respondent"),
                         ec.CASE.format(item), json.dumps(areas),
                         json.dumps(res.matched_terms or []), res.tier, today, today))
                if len(got) < PAGE:
                    break
            if not dry_run:
                conn.commit()
    if not dry_run:
        for g in gaps:
            db.record_gap(conn, FEED, g, today)
        conn.commit()
    return read, stored, gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--since", type=int, default=2010)
    ap.add_argument("--until", type=int, default=datetime.date.today().year)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=1.0, max_retries=1)
    read, stored, gaps = run(conn, client, range(args.since, args.until + 1),
                             datetime.date.today().isoformat(), dry_run=args.dry_run)
    print("eu-hudoc: {0} feed item(s) read, {1} judgment(s) on our ground {2}, {3} gap(s).".format(
        read, stored, "found (dry run)" if args.dry_run else "stored", len(gaps)))
    for g in gaps[:20]:
        print("  [gap] " + g)
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
