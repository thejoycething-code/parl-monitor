"""Build the Statements and publications archive (src/statements_page.py) from the store.

    python3 tools/make_statements_page.py [partner_site] [--db PATH]

Runs in every deploy (jobs/deploy-tracker.sh), after tools/pull_statements.py
has filled the statements table on the first deploy (26 October 2026).
"""

from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, intel, statements_page  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("site", nargs="?", default=os.path.join(ROOT, "partner_site"))
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(sys.argv[1:] if argv is None else argv)
    conn = db.connect(args.db)
    path = statements_page.build(args.site, conn, intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml")))
    print("statements page: " + path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
