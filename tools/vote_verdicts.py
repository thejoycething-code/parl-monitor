#!/usr/bin/env python3
"""Automatic "with us" verdicts for every country's recorded votes on our
ground, from config/settled_positions.yaml (src/vote_verdicts.py).

    python3 tools/vote_verdicts.py                        # counts by country
    python3 tools/vote_verdicts.py --rules                # store the rule verdicts (all countries)
    python3 tools/vote_verdicts.py --rules --cc pl
    python3 tools/vote_verdicts.py --show pl              # every verdict of one country, with reasons
    python3 tools/vote_verdicts.py --members pl           # members' with-us / against-us tallies
    python3 tools/vote_verdicts.py --parties pl           # each party's derived line against the verdicts
    python3 tools/vote_verdicts.py --positions            # the settled positions, by area
    python3 tools/vote_verdicts.py --queue-out /tmp/q.md --limit 20   # for a session
    python3 tools/vote_verdicts.py --queue-in /tmp/q.md               # apply its verdicts

The session flags are what tools/session_judge.sh drives (with
SESSION_JUDGE_PROMPT set to src/vote_verdicts.VERDICT_PROMPT), in the Sunday
editions-session-judge job, with a weekly budget of its own
(VOTE_VERDICTS_MAX, jobs/editions-session-judge.sh). Claude Code on the Mac
Mini, plan allowance: no API key, no spend. Every verdict is AUTOMATIC, not
signed off; a signed reading in config/<cc>_stance.yaml always wins.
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
from src import vote_verdicts as vv  # noqa: E402

VERDICT_PROMPT = vv.VERDICT_PROMPT


def show(conn, cc, limit=60):
    rows = [r for r in vv.issue_votes(conn, cc) if r["with_us_side"]][:limit]
    for r in rows:
        side = r["yes_label"] if r["with_us_side"] == "yes" else r["no_label"]
        print("{0} {1} [{2}] {3}".format(r["date"], r["key"], ",".join(str(a) for a in r["areas"]),
                                         vv.clip(r["question"], 100)))
        print("   with us: {0} -- {1}".format(side, r["label"]))
        if r["reason"]:
            print("   " + vv.clip(r["reason"], 300))


def members(conn, cc, limit=25):
    got = vv.member_counts(conn, cc)
    rows = sorted(got.items(), key=lambda kv: (-(kv[1]["with"] + kv[1]["against"]), kv[0]))
    print("{0}: {1} member(s) with a with-us or against-us position on a vote with a verdict "
          "(recorded positions only).".format(vv.source(cc).name, len(rows)))
    for mid, c in rows[:limit]:
        print("  {0:<28} {1:<22} with us {2:>3} ({3} automatic), against us {4:>3} ({5} automatic)".format(
            vv.clip(c.get("name") or mid, 28), vv.clip(c.get("party") or "?", 22), c["with"],
            c["with_auto"], c["against"], c["against_auto"]))


def parties(conn, cc):
    for party, c in sorted(vv.party_records(conn, cc).items(), key=lambda kv: -(kv[1]["with"] + kv[1]["against"])):
        print("  {0:<40} line with us {1:>3}, against us {2:>3} ({3} on automatic verdicts)".format(
            vv.clip(party, 40), c["with"], c["against"], c["auto"]))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    ap.add_argument("--cc", action="append", help="one country (repeatable); default every country")
    ap.add_argument("--limit", type=int, default=20)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--rules", action="store_true", help="store the rule verdicts")
    g.add_argument("--queue-out", metavar="PATH")
    g.add_argument("--queue-in", metavar="PATH")
    g.add_argument("--show", metavar="CC")
    g.add_argument("--members", metavar="CC")
    g.add_argument("--parties", metavar="CC")
    g.add_argument("--positions", action="store_true")
    args = ap.parse_args(argv)
    ccs = args.cc or list(vv.countries())
    bad = [c for c in ccs + [x for x in (args.show, args.members, args.parties) if x]
           if c not in vv.countries()]
    if bad:
        ap.error("no recorded votes for {0}; countries: {1}".format(", ".join(bad), ", ".join(vv.countries())))
    pos = vv.load_positions()
    if args.positions:
        print("Settled positions, version {0} (config/settled_positions.yaml):".format(pos["version"]))
        for a, ar in sorted(pos["areas"].items()):
            print("  A{0:<3} {1:<8} {2}".format(a, ar["settled"], vv.position_line(pos, a, 200)))
        return 0
    conn = db.connect(args.db)
    conn.row_factory = sqlite3.Row
    vv.ensure_table(conn)
    if args.rules:
        rc = 0
        for cc in ccs:
            try:
                vv.write_rules(conn, cc, args.date)
            except Exception as exc:     # one country's failure is a gap, not a lost run
                print("  [gap] vote-verdicts: {0}: {1}: {2}".format(cc, type(exc).__name__, exc))
                rc = 1
        return rc
    if args.queue_out:
        vv.queue_out(conn, args.queue_out, args.date, args.limit, args.cc)
        return 0
    if args.queue_in:
        return 1 if vv.queue_in(conn, args.queue_in, args.date, args.cc) is None else 0
    if args.show:
        show(conn, args.show, max(args.limit, 60))
        return 0
    if args.members:
        members(conn, args.members, max(args.limit, 25))
        return 0
    if args.parties:
        parties(conn, args.parties)
        return 0
    print("Vote verdicts, positions version {0} (on our ground / signed / rules / judge / judge "
          "unclear / none):".format(pos["version"]))
    for cc in ccs:
        c = vv.counts(conn, cc)
        if c["on_ground"]:
            print("  {0:<20} {1:>5}: {2} / {3} / {4} / {5} / {6}".format(
                vv.source(cc).name, c["on_ground"], c["signed"], c["rules"], c["judge"], c["unclear"],
                c["none"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
