"""Build the petitions page (src/petitions_page.py) from the store.

    python3 tools/make_petitions_page.py [partner_site]

Runs in every deploy (jobs/deploy-tracker.sh) as well as on Mondays, so the
page follows each sweep and each newly scheduled debate.
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, intel, petitions_page  # noqa: E402


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    site = argv[0] if argv else os.path.join(ROOT, "partner_site")
    conn = db.connect(os.path.join(ROOT, "data", "parl-monitor.db"))
    path = petitions_page.build(site, conn, intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml")))
    print("petitions page: " + path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
