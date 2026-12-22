#!/usr/bin/env python3
"""Load issue-by-issue speech scores into stance_area (src/db.py).

    python3 tools/import_area_scores.py --dry-run      # say what would change
    python3 tools/import_area_scores.py                # write

Two files from the member profiles review of 22 December 2026 (Asana task
1221758559147177), kept in data/profiles-review-2026-12-22/:

new-scores.csv: 2,457 scores, one per (speech, issue), on TheyWorkForYou,
committee evidence and Hansard items the Monitor had never scored. Every
issue the item is filed under gets a row: its score where the file has one,
else 0. The item's one `stance` row (still read by the profiles, the judge
queue and James Bot) takes its strongest score, unless it already has one.

monitor-scores-on-wrong-area.csv: 3,018 (ref, area) pairs where the
Monitor's one score is about a different issue from the area it counts on,
picked by a keyword rule (expect some false hits). The ref gets a row per
area: 0 on the listed areas, its one score on the others.

wrong-area-restore.csv (optional): the false hits, (ref, area) pairs from
the file above whose score is about that issue after all (mostly free
speech: buffer zones, online safety, protest, surveillance), found by
reading the reasons. They keep the ref's one score on that area.

Votes are never touched: a division is scored by the side, not the issue.
Idempotent; rows already in stance_area are replaced by the same values.
"""

import argparse
import csv
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, stance  # noqa: E402

DIR = os.path.join(ROOT, "data", "profiles-review-2026-12-22")
NEW_MODEL = "profiles-review-2026-12-22"
WRONG_MODEL = "wrong-area-keyword-2026-12-22"
OFF_ISSUE = "Not about this issue (profiles review, 22 Dec 2026)"


def _read(path):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def _event(conn, ref):
    """(kind, [areas]) of the ref's ledger rows, or None."""
    r = conn.execute("SELECT kind, areas FROM mp_events WHERE ref = ? LIMIT 1", (ref,)).fetchone()
    if not r:
        return None
    return r[0], [int(a) for a in json.loads(r[1] or "[]")]


def plan_new(conn, rows):
    """[(ref, area, stance, why, model)], {ref: (stance, why)} for new-scores rows."""
    by_ref = {}
    for r in rows:
        by_ref.setdefault(r["ref"], {})[int(r["area"])] = (int(r["stance"]), r["why"].strip())
    area_rows, one = [], {}
    for ref, scores in by_ref.items():
        ev = _event(conn, ref)
        if not ev or ev[0] == "vote":
            continue
        for area in sorted(set(ev[1]) | set(scores)):
            st, why = scores.get(area, (0, OFF_ISSUE))
            area_rows.append((ref, area, st, why, NEW_MODEL))
        best = max(scores.items(), key=lambda kv: (abs(kv[1][0]), -kv[0]))
        one[ref] = best[1]
    return area_rows, one


def plan_wrong(conn, rows, restore=frozenset()):
    """[(ref, area, stance, why, model)] for the wrong-area pairs.

    A (ref, area) pair in `restore` keeps the ref's one score; the ref still
    gets its rows, so a re-run replaces an earlier 0."""
    wrong = {}
    for r in rows:
        areas = wrong.setdefault(r["ref"], set())
        if (r["ref"], r["area"]) not in restore:
            areas.add(int(r["area"]))
    out = []
    for ref, areas in wrong.items():
        ev = _event(conn, ref)
        have = conn.execute("SELECT stance, why FROM stance WHERE ref = ?", (ref,)).fetchone()
        if not ev or ev[0] == "vote" or not have:
            continue
        for area in ev[1]:
            if area in areas:
                out.append((ref, area, 0, "Score is about another issue (keyword check, 22 Dec 2026): " + (have[1] or ""), WRONG_MODEL))
            else:
                out.append((ref, area, have[0], have[1], WRONG_MODEL))
    return out


def apply(conn, area_rows, one, today):
    stance.ensure_table(conn)
    conn.executemany("INSERT OR REPLACE INTO stance_area (ref, area, stance, why, model, scored_at) "
                     "VALUES (?,?,?,?,?,?)", [r + (today,) for r in area_rows])
    n_one = 0
    for ref, (st, why) in one.items():
        cur = conn.execute("INSERT OR IGNORE INTO stance (ref, stance, why, model, scored_at) VALUES (?,?,?,?,?)",
                           (ref, st, why, NEW_MODEL, today))
        n_one += cur.rowcount
    conn.commit()
    return n_one


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=None, help="store path (default: the working store)")
    ap.add_argument("--dir", default=DIR)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    conn = db.connect(a.db or os.path.join(ROOT, "data", "parl-monitor.db"))
    stance.ensure_table(conn)
    new_rows, one = plan_new(conn, _read(os.path.join(a.dir, "new-scores.csv")))
    new_refs = {r[0] for r in new_rows}
    restore_path = os.path.join(a.dir, "wrong-area-restore.csv")
    restore = ({(r["ref"], r["area"]) for r in _read(restore_path)}
               if os.path.exists(restore_path) else set())
    wrong_rows = [r for r in plan_wrong(conn, _read(os.path.join(a.dir, "monitor-scores-on-wrong-area.csv")),
                                        restore)
                  if r[0] not in new_refs]
    print("new scores: %d area rows over %d refs; wrong area: %d area rows over %d refs; "
          "%d pairs restored" % (len(new_rows), len(new_refs), len(wrong_rows),
                                 len({r[0] for r in wrong_rows}), len(restore)))
    if a.dry_run:
        return 0
    n = apply(conn, new_rows + wrong_rows, one, datetime.date.today().isoformat())
    print("written; %d new stance rows" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
