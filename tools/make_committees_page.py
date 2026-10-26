"""Build the Committees page (src/committees_page.py) from the store.

    python3 tools/make_committees_page.py [partner_site] [--db PATH]

Runs in every deploy (jobs/deploy-tracker.sh), so the page follows each
Sunday pull of the Committees API (tools/pull_committees.py) and each
devolved agenda sweep. The "coming up" strip is worked out in the browser.
"""

from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import committees_page, db, intel  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("site", nargs="?", default=os.path.join(ROOT, "partner_site"))
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(sys.argv[1:] if argv is None else argv)
    conn = db.connect(args.db)
    path = committees_page.build(args.site, conn, intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml")))
    print("committees page: " + path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
