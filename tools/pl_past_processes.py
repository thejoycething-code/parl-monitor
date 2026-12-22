#!/usr/bin/env python3
"""Build data/pl-past-processes.json: the prints and votes of every bill and
draft resolution (uchwała, since 22 December 2026) of the Sejm's 6th, 7th and
8th terms (2007-2019), from the Sejm API's process records
(20 December 2026; src/amendtext_pl.py, PAST TERMS).

Those terms' vote records name no print, so the amendment-text reader links a
vote to its bill through the bill's own record: the votes it lists (sitting,
title) and the prints of its stages. The terms are closed, so this runs once
(a few hours at the API's pace) and the file is committed; rerun only to
repair it.

    python3 tools/pl_past_processes.py                 # terms 6 7 8
    python3 tools/pl_past_processes.py --terms 9 --no-senate-titles   # 2019-23 (22 December 2026)

Term 9's votes name their prints from 2021 and the chair's words place most
of the rest (tools/pl_chair_votes.py); its bills are in the file for the
votes neither places (70 on 22 December 2026). The run keeps the terms it
does not build.
    python3 tools/pl_past_processes.py --terms 8 --cache /tmp/plp

--cache DIR reads DIR/p<term>/<number>.json first (a record already fetched)
and writes what it fetches there.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

API = "https://api.sejm.gov.pl/sejm/term{0}"
FEED = "pl-past-processes"


def summary(rec):
    """The parts of a process record the reader uses."""
    votes, senate_sittings, reports, senate = [], [], [], []

    def walk(stages, parent=None):
        for st in stages or []:
            typ = st.get("stageType")
            if typ == "Voting" and st.get("voting"):
                v = st["voting"]
                if v.get("sitting") is not None and v.get("title"):
                    pair = [int(v["sitting"]), v["title"]]
                    if pair not in votes:
                        votes.append(pair)
                if parent == "SenatePositionConsideration" and v.get("sitting") is not None:
                    if int(v["sitting"]) not in senate_sittings:
                        senate_sittings.append(int(v["sitting"]))
            if typ == "SenatePositionConsideration" and st.get("sittingNum") is not None:
                if int(st["sittingNum"]) not in senate_sittings:
                    senate_sittings.append(int(st["sittingNum"]))
            pn = "".join((st.get("printNumber") or "").split())        # "2796- A" -> "2796-A"
            if typ == "SenatePosition" and pn:
                if pn not in senate:
                    senate.append(pn)
            # A committee's report on the bill, not its report on the Senate's
            # resolution (that one only says which poprawki to accept) or on
            # the President's veto.
            if typ == "CommitteeReport" and pn and parent != "SenateWork":
                if pn not in reports:
                    reports.append(pn)
            ctx = parent
            if typ == "CommitteeWork" and re.search(r"Senatu|Prezydenta", st.get("stageName") or ""):
                ctx = "SenateWork"
            elif typ in ("SenatePositionConsideration",):
                ctx = typ
            walk(st.get("children"), ctx)

    walk(rec.get("stages"))
    out = {"n": rec.get("number"), "votes": votes}
    if senate:
        out["title"] = rec.get("title") or ""
    if reports:
        out["reports"] = reports
    if senate:
        out["senate"] = senate
    if senate_sittings:
        out["senate_sittings"] = senate_sittings
    return out


_PRINTS = {}


def _bill_name(title):
    m = re.search(r"projek\w*\s+ustaw\w*\s+(.*)$", title or "", re.I | re.S)
    if m:
        # "... - trzecie czytanie", "(druki nr 963 i 1052)": the agenda's, not the bill's
        m = re.match(r"(.*?)(?:\s*\(druk[^)]*\))?(?:\s*[-–]\s*(?:drugie|trzecie)\s+czytanie)?\s*\.?\s*$", m.group(1), re.S)
    return re.sub(r"[^\w]+", " ", m.group(1)).strip().lower() if m else None


def from_prints(client, base, term, item, conn):
    """A process whose own record the API will not serve (HTTP 500: 8/963, the
    2016 Constitutional Tribunal act; 8/2389; 6/1947, 22 December 2026),
    built from what else is open: its reports, the prints that name it
    (processPrint), and its Sejm votes, those in the store whose agenda title
    names the bill as its own title does (never a Senate stage). None when
    either is missing."""
    if term not in _PRINTS:
        _PRINTS[term] = client.get_json(base + "/prints?limit=10000", FEED, "prints-{0}".format(term),
                                        archive=False) or []
    num = item["number"]
    reports = sorted(p["number"] for p in _PRINTS[term] if num in (p.get("processPrint") or [])
                     and re.match(r"\s*(?:Dodatkowe\s+)?sprawozdanie\s+Komisji", p.get("title") or "", re.I))
    name = _bill_name(item.get("title"))
    if not reports or not name:
        return None
    votes = sorted({(s, t) for s, t in conn.execute(
        "SELECT sitting, title FROM pl_divisions WHERE term = ? AND title NOT LIKE '%Senat%'", (term,))
        if _bill_name(t) == name})
    if not votes:
        return None
    return {"n": num, "title": item.get("title") or "", "reports": reports, "votes": [list(v) for v in votes]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--terms", nargs="+", type=int, default=[6, 7, 8])
    ap.add_argument("--cache", help="directory of records already fetched (p<term>/<number>.json)")
    ap.add_argument("--cache-only", action="store_true",
                    help="build from the cached records alone (the reader links nothing to a bill not in the file)")
    ap.add_argument("--no-senate-titles", action="store_true",
                    help="skip the Senate resolutions' own titles (the bill's title is the link then)")
    ap.add_argument("--db", help="the store: fetch Senate titles only for the sittings whose Senate-poprawka "
                                 "votes are on our ground (the rest on a later run without --db)")
    ap.add_argument("--types", nargs="+", default=["BILL", "DRAFT_RESOLUTION"],
                    help="process types to keep (documentTypeEnum); resolutions since 22 December 2026, their "
                         "amendment votes ('projekt uchwały ... w sprawie zmiany Regulaminu Sejmu') had no link")
    ap.add_argument("--out", default=os.path.join(ROOT, "data", "pl-past-processes.json"))
    args = ap.parse_args(argv)
    from src.http import HttpClient
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    try:
        with open(args.out, encoding="utf-8") as fh:
            index = json.load(fh)
    except (OSError, ValueError):
        index = {}
    failed = 0
    wanted = None
    conn = None
    if args.db:
        import sqlite3
        conn = sqlite3.connect("file:{0}?mode=ro".format(args.db), uri=True)
        wanted = {(t, s) for t, s in conn.execute(
            "SELECT DISTINCT term, sitting FROM pl_divisions WHERE term < 9 AND topic LIKE '%poprawk%' "
            "AND title LIKE '%Senat%' AND areas IS NOT NULL AND areas NOT IN ('', '[]')")}
    old = {str(t): {p["n"]: p.get("senate_title") for p in (index.get(str(t)) or {}).get("processes") or []
                    if p.get("senate_title")} for t in args.terms}
    for term in args.terms:
        base = API.format(term)
        cached = os.path.join(args.cache, "list{0}.json".format(term)) if args.cache else None
        if cached and os.path.exists(cached):
            with open(cached, encoding="utf-8") as fh:
                listing = json.load(fh)
        else:
            listing = client.get_json(base + "/processes?limit=5000", FEED, "list-{0}".format(term))
        procs = []
        for item in listing or []:
            if item.get("documentTypeEnum") not in args.types:
                continue
            num = item["number"]
            rec = None
            path = os.path.join(args.cache, "p{0}".format(term), num + ".json") if args.cache else None
            if path and os.path.exists(path):
                with open(path, encoding="utf-8") as fh:
                    rec = json.load(fh)
            if not rec and args.cache_only:
                continue
            if not rec:
                try:
                    rec = client.get_json("{0}/processes/{1}".format(base, num), FEED,
                                          "process-{0}-{1}".format(term, num), archive=False)
                except Exception as exc:            # noqa: BLE001 - counted, the run goes on
                    s = from_prints(client, base, term, item, conn) if conn is not None else None
                    if s:
                        print("  [prints] term {0} process {1}: its record fails, built from its prints".format(term, num))
                        procs.append(s)
                        continue
                    print("  [gap] term {0} process {1}: {2}".format(term, num, str(exc)[:120]))
                    failed += 1
                    continue
                if path and rec:
                    os.makedirs(os.path.dirname(path), exist_ok=True)
                    with open(path, "w", encoding="utf-8") as fh:
                        json.dump(rec, fh, ensure_ascii=False)
            s = summary(rec or {})
            if s["votes"] or s.get("senate"):
                procs.append(s)
        # The Senate resolution's own title names the act as passed: the link
        # for a vote on its poprawki when two were considered at one sitting.
        for s in procs:
            if old[str(term)].get(s["n"]):
                s["senate_title"] = old[str(term)][s["n"]]
        for s in ([] if args.no_senate_titles else procs):
            if s.get("senate_title") or (wanted is not None and not any(
                    (term, x) in wanted for x in s.get("senate_sittings") or [])):
                continue
            for n in s.get("senate") or []:
                try:
                    rec = client.get_json("{0}/prints/{1}".format(base, n), FEED, "print-{0}-{1}".format(term, n),
                                          archive=False) or {}
                except Exception as exc:            # noqa: BLE001
                    print("  [gap] term {0} print {1}: {2}".format(term, n, str(exc)[:120]))
                    failed += 1
                    continue
                s.setdefault("senate_title", rec.get("title") or "")
        index[str(term)] = {"processes": sorted(procs, key=lambda p: int(re.sub(r"\D", "", p["n"]) or 0))}
        print("term {0}: {1} bills with votes or a Senate resolution".format(term, len(procs)))
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(index, fh, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        fh.write("\n")
    print("wrote {0}{1}".format(args.out, " ({0} records not read)".format(failed) if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
