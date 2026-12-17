#!/usr/bin/env python3
"""Backfill debate and evidence packs over a stretch of past days (src/packwatch.py).

    python3 tools/pack_backfill.py --since 2026-09-14            # to today
    python3 tools/pack_backfill.py --since 2026-09-14 --until 2026-10-31 --only hansard
    python3 tools/pack_backfill.py --since 2026-09-14 --dry-run  # what would be built, nothing written

Three passes, each skipping what already has a pack: every config/debate_watch.yaml watch in the stretch; every
Hansard section whose title earns an area (both Houses, Westminster Hall and committees included) with enough
speakers (4 for Westminster Hall, statements and urgent questions, else 6); and every committee evidence session
whose committee's name earns an area. No paid AI (--no-read). Long: run it on the Mini
(tools/mini_run.sh pack-backfill), which commits data/packs/.
"""

import argparse
import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import debatewatch, packwatch  # noqa: E402
from src import filter as filt  # noqa: E402
from src.http import HttpClient  # noqa: E402


def tracker_terms():
    from src import trackerledger as tl
    terms = {}
    for i in tl.load_config().get("issues") or []:
        for t in i.get("debate_match") or []:
            terms.setdefault(t, i.get("area"))
    return terms


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--since", help="first day (default: 92 days ago)")
    ap.add_argument("--until", help="last day (default: today)")
    ap.add_argument("--only", choices=("watches", "hansard", "evidence"))
    ap.add_argument("--dry-run", action="store_true", help="list what would be built")
    ap.add_argument("--raw", default=os.path.join(ROOT, "data", "raw"), help="raw archive (default data/raw)")
    args = ap.parse_args(argv)
    last = datetime.date.fromisoformat(args.until) if args.until else datetime.date.today()
    first = datetime.date.fromisoformat(args.since) if args.since else last - datetime.timedelta(days=92)
    client = HttpClient(args.raw)
    conn = None
    store = os.path.join(ROOT, "data", "parl-monitor.db")
    if os.path.exists(store):
        import sqlite3
        conn = sqlite3.connect("file:%s?mode=ro" % store, uri=True)
    dry = (lambda *a, **k: None) if args.dry_run else None
    build = (lambda date, ext_id, house, log=print: "(dry run) %s %s" % (date, ext_id)) if args.dry_run else packwatch.build_pack
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    total = 0
    if args.only in (None, "watches"):
        watches = [w for w in debatewatch.load() if w["date"] <= last.isoformat()]
        days = (last - first).days
        ev = (lambda w: ["(dry run)"]) if dry else None
        for w, what in packwatch.run(watches, client, today=last, conn=conn, build=build, evidence=ev, days=days):
            print("watch:    %s %s | %s" % (w["date"], w["term"], what))
            total += 1
    if args.only in (None, "hansard"):
        for date, title, what in packwatch.scan_hansard(client, first, last, tax, wl, tracker_terms(), build=build):
            print("hansard:  %s %s | %s" % (date, title, what))
            total += 1
    if args.only in (None, "evidence"):
        ev = (lambda day, name, area: ["(dry run)"]) if dry else None
        for date, committee, what in packwatch.scan_evidence(client, first, last, tax, wl, conn=conn, evidence=ev):
            print("evidence: %s %s | %s" % (date, committee, what))
            total += 1
    print("pack backfill %s..%s: %d sitting(s) looked at" % (first, last, total))
    return 0


if __name__ == "__main__":
    sys.exit(main())
