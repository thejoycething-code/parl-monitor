"""Same-day alerts (handoff section 8; src/alerts.py holds the triggers).

    python3 run_alerts.py                       # check, DM Chris what is new, record it
    python3 run_alerts.py --dry-run             # print the DM; send and record nothing
    python3 run_alerts.py --only uq,closing     # some triggers only
    python3 run_alerts.py --date 2026-11-24     # as if on another day

Reads the store read-only (never db.init_db, so no migration can touch it)
and writes only the dedupe ledger data/alerts/sent.json. One DM per run;
nothing new means no DM. Run by jobs/alerts.sh on the Mac Mini.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from src import alerts, filter as filt, publish, today_feed  # noqa: E402
from src.http import HttpClient  # noqa: E402

LEDGER = os.path.join(ROOT, "data", "alerts", "sent.json")
STORE = os.path.join(ROOT, "data", "parl-monitor.db")


def open_store(path):
    return sqlite3.connect("file:{0}?mode=ro".format(path), uri=True)


def main(argv=None, client=None, conn=None, secrets=None, send=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--date", default="", help="YYYY-MM-DD (blank = today)")
    ap.add_argument("--only", default="", help="comma-separated triggers: " + ",".join(alerts.ORDER))
    ap.add_argument("--dry-run", action="store_true", help="print the DM; send and record nothing")
    ap.add_argument("--ledger", default=LEDGER)
    args = ap.parse_args(argv)

    today = datetime.date.fromisoformat(args.date) if args.date else datetime.date.today()
    only = [t.strip() for t in args.only.split(",") if t.strip()] or None
    bad = [t for t in (only or []) if t not in alerts.ORDER]
    if bad:
        ap.error("unknown trigger(s): " + ", ".join(bad))

    conn = conn or open_store(STORE)
    client = client or HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))

    found, gaps = alerts.collect(conn, client, tax, wl, today, only=only)
    ledger = alerts.load_ledger(args.ledger)
    new = alerts.fresh(found, ledger)
    for g in gaps:
        print("  [gap] " + g)
    print("alerts: {0} raised, {1} new, {2} gap(s)".format(len(found), len(new), len(gaps)))
    if not new:
        return 0
    text = alerts.message(new, today, gaps)
    if args.dry_run:
        print(text)
        return 0
    secrets = secrets if secrets is not None else publish.load_secrets()
    if send is None and today_feed.enabled():
        # The Today page (A1): only what is due within a day is DMed; the
        # rest goes to the morning page. Both count as delivered.
        now = [a for a in new if alerts.due_within_a_day(a, today)]
        later = [a for a in new if not alerts.due_within_a_day(a, today)]
        result = {}
        if later:
            result = publish.slack_dm(secrets, alerts.message(later, today, gaps), urgent=False)
        if now and not result.get("error"):
            result = publish.slack_dm(secrets, alerts.message(now, today, gaps if not later else ()), urgent=True)
    else:
        send = send or publish.slack_dm
        result = send(secrets, text)
    if result.get("error"):
        print("  DM failed: " + result["error"])
        return 1
    if result.get("skipped"):
        # Not recorded: the next run with a token sends them.
        print("  DM skipped: " + result["skipped"])
        print(text)
        return 0
    stamp = today.isoformat()
    for a in new:
        ledger[alerts.key(a["trigger"], a["ref"], a["date"])] = stamp
    alerts.save_ledger(args.ledger, ledger, today)
    print("  DM sent; {0} recorded in {1}".format(len(new), os.path.relpath(args.ledger, ROOT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
