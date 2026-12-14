#!/usr/bin/env python3
"""Apply newly reviewed division facts to the votes already stored.

    python3 tools/prov_apply_reviewed.py --prov yt
    python3 tools/prov_apply_reviewed.py --prov yt --dry-run      # list, store nothing

A reviewed fact about one division (config/prov_record.yaml: `hansard_totals`,
`added_members`,
`hansard_rolls`) takes effect when its record is next read. Yukon's site no
longer lets the Mini in (config/ip_allowlists.yaml), so its Journals cannot be
read again. This rebuilds each such division from the names and totals the
store kept from the record, and puts it through the reader's own
resolve_division, the tally check included. Nothing is fetched. Only a
division that has a reviewed fact AND is stored untrusted or with a member
unknown is looked at, and it is written only when the check then passes in
full; otherwise it stays exactly as it was.

--prov pe is the same idea for Prince Edward Island's listed members: the
stored votes with no party take the one config/prov_pe_rosters.yaml dates to
the day (prov_pe.fill_listed_parties). --prov qc gives the votes of 2010-2012,
whose record prints no party, the one each member was elected under and the
Assembly's dated changes (prov_qc.fill_elected_parties); exit 1 if the members
do not add up to the composition the Assembly prints. --prov yt also dates the
parties of 2010-2013, before the Hansard listed the members by caucus
(prov_yt_hansard.fill_reviewed_parties, config/prov_yt_parties.yaml).
"""

from __future__ import annotations

import argparse
import importlib
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, prov_names as pn, prov_store as ps  # noqa: E402


def owed(conn, prov):
    """The stored divisions with a vote still owed."""
    return conn.execute(
        "SELECT division_key, legislature, date, yeas, nays, source_url FROM prov_divisions "
        "WHERE prov=? AND kind='recorded' AND (positions_ok=0 OR tally_note LIKE '*%') "
        "ORDER BY division_key", (prov,)).fetchall()


def run(conn, prov, dry_run=False, log=print):
    reader = importlib.import_module("src.ingest.prov_{0}".format(prov))
    if prov == "pe":
        filled = reader.fill_listed_parties(conn)
        log("pe: {0} vote(s) given the listed member's party".format(filled))
        conn.rollback() if dry_run else conn.commit()
        return filled
    if prov == "qc":
        filled, problems = reader.fill_elected_parties(conn)
        for problem in problems:
            log("qc: nothing written: {0}".format(problem))
        log("qc: {0} vote(s) of 2010-2012 given a party".format(filled))
        conn.rollback() if dry_run else conn.commit()
        return None if problems else filled
    if prov == "yt":
        hansard = importlib.import_module("src.ingest.prov_yt_hansard")
        log("yt: {0} vote(s) of 2010-2013 given a party".format(hansard.fill_reviewed_parties(conn)))
    reviewed = pn.ReviewedDivisions.load(prov)
    base = reader.make_resolver(conn)
    resolver = pn.Aliased(base, pn.load_aliases(prov), base=base)
    settled = 0
    for key, leg, date, yeas, nays, url in owed(conn, prov):
        if not reviewed.facts(key):
            continue
        labels = {"Yea": [], "Nay": []}
        for position, label in conn.execute(
                "SELECT position, raw_label FROM prov_votes WHERE division_key=? ORDER BY position, ordinal", (key,)):
            labels[position].append(label)
        if not labels["Yea"] and not labels["Nay"] and "hansard_rolls" not in reviewed.facts(key):
            log("  {0}: no names stored from the record; left as it was".format(key))
            continue
        raw = {"yeas": yeas, "nays": nays, "yea_labels": labels["Yea"], "nay_labels": labels["Nay"], "problem": None}
        votes, ok, note = reader.resolve_division(raw, resolver, date, int(leg), document=url.split("#")[0],
                                                  reviewed=reviewed, division_key=key)
        log("  {0}: {1}; {2}".format(key, "settled" if ok else "still owed, left as it was", note))
        if not ok:
            continue
        settled += 1
        if dry_run:
            continue
        conn.execute("UPDATE prov_divisions SET yeas=?, nays=?, positions_ok=1, tally_note=?, last_seen=? "
                     "WHERE division_key=?", (raw["yeas"], raw["nays"], note, ps.today(), key))
        have = {(p, n) for p, n in conn.execute(
            "SELECT position, ordinal FROM prov_votes WHERE division_key=?", (key,))}
        for v in votes:
            if (v["position"], v["ordinal"]) not in have:
                conn.execute("INSERT INTO prov_votes (division_key, position, ordinal, raw_label, member_key, how, "
                             "party_at_vote) VALUES (?,?,?,?,?,?,?)",
                             (key, v["position"], v["ordinal"], v["raw_label"], v["member_key"], v["how"],
                              v["party_at_vote"]))
        if not conn.execute("SELECT 1 FROM prov_divisions WHERE prov=? AND source_url=? AND "
                            "(positions_ok=0 OR tally_note LIKE '*%')", (prov, url)).fetchone():
            conn.execute("UPDATE prov_sittings SET status='ok' WHERE prov=? AND record_url=? AND status='gap'",
                         (prov, url))
    if not dry_run:
        conn.commit()
    else:
        conn.rollback()
    log("{0}: {1} division(s) settled".format(prov, settled))
    return settled


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prov", required=True, choices=("yt", "pe", "qc"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    done = run(conn, args.prov, dry_run=args.dry_run)
    conn.close()
    return 1 if done is None else 0


if __name__ == "__main__":
    sys.exit(main())
