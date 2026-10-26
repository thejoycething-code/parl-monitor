"""Build the ministers and departments page (src/ministers_page.py) from the store.

    python3 tools/make_ministers_page.py [partner_site] [--db PATH]

Runs in every deploy (jobs/deploy-tracker.sh); the posts, responsibilities
and answering ministers come from tools/pull_ministers.py (the Sunday pull).
"""

from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, intel, ministers_page  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("site", nargs="?", default=os.path.join(ROOT, "partner_site"))
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(sys.argv[1:] if argv is None else argv)
    conn = db.connect(args.db)
    path = ministers_page.build(args.site, conn, intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml")))
    print("ministers page: " + path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
