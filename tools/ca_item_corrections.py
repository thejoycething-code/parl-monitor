#!/usr/bin/env python3
"""Apply the reviewed item corrections of config/ca_area_corrections.yaml
(`items:`) to the stored Canadian rows (17 December 2026).

    python3 tools/ca_item_corrections.py               # the weekly step (jobs/ca-weekly.sh)
    python3 tools/ca_item_corrections.py --db PATH

Runs after every collector that could re-tag a corrected row, so the store
the run publishes carries the correction. Offline; exit 0.
"""

from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ca_store, db  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = ca_store.ensure_schema(db.init_db(db.connect(args.db)))
    n = ca_store.correct_item_areas(conn)
    print("  ca item corrections: {0} row(s) corrected".format(n))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
