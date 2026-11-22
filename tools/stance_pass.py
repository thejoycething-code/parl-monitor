#!/usr/bin/env python3
"""The stance pass for twenty editions (src/stance_pass.py): a member's own
speeches and questions read onto the -2..+2 gradient by the FREE session
judge, as Canada's (tools/ca_stance.py) and Germany's (tools/de_stance.py).
(23 October 2026: Chris, "Do whatever else is possible for parity")

    python3 tools/stance_pass.py --pending                 # per country, offline
    python3 tools/stance_pass.py --pending --per-day 100 --workers 3
    python3 tools/stance_pass.py --queue-out /tmp/q.md --limit 20   # for a session
    python3 tools/stance_pass.py --queue-in /tmp/q.md               # apply its stances
    python3 tools/stance_pass.py --report                  # readings so far, offline

--edition limits any of them to some editions (repeatable: us ie au eu fr es
it pt nl be at ch pl sk hr hu br ar mx latam).

Run by tools/session_judge.sh from jobs/editions-session-judge.sh with
uk_stance_judge.STANCE_PROMPT, at most STANCE_PASS_MAX a week. Nothing here
calls a model or the network; there is no paid path.

ONE WRITER AT A TIME on data/parl-monitor.db (only --queue-in writes).
"""

from __future__ import annotations

import argparse
import datetime
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, stance  # noqa: E402
from src import stance_pass as sp  # noqa: E402
import uk_stance_judge  # noqa: E402  (the stance queue's reader)


def queue_out(conn, path, today, limit, editions=None, log=print):
    """The first `limit` items in the fair order, for a Claude Code session."""
    got = sp.items(conn, editions=editions)
    order = sp.queue_order(got)
    chosen = order[:max(0, limit)]
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(sp.queue_text(chosen, today))
    by = {}
    for it in chosen:
        by[it.source.cc] = by.get(it.source.cc, 0) + 1
    log("stance-pass: session queue: {0} item(s) written to {1} ({2}); {3} unscored and "
        "queueable in all.".format(len(chosen), path,
                                   ", ".join("{0} {1}".format(k, v) for k, v in sorted(by.items())) or "none",
                                   len(order)))
    return len(chosen)


def queue_in(conn, path, today, log=print):
    """Store a filled-in queue's stances strictly. None if not our file."""
    results, refused, blank = uk_stance_judge.read_queue(path, sp.QUEUE_MARKER)
    if refused and refused[0][0] == "(file)":
        log("  [gap] session queue {0} refused: {1}".format(path, refused[0][1]))
        return None
    open_refs = {it.ref for it in sp.items(conn) if it.why_not is None}
    good = []
    for res in results:
        if res.ref in open_refs:
            good.append(res)
        else:
            refused.append((res.ref, "not an unscored stance-pass speech or question"))
    stance.store_scores(conn, good, today, model=sp.SESSION_MODEL)
    conn.commit()
    for ref, why in refused:
        log("  [gap] queue item refused: {0}: {1}".format(ref, why))
    log("stance-pass: session queue: {0} item(s) scored, {1} refused, {2} left blank.".format(
        len(good), len(refused), len(blank)))
    return len(good)


def pending_report(conn, editions=None, per_day=100, workers=1, log=print):
    """Per edition and store: what would be queued, and the judge-days to
    clear it at `per_day` items a day per worker. Read-only."""
    got = sp.pending(conn, editions)
    total = 0
    log("stance-pass: unscored items on our ground, by edition (store), that the free session "
        "judge would read. Nothing is sent from here.")
    log("  {0:<7} {1:<4} {2:>6} {3:>7} {4:>8} {5:>9}  {6}".format(
        "edition", "cc", "queue", "speech", "passage", "question", "not queued"))
    for ed in sp.EDITIONS if not editions else editions:
        stores = got.get(ed) or {}
        if not stores:
            log("  {0:<7} {1:<4} {2:>6}  (no speeches or questions stored)".format(ed, "-", 0))
            continue
        for cc, d in sorted(stores.items()):
            total += d["queueable"]
            nq = ", ".join("{0} {1}".format(n, why) for why, n in sorted(d["not_queued"].items(),
                                                                         key=lambda p: -p[1]))
            log("  {0:<7} {1:<4} {2:>6} {3:>7} {4:>8} {5:>9}  {6}".format(
                ed, cc, d["queueable"], d["speech"], d["excerpt"],
                "{0}{1}".format(d["question"], " ({0} title)".format(d["title_only"]) if d["title_only"] else ""),
                nq or "-"))
    per = max(1, per_day) * max(1, workers)
    log("  total queueable: {0}; at {1} a day: {2} judge-day(s){3}.".format(
        total, per_day, math.ceil(total / max(1, per_day)),
        "; with {0} workers ({1} a day): {2}".format(workers, per, math.ceil(total / per))
        if workers > 1 else ""))
    return total


def report(conn, log=print, top=10):
    """Readings so far, by store. Read-only."""
    read = sp.readings(conn)
    by = {}
    for ref, (s, _why) in read.items():
        cc = ref.split("-", 1)[0]
        by.setdefault(cc, []).append(s)
    log("stance-pass: {0} reading(s) stored.".format(len(read)))
    for cc, vals in sorted(by.items(), key=lambda p: -len(p[1]))[:top]:
        log("  {0:<3} {1:>5} read: {2}".format(cc, len(vals), "  ".join(
            "{0:+d} x{1}".format(v, vals.count(v)) for v in (2, 1, 0, -1, -2) if vals.count(v))))
    return by


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    ap.add_argument("--queue-out", metavar="PATH")
    ap.add_argument("--queue-in", metavar="PATH")
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--edition", action="append", choices=sp.EDITIONS,
                    help="only these editions (repeatable)")
    ap.add_argument("--pending", action="store_true", help="count what would be queued, offline")
    ap.add_argument("--per-day", type=int, default=100, help="--pending: items a judge-day")
    ap.add_argument("--workers", type=int, default=int(os.environ.get("JUDGE_WORKERS") or 1),
                    help="--pending: parallel sessions (JUDGE_WORKERS)")
    ap.add_argument("--report", action="store_true", help="the readings so far, offline")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    try:
        if args.queue_out:
            queue_out(conn, args.queue_out, args.date, args.limit, args.edition)
            return 0
        if args.queue_in:
            return 1 if queue_in(conn, args.queue_in, args.date) is None else 0
        if args.report:
            report(conn)
            return 0
        pending_report(conn, args.edition, args.per_day, args.workers)
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
