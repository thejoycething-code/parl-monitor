#!/usr/bin/env python3
"""Members' election ad spend from Google's political ads report (src/ad_spend.py).

    python3 tools/pull_ad_spend.py              # the weekly step (jobs/us-weekly.sh)
    python3 tools/pull_ad_spend.py --dry-run    # read and match, store nothing
    python3 tools/pull_ad_spend.py --status

Reads two files out of Google's weekly bundle by byte range (the zip's
directory says where), congress-legislators' current members (their FEC
candidate IDs) and the FEC's candidate-committee linkage for CYCLES, then
stores each member's advertisers in ad_spend. Then the FEC's by-purpose
totals for each member's own campaign committees (advertising, this cycle and
the last; each re-read every four weeks, at most --fec-limit a run). Keyless; robots-guarded through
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
    ap.add_argument("--fec-limit", type=int, default=200, help="FEC reads this run (api.data.gov allows 1,000 an hour)")
    args = ap.parse_args(argv)
    conn = db.connect(args.db)
    ad_spend.ensure(conn)
    if args.status:
        for cc, src, n, m, last in conn.execute("SELECT cc, source, COUNT(*), COUNT(DISTINCT member_key), "
                                                "MAX(last_seen) FROM ad_spend GROUP BY cc, source"):
            print("{0} {1}: {2} row(s) for {3} member(s), last read {4}".format(cc, src, n, m, last))
        return 0
    today = datetime.date.today()
    client = robots_guard.guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), FEED)
    gaps = []
    stats = weekly = None
    try:
        files = bundle_entries(client, (ad_spend.STATS, ad_spend.WEEKLY))
        stats, weekly = ad_spend.read_csv(files[ad_spend.STATS]), ad_spend.read_csv(files[ad_spend.WEEKLY])
        print("ad-spend: Google's report: {0} advertiser(s), {1} weekly row(s)".format(len(stats), len(weekly)))
    except (FetchError, ValueError, OSError) as exc:
        print("  [gap] ad-spend: Google's report not read ({0})".format(str(exc)[:120]))
        gaps.append("google bundle: {0}".format(exc))
    try:
        legislators = json.loads(client.get_bytes(LEGISLATORS, FEED, "legislators-current", archive=False))
    except (FetchError, ValueError) as exc:
        print("  [gap] ad-spend: congress-legislators not read ({0})".format(str(exc)[:120]))
        legislators = None
        gaps.append("congress-legislators")
    texts = []
    for cyc in cycles(today):
        try:
            texts.append(ccl_text(client.get_bytes(CCL.format(cyc, str(cyc)[2:]), FEED, "ccl{0}".format(cyc),
                                                   archive=False)))
        except (FetchError, zipfile.BadZipFile, OSError) as exc:
            gaps.append("ccl{0}: {1}".format(cyc, exc))
            print("  [gap] ad-spend: FEC linkage {0} not read ({1})".format(cyc, str(exc)[:100]))
    if legislators and stats is not None:
        links = ad_spend.us_links(legislators, texts)
        matches = ad_spend.us_matches(stats, links)
        recent = ad_spend.recent_spend(weekly, {r["Advertiser_ID"] for _k, r, _c in matches}, today)
        print("ad-spend us: {0} committee(s) linked to members, {1} advertiser(s) matched for {2} member(s)".format(
            len(links), len(matches), len({k for k, _r, _c in matches})))
        if not args.dry_run:
            ad_spend.store(conn, "us", matches, recent, today)
    if legislators and texts:
        gaps += fec_media(conn, client, ad_spend.us_campaign_committees(legislators, texts), today,
                          dry_run=args.dry_run, limit=args.fec_limit)
    if not args.dry_run:
        for g in gaps:
            db.record_gap(conn, FEED, g, today.isoformat())
        conn.commit()
    return 1 if gaps else 0


def fec_key():
    from src import publish, us_store
    return us_store.clean_key(os.environ.get("CONGRESS_API_KEY") or publish.load_secrets().get("congress_api_key"))


def fec_media(conn, client, committees, today, dry_run=False, limit=200, key=None):
    """Campaign advertising per member committee and cycle (src/ad_spend.py, source "fec"). [gaps]."""
    key = key or fec_key()
    if not key:
        print("  [gap] ad-spend: no api.data.gov key (congress_api_key); FEC media spend not read")
        return ["fec: no key"]
    due = ad_spend.fec_due(conn, committees, cycles(today)[:2], today, limit=limit)
    done, gaps = 0, []
    for cid, cyc in due:
        try:
            raw = client.get_bytes(ad_spend.FEC_BY_PURPOSE.format(cid, cyc), FEED, "fec-{0}-{1}".format(cid, cyc),
                                   headers={"X-Api-Key": key})
            total, count = ad_spend.advertising_of(json.loads(raw))
        except (FetchError, ValueError) as exc:
            gaps.append("fec {0}/{1}: {2}".format(cid, cyc, str(exc)[:120]))
            if len(gaps) >= 5:
                print("  [gap] ad-spend: FEC refused 5 reads; the rest wait for next week")
                break
            continue
        if not dry_run:
            ad_spend.store_fec(conn, "us", committees[cid], cid, cyc, total, count, today)
        done += 1
    print("ad-spend fec: {0} committee(s) of members; {1} committee-cycle(s) due, {2} read, {3} gap(s)".format(
        len(committees), len(due), done, len(gaps)))
    return gaps

if __name__ == "__main__":
    sys.exit(main())
