#!/usr/bin/env python3
"""Wyoming roll calls whose names don't add up, read again from the Legislature (20 December 2026).

Open States splits Wyoming's comma lists at every comma: "Larsen, Lloyd" becomes two voters, Larsen and Lloyd,
and "Zwonitzer, Dan, Zwonitzer, Dave" four. So 153 Wyoming roll calls carry more names than their tally and are
held from scoring (positions_ok 0). The Legislature's own service (lsoservice.wyoleg.gov, a documented JSON API
answering the Mac Mini) gives each bill's roll calls with the same comma lists, and a roster a year:

    GET /api/BillInformation/{year}/{bill}       -> rollCalls [{chamber, voteDate, yesVotesCount, yesVotes, ...}]
    GET /api/legislator/{year}/{H|S}             -> [{firstName, lastName, name}]

A list is split at commas, and a piece that is no member's surname (a first name, initials, "Jr") is joined to
the piece before it. A roll call is matched by chamber, day and Yes/No tally, one only; its names are kept only
when every list has exactly its count. Names are stored as the roster prints them ("Lloyd Larsen") and linked
by tools/us_states.link_named_voters (exact first and last name), as every state's are. Nothing is deleted:
the vote's names are rewritten, as tools/us_states_ks_votes.py does for Kansas.

    python3 tools/us_states_wy_votes.py [--dry-run]       # exit 3: some not matched (gaps, not failures)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, us_states_store as uss  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
import us_states  # noqa: E402

FEED = "us-states-wy-votes"
API = "https://lsoservice.wyoleg.gov/api"
CHAMBER = {"lower": "H", "upper": "S"}
LISTS = (("yes", "yesVotes", "yesVotesCount"), ("no", "noVotes", "noVotesCount"),
         ("absent", "absentVotes", "absentVotesCount"), ("excused", "excusedVotes", "excusedVotesCount"),
         ("other", "conflictVotes", "conflictVotesCount"))
TITLE = re.compile(r"^(?:Speaker|President|Vice President|Majority Floor Leader|Minority Floor Leader)\s+", re.I)


def fold(s):
    return " ".join(re.sub(r"[^a-z ]", " ", (s or "").lower().replace("-", " ").replace("'", "")).split())


def bill_number(identifier):
    """"HB 148" -> "HB0148"."""
    m = re.match(r"^\s*([A-Z]+)\s*0*(\d+)\s*$", (identifier or "").upper())
    return "{0}{1:04d}".format(m.group(1), int(m.group(2))) if m else None


def surname(member):
    """A roster member's surname, folded, without a suffix ("Burkhart, Jr" -> "burkhart")."""
    return fold((member.get("lastName") or "").split(",")[0])


def split_names(text, roster):
    """Members' roster names from one comma list, or None when a piece names
    no member, or two. roster: [{firstName, lastName, name}]."""
    surnames = {surname(r) for r in roster}
    pieces = [p.strip() for p in (text or "").split(",") if p.strip()]
    joined = []
    for p in pieces:
        bare = TITLE.sub("", p)
        if joined and fold(bare) not in surnames:
            joined[-1] = joined[-1] + ", " + p
        else:
            joined.append(p)
    out = []
    for j in joined:
        sur, _, qual = TITLE.sub("", j).partition(", ")
        hits = [r for r in roster if surname(r) == fold(sur)]
        if len(hits) > 1 and qual:
            q = fold(qual)
            hits = [r for r in hits if fold(r["firstName"]).startswith(q) or
                    "".join(w[0] for w in fold(r["firstName"]).split()) == q.replace(" ", "")]
        if len(hits) != 1:
            return None
        out.append(" ".join(hits[0]["name"].split()))
    return out


def roll_people(roll, roster):
    """[(name, option)] for a roll call, or None when a list names someone not
    on the roster (or ambiguously), or one member twice. Whether the names
    add up to the tally is the store's rule (us_states_store.positions_state:
    exact, every Yes and No, or one short), as for every state."""
    people = []
    for option, names_key, _count_key in LISTS:
        names = split_names(roll.get(names_key) or "", roster)
        if names is None:
            return None
        people += [(n, option) for n in names]
    if len({n for n, _ in people}) != len(people):
        return None
    return people


def same_day(api_stamp, day):
    """The service stamps a vote in UTC; Open States dates it in Wyoming: a
    late sitting falls a day apart. The day itself or the day before."""
    import datetime
    try:
        d = datetime.date.fromisoformat(day)
    except ValueError:
        return False
    return (api_stamp or "")[:10] in (day, (d - datetime.timedelta(days=1)).isoformat())


