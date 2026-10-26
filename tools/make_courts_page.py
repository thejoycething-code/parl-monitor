"""Build the courts page (src/courts_page.py) from the store.

    python3 tools/make_courts_page.py [partner_site] [--db path]

Runs in every deploy (jobs/deploy-tracker.sh), so the page follows each weekly
sweep's judgments and each Sunday's Supreme Court pull (tools/pull_judgments.py).
"""

from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import courts_page, db, intel  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("site", nargs="?", default=os.path.join(ROOT, "partner_site"))
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.connect(args.db)
    path = courts_page.build(args.site, conn, intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml")))
    print("courts page: " + path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
