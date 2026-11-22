"""Build the consultations and calls for evidence page
(src/consultations_page.py, 26 October 2026) from the store.

    python3 tools/make_consultations_page.py [partner_site] [--db PATH]

Runs in every deploy (jobs/deploy-tracker.sh), after the petitions page.
"""

from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import consultations_page, db, intel  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("site", nargs="?", default=os.path.join(ROOT, "partner_site"))
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.connect(args.db)
    path = consultations_page.build(args.site, conn, intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml")))
    print("consultations page: " + path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
