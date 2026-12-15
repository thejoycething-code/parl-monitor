#!/usr/bin/env python3
"""Yukon: recorded votes read from Hansards already in our raw archive.

    python3 tools/yt_hansard_votes.py              # store the days no Votes and Proceedings was read for
    python3 tools/yt_hansard_votes.py --check      # only compare with the votes the store already has

yukonassembly.ca refuses the Mini (403 since December 2026), so the Votes and
Proceedings after 10 November 2026 were never read. The Hansards to 25
November had been, and Hansard prints each poll member by member:

    Speaker: Clerk, please poll the House.
    Hon. Currie Dixon: Agree.  ...  Justin Ziegler: Désaccord.
    Clerk: Madam Speaker, the results are 14 yea, six nay.
    ...
    Motion for Third Reading of Bill No. 11 agreed to

prov_yt_hansard.parse_polls reads it; names, tally check and classification
are the vote collector's. Only a day with no stored sitting is written, under
the keys the Votes and Proceedings would give it, so that record replaces this
one when it can be read. Nothing is requested from any site.
"""

from __future__ import annotations

import argparse
import glob
import gzip
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, prov_classify as pc, prov_store as ps  # noqa: E402
from src.ingest import prov_yt as base, prov_yt_hansard as yh  # noqa: E402
from src.prov_fetch import Unreadable, pdf_text  # noqa: E402

PROV = "yt"
_FILE = re.compile(r"hansard-yt-yt-(\d+)-(\d+)-(\d{4}-\d{2}-\d{2})\.json\.gz$")


def archived(raw_dir):
    """{(legislature, session, date): newest path}"""
    out = {}
    for path in sorted(glob.glob(os.path.join(raw_dir, "20??-??-??", "prov-yt_hansard-yt-*.json.gz"))):
        m = _FILE.search(path)
        if m:
            out[(int(m.group(1)), int(m.group(2)), m.group(3))] = path
    return out


def stored_votes(conn, leg, sess, date):
    """[(yeas, nays, {(member, position)})] of a day's recorded divisions."""
    out = []
    for key, y, n in conn.execute(
            "SELECT division_key, yeas, nays FROM prov_divisions WHERE prov='yt' AND legislature=? AND session=? "
            "AND date=? AND kind='recorded' ORDER BY seq", (leg, sess, date)).fetchall():
        out.append((y, n, set(conn.execute("SELECT member_key, position FROM prov_votes WHERE division_key=?",
                                           (key,)).fetchall())))
    return out


def run(conn, raw_dir, check=False, log=print):
    """Returns (days stored, divisions stored, divisions that do not tally)."""
    tax, wl = pc.load_taxonomy(), pc.load_watchlist(PROV)
    resolver = yh.resolver(argparse.Namespace(conn=conn))
    days = divs = bad = agree = differ = 0
    for (leg, sess, date), path in sorted(archived(raw_dir).items()):
        row = conn.execute("SELECT 1 FROM prov_sittings WHERE prov='yt' AND date=?", (date,)).fetchone()
        speech = conn.execute("SELECT record_url FROM prov_speech_sittings WHERE prov='yt' AND date=?", (date,)).fetchone()
        if check != bool(row) or not speech:
            continue                # a day is written only where the store has its Hansard and no vote record
        try:
            with gzip.open(path) as handle:
                polls = yh.parse_polls(pdf_text(handle.read()))
        except (OSError, Unreadable) as exc:
            log("  yt {0}: {1}".format(date, exc))
            continue
        read = []
        for p in polls:
            key = ps.division_key(PROV, leg, sess, date, p["seq"])
            votes, ok, note = base.resolve_division(p, resolver, date, leg, document=speech[0])
            read.append((p["yeas"], p["nays"], {(v["member_key"], v["position"]) for v in votes}))
            if check:
                continue
            bkey = ps.bill_key(PROV, leg, sess, p["bill_number"]) if p["bill_number"] else None
            res = pc.classify(tax, wl, PROV, texts=[p["question"]], bill_key=bkey)
            ps.store_division(conn, {
                "division_key": key, "prov": PROV, "legislature": leg, "session": sess, "date": date,
                "seq": p["seq"], "kind": "recorded", "question": p["question"], "vote_on": p["vote_on"],
                "bill_key": bkey, "also_bill_keys": [], "stage": p["stage"], "result": p["result"],
                "yeas": p["yeas"], "nays": p["nays"], "abstentions": None, "source_url": speech[0],
                "areas": res.areas, "matched_terms": res.terms, "tier": res.tier, "excerpt": res.excerpt,
                "positions_ok": 1 if ok else 0, "tally_note": note, "votes": votes})
            divs, bad = divs + 1, bad + (not ok)
            log("  {0}: {1}-{2} {3}{4}".format(key, p["yeas"], p["nays"], p["question"][:90],
                                               "" if ok else " [NOT TRUSTED: {0}]".format(note)))
        if check:
            same = stored_votes(conn, leg, sess, date) == read
            agree, differ = agree + same, differ + (not same)
            if not same:
                log("  yt {0}: Hansard {1}, stored {2}".format(
                    date, [r[:2] for r in read], [r[:2] for r in stored_votes(conn, leg, sess, date)]))
            continue
        ps.store_sitting(conn, PROV, ps.sitting_key(PROV, leg, sess, date), date, speech[0], divisions=len(polls),
                         status="ok")
        days += 1
    conn.commit()
    if check:
        log("yt Hansard votes: {0} day(s) the same as the Votes and Proceedings, {1} not".format(agree, differ))
    else:
        log("yt Hansard votes: {0} day(s) and {1} division(s) stored, {2} not trusted".format(days, divs, bad))
    return days, divs, bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    conn = db.connect(args.db)
    run(conn, args.raw_dir, check=args.check)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
