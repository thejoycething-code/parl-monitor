"""Build the Elections page (src/elections_page.py) from the store.

    python3 tools/make_elections_page.py [partner_site] [--db PATH]

Runs in every deploy (jobs/deploy-tracker.sh), after tools/pull_elections.py
has filled the store once; the Sunday pull keeps it current (26 October 2026).
"""

from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, elections_page  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("site", nargs="?", default=os.path.join(ROOT, "partner_site"))
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(sys.argv[1:] if argv is None else argv)
    os.makedirs(args.site, exist_ok=True)
    conn = db.init_db(db.connect(args.db))
    path = elections_page.build(args.site, conn)
    print("elections page: " + path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
