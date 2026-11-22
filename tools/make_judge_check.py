#!/usr/bin/env python3
"""Build the five-minute monthly check page (F4; src/judge_check.py).

    python3 tools/make_judge_check.py [partner_site] [--db PATH] [--no-announce]
"""

from __future__ import annotations

import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import judge_check  # noqa: E402


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    site = next((a for a in argv if not a.startswith("--")), "partner_site")
    db_path = argv[argv.index("--db") + 1] if "--db" in argv else os.path.join(ROOT, "data", "parl-monitor.db")
    conn = sqlite3.connect("file:{0}?mode=ro".format(db_path), uri=True)
    path, n = judge_check.build(site, conn, announce="--no-announce" not in argv)
    print("monthly check: {0} item(s) -> {1}".format(n, os.path.relpath(path, ROOT) if path.startswith(ROOT) else path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
