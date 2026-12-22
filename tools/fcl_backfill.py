#!/usr/bin/env python3
"""Find Case Law history back to 2010 -> items (feed 'judgment'), the same as
the weekly sweep (run_weekly.sweep_judgments) for the years before it began
on 7 September 2026.

    FCL_LICENSED=1 python3 tools/fcl_backfill.py --since 2010-01-01   # jobs/fcl-backfill.sh

HELD UNTIL THE LICENCE (22 December 2026). Reading past judgments in bulk is
computational analysis under the Open Justice Licence, which needs The
National Archives' transactional licence; Chris applied for it on 22 December
2026. Until it is granted this refuses to run: the job sets FCL_LICENSED=1
only once it is. The application promised a gentle rate outside working
hours, so the reader paces each request (--pace, default 3 seconds) and stops
at 07:00 London unless --any-hour; a later run carries on where it stopped.

Each court's Atom feed is walked newest first, page by page, from --until
(the day before the weekly sweep began) back to --since. Every judgment read
is noted in fcl_read, on our ground or not, so a re-run reads only what is
new; one on our ground is stored as the weekly sweep stores it. Nothing is
deleted. Exit 3 when a page or a text could not be read (a gap).
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import court_gate, db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.ingest import caselaw  # noqa: E402

FEED = "caselaw"
PAGE = 50
UNTIL = "2026-09-06"
FIRST = "2010-01-01"
STOP_HOUR = 7                   # London: stop before the working day


def page_url(court, page, n=PAGE):
    return caselaw.FEED.format(court=court, n=n) + "&page={0}".format(page)


def licensed():
    return os.environ.get("FCL_LICENSED") == "1"


def london_hour(now=None):
    try:
        from zoneinfo import ZoneInfo
        return (now or datetime.datetime.now(ZoneInfo("Europe/London"))).hour
    except Exception:  # noqa: BLE001  no tz data: the UTC hour is within one of London's
        return (now or datetime.datetime.utcnow()).hour


def held(conn):
    return {r[0] for r in conn.execute("SELECT key FROM fcl_read")}


def store(conn, j, text, tax, wl, now):
    """Note the judgment as read; store it as the weekly sweep does when ours."""
    from run_weekly import store_item
    hit = court_gate.classify(filt, tax, wl, j.title, text or j.summary)
    conn.execute("INSERT OR REPLACE INTO fcl_read (key, court, published, ours, read_at) VALUES (?,?,?,?,?)",
                 (j.key, j.court, j.published.isoformat() if j.published else None, 1 if hit else 0, now))
    if not hit:
        return False
    r, terms, excerpt = hit
    store_item(conn, "judgment:{0}".format(j.key or j.url), "judgment", "judgment",
               "{0}: {1}{2}".format(j.court_name, j.title, " " + j.ncn if j.ncn else ""), j.url, r,
               event_date=j.published.isoformat() if j.published else None,
               extra={"court": j.court_name, "ncn": j.ncn, "excerpt": (excerpt or "")[:400], "terms": terms[:8],
                      "backfill": True})
    return True


def walk(conn, client, court, since, until, tax, wl, now, gaps, stop, args, stats):
    have = held(conn)
    page = 1
    while True:
        if stop():
            gaps.append("{0}: stopped at page {1}".format(court, page))
            return
        try:
            rows = caselaw.parse_feed(client.get_text(page_url(court, page), FEED,
                                                      "history-{0}-{1}".format(court.replace("/", "-"), page),
                                                      archive=False, timeout=120), court)
        except FetchError as exc:
            gaps.append("{0} page {1} not read ({2})".format(court, page, exc.cause))
            return
        if not rows:
            return
        older = 0
        for j in rows:
            day = j.published.isoformat() if j.published else ""
            if day and day > until:
                continue
            if day and day < since:
                older += 1
                continue
            if j.key in have:
                continue
            if stop():
                gaps.append("{0}: stopped at {1}".format(court, day))
                return
            try:
                text = caselaw.fetch_text(client, j)
            except FetchError as exc:
                gaps.append("{0} not read ({1})".format(j.url, exc.cause))
                continue
            have.add(j.key)
            stats["read"] += 1
            stats["ours"] += store(conn, j, text, tax, wl, now)
            if stats["read"] % 100 == 0:
                conn.commit()
                print("  ...{0} read, {1} on our ground (at {2} {3})".format(stats["read"], stats["ours"], court, day),
                      flush=True)
        conn.commit()
        if older == len(rows):
            return
        page += 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default=FIRST)
    ap.add_argument("--until", default=UNTIL)
    ap.add_argument("--court", action="append", help="one court key (repeatable); default all the sweep's courts")
    ap.add_argument("--pace", type=float, default=3.0, help="seconds between requests to Find Case Law")
    ap.add_argument("--budget-seconds", type=int, default=21600)
    ap.add_argument("--any-hour", action="store_true", help="do not stop at 07:00 London")
    ap.add_argument("--gaps-ok", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    if not licensed():
        print("fcl_backfill: held until The National Archives grants the computational analysis licence "
              "(set FCL_LICENSED=1 once it is).")
        return 0
    now = datetime.datetime.now().isoformat(timespec="seconds")
    conn = db.init_db(db.connect(args.db))
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    client.set_host_throttle("caselaw.nationalarchives.gov.uk", args.pace)
    deadline = time.time() + args.budget_seconds

    def stop():
        if time.time() > deadline:
            return True
        return not args.any_hour and STOP_HOUR <= london_hour() < 19

    gaps, stats = [], {"read": 0, "ours": 0}
    for court in args.court or list(caselaw.COURTS):
        walk(conn, client, court, max(args.since, FIRST), args.until, tax, wl, now, gaps, stop, args, stats)
    print("Find Case Law {0}..{1}: {2} read, {3} on our ground".format(args.since, args.until, stats["read"],
                                                                      stats["ours"]))
    if gaps:
        db.record_gaps(conn, FEED, gaps)
    conn.commit()
    conn.close()
    return 3 if gaps and not args.gaps_ok else 0


if __name__ == "__main__":
    sys.exit(main())
