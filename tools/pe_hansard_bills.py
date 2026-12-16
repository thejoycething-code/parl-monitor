#!/usr/bin/env python3
"""Prince Edward Island: the bills the Clerk reads out, from the Hansards
already in our raw archive (src/ingest/prov_pe_hansard_bills.py).

    python3 tools/pe_hansard_bills.py            # store the bills we do not hold
    python3 tools/pe_hansard_bills.py --check    # only compare titles with the ones we do

A bill already held is never changed: its own page or the Orders of the Day
are the better record. Nothing is requested from any site.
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
from src.ingest import prov_pe as pe, prov_pe_hansard_bills as hb  # noqa: E402
from src.prov_fetch import Unreadable, pdf_text  # noqa: E402

PROV = "pe"
_FILE = re.compile(r"prov-pe_hansard-pe-(\d{4}-\d{2}-\d{2})\.json\.gz$")


def archived(raw_dir):
    """{date: newest archived Hansard}"""
    out = {}
    for path in sorted(glob.glob(os.path.join(raw_dir, "20??-??-??", "prov-pe_hansard-pe-*.json.gz"))):
        m = _FILE.search(path)
        if m:
            out[m.group(1)] = path
    return out


def read_days(raw_dir, log=print):
    days = []
    for date, path in sorted(archived(raw_dir).items()):
        try:
            with gzip.open(path) as handle:
                text = pdf_text(handle.read())
        except (OSError, EOFError, Unreadable) as exc:
            log("  pe {0}: {1}".format(date, exc))
            continue
        leg, sess = pe.session_of(text)
        if leg:
            days.append((leg, sess, date, hb.heard(text)))
    return days


def store(conn, days, check=False, log=print):
    """Returns (stored, held with the same title, held with another)."""
    tax, wl = pc.load_taxonomy(), pc.load_watchlist(PROV)
    held = {(leg, sess, str(n)): t for leg, sess, n, t in conn.execute(
        "SELECT legislature, session, number, title_en FROM prov_bills WHERE prov=?", (PROV,))}
    taken = {(leg, sess, hb.same(t or "")) for (leg, sess, _n), t in held.items()}
    urls = dict(conn.execute("SELECT date, record_url FROM prov_speech_sittings WHERE prov=?", (PROV,)))
    heard_on = {}
    for leg, sess, date, lines in days:
        for number, _title, _stage in lines:
            heard_on.setdefault((leg, sess, number), date)
    new = same = other = ours = 0
    for (leg, sess, number), b in sorted(hb.collate(days).items()):
        key = (leg, sess, number)
        if key in held:
            agree = hb.same(held[key] or "") == hb.same(b["title"])
            same, other = same + agree, other + (not agree)
            if not agree:
                log("  pe {0}-{1} Bill {2}: held as {3!r}, read out as {4!r}".format(leg, sess, number, held[key], b["title"]))
            continue
        if b["heard"] == 1 and (leg, sess, hb.same(b["title"])) in taken:
            log("  pe {0}-{1} Bill {2}: {3!r}, heard once, is held under another number; not stored".format(leg, sess, number, b["title"]))
            continue
        new += 1
        if check:
            continue
        bkey = ps.bill_key(PROV, leg, sess, number)
        res = pc.classify(tax, wl, PROV, title=b["title"], texts=[], bill_key=bkey)
        ours += bool(res.areas)
        ps.store_bill(conn, {
            "bill_key": bkey, "prov": PROV, "legislature": leg, "session": sess, "number": number,
            "title_en": b["title"], "stages": b["stages"] or None,
            "latest_stage": b["stages"][-1]["stage"] if b["stages"] else None,
            "page_url": urls.get(heard_on[key]), "text_read": 0, "areas": res.areas,
            "matched_terms": res.terms, "tier": res.tier, "excerpt": res.excerpt})
    conn.commit()
    log("pe Hansard bills: {0} day(s) read; {1} bill(s) {2}, {3} on our ground; of those already held {4} have the same "
        "title and {5} another".format(len(days), new, "not held" if check else "stored", ours, same, other))
    return new, same, other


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
