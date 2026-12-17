#!/usr/bin/env python3
"""How each EU government voted in the Council on legislative acts, 2009 to
May 2023, from the Council's own open data, read from the Internet Archive
(17 December 2026).

    python3 tools/eu_council_votes.py              # store acts on our ground
    python3 tools/eu_council_votes.py --dry-run

WHY. The store held no Council of the EU votes at all. consilium.europa.eu
now answers every request with a browser check (403), which we do not get
round, and its public-voting dataset was discontinued. The last copy of the
dataset zip is on the Wayback Machine (captured 23 May 2023):
data.consilium.europa.eu/data/public-voting/council-votes-on-legislative-acts.zip

THE SOURCE. Three Turtle dumps in the zip, read with src/turtle.py:
  VotingResults.ttl.gz     an RDF Data Cube, 2009 to 2016: one observation a
                           country a vote (act, actdate, vote, docnrinterinst,
                           policyarea, configuration, votingrule,
                           actionbycouncil); the act's skos:definition is its
                           title.
  VotingResultsNew.ttl.gz  codi schema, 2016 to May 2023: VotingProcedure
                           (forInterInstitutionalCode, policyArea, votingRule,
                           hasVoteOutcome) -> VotingDecision (dateAccepted,
                           councilAction, hasVotingPosition -> country,
                           votingposition). No titles: a legislative act's
                           title comes from Parltrack's dossiers by its
                           procedure code ('2016/0185 (COD)'); a vote with no
                           procedure code has no title and is counted, not
                           stored. This graph re-lists the 2009-2016
                           votes as well: merge() keeps one record a vote.

WHAT IS STORED. Acts on our ground only (title through the taxonomy, or an
adopted EP text's areas by eu_rcv.classify), into eu_council_acts and every
government's position into eu_council_positions (favor, against, abstention,
not participating). Governments, not people: nothing here feeds a member's
score. Re-running is safe (upserts).

ONE WRITER AT A TIME on data/parl-monitor.db.
"""

from __future__ import annotations

import argparse
import collections
import datetime
import gzip
import io
import json
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, filter as filt, turtle  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

import eu_parltrack_votes as ptv  # noqa: E402
import eu_rcv  # noqa: E402

FEED = "eu-council-votes"
ZIP = ("https://web.archive.org/web/20230523060831id_/https://data.consilium.europa.eu/"
       "data/public-voting/council-votes-on-legislative-acts.zip")
POSITIONS = {"votedinfavour": "favor", "votedagainst": "against", "abstained": "abstention",
             "notparticipating": "not participating"}


def _tail(uri):
    return uri.rstrip("/").rsplit("/", 1)[-1] if isinstance(uri, str) else None


def _lit(o):
    return o[1] if isinstance(o, tuple) else None


def proc_key(code):
    """'2016/0185 (COD)' and '2016/0185(COD)' -> '2016/0185(COD)'."""
    m = re.match(r"\s*(\d{4})/(\d{1,4})\s*\(([A-Za-z]{3})\)", code or "")
    return "{0}/{1}({2})".format(m.group(1), m.group(2).zfill(4), m.group(3).upper()) if m else None


def graph(text):
    g = collections.defaultdict(lambda: collections.defaultdict(list))
    for s, p, o in turtle.triples(text):
        g[s][_tail(p.replace("#", "/"))].append(o)
    return g


def old_votes(g):
    """VotingResults (2009-2016) -> {act_id: vote dict}."""
    out = {}
    for s, props in g.items():
        if not props.get("vote") or not props.get("act"):
            continue
        act = props["act"][0]
        vid = "CV1-" + _tail(act)
        v = out.get(vid)
        if v is None:
            code = None
            for d in props.get("docnrinterinst", []):
                code = (_lit((g.get(d) or {}).get("prefLabel", [None])[0]) or None)
            v = out[vid] = {
                "act_id": vid,
                "date": (_lit(props.get("actdate", [None])[0]) or "")[:10],
                "title": _lit((g.get(act) or {}).get("definition", [None])[0]),
                "procedure": code,
                "policy_area": _tail(props.get("policyarea", [None])[0]),
                "council_action": ", ".join(sorted(_tail(a) for a in props.get("actionbycouncil", []))),
                "voting_rule": _tail(props.get("votingrule", [None])[0]),
                "configuration": _tail(props.get("configuration", [None])[0]),
                "positions": {}}
        country = (_tail(props["country"][0]) or "").upper()
        v["positions"][country] = POSITIONS.get(_tail(props["vote"][0]), _tail(props["vote"][0]))
    return out