def held(conn):
    out = {}
    for vid, sess, date, chamber, yes, no, other, ident in conn.execute(
            "SELECT v.vote_id, v.session, v.date, v.chamber, v.yes, v.no, v.other, b.identifier "
            "FROM uss_votes v JOIN uss_bills b ON b.bill_id = v.bill_id "
            "WHERE v.state = 'wy' AND v.positions_ok = 0 ORDER BY v.date"):
        out.setdefault((str(sess)[:4], bill_number(ident)), []).append(
            {"vote_id": vid, "date": (date or "")[:10], "chamber": chamber, "yes": yes, "no": no,
             "other": other or 0})
    return out


def store(conn, vote, url, people):
    counts = {"yes": vote["yes"], "no": vote["no"], "other": vote["other"]}
    ok = uss.positions_state(counts, [p[1] for p in people])
    conn.execute("UPDATE uss_votes SET positions = ?, positions_ok = ? WHERE vote_id = ?",
                 (len(people), ok, vote["vote_id"]))
    conn.execute("DELETE FROM uss_vote_people WHERE vote_id = ?", (vote["vote_id"],))
    conn.execute("DELETE FROM uss_vote_links WHERE vote_id = ?", (vote["vote_id"],))
    for i, (name, option) in enumerate(people):
        conn.execute("INSERT INTO uss_vote_people (vote_id, seq, voter_name, person_id, option) "
                     "VALUES (?,?,?,?,?)", (vote["vote_id"], i, name, None, option))
    return ok


def run(conn, client, dry_run=False, log=print):
    stats = {"held": 0, "matched": 0, "stored": 0, "trusted": 0, "gaps": 0}
    rosters = {}
    for (year, bill), votes in held(conn).items():
        stats["held"] += len(votes)
        if not bill or not year.isdigit():
            stats["gaps"] += len(votes)
            continue
        url = "{0}/BillInformation/{1}/{2}".format(API, year, bill)
        try:
            info = json.loads(client.get_text(url, FEED, "wy-bill-{0}-{1}".format(year, bill)))
        except (FetchError, ValueError) as exc:
            log("  [gap] WY {0} {1}: bill not read ({2})".format(year, bill, exc))
            stats["gaps"] += len(votes)
            continue
        rolls = info.get("rollCalls") or []
        for v in votes:
            ch = CHAMBER.get(v["chamber"])
            same = [r for r in rolls if r.get("chamber") == ch and same_day(r.get("voteDate"), v["date"])
                    and (int(r.get("yesVotesCount") or 0), int(r.get("noVotesCount") or 0)) == (v["yes"], v["no"])]
            if len(same) != 1:
                log("  [gap] WY {0} {1} {2} {3}-{4}: {5} roll call(s) match".format(
                    bill, v["date"], v["chamber"], v["yes"], v["no"], len(same)))
                stats["gaps"] += 1
                continue
            key = (year, ch)
            if key not in rosters:
                try:
                    rosters[key] = json.loads(client.get_text("{0}/legislator/{1}/{2}".format(API, year, ch), FEED,
                                                              "wy-legislators-{0}-{1}".format(year, ch)))
                except (FetchError, ValueError) as exc:
                    log("  [gap] WY roster {0} {1} not read ({2})".format(year, ch, exc))
                    rosters[key] = []
            people = roll_people(same[0], rosters[key]) if rosters[key] else None
            if not people:
                log("  [gap] WY {0} {1} {2}: names don't split into the tally".format(bill, v["date"], ch))
                stats["gaps"] += 1
                continue
            counts = {"yes": v["yes"], "no": v["no"], "other": v["other"]}
            if not uss.positions_state(counts, [p[1] for p in people]):
                log("  [gap] WY {0} {1} {2}: the Legislature's names don't add up to the tally either".format(
                    bill, v["date"], ch))
                stats["gaps"] += 1
                continue
            stats["matched"] += 1
            if dry_run:
                continue
            ok = store(conn, v, url, people)
            stats["stored"] += 1
            stats["trusted"] += 1 if ok else 0
        conn.commit()
    if not dry_run:
        stats["linked"] = us_states.link_named_voters(conn)
        conn.commit()
    return stats


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    stats = run(conn, HttpClient(raw_dir=args.raw_dir), args.dry_run)
    print("us-states WY votes: {0}".format(stats))
    if stats["gaps"]:
        db.record_gap(conn, FEED, "{0} Wyoming roll call(s) not re-read from the Legislature".format(stats["gaps"]))
        conn.commit()
    conn.close()
    return 3 if stats["gaps"] else 0


if __name__ == "__main__":
    sys.exit(main())
