#!/usr/bin/env python3
"""Official member photos for the member cards: fetch, pack, list (src/member_photos.py).

    python3 tools/member_photos.py fetch                      # every country, what is due
    python3 tools/member_photos.py fetch --country de --max 50
    python3 tools/member_photos.py fetch --budget-seconds 2100 --workers 4
    python3 tools/member_photos.py pack partner_site          # the deploy step
    python3 tools/member_photos.py list                       # routes, licences, holds
    python3 tools/member_photos.py commons-dry-run [--country fr]   # what Commons would add

FETCH (jobs/member-photos.sh, weekly on the Mini; its workflow is the backup)
reads each country's sitting members from the store (read-only), asks only
for what is due (new members, changed portraits, 180-day refreshes, 30-day
rechecks of members without one), writes 120 px thumbnails to
data/raw/member-photos/<cc>/ (published with the raw archive by the job's
raw_state.py --push) and the manifests data/member-photos/<cc>.json
(committed). Countries are fetched side by side, one thread each (--workers),
every host on src/http.py's throttle and its robots.txt Crawl-delay, until
--budget-seconds runs out; whatever is left waits a week. Held routes (a
host that refuses us, a bot check, terms that forbid reuse) are never asked
and print a [gap] line with their member count.

Exit 0 when every usable route was read in full, 3 when photos were stored
but something was left or refused ([gap] lines say what), 1 on a failure
that stored nothing (no store).

PACK (jobs/deploy-tracker.sh, after the raw archive is pulled)
writes partner_site/member-photos/<cc>.json, one file per country, and
partner_site/photo-credits.html, and prints the deploy's size line.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import os
import sqlite3
import sys
import time
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import member_photos as mph  # noqa: E402


def cmd_list(args):
    for cc in mph.countries():
        for r in mph.ROUTES[cc]:
            print("{0}  {1:<44} {2:<12} {3}".format(
                cc, r.chamber[:44], r.licence_class,
                "fetch: " + r.credit if r.usable else "held: " + (r.hold or r.licence_class)))
    return 0


def cmd_fetch(args, client=None, log=print):
    if not os.path.exists(args.db):
        log("member-photos: no store at {0}".format(args.db))
        return 1
    conn_path = "file:{0}?mode=ro".format(args.db)
    if client is None:
        from src.http import HttpClient
        client = HttpClient(os.path.join(ROOT, "data", "raw"))
    deadline = time.monotonic() + args.budget_seconds if args.budget_seconds else None
    run = mph.Run(client, args.date, photos_dir=args.photos, manifest_dir=args.manifests,
                  deadline=deadline, log=log, max_per_country=args.max)
    wanted = args.country or mph.countries()
    results, failed = [], []

    def one(cc):
        conn = sqlite3.connect(conn_path, uri=True, check_same_thread=False)
        try:
            return run.country(conn, cc)
        finally:
            conn.close()

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futures = {pool.submit(one, cc): cc for cc in wanted if cc in mph.ROUTES}
        for fut in concurrent.futures.as_completed(futures):
            cc = futures[fut]
            try:
                results.append(fut.result())
            except Exception:
                traceback.print_exc()
                log("  [gap] member-photos {0}: failed; the stored photos stand".format(cc))
                failed.append(cc)
    rc = 0
    for c in sorted(results, key=lambda c: c["cc"]):
        log(mph.summary_line(c))
        for g in c["gaps"]:
            log("  [gap] member-photos {0}: {1}".format(c["cc"], g))
        if c["left"]:
            log("  [gap] member-photos {0}: {1} member(s) left for the next run (budget or "
                "cap)".format(c["cc"], c["left"]))
        if c["left"] or c["refused"]:
            rc = 3
    tot = {k: sum(c[k] for c in results) for k in ("sitting", "have", "fetched", "held", "left")}
    log("member-photos: {sitting:,} sitting member(s), {have:,} with a photo; {fetched:,} "
        "fetched this run, {held:,} held, {left:,} left".format(**tot))
    if failed:
        return 3 if results else 1
    return rc


# No size line here (23 November 2026). The pack runs before tools/wrap_site.py
# shares the pages' styles, scripts, menus and data, so its "deploy size" was
# the unslimmed site: 2,022 MB and a [gap] "near the limit" on 23 November,
# when what went up was 738 MB. The wrap's own size line, the last step before
# the upload, is the only one.
def cmd_pack(args, log=print):
    mph.pack(args.site, manifest_dir=args.manifests, photos_dir=args.photos, log=log)
    return 0


class _Counting:
    """The HTTP client, counting requests per host (the dry run's report)."""

    def __init__(self, client):
        self._client, self.hosts = client, {}

    def _count(self, url):
        from urllib.parse import urlsplit
        host = urlsplit(url).hostname or ""
        self.hosts[host] = self.hosts.get(host, 0) + 1

    def get_json(self, url, *a, **kw):
        self._count(url)
        return self._client.get_json(url, *a, **kw)

    def get_text(self, url, *a, **kw):
        self._count(url)
        return self._client.get_text(url, *a, **kw)

    def get_bytes(self, url, *a, **kw):
        self._count(url)
        return self._client.get_bytes(url, *a, **kw)

    def __getattr__(self, name):
        return getattr(self._client, name)


def cmd_commons_dry_run(args, client=None, log=print):
    """Per Commons route: members, members without a photo, matched, with an
    image, freely licensed (the photos a run would add). Reads Wikidata and
    the Commons API (one SPARQL request per chamber, one Commons request per
    50 files); no image, no manifest, nothing written (22 October 2026:
    Chris, Commons for every chamber)."""
    if not os.path.exists(args.db):
        log("member-photos: no store at {0}".format(args.db))
        return 1
    conn = sqlite3.connect("file:{0}?mode=ro".format(args.db), uri=True)
    if client is None:
        from src.http import HttpClient
        client = HttpClient(os.path.join(ROOT, "data", "raw"))
    counting = _Counting(client)
    rows = mph.commons_dry_run(conn, counting, args.country, args.manifests, log=log)
    conn.close()
    log("")
    log("{0:<3} {1:<36} {2:>7} {3:>7} {4:>7} {5:>6} {6:>6}  {7}".format(
        "cc", "chamber", "members", "without", "matched", "image", "GAIN", "matched by"))
    for r in rows:
        log("{0:<3} {1:<36} {2:>7} {3:>7} {4:>7} {5:>6} {6:>6}  {7}".format(
            r["cc"], r["chamber"][:36], r["members"], r["without"], r["matched"],
            r["with_image"], r["free"],
            r["error"] or ", ".join("{0} {1}".format(v, k) for k, v in sorted(r["how"].items()))))
    log("total gaining a photo: {0:,}; requests: {1}".format(
        sum(r["free"] for r in rows),
        ", ".join("{0} {1}".format(h, n) for h, n in sorted(counting.hosts.items())) or "none"))
    return 0


def main(argv=None, client=None, log=print):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--country", action="append")
    f.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    f.add_argument("--max", type=int, default=400, help="photos fetched per country per run")
    f.add_argument("--budget-seconds", type=int, default=0)
    f.add_argument("--workers", type=int, default=8)
    f.add_argument("--date", default=datetime.date.today().isoformat())
    f.add_argument("--photos", default=mph.PHOTOS_DIR)
    f.add_argument("--manifests", default=mph.MANIFEST_DIR)
    p = sub.add_parser("pack")
    p.add_argument("site")
    p.add_argument("--photos", default=mph.PHOTOS_DIR)
    p.add_argument("--manifests", default=mph.MANIFEST_DIR)
    sub.add_parser("list")
    d = sub.add_parser("commons-dry-run")
    d.add_argument("--country", action="append")
    d.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    d.add_argument("--manifests", default=mph.MANIFEST_DIR)
    args = ap.parse_args(argv)
    if args.cmd == "list":
        return cmd_list(args)
    if args.cmd == "commons-dry-run":
        return cmd_commons_dry_run(args, client=client, log=log)
    if args.cmd == "pack":
        return cmd_pack(args, log=log)
    return cmd_fetch(args, client=client, log=log)


if __name__ == "__main__":
    sys.exit(main())
