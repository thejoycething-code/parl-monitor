#!/usr/bin/env python3
"""Northwest Territories: bills, readings and sponsors from the Hansards
already in our raw archive (src/ingest/prov_nt_hansard_bills.py).

    python3 tools/nt_hansard_bills.py            # store what we do not hold
    python3 tools/nt_hansard_bills.py --check    # only compare with what we do

A bill not held is stored. One held gets its readings or its sponsor only
where it has none, and only when its title is the same or nearly so; nothing
the Assembly's own bill pages gave is changed. No request to any site.
"""

from __future__ import annotations

import argparse
import difflib
import glob
import gzip
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, prov_classify as pc, prov_store as ps  # noqa: E402
from src.ingest import prov_nt as nt, prov_nt_hansard_bills as hb  # noqa: E402
from src.prov_fetch import Unreadable, pdf_text  # noqa: E402

PROV = "nt"
_FILE = re.compile(r"prov-nt_hansard-nt-(\d{4}-\d{2}-\d{2})[^/]*\.json\.gz$")


def read_days(raw_dir, log=print):
    paths = {}
    for path in sorted(glob.glob(os.path.join(raw_dir, "20??-??-??", "prov-nt_hansard-nt-*.json.gz"))):
        m = _FILE.search(path)
        if m and os.path.getsize(path) > 1000:
            paths[m.group(1)] = path
    days = []
    for date, path in sorted(paths.items()):
        try:
            with gzip.open(path) as handle:
                text = pdf_text(handle.read())
        except (OSError, EOFError, Unreadable) as exc:
            log("  nt {0}: {1}".format(date, exc))
            continue
        leg, sess = nt.session_of(text)
        if leg and sess:
            days.append((leg, sess, date, hb.heard(text)))
    return days


def store(conn, days, check=False, log=print):
    """Returns {new, staged, sponsored, unlike, agree, differ}."""
    tax, wl = pc.load_taxonomy(), pc.load_watchlist(PROV)
    urls = dict(conn.execute("SELECT date, record_url FROM prov_speech_sittings WHERE prov=?", (PROV,)))
    n = dict.fromkeys(("new", "staged", "sponsored", "unlike", "agree", "differ"), 0)
    for (leg, sess, number), b in sorted(hb.collate(days).items()):
        bkey = ps.bill_key(PROV, leg, sess, number)
        held = conn.execute("SELECT title_en, stages, sponsor FROM prov_bills WHERE bill_key=?", (bkey,)).fetchone()
        if held is None:
            n["new"] += 1
            if not check:
                res = pc.classify(tax, wl, PROV, title=b["title"], texts=[], bill_key=bkey)
                ps.store_bill(conn, {
                    "bill_key": bkey, "prov": PROV, "legislature": leg, "session": sess, "number": number,
                    "title_en": b["title"], "sponsor": b["sponsor"], "stages": b["stages"],
                    "latest_stage": b["stages"][-1]["stage"], "page_url": urls.get(b["stages"][0]["date"]),
                    "text_read": 0, "areas": res.areas, "matched_terms": res.terms, "tier": res.tier,
                    "excerpt": res.excerpt})
            continue
        title, stages, sponsor = held[0] or "", json.loads(held[1]) if held[1] else [], held[2]
        if difflib.SequenceMatcher(None, hb.same(title), hb.same(b["title"])).ratio() < 0.7:
            n["unlike"] += 1
            log("  nt {0}-{1} Bill {2}: held as {3!r}, moved as {4!r}; left alone".format(leg, sess, number, title, b["title"]))
            continue
        dates = {s["stage"]: s.get("date") for s in stages}
        for s in b["stages"]:
            if dates.get(s["stage"]):
                n["agree" if dates[s["stage"]] == s["date"] else "differ"] += 1
        if not stages:
            n["staged"] += 1
            if not check:
                conn.execute("UPDATE prov_bills SET stages=?, latest_stage=COALESCE(latest_stage, ?) WHERE bill_key=?",
                             (json.dumps(b["stages"]), b["stages"][-1]["stage"], bkey))
        if not sponsor and b["sponsor"]:
            n["sponsored"] += 1
            if not check:
                conn.execute("UPDATE prov_bills SET sponsor=? WHERE bill_key=?", (b["sponsor"], bkey))
    conn.commit()
    log("nt Hansard bills: {0} day(s) read; {new} bill(s) not held{1}; of those held, {staged} given readings, {sponsored} "
        "a sponsor, {unlike} left alone for an unlike title; reading dates held already: {agree} agree, {differ} do not"
        .format(len(days), "" if check else ", stored", **n))
    return n


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    conn = db.connect(args.db)
    store(conn, read_days(args.raw_dir), check=args.check)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