def new_votes(g, titles):
    """VotingResultsNew (2016-2023) -> {act_id: vote dict}."""
    out = {}
    for s, props in g.items():
        if not props.get("hasVoteOutcome"):
            continue
        dec = g.get(props["hasVoteOutcome"][0]) or {}
        code = _lit(props.get("forInterInstitutionalCode", [("lit", "")])[0]) or None
        key = proc_key(code)
        vid = "CV2-" + _tail(s)
        positions = {}
        for pos in dec.get("hasVotingPosition", []):
            pp = g.get(pos) or {}
            c = pp.get("country", [None])[0]
            iso = _lit(((g.get(c) or {}).get("notation") or [None])[0]) or _tail(pos)
            vp = _tail(pp.get("votingposition", [None])[0])
            positions[iso] = POSITIONS.get(vp, vp)
        out[vid] = {
            "act_id": vid,
            "date": _lit(dec.get("dateAccepted", [None])[0]) or "",
            "title": titles.get(key) if key else None,
            "procedure": code,
            "policy_area": _tail(props.get("policyArea", [None])[0]),
            "council_action": _tail(dec.get("councilAction", [None])[0]),
            "voting_rule": _tail(props.get("votingRule", [None])[0]),
            "configuration": None,
            "positions": positions}
    return out


def merge(old, new):
    """One record a vote. VotingResultsNew re-lists the 2009-2016 votes too
    (same date and procedure code): those keep the new record, with the old
    act's fuller title where Parltrack had none and its configuration; old
    votes the new graph lacks are kept as they are."""
    by_key = {}
    for v in new.values():
        by_key.setdefault((v["date"], proc_key(v["procedure"])), []).append(v)
    out = dict(new)
    for v in old.values():
        twins = by_key.get((v["date"], proc_key(v["procedure"]))) if proc_key(v["procedure"]) else None
        if not twins:
            out[v["act_id"]] = v
            continue
        for t in twins:
            t["title"] = t["title"] or v["title"]
            t["configuration"] = t["configuration"] or v["configuration"]
    return list(out.values())


def read_zip(blob):
    z = zipfile.ZipFile(io.BytesIO(blob))
    def text(name):
        return gzip.decompress(z.read(name)).decode("utf-8")
    return text("VotingResults.ttl.gz"), text("VotingResultsNew.ttl.gz")


def run(conn, votes, today, dry_run=False, tax=None, wl=None, log=print):
    tax = tax if tax is not None else filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = wl if wl is not None else filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    stored = positions = untitled = 0
    per_year = collections.Counter()
    for v in sorted(votes, key=lambda x: (x["date"], x["act_id"])):
        if not v["title"]:
            untitled += 1
            continue
        cls = eu_rcv.classify(conn, tax, wl, v["title"], v["date"])
        if cls is None:
            continue
        areas, terms, tier, inherited = cls
        stored += 1
        per_year[v["date"][:4]] += 1
        conn.execute(
            "INSERT INTO eu_council_acts (act_id, date, title, procedure_ref, policy_area, "
            "council_action, voting_rule, configuration, areas, matched_terms, tier, "
            "inherited_from, url, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(act_id) DO UPDATE SET date=excluded.date, title=excluded.title, "
            "procedure_ref=excluded.procedure_ref, policy_area=excluded.policy_area, "
            "council_action=excluded.council_action, voting_rule=excluded.voting_rule, "
            "configuration=excluded.configuration, areas=excluded.areas, "
            "matched_terms=excluded.matched_terms, tier=excluded.tier, "
            "inherited_from=excluded.inherited_from, url=excluded.url, last_seen=excluded.last_seen",
            (v["act_id"], v["date"], v["title"][:1000], v["procedure"], v["policy_area"],
             v["council_action"], v["voting_rule"], v["configuration"], json.dumps(areas),
             json.dumps(terms), tier, inherited, ZIP, today, today))
        for country, pos in sorted(v["positions"].items()):
            conn.execute("INSERT OR REPLACE INTO eu_council_positions (act_id, country, position) "
                         "VALUES (?,?,?)", (v["act_id"], country, pos))
            positions += 1
    for y in sorted(per_year):
        log("eu-council {0}: {1} act(s) on our ground".format(y, per_year[y]))
    if dry_run:
        conn.rollback()
    else:
        conn.commit()
    return stored, positions, untitled


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=2.0, max_retries=3)
    try:
        old_text, new_text = read_zip(client.get_bytes(ZIP, FEED, "council-votes-2023-05-23",
                                                       timeout=180))
        titles = ptv.dossier_titles(ptv.fetch(client, "ep_dossiers.json.zst", False))
        titles = {proc_key(k): t for k, t in titles.items() if proc_key(k)}
    except (FetchError, ValueError, zipfile.BadZipFile, OSError) as exc:
        detail = "Council votes archive unreadable: {0}".format(str(exc)[:160])
        if not args.dry_run:
            db.record_gap(conn, FEED, detail)
        print("  [gap] " + detail)
        return 3
    votes = merge(old_votes(graph(old_text)), new_votes(graph(new_text), titles))
    today = datetime.date.today().isoformat()
    stored, positions, untitled = run(conn, votes, today, dry_run=args.dry_run)
    print("eu-council: {0} Council vote(s) 2009 to May 2023 read, {1} on our ground {2} "
          "({3} government positions); {4} with no title (no procedure code), not judged."
          .format(len(votes), stored, "found (dry run)" if args.dry_run else "stored",
                  positions, untitled))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
