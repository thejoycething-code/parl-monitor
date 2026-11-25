#!/usr/bin/env python3
"""Add "Why this item" and thumbs to the site's edition (B3, F1; src/edition_marks.py).

    python3 tools/make_edition_marks.py [partner_site] [--db PATH]
"""

from __future__ import annotations

import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import edition_marks  # noqa: E402


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    site = next((a for a in argv if not a.startswith("--")), "partner_site")
    db_path = argv[argv.index("--db") + 1] if "--db" in argv else os.path.join(ROOT, "data", "parl-monitor.db")
    conn = sqlite3.connect("file:{0}?mode=ro".format(db_path), uri=True)
    n, tagged = edition_marks.apply(site, conn)
    print("edition marks: {0} item(s) on the page{1}".format(n, ", script added" if tagged else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
