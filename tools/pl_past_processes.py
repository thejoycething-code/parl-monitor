#!/usr/bin/env python3
"""Build data/pl-past-processes.json: the prints and votes of every bill of the
Sejm's 6th, 7th and 8th terms (2007-2019), from the Sejm API's process records
(20 December 2026; src/amendtext_pl.py, PAST TERMS).

Those terms' vote records name no print, so the amendment-text reader links a
vote to its bill through the bill's own record: the votes it lists (sitting,
title) and the prints of its stages. The terms are closed, so this runs once
(a few hours at the API's pace) and the file is committed; rerun only to
repair it.

    python3 tools/pl_past_processes.py                 # terms 6 7 8
    python3 tools/pl_past_processes.py --terms 8 --cache /tmp/plp

--cache DIR reads DIR/p<term>/<number>.json first (a record already fetched)
and writes what it fetches there.
"""

from __future__ import annotations

import argparse
import json
import os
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
            if typ == "SenatePosition" and st.get("printNumber"):
                if st["printNumber"] not in senate:
                    senate.append(st["printNumber"])
            # A committee's report on the bill, not its report on the Senate's
            # resolution (that one only says which poprawki to accept).
            if typ == "CommitteeReport" and st.get("printNumber") and parent != "SenateWork":
                if st["printNumber"] not in reports:
                    reports.append(st["printNumber"])
            ctx = parent
            if typ == "CommitteeWork" and "Senatu" in (st.get("stageName") or ""):
                ctx = "SenateWork"
            elif typ in ("SenatePositionConsideration",):
                ctx = typ
            walk(st.get("children"), ctx)

    walk(rec.get("stages"))
    out = {"n": rec.get("number"), "votes": votes}
    if reports:
        out["reports"] = reports
    if senate:
        out["senate"] = senate
    if senate_sittings:
        out["senate_sittings"] = senate_sittings
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--terms", nargs="+", type=int, default=[6, 7, 8])
    ap.add_argument("--cache", help="directory of records already fetched (p<term>/<number>.json)")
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
    for term in args.terms:
        base = API.format(term)
        listing = client.get_json(base + "/processes?limit=5000", FEED, "list-{0}".format(term))
        procs = []
        for item in listing or []:
            if item.get("documentTypeEnum") != "BILL":
                continue
            num = item["number"]
            rec = None
            path = os.path.join(args.cache, "p{0}".format(term), num + ".json") if args.cache else None
            if path and os.path.exists(path):
                with open(path, encoding="utf-8") as fh:
                    rec = json.load(fh)
            if not rec:
                try:
                    rec = client.get_json("{0}/processes/{1}".format(base, num), FEED,
                                          "process-{0}-{1}".format(term, num), archive=False)
                except Exception as exc:            # noqa: BLE001 - counted, the run goes on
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
            for n in s.get("senate") or []:
                try:
                    rec = client.get_json("{0}/prints/{1}".format(base, n), FEED, "print-{0}-{1}".format(term, n),
                                          archive=False) or {}
                except Exception as exc:            # noqa: BLE001
                    print("  [gap] term {0} print {1}: {2}".format(term, n, str(exc)[:120]))
                    failed += 1
                    continue
                s.setdefault("senate_title", rec.get("title") or "")
        index[str(term)] = {"processes": procs}
        print("term {0}: {1} bills with votes or a Senate resolution".format(term, len(procs)))
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(index, fh, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        fh.write("\n")
    print("wrote {0}{1}".format(args.out, " ({0} records not read)".format(failed) if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
