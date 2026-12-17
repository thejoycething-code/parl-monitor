#!/usr/bin/env python3
"""EU roll calls of the 7th and 8th terms (2010 to June 2019), every MEP's
vote, from Parltrack's open data dumps (17 December 2026).

    python3 tools/eu_parltrack_votes.py                          # 2010-01-01 to 2019-07-01
    python3 tools/eu_parltrack_votes.py --since 2015-01-01 --until 2016-01-01 --dry-run

WHY. eu_divisions held nothing before July 2019: tools/eu_rcv.py reads the
minutes' roll-call annexes from the 9th term on, and the 8th term's annexes
on data.europarl name members by MepId alone (681 ids on 12 December 2018,
276 in config/eu-mep-ids.json, and the French XML of that time prints no
person id either). The 7th term's annexes are not on that host at all (404).

THE SOURCE. Parltrack (parltrack.org/dumps), which has read every roll-call
annex since 2004 and resolved its members to the Parliament's person ids:
ep_votes.json.zst (one record a roll call: ts, title, doc, epref, votes
{'+','-','0': {total, groups: {group: [{mepid}]}}}; a member Parltrack could
not resolve is {name, obscure_id}), ep_dossiers.json.zst (procedure
reference -> title) and ep_meps.json.zst (person id -> name). Licence: Open
Database Licence; credit "Parltrack" where the data is shown.

WHAT IS STORED. As tools/eu_rcv.py stores: only roll calls on our ground
(the procedure's title and the vote label through the taxonomy, or an
adopted text's areas by inherit_from_text), into eu_divisions (vote_id
'PT-<Parltrack voteid>', sitting_id 'MTG-PL-<date>', outcome NULL: never
derived from tallies) and eu_votes (person id, favor/against/abstention).
MEPs missing from eu_meps are added with their names. A member Parltrack
left unresolved is a gap, never a guess. Re-running is safe (upserts).

RAW ARCHIVE. The votes dump (11 MB) is archived; the dossiers and MEPs dumps
(64 MB, reference data) are not.

ONE WRITER AT A TIME on data/parl-monitor.db.
"""

from __future__ import annotations

import argparse
import datetime
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

import eu_rcv  # noqa: E402

FEED = "eu-parltrack"
DUMPS = "https://parltrack.org/dumps/{0}"
POSITIONS = {"+": "favor", "-": "against", "0": "abstention"}
SINCE, UNTIL = "2010-01-01", "2019-07-02"    # eu_rcv reads from 2 July 2019


def unzstd(blob):
    """Bytes of a .zst file, decompressed (stdlib on 3.14, else zstandard)."""
    try:
        from compression import zstd           # Python 3.14
        return zstd.decompress(blob)
    except ImportError:
        import zstandard
        return zstandard.ZstdDecompressor().stream_reader(io.BytesIO(blob)).read()


def dossier_titles(dossiers):
    out = {}
    for d in dossiers:
        p = d.get("procedure") or {}
        if p.get("reference") and p.get("title"):
            out[p["reference"]] = p["title"]
    return out


def mep_names(meps):
    out = {}
    for m in meps:
        name = (m.get("Name") or {}).get("full")
        if m.get("UserID") and name:
            out[str(m["UserID"])] = name
    return out


def to_vote(rec, titles):
    """A Parltrack roll call -> eu_rcv's vote shape plus date and vote id."""
    label = rec.get("title") or ""
    for ref in rec.get("epref") or []:
        t = titles.get(ref)
        if t and t.lower() not in label.lower():
            label = "{0} - {1}".format(t, label)
            break
    counts, members, unknown = {}, {}, set()
    for sign, pos in POSITIONS.items():
        block = (rec.get("votes") or {}).get(sign) or {}
        counts[pos] = block.get("total")
        members[pos] = []
        for group in (block.get("groups") or {}).values():
            for m in group:
                if m.get("mepid"):
                    members[pos].append(str(m["mepid"]))
                else:
                    unknown.add("{0} ({1})".format(m.get("name"), m.get("obscure_id")))
    return {"identifier": str(rec.get("voteid")), "date": (rec.get("ts") or "")[:10],
            "label": label, "counts": counts, "members": members, "unknown": unknown}


