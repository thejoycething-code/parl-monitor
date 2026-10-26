"""Build the early day motions page (src/edms_page.py) from the store.

    python3 tools/make_edms_page.py [partner_site] [--db PATH]

Runs in every deploy (jobs/deploy-tracker.sh), so the page follows each
Sunday pull of motions and signatories (tools/pull_edms.py).
"""

from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, edms_page, intel  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("site", nargs="?", default=os.path.join(ROOT, "partner_site"))
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))   # edms tables are in src/db.py's schema
    path = edms_page.build(args.site, conn, intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml")))
    print("edms page: " + path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
