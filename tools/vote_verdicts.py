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
    python3 tools/vote_verdicts.py --pending                          # queue size, before and after grouping
                                                                      # (and how many are offered again)

The session flags are what tools/session_judge.sh drives (with
SESSION_JUDGE_PROMPT set to src/vote_verdicts.VERDICT_PROMPT), DAILY on the
Mac Mini since 20 October 2026 (jobs/vote-verdicts-judge.sh, 05:05 London,
VOTE_VERDICTS_DAILY_MAX items a day, 25 to a session). Claude Code on the
Mini, plan allowance: no API key, no spend. Every verdict is AUTOMATIC, not
signed off; a signed reading in config/<cc>_stance.yaml always wins.

A QUEUE ITEM is one vote, or a GROUP of votes that are the same decision in
substance (src/vote_verdicts.group_pending): one answer applies to every
member. --limit counts items, so a group costs one. The order: each
country's current term first (config/legislative_terms.yaml), then newer
before older.

OFFERED AGAIN (20 October 2026, branch verdicts-reoffer): a vote judged
UNCLEAR is queued again once what the judge reads about it has changed
(amendment or motion text, meaning line, bill direction, areas), and one
judged YES or NO with no text is queued again once text arrives
(src/vote_verdicts.py, OFFERED AGAIN). Since positions version 2 (20
October 2026) the positions are versioned PER AREA: a version bump offers
again only the UNCLEARs in the areas whose position changed, never a YES or
NO and never an area that did not change (src/vote_verdicts.py, POSITIONS
VERSIONED PER AREA). --pending's first line says how many; the daily job
needs no change to pick them up.

A BATCH, scored anywhere and applied on the Mini (20 October 2026):

    # 1. export the whole remaining queue from a store copy (grouped, in order)
    python3 tools/vote_verdicts.py --db <store copy> --queue-out batch.md --all
    #    narrower: --current-term-only, --since 2025-01-01, --cc fr (repeatable)
    # 2. score it: fill in batch.md's four lines per item, OR write answers.txt
    # 3. dry run on the copy, then on the Mini (copy the file under ~/runner/ first):
    python3 tools/vote_verdicts.py --db <store copy> --queue-in answers.txt
    VERDICTS_FILE=~/runner/answers.txt JOB_TIMEOUT=1800 ~/runner/parl-monitor/tools/mini_run.sh vote-verdicts-apply

THE ANSWERS FILE (one line per item; the alternative to filling in the queue):

    # vote-verdict-answers v1
    <ID> | <WITH_US> | <CONFIDENCE> | <POSITION> | <WHY>

    ID          the item id exactly as on its "### item:" line: `cc:<division key>` for
                one vote, `cc:<leader key>+<others>@<hash>` for a group (the hash names
                its members; a group that has changed since the export is refused, so
                export again)
    WITH_US     YES (the Yes lobby was with CitizenGO), NO (the No lobby was), or
                UNCLEAR (the record does not decide it; stored, not offered again
                until the positions of its areas or what the judge reads change)
    CONFIDENCE  high or medium; empty with UNCLEAR
    POSITION    the settled area number applied (1 to 13, or A1); it must be one of
                the item's settled areas; empty with UNCLEAR
    WHY         one sentence, at most 400 characters (aim for 40 words), British
                spelling, no em dashes; it may contain "|"

    The first non-blank line must be the marker; blank lines and lines starting
    with "#" are skipped. Example:

    # vote-verdict-answers v1
    fr:an-17-7765 | NO | high | 2 | It lets any person, not a health professional, administer the lethal substance, extending assisted dying.
    fr:an-17-7726+1@6e0f34a7 | UNCLEAR | | | Information duties to relatives; no settled position decides it.

Strict on the way back, item by item: a malformed line, a duplicate id, an
area outside the vote's settled areas, or a vote no longer pending is
refused and logged as a [gap]; everything else is stored. A group's answer
goes to every member still pending and still in the same group.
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
    ap.add_argument("--limit", type=int, default=20, help="queue items to write (a group counts once)")
    ap.add_argument("--all", action="store_true", help="--queue-out: the whole remaining queue")
    ap.add_argument("--since", metavar="YYYY-MM-DD", help="--queue-out / --pending: votes on or after this day")
    ap.add_argument("--current-term-only", action="store_true",
                    help="--queue-out / --pending: each country's current term only")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--pending", action="store_true",
                   help="the judge's queue: votes waiting, and queue items after grouping")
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
    if args.since:
        try:
            datetime.date.fromisoformat(args.since)
        except ValueError:
            ap.error("--since takes a date, YYYY-MM-DD")
    if args.queue_out:
        vv.queue_out(conn, args.queue_out, args.date, args.limit, args.cc, since=args.since,
                     current_only=args.current_term_only, everything=args.all)
        return 0
    if args.pending:
        todo = vv.pending(conn, args.cc, since=args.since, current_only=args.current_term_only)
        groups = vv.group_pending(conn, todo)
        again = [p for p in todo if p.get("reoffered")]
        print("Vote verdicts queue: {0} votes waiting for the judge ({1} in a current term; {5} "
              "offered again: {8} unclear in an area whose position changed since, {6} unclear "
              "whose inputs changed, {7} judged without text that now has text); {2} queue items "
              "after grouping ({3} groups covering {4} votes).".format(
                  len(todo), sum(1 for p in todo if p["current"]), len(groups),
                  sum(1 for x in groups if len(x["members"]) > 1),
                  sum(len(x["members"]) for x in groups if len(x["members"]) > 1),
                  len(again), sum(1 for p in again if p["reoffered"] == "inputs"),
                  sum(1 for p in again if p["reoffered"] == "text"),
                  sum(1 for p in again if p["reoffered"] == "positions")))
        by = {}
        for x in groups:
            c = by.setdefault(x["cc"], [0, 0])
            c[0] += len(x["members"])
            c[1] += 1
        for cc, (v, i) in sorted(by.items(), key=lambda kv: -kv[1][0]):
            print("  {0:<20} {1:>5} votes, {2:>5} items".format(vv.source(cc).name, v, i))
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
    if not args.cc:
        # Westminster reads its automatic verdicts from the 5CA stance judge,
        # not this queue (src/vote_verdicts.uk_combined; 23 October 2026).
        c = vv.uk_counts(conn)
        if c["on_ground"]:
            print("  {0:<20} {1:>5}: {2} / {3} / {4} / {5} / {6}  (5CA stance judge)".format(
                "Westminster", c["on_ground"], c["signed"], c["rules"], c["judge"], c["unclear"],
                c["none"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
