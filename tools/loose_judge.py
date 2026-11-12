"""Session judge for the loosely matched Parliament & Government rows.

    python3 tools/loose_judge.py --pending
    python3 tools/loose_judge.py --queue-out PATH [--limit N]
    python3 tools/loose_judge.py --queue-in PATH

Run by tools/session_judge.sh on the Mac Mini (jobs/uk-session-judge.sh,
Sundays), never by hand against the API: THERE IS NO PAID PATH HERE. Items
carry the UK judge's frame (triage.SYSTEM_PROMPT) and the row's own title and
text; the score goes to loose_verdicts (src/loose.py) and the pages hide a 0.

Chris, 27 October 2026 ("Opt for 4 and build this across the monitoring
stack"): EDMs, statements, GOV.UK publications, committee inquiries, calls
for evidence, SIs and Supreme Court cases. Each row is judged once; the queue
takes the kinds in turn (so 900 statements cannot crowd out 9 court cases),
tier 1 before tier 2 and newest first within each.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys
from dataclasses import dataclass, field

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, intel, loose, session_queue, triage  # noqa: E402

QUEUE_MARKER = "<!-- loose-match-session-queue v1 -->"
JUDGE = "uk-loose"
LABEL = "loose-judge"

FRAME = triage.SYSTEM_PROMPT + """

THESE ITEMS were picked up because one of our search terms appears in the
title or text. A term is not a topic: score 0 when the item is not, in fact,
about any of the areas above (a passing mention, a list, another meaning of
the word). Kinds: edms = early day motion; statements = ministerial
statement; govuk_docs = GOV.UK publication; committee_business = select
committee inquiry; committee_calls = call for evidence; uk_sis = statutory
instrument; uksc_cases = Supreme Court case."""


@dataclass
class Item:
    id: str
    title: str
    text: str
    tier: object
    issue_areas: list = field(default_factory=list)
    date: str = ""


def _db_path(arg):
    if arg:
        return arg
    name = os.environ.get("PARL_DB") or "parl-monitor.db"
    return name if os.path.isabs(name) else os.path.join(ROOT, "data", name)


def _has(conn, table):
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table', 'view') AND name=?", (table,)).fetchone() is not None


def pending(conn, labels=None):
    """Every shown, unjudged row, in the order the cap takes them."""
    labels = labels or {}
    done = set(loose.verdicts(conn))
    lanes = []
    for table, (key, where, title, text, date) in loose.SOURCES.items():
        if not _has(conn, table):
            continue
        cols = {c[1] for c in conn.execute("PRAGMA table_info({0})".format(table))}
        tier = "tier" if "tier" in cols else "NULL"
        lane = []
        for r in conn.execute("SELECT {0}, {1}, {2}, areas, {3}, {4} FROM {5} WHERE {6}".format(
                key, title, text, tier, date, table, where)):
            iid = loose.item_id(table, r[0])
            raw = loose.areas(r[3])
            if iid in done or (raw and all(a in loose.HIDDEN for a in raw)):
                continue                # migration-only rows never reach a page
            ar = [str(labels.get(a, a)) for a in raw]
            lane.append(Item(iid, r[1] or "", (r[2] or "")[:1500], r[4] if r[4] is not None else "-", ar, r[5] or ""))
        lane.sort(key=lambda i: i.date, reverse=True)
        lane.sort(key=lambda i: 0 if i.tier == 1 else 1)
        if lane:
            lanes.append(lane)
    out = []
    while lanes:
        for lane in list(lanes):
            out.append(lane.pop(0))
            if not lane:
                lanes.remove(lane)
    return out


def queue_out(conn, path, today, limit, labels=None, log=print):
    items = pending(conn, labels)
    chosen = items[:max(0, limit)]
    return session_queue.queue_out_items(path, chosen, "Loose-match judge queue, {0}".format(today),
                                         QUEUE_MARKER, FRAME, LABEL, log=log, total=len(items))


def apply(conn, results, today):
    for r in results:
        conn.execute("INSERT OR REPLACE INTO loose_verdicts (item, score, why, judged_at) VALUES (?,?,?,?)",
                     (r.id, r.score if r.score is not None else 0, r.why or "", today))
    conn.commit()


def queue_in(conn, path, today, log=print):
    results, refused, blank = session_queue.read_queue(path, QUEUE_MARKER)
    if refused and refused[0][0] == "(file)":
        log("  [gap] session queue {0} refused: {1}".format(path, refused[0][1]))
        return None
    open_ids = {i.id for i in pending(conn)}
    good = []
    for res in results:
        if res.id not in open_ids:
            refused.append((res.id, "not an unjudged loose-match row"))
        else:
            good.append(res)
    apply(conn, good, today)
    session_queue.record(conn, JUDGE, good, today)
    for iid, why in refused:
        log("  [gap] queue item refused: {0}: {1}".format(iid, why))
    log("{0}: session queue: {1} item(s) scored, {2} refused, {3} left blank "
        "(they stay pending for the next run).".format(LABEL, len(good), len(refused), len(blank)))
    return len(good)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db")
    ap.add_argument("--limit", type=int, default=25)
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    q = ap.add_mutually_exclusive_group(required=True)
    q.add_argument("--queue-out", metavar="PATH")
    q.add_argument("--queue-in", metavar="PATH")
    q.add_argument("--pending", action="store_true")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(_db_path(args.db)))
    labels = intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml"))
    try:
        if args.pending:
            print("{0}: {1} unjudged loose-match row(s)".format(LABEL, len(pending(conn, labels))))
            return 0
        if args.queue_out:
            queue_out(conn, args.queue_out, args.date, args.limit, labels)
            return 0
        return 1 if queue_in(conn, args.queue_in, args.date) is None else 0
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
