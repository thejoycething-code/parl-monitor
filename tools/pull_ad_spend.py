#!/usr/bin/env python3
"""Members' election ad spend from Google's political ads report (src/ad_spend.py).

    python3 tools/pull_ad_spend.py              # the weekly step (jobs/us-weekly.sh)
    python3 tools/pull_ad_spend.py --dry-run    # read and match, store nothing
    python3 tools/pull_ad_spend.py --status

Reads two files out of Google's weekly bundle by byte range (the zip's
directory says where), congress-legislators' current members (their FEC
candidate IDs) and the FEC's candidate-committee linkage for CYCLES, then
stores each member's advertisers in ad_spend. Keyless; robots-guarded through
src/http.py (both hosts are documented open data). A source that fails is a
[gap] and the stored rows stand. Exit 0 read, 1 gaps.
"""

from __future__ import annotations

import argparse
import datetime
import io
import json
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ad_spend, db, robots_guard  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "ad-spend"
LEGISLATORS = "https://unitedstates.github.io/congress-legislators/legislators-current.json"
CCL = "https://www.fec.gov/files/bulk-downloads/{0}/ccl{1}.zip"


def cycles(today):
    """The FEC two-year cycles whose committees a sitting member may still spend through:
    the current one and the three before (a senator elected in 2020 last ran then)."""
    year = today.year + (today.year % 2)
    return [year - 2 * i for i in range(4)]


def bundle_entries(client, names):
    """{name: bytes} for the bundle's files `names`, by byte range."""
    tail = client.get_bytes(ad_spend.BUNDLE, FEED, "bundle-tail", last_bytes=ad_spend.TAIL)
    entries = ad_spend.zip_directory(tail)
    out = {}
    for name in names:
        if name not in entries:
            raise FetchError(ad_spend.BUNDLE, FEED, name, 1, ValueError("not in the bundle"))
        first, last = ad_spend.entry_range(entries[name])
        raw = client.get_bytes(ad_spend.BUNDLE, FEED, name, headers={"Range": "bytes={0}-{1}".format(first, last)})
        out[name] = ad_spend.inflate(raw)
    return out


def ccl_text(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        return "\n".join(z.read(n).decode("latin-1") for n in z.namelist() if n.lower().endswith(".txt"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args(argv)
    conn = db.connect(args.db)
    ad_spend.ensure(conn)
    if args.status:
        for cc, n, m, last in conn.execute("SELECT cc, COUNT(*), COUNT(DISTINCT member_key), MAX(last_seen) "
                                           "FROM ad_spend GROUP BY cc"):
            print("{0}: {1} advertiser(s) for {2} member(s), last read {3}".format(cc, n, m, last))
        return 0
    today = datetime.date.today()
    client = robots_guard.guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), FEED)
    gaps = []
    try:
        files = bundle_entries(client, (ad_spend.STATS, ad_spend.WEEKLY))
        stats, weekly = ad_spend.read_csv(files[ad_spend.STATS]), ad_spend.read_csv(files[ad_spend.WEEKLY])
    except (FetchError, ValueError, OSError) as exc:
        print("  [gap] ad-spend: Google's report not read ({0})".format(str(exc)[:120]))
        if not args.dry_run:
            db.record_gap(conn, FEED, "google bundle: {0}".format(exc), today.isoformat())
        return 1
    print("ad-spend: Google's report: {0} advertiser(s), {1} weekly row(s)".format(len(stats), len(weekly)))
    try:
        legislators = json.loads(client.get_bytes(LEGISLATORS, FEED, "legislators-current", archive=False))
    except (FetchError, ValueError) as exc:
        print("  [gap] ad-spend: congress-legislators not read ({0})".format(str(exc)[:120]))
        legislators = None
    texts = []
    for cyc in cycles(today):
        try:
            texts.append(ccl_text(client.get_bytes(CCL.format(cyc, str(cyc)[2:]), FEED, "ccl{0}".format(cyc),
                                                   archive=False)))
        except (FetchError, zipfile.BadZipFile, OSError) as exc:
            gaps.append("ccl{0}: {1}".format(cyc, exc))
            print("  [gap] ad-spend: FEC linkage {0} not read ({1})".format(cyc, str(exc)[:100]))
    if legislators:
        links = ad_spend.us_links(legislators, texts)
        matches = ad_spend.us_matches(stats, links)
        recent = ad_spend.recent_spend(weekly, {r["Advertiser_ID"] for _k, r, _c in matches}, today)
        print("ad-spend us: {0} committee(s) linked to members, {1} advertiser(s) matched for {2} member(s)".format(
            len(links), len(matches), len({k for k, _r, _c in matches})))
        if not args.dry_run:
            ad_spend.store(conn, "us", matches, recent, today)
    else:
        gaps.append("congress-legislators")
    if not args.dry_run:
        for g in gaps:
            db.record_gap(conn, FEED, g, today.isoformat())
        conn.commit()
    return 1 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
