#!/usr/bin/env python3
"""Join each Camera deputy's member keys into one person (src/it_people.py,
13 December 2026), and fill the Openpolis person IDs that join them best.

    python3 tools/it_people.py                  link only, offline
    python3 tools/it_people.py --openpolis      first read one Openpolis vote
                                                record per uncovered member, 18th
                                                and 19th, then link

--openpolis asks service.opdm.openpolis.io for whole vote records (every
deputy of the vote, each with their portrait path, whose number is the
Openpolis person). It picks the vote that covers most deputies still
without one, so a legislature takes a few dozen requests. Exit 3: some
members still have no person ID (a gap, not a failure).
"""

from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, it_people  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from tools import it_rollcalls as rc  # noqa: E402

LEGS = (18, 19)
MAX_REQUESTS = 120


def uncovered(conn, leg):
    """{division_key: {member_key}} of the leg's Openpolis-keyed members
    without an Openpolis person, by the divisions they voted in."""
    want = {k for (k,) in conn.execute("SELECT member_key FROM it_members WHERE chamber='camera' "
                                       "AND member_key LIKE 'C:%' AND op_person IS NULL")}
    out = {}
    if not want:
        return out
    for dk, mk in conn.execute(
            "SELECT v.division_key, v.member_key FROM it_divisions d JOIN it_votes v "
            "ON v.division_key = d.division_key WHERE d.chamber='camera' AND d.legislature=?", (leg,)):
        if mk in want:
            out.setdefault(dk, set()).add(mk)
    return out


def fill(conn, client, leg, budget=MAX_REQUESTS, log=print):
    """(requests, members still without a person)."""
    todo = uncovered(conn, leg)
    asked = 0
    while todo and asked < budget:
        dk = max(sorted(todo), key=lambda k: len(todo[k]))
        ident = dk[len("camera-"):]
        asked += 1
        try:
            rec = client.get_json(rc.OPENPOLIS.format(leg) + "votings/{0}/".format(ident),
                                  rc.FEED, "camera-voting-" + ident)
        except FetchError as exc:
            log("  [gap] it-people {0}: {1}".format(dk, str(exc)[:200]))
            todo.pop(dk)
            continue
        rc.note_op_persons(conn, rec)
        conn.commit()
        done = {k for (k,) in conn.execute("SELECT member_key FROM it_members WHERE "
                                           "op_person IS NOT NULL AND member_key LIKE 'C:%'")}
        todo = {k: v - done for k, v in todo.items() if k != dk and v - done}
    left = len(set().union(*todo.values())) if todo else 0
    log("it-people {0}th: {1} vote record(s) read, {2} member(s) still without an Openpolis "
        "person".format(leg, asked, left))
    return asked, left


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--openpolis", action="store_true")
    ap.add_argument("--legislature", type=int, action="append", choices=LEGS)
    args = ap.parse_args()
    conn = db.init_db(db.connect(args.db))
    left = 0
    if args.openpolis:
        client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
        for leg in args.legislature or LEGS:
            left += fill(conn, client, leg)[1]
    it_people.link(conn)
    for via, n in conn.execute("SELECT person_via, COUNT(*) FROM it_members WHERE person_key IS NOT "
                               "NULL GROUP BY 1 ORDER BY 1"):
        print("  joined by {0}: {1} key(s)".format(via, n))
    conn.close()
    return 3 if left else 0


if __name__ == "__main__":
    sys.exit(main())
