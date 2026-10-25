"""Build the Constituencies page and a page per Westminster seat (src/constituencies.py).

    python3 tools/make_constituencies.py [partner_site]
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import constituencies, db  # noqa: E402


if __name__ == "__main__":
    site = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "partner_site")
    path, n = constituencies.write(site, db.connect(os.path.join(ROOT, "data", "parl-monitor.db")))
    print("constituencies: {0} and {1} seat pages".format(path, n))
