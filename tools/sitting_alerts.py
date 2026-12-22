#!/usr/bin/env python3
"""Top three moments after each sitting, posted by James Bot (src/sitting_alerts.py; Chris, 22 December 2026).

    python3 tools/sitting_alerts.py                    # send what is due (preview only while no channel is set)
    python3 tools/sitting_alerts.py --preview          # write the preview, post nothing, whatever the config says
    tools/session_judge.sh tools/sitting_alerts.py 60 20   # the free judge scores moments with each country's words

The judge interface (tools/session_judge.sh): --queue-out PATH --limit N writes unscored moments, --queue-in PATH
applies a filled-in queue to data/alerts/sitting-judge.json. The store is opened read-only; nothing writes it.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import sitting_alerts as sa  # noqa: E402


def open_store(path):
    return sqlite3.connect("file:{0}?mode=ro".format(path), uri=True)


def main(argv=None, conn=None, post=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--date", default="", help="YYYY-MM-DD (blank = today)")
    ap.add_argument("--preview", action="store_true", help="post nothing; write data/alerts/sitting-preview/")
    ap.add_argument("--queue-out")
    ap.add_argument("--queue-in")
    ap.add_argument("--limit", type=int, default=60)
    ap.add_argument("--asana", action="store_true",
                    help="rewrite the weekly review task in Asana with this week's alerts and open consultations")
    args = ap.parse_args(argv)
    today = datetime.date.fromisoformat(args.date) if args.date else datetime.date.today()
    conf = sa.settings()

    if args.queue_in:
        judged = sa._load(sa.JUDGED)
        n, refused, blank = sa.queue_in(args.queue_in, judged, today)
        sa._save(sa.JUDGED, judged)
        for iid, why in refused[:10]:
            print("  refused %s: %s" % (iid, why))
        print("sitting alerts: session queue: %d item(s) scored, %d refused, %d left blank" % (
            n, len(refused), len(blank)))
        return 0

    if conn is None:
        if not os.path.exists(args.db):
            print("[gap] sitting alerts: no store at %s" % args.db)
            return 1
        conn = open_store(args.db)
    since = (today - datetime.timedelta(days=conf["days"])).isoformat()

    if args.asana:
        from src import publish
        out = sa.update_review_task(conn, publish.load_secrets(), today=today)
        print("sitting alerts: review task: %s" % out)
        return 1 if out.get("error") else 0

    if args.queue_out:
        sent = sa._load(sa.SENT)
        found = [m for m in sa.moments(conn, since, conf["sources"], conf["countries"]) if m["sitting"] not in sent]
        n = sa.queue_out(found, sa._load(sa.JUDGED), args.queue_out, args.limit, conf["countries"])
        print("sitting alerts: session queue: %d item(s) written to %s" % (n, args.queue_out))
        return 0

    if conf.get("channel"):
        resolved = sa.resolve_channel(conf["channel"])
        if not resolved:
            print("[gap] sitting alerts: channel 'dm' but no slack_dm_user_id in config/secrets.yaml; preview only")
        conf = dict(conf, channel=resolved)
    if args.preview:
        conf = dict(conf, channel=None)
    if conf.get("channel") and post is None:
        post = sa.james_bot_post()
        if post is None:
            print("[gap] sitting alerts: James Bot's sender is not on this machine; nothing sent")
            return 3
    sa.run(conn, today=today, conf=conf, post=post)
    return 0


if __name__ == "__main__":
    sys.exit(main())
