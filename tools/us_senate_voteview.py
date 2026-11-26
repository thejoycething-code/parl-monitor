#!/usr/bin/env python3
"""Senate roll calls the store lacks, from Voteview (UCLA).

    python3 tools/us_senate_voteview.py --congress 116          # fill what is missing
    python3 tools/us_senate_voteview.py --congress 111 --dry-run
    python3 tools/us_senate_voteview.py --congress 116 --check 20   # compare 20 held rolls

26 November 2026 (Chris: "Try and solve those gaps"). The history backfill
reads past Senate votes from the Congressional Record
(tools/us_senate_record.py), because senate.gov refuses the Mini and GitHub.
Some days the Record prints fewer roll calls than the Daily Digest counts,
or a list that does not add up, and those rolls stay missing (2010 to 2020:
about 200 of them, and 2009 not read). Voteview (voteview.com: Lewis, Poole,
Rosenthal, Boche, Rudkin and Sonnet, "Voteview: Congressional Roll-Call
Votes Database") publishes every Senate roll call with each member's vote:

  * static/data/out/rollcalls/S<congress>_rollcalls.csv: the clerk's roll
    number and session, date, totals, bill, question, result, description;
  * static/data/out/votes/S<congress>_votes.csv: one row per member, cast_code;
  * static/data/out/members/S<congress>_members.csv: ICPSR to Bioguide.

Three requests a Congress, through src/http.py, each archived before it is
read. voteview.com has no robots.txt (404, 26 November 2026), and its data
page offers these files for download, asking only that the dataset be cited.

WHAT IS STORED: ONLY roll calls the store does not hold (any record_source),
keyed as every Senate roll is ('senate-116-1-27'), record_source 'voteview',
through tools/us_rollcalls.store_division (the taxonomy over the question
and description, as the Record reader's rows). A roll is stored only when
every member who voted has a Bioguide ID and the file's own Yea and Nay
counts equal its totals. Never overwrites a held row; never deletes.
cast_code: 1 Yea; 6 Nay; 7 and 8 Present; 2 to 5 (paired, announced) and
9 Not Voting, as the Senate's own tallies count them; 0 not a member.

--check N compares N held rolls with Voteview's totals and positions and
prints the agreement; it stores nothing.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import io
import os
import random
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import us_rollcalls as usr  # noqa: E402
from src import db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "us-senate-voteview"
SOURCE = "voteview"
BASE = "https://voteview.com/static/data/out/{0}/S{1}_{0}.csv"
CAST = {1: "Yea", 2: "Not Voting", 3: "Not Voting", 4: "Not Voting", 5: "Not Voting",
        6: "Nay", 7: "Present", 8: "Present", 9: "Not Voting"}
PARTY = {100: "D", 200: "R", 328: "I"}
BILL = (("HCONRES", "H.Con.Res."), ("SCONRES", "S.Con.Res."), ("HJRES", "H.J.Res."),
        ("SJRES", "S.J.Res."), ("HRES", "H.Res."), ("SRES", "S.Res."), ("HR", "H.R."), ("S", "S."))


def legis_num(bill):
    """Voteview's 'HR6395' -> 'H.R. 6395'; a nomination (PN...) or nothing -> None."""
    b = re.sub(r"[^A-Z0-9]", "", (bill or "").upper())
    for short, long_ in BILL:
        hit = re.fullmatch(short + r"(\d+)", b)
        if hit:
            return "{0} {1}".format(long_, int(hit.group(1)))
    return None


def fetch(client, congress, what):
    raw = client.get_bytes(BASE.format(what, congress), FEED, "S{0}-{1}".format(congress, what))
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))


