#!/usr/bin/env python3
"""A second reading of the judge's stored YES/NO vote verdicts, in two passes
(src/verdict_recheck.py; 22 December 2026, the Opus 5.6 pilot).

    python3 tools/verdict_recheck.py --status
    # pass 1, first reading (what jobs/verdict-recheck.sh drives through tools/session_judge.sh):
    python3 tools/verdict_recheck.py --model haiku --queue-out /tmp/q.md --limit 25
    python3 tools/verdict_recheck.py --model haiku --queue-in /tmp/q.md
    # pass 2, the referee, disputed votes only; its answers replace the stored verdicts:
    python3 tools/verdict_recheck.py --referee --model claude-opus-5-6 --queue-out /tmp/q.md --limit 25
    python3 tools/verdict_recheck.py --referee --model claude-opus-5-6 --queue-in /tmp/q.md
    python3 tools/verdict_recheck.py --undo            # put back every verdict the referee replaced

The queue and its prompt are the daily judge's (src/vote_verdicts.VERDICT_PROMPT).
--queue-in prints "session queue: N item(s) scored", as tools/session_judge.sh expects.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db  # noqa: E402
from src import verdict_recheck as vr  # noqa: E402
from src import vote_verdicts as vv  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    ap.add_argument("--cc", action="append", help="one country (repeatable); default every country")
    ap.add_argument("--limit", type=int, default=25, help="queue items to write (a group counts once)")
    ap.add_argument("--referee", action="store_true", help="pass 2: the disputed votes only")
    ap.add_argument("--model", default=os.environ.get("CLAUDE_MODEL", "haiku"),
                    help="the model that answered, recorded with each answer")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--queue-out", metavar="PATH")
    g.add_argument("--queue-in", metavar="PATH")
    g.add_argument("--status", action="store_true")
    g.add_argument("--undo", action="store_true")
    args = ap.parse_args(argv)
    conn = db.connect(args.db)
    conn.row_factory = sqlite3.Row
    vr.ensure_table(conn)
    if args.status:
        c = vr.counts(conn)
        print("vote-verdicts recheck: {0} waiting for a first reading, {1} confirmed, {2} disputed "
              "(waiting for the referee), {3} refereed, {4} undone.".format(
                  c.get("waiting", 0), c.get("confirmed", 0), c.get("disputed", 0),
                  c.get("refereed", 0), c.get("undone", 0)))
        return 0
    if args.undo:
        vr.undo(conn, args.cc)
        return 0
    if args.queue_out:
        only = vr.disputed(conn, args.cc) if args.referee else vr.candidates(conn, args.cc)
        vv.queue_out(conn, args.queue_out, args.date, args.limit, args.cc, only=only)
        return 0
    if args.referee:
        n = vr.referee_in(conn, args.queue_in, args.model, args.date)
    else:
        got = vr.record_first(conn, args.queue_in, args.model, args.date)
        n = None if got is None else got[0] + got[1]
    if n is None:
        return 1
    print("vote-verdicts recheck: session queue: {0} item(s) scored".format(n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