def run(conn, votes, titles, names, today, since=SINCE, until=UNTIL, dry_run=False,
        tax=None, wl=None, log=print):
    tax = tax if tax is not None else filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = wl if wl is not None else filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    held = {r[0] for r in conn.execute("SELECT person_id FROM eu_meps")}
    seen = stored = positions = 0
    unknown_by_year, per_year = {}, {}
    for rec in votes:
        date = (rec.get("ts") or "")[:10]
        if not (since <= date < until) or not rec.get("votes"):
            continue
        seen += 1
        v = to_vote(rec, titles)
        cls = eu_rcv.classify(conn, tax, wl, v["label"], date)
        if cls is None:
            continue
        stored += 1
        per_year[date[:4]] = per_year.get(date[:4], 0) + 1
        if v["unknown"]:
            unknown_by_year.setdefault(date[:4], set()).update(v["unknown"])
        vid = "PT-" + v["identifier"]
        areas, terms, tier, inherited = cls
        c = v["counts"]
        conn.execute(
            "INSERT INTO eu_divisions (vote_id, sitting_id, date, label, favor, against, "
            "abstention, outcome, areas, matched_terms, tier, inherited_from, first_seen, "
            "last_seen) VALUES (?,?,?,?,?,?,?,NULL,?,?,?,?,?,?) ON CONFLICT(vote_id) DO UPDATE SET "
            "label=excluded.label, favor=excluded.favor, against=excluded.against, "
            "abstention=excluded.abstention, areas=excluded.areas, "
            "matched_terms=excluded.matched_terms, tier=excluded.tier, "
            "inherited_from=COALESCE(excluded.inherited_from, eu_divisions.inherited_from), "
            "last_seen=excluded.last_seen",
            (vid, "MTG-PL-" + date, date, v["label"][:1000], c.get("favor"), c.get("against"),
             c.get("abstention"), json.dumps(areas), json.dumps(terms), tier, inherited,
             today, today))
        for pos, ids in v["members"].items():
            for p in ids:
                conn.execute("INSERT OR REPLACE INTO eu_votes (vote_id, person_id, position) "
                             "VALUES (?,?,?)", (vid, p, pos))
                positions += 1
                if p not in held and p in names:
                    conn.execute("INSERT OR IGNORE INTO eu_meps (person_id, name, first_seen, "
                                 "last_seen) VALUES (?,?,?,?)", (p, names[p], today, today))
                    held.add(p)
    gaps = ["Parltrack roll calls of {0}: {1} member(s) Parltrack left unresolved: {2}".format(
        y, len(u), ", ".join(sorted(u))[:150]) for y, u in sorted(unknown_by_year.items())]
    for y in sorted(per_year):
        log("eu-parltrack {0}: {1} roll call(s) on our ground".format(y, per_year[y]))
    if dry_run:
        conn.rollback()
    else:
        for g in gaps:
            db.record_gap(conn, FEED, g, today)
        conn.commit()
    return seen, stored, positions, gaps


def fetch(client, name, archive):
    return json.loads(unzstd(client.get_bytes(DUMPS.format(name), FEED, name.split(".")[0],
                                              archive=archive)))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--since", default=SINCE)
    ap.add_argument("--until", default=UNTIL)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=2.0, max_retries=2)
    try:
        votes = fetch(client, "ep_votes.json.zst", True)
        titles = dossier_titles(fetch(client, "ep_dossiers.json.zst", False))
        names = mep_names(fetch(client, "ep_meps.json.zst", False))
    except (FetchError, ValueError) as exc:
        detail = "Parltrack dumps unreadable: {0}".format(str(exc)[:160])
        if not args.dry_run:
            db.record_gap(conn, FEED, detail)
        print("  [gap] " + detail)
        return 3
    today = datetime.date.today().isoformat()
    seen, stored, positions, gaps = run(conn, votes, titles, names, today, args.since,
                                        args.until, dry_run=args.dry_run)
    print("eu-parltrack: {0} roll call(s) {1} to {2}, {3} on our ground {4} ({5} positions), "
          "{6} gap(s).".format(seen, args.since, args.until, stored,
                               "found (dry run)" if args.dry_run else "stored", positions,
                               len(gaps)))
    for g in gaps:
        print("  [gap] " + g)
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