def _int(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def build(congress, rollcalls, votes, members):
    """{(session, clerk roll): vote dict for store_division, or (None, why)}."""
    who = {}
    for m in members:
        if m.get("chamber") == "Senate":
            who[_int(m["icpsr"])] = {"bioguide": m.get("bioguide_id") or None, "state": m.get("state_abbrev"),
                               "party": PARTY.get(_int(m.get("party_code")), "I"),
                               "name": m.get("bioname")}
    by_roll = {}
    for v in votes:
        if v.get("chamber") == "Senate":
            by_roll.setdefault(_int(v["rollnumber"]), []).append(v)
    out = {}
    for rc in rollcalls:
        session, roll = _int(rc.get("session")), _int(rc.get("clerk_rollnumber"))
        if not session or not roll:
            continue
        positions, why, chair = [], None, {"Yea": 0, "Nay": 0}
        for v in by_roll.get(_int(rc["rollnumber"]), []):
            pos = CAST.get(_int(v.get("cast_code")))
            if pos is None:
                continue
            m = who.get(_int(v["icpsr"]))
            if m is None and str(_int(v["icpsr"])).startswith("999"):
                # The Vice President's casting vote (ICPSR 999xx, listed as
                # President): in Voteview's totals, never a senator's row.
                chair[pos] = chair.get(pos, 0) + 1
                continue
            if not m or not m["bioguide"]:
                why = "member {0} has no Bioguide ID".format(v["icpsr"])
                break
            positions.append({"lis_id": None, "bioguide": m["bioguide"], "name": m["name"],
                              "party": m["party"], "state": m["state"], "position": pos})
        count = {k: sum(1 for p in positions if p["position"] == k)
                 for k in ("Yea", "Nay", "Present", "Not Voting")}
        totals = (_int(rc.get("yea_count")), _int(rc.get("nay_count")))
        if not why and (count["Yea"], count["Nay"]) != totals and \
                (count["Yea"] + chair["Yea"], count["Nay"] + chair["Nay"]) != totals:
            why = "positions give {0}-{1}, totals {2}-{3}".format(
                count["Yea"], count["Nay"], rc.get("yea_count"), rc.get("nay_count"))
        if why:
            out[(session, roll)] = (None, why)
            continue
        question = rc.get("vote_question") or None
        amend = re.search(r"\bS\.?\s*Amdt\.?\s*(\d+)", rc.get("dtl_desc") or "") or None
        out[(session, roll)] = ({
            "chamber": "senate", "congress": congress, "session": session, "roll": roll,
            "date": rc.get("date"), "legis_num": legis_num(rc.get("bill_number")),
            "question": question, "description": rc.get("vote_desc") or None,
            "vote_type": rc.get("majority_requirement") or None,
            "result": rc.get("vote_result") or None,
            "amendment_num": "S.Amdt. {0}".format(amend.group(1)) if amend else None,
            "amendment_author": None, "amendment_text": None,
            "amendment_key": usr.senate_amendment_key(congress, "S.Amdt. {0}".format(amend.group(1)))
            if amend else None, "purpose_source": None,
            "yeas": count["Yea"], "nays": count["Nay"], "present": count["Present"] or None,
            "not_voting": count["Not Voting"] or None, "positions": positions}, None)
    return out


def held(conn, congress):
    return {(s, r) for s, r in conn.execute(
        "SELECT session, roll FROM us_divisions WHERE chamber='senate' AND congress=?", (congress,))}


def fill(conn, congress, built, today, tax, wl, dry_run=False, log=print):
    have = held(conn, congress)
    stored = ours = gaps = 0
    for (session, roll), (d, why) in sorted(built.items()):
        if (session, roll) in have:
            continue
        key = "senate-{0}-{1}-{2}".format(congress, session, roll)
        if d is None:
            conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                         (today, FEED, "{0}: {1}; nothing stored".format(key, why)))
            log("  [gap] {0}: {1}".format(key, why))
            gaps += 1
            continue
        if dry_run:
            stored += 1
            continue
        _key, areas = usr.store_division(conn, d, tax, wl, today)
        conn.execute("UPDATE us_divisions SET record_source=? WHERE division_key=? "
                     "AND record_source IS NULL", (SOURCE, key))
        stored += 1
        ours += usr.on_our_ground(areas)
    return stored, ours, gaps


def check(conn, congress, built, n, seed=26):
    """(rolls compared, totals agree, positions agree, positions compared)."""
    rows = conn.execute("SELECT division_key, session, roll, yeas, nays FROM us_divisions "
                        "WHERE chamber='senate' AND congress=?", (congress,)).fetchall()
    random.Random(seed).shuffle(rows)
    rolls = tot = pos_ok = pos_n = 0
    for key, session, roll, yeas, nays in rows:
        d, _why = built.get((session, roll), (None, None))
        if d is None:
            continue
        rolls += 1
        tot += (d["yeas"], d["nays"]) == (yeas, nays)
        mine = {b: p for b, p in conn.execute("SELECT bioguide, position FROM us_votes "
                                              "WHERE division_key=?", (key,))}
        for p in d["positions"]:
            if p["bioguide"] in mine:
                pos_n += 1
                pos_ok += mine[p["bioguide"]] == p["position"]
        if rolls >= n:
            break
    return rolls, tot, pos_ok, pos_n


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--congress", type=int, action="append", required=True)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--check", type=int, default=0, metavar="N",
                    help="compare N held rolls with Voteview; store nothing")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    if args.check:
        # A check stores nothing: read the store as it stands, never write.
        import sqlite3
        conn = sqlite3.connect("file:{0}?mode=ro".format(args.db), uri=True)
    else:
        conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=args.raw_dir)
    tax = filt.load_taxonomy(usr.TAXONOMY)
    wl = usr.empty_watchlist()
    rc = 0
    for congress in args.congress:
        try:
            built = build(congress, fetch(client, congress, "rollcalls"),
                          fetch(client, congress, "votes"), fetch(client, congress, "members"))
        except (FetchError, ValueError, KeyError) as exc:
            print("  [gap] us-senate-voteview: S{0} files not read ({1})".format(congress, exc))
            if not args.dry_run and not args.check:
                conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                             (today, FEED, "S{0}: Voteview files not read".format(congress)))
                conn.commit()
            rc = 1
            continue
        if args.check:
            rolls, tot, ok, n = check(conn, congress, built, args.check)
            print("us-senate-voteview: S{0} check: {1} held roll(s) compared; totals agree on {2}; "
                  "positions agree {3} of {4} ({5:.2f}%)".format(
                      congress, rolls, tot, ok, n, 100.0 * ok / n if n else 0))
            continue
        before = len(held(conn, congress))
        stored, ours, gaps = fill(conn, congress, built, today, tax, wl, dry_run=args.dry_run)
        conn.commit()
        print("us-senate-voteview: S{0}: Voteview lists {1} roll call(s), the store held {2}; "
              "{3} {4} ({5} on our ground), {6} gap(s)".format(
                  congress, len(built), before, "would store" if args.dry_run else "stored",
                  stored, ours, gaps))
        rc = rc or (3 if gaps else 0)
    conn.close()
    return rc


if __name__ == "__main__":
    sys.exit(main())
