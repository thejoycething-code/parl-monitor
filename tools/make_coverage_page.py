"""Build the Data health page (src/coverage_page.py) from the store.

    python3 tools/make_coverage_page.py [partner_site]

Runs in every deploy (jobs/deploy-tracker.sh), after the other pages, so it
reports the runs and gaps as they stand.
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import coverage_page, db  # noqa: E402


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    site = argv[0] if argv else os.path.join(ROOT, "partner_site")
    path = coverage_page.build(site, db.connect(os.path.join(ROOT, "data", "parl-monitor.db")))
    print("data health page: " + path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
