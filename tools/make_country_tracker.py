"""Build the country editions' staff-site pages (src/country_site.py).

    TRACKER_COUNTRIES=ca,de,ie python3 tools/make_country_tracker.py --out /tmp/site
    python3 tools/make_country_tracker.py --countries all --out /tmp/site --no-snapshot

The pages are behind a switch that is off (Christopher, 19 October 2026: built,
not live until he turns them on). Off, this writes nothing and says so. With
--countries the switch is given on the command line for this run only.

--out defaults to partner_site, the deployed site; for a look, point it at a
scratch directory (it copies the site there first with --copy-site, so the
sidebar links resolve). Read only on the store. The Monday publish calls
country_site.build_all itself (run_monday.py).
"""

from __future__ import annotations

import argparse
import datetime
import os
import shutil
import sqlite3
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_site, intel  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--out", default=os.path.join(ROOT, "partner_site"))
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    ap.add_argument("--countries", default=None,
                    help="the switch for this run: all, or codes such as ca,de,ie (default: $TRACKER_COUNTRIES)")
    ap.add_argument("--copy-site", action="store_true", help="copy partner_site into --out first")
    ap.add_argument("--wrap", action="store_true", help="then wrap every page of --out (tools/wrap_site.py)")
    ap.add_argument("--no-snapshot", action="store_true", help="keep what-changed snapshots in a temp dir")
    args = ap.parse_args(argv)
    if args.countries is not None:
        os.environ[country_site.SWITCH] = args.countries
    on = country_site.selected()
    if not on:
        print("country site: off ({0} is not set); nothing written".format(country_site.SWITCH))
        return 0
    if args.copy_site and os.path.abspath(args.out) != os.path.join(ROOT, "partner_site"):
        shutil.copytree(os.path.join(ROOT, "partner_site"), args.out, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns(".vercel", ".env.local"))
    today = datetime.date.fromisoformat(args.date)
    conn = None
    if os.path.exists(args.db):
        conn = sqlite3.connect("file:{0}?mode=ro".format(args.db), uri=True)
        conn.row_factory = sqlite3.Row
    else:
        print("  [gap] no store at {0}: pages from the sidecar and the editions only".format(args.db))
    labels = intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml"))
    snap_root = tempfile.mkdtemp() if args.no_snapshot else None
    results = country_site.build_all(args.out, conn, today, labels, snap_root=snap_root)
    for line in country_site.summary_lines(results):
        print(line)
    if args.wrap:
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import wrap_site
        print("wrap-site: {0} wrapped, {1} already".format(*wrap_site.wrap_site(args.out)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
