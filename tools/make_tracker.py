"""Build the tracker app (src/tracker_app.py) into partner_site/tracker/.

    python3 tools/make_tracker.py                      # store as is, countries from the sidecar
    python3 tools/make_tracker.py --countries          # recompute other parliaments' timelines
    python3 tools/make_tracker.py --date 2026-10-19 --out /tmp/site --no-snapshot

The Monday publish calls tracker_app.build() itself (run_monday.py); this is
for local builds and checks. Read-only on the store.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sqlite3
import sys
import tempfile
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import intel, tracker_app  # noqa: E402


def area_labels():
    return intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml"))


def country_timelines(conn, today):
    from src import country_votes as cv
    out = []
    for cc in cv.TIMELINE_COUNTRIES:      # the older editions too (21 October 2026)
        try:
            out.append((cc, cv.mp.country_name(cc), cv.timelines(conn, cc, today)))
        except Exception:                                   # noqa: BLE001
            traceback.print_exc()
            print("  [gap] tracker timelines {0}: failed".format(cc))
    conn.row_factory = sqlite3.Row
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--out", default=os.path.join(ROOT, "partner_site"))
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    ap.add_argument("--countries", action="store_true", help="recompute other parliaments' timelines (the sidecar)")
    ap.add_argument("--with-countries", action="store_true", help="include other parliaments' bills (not the UK edition)")
    ap.add_argument("--no-snapshot", action="store_true", help="do not write data/tracker/items-<date>.json")
    args = ap.parse_args(argv)
    today = datetime.date.fromisoformat(args.date)
    conn = sqlite3.connect("file:{0}?mode=ro".format(args.db), uri=True)
    conn.row_factory = sqlite3.Row
    # The UK edition is Westminster and the devolved legislatures only
    # (Christopher, 19 October 2026); --countries refreshes the sidecar and
    # --with-countries puts other parliaments' bills back in.
    countries = ()
    if args.countries:
        tracker_app.write_country_sidecar(country_timelines(conn, args.date), args.date)
    if args.with_countries:
        countries = tracker_app.load_country_sidecar()
    snap_dir = tempfile.mkdtemp() if args.no_snapshot else tracker_app.SNAP_DIR
    if args.no_snapshot:                # still compare with the real history
        import shutil
        if os.path.isdir(tracker_app.SNAP_DIR):
            for name in os.listdir(tracker_app.SNAP_DIR):
                if name.startswith("items-"):
                    shutil.copy(os.path.join(tracker_app.SNAP_DIR, name), snap_dir)
    path, n, changed = tracker_app.build(args.out, conn, today, area_labels(), countries, snap_dir=snap_dir)
    print("tracker: {0} item(s), {1} change(s) -> {2}".format(n, changed, path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
