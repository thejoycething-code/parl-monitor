"""Build the sitting calendar (src/sittings_page.py) from the store.

    python3 tools/make_sittings_page.py [partner_site] [--db PATH]

Runs in every deploy (jobs/deploy-tracker.sh) straight after
tools/pull_sittings.py has refreshed sitting_calendar, so the page has the
latest published recesses and sitting lists. The days themselves are worked
out in the browser, so the page stays current between deploys.
"""

from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, sittings_page  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("site", nargs="?", default=os.path.join(ROOT, "partner_site"))
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(sys.argv[1:] if argv is None else argv)
    conn = db.connect(args.db)
    print("sittings page: " + sittings_page.build(args.site, conn))
    return 0


if __name__ == "__main__":
    sys.exit(main())
