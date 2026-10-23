"""Build Politician Profiles (src/politicians.py): every sitting MP, peer, MSP,
Senedd member and MLA, and the index with a tab for each chamber.

    python3 tools/make_politicians.py [partner_site]

Runs in every deploy (jobs/deploy-tracker.sh) after the vote pages, the 5CA
and the tracker are built, and before the pages are wrapped.
"""

from __future__ import annotations

import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, politicians  # noqa: E402


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    site = argv[0] if argv else os.path.join(ROOT, "partner_site")
    conn = db.connect(os.path.join(ROOT, "data", "parl-monitor.db"))
    done = politicians.write(site, conn, datetime.date.today())
    print("politicians: " + ", ".join("{0} {1}".format(n, k) for k, n in done.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
