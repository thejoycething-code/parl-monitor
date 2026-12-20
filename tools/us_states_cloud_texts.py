#!/usr/bin/env python3
"""Texts of held state roll calls read from the cloud, handed to the Mini (20 December 2026).

Nevada (www.leg.state.nv.us), North Carolina (www.ncleg.gov) and Tennessee (capitol.tn.gov) refuse the Mac
Mini (HTTP 403, or port 443 closed) but answer a Claude cloud session, with no challenge. Chris, 20 December
2026: "fecth from the cloud where needed". New Jersey (pub.njleg.state.nj.us), Rhode Island, Oregon and Idaho time
out from the Mini and answer the cloud too (added the same evening). The cloud never writes the store (one writer: the Mini), so:

    python3 tools/us_states_cloud_texts.py --fetch --states nv,nc,tn      # in the cloud, store read-only
        -> data/handoff/uss-texts-cloud.jsonl.gz, committed to main
    python3 tools/us_states_cloud_texts.py --import                       # on the Mini, in the texts jobs
        -> amendment_text rows for votes that have none; never replaces a stored read

The reading is src/amendtext_uss.py's own (same links, same summaries); only where it runs differs. A bot
check or a challenge is a failure here as anywhere; a host that refuses the cloud too is left a gap.
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import sqlite3
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import amendtext, amendtext_uss, db  # noqa: E402

HANDOFF = os.path.join(ROOT, "data", "handoff", "uss-texts-cloud.jsonl.gz")
CLOUD_STATES = ("nv", "nc", "tn", "nj", "ri", "or", "id")


def read_handoff(path=HANDOFF):
    if not os.path.exists(path):
        return {}
    out = {}
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                rec = json.loads(line)
                out[str(rec["key"])] = rec
    return out


def write_handoff(records, path=HANDOFF):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with gzip.open(tmp, "wt", encoding="utf-8") as fh:
        for key in sorted(records):
            fh.write(json.dumps(records[key], ensure_ascii=False, sort_keys=True) + "\n")
    os.replace(tmp, path)


def fetch(conn, reader, states, have, budget_seconds=None, log=print, clock=time.monotonic):
    """{key: record} newly read for held votes of `states` not in `have` and not
    already stored. Read-only on the store."""
    stored = {r[0] for r in conn.execute("SELECT division_key FROM amendment_text WHERE cc='uss'")}
    start, got, tried = clock(), {}, 0
    for row in reader.candidates(conn):
        if row["state"] not in states or str(row["key"]) in stored or str(row["key"]) in have:
            continue
        if budget_seconds is not None and clock() - start > budget_seconds:
            break
        refs = reader.refs(row)
        if not refs:
            continue
        tried += 1
        try:
            lk = reader.fetch(row, refs)
        except Exception as exc:                        # noqa: BLE001 - a gap, never fatal
            lk = amendtext.unreadable(refs, "{0}: {1}".format(type(exc).__name__, str(exc)[:160]))
        if lk.status == "ok":
            got[str(row["key"])] = {"key": str(row["key"]), "state": row["state"], "refs": lk.refs,
                                    "texts": lk.texts, "reason": lk.reason, "read_on": time.strftime("%Y-%m-%d")}
        if tried % 25 == 0:
            log("  {0} tried, {1} read".format(tried, len(got)))
    log("cloud texts: {0} tried, {1} read".format(tried, len(got)))
    return got


def import_handoff(conn, records, version, log=print):
    """Store each record as amendment_text where the vote has no stored read.
    Returns the number stored."""
    n = 0
    for key, rec in sorted(records.items()):
        if conn.execute("SELECT 1 FROM amendment_text WHERE cc='uss' AND division_key=?", (key,)).fetchone():
            continue
        if not conn.execute("SELECT 1 FROM uss_votes WHERE vote_id=?", (key,)).fetchone():
            continue
        lk = amendtext.Lookup("ok", refs=list(rec.get("refs") or []), texts=list(rec.get("texts") or []),
                              reason=rec.get("reason"))
        amendtext.store(conn, "uss", key, lk, rec.get("read_on"), version)
        n += 1
    conn.commit()
    log("cloud texts imported: {0} of {1} handed over".format(n, len(records)))
    return n


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--import", dest="do_import", action="store_true")
    ap.add_argument("--states", default=",".join(CLOUD_STATES))
    ap.add_argument("--budget-seconds", type=float)
    ap.add_argument("--handoff", default=HANDOFF)
    args = ap.parse_args(argv)
    reader = amendtext_uss.make_reader(None)
    if args.fetch:
        from src.http import HttpClient
        reader.client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
        reader._ca.client = reader.client
        conn = sqlite3.connect("file:{0}?mode=ro".format(args.db), uri=True)
        have = read_handoff(args.handoff)
        states = {s.strip().lower() for s in args.states.split(",") if s.strip()}
        have.update(fetch(conn, reader, states, have, args.budget_seconds))
        write_handoff(have, args.handoff)
        return 0
    if args.do_import:
        records = read_handoff(args.handoff)
        if not records:
            print("cloud texts: nothing handed over")
            return 0
        conn = db.connect(args.db)
        import_handoff(conn, records, reader.version)
        return 0
    ap.error("--fetch or --import")


if __name__ == "__main__":
    sys.exit(main())
