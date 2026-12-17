#!/usr/bin/env python3
"""Build the pack for a committee's oral evidence session (src/evidencepack.py).

    python3 tools/evidence_pack.py --date 2026-12-14 --committee "Draft Conversion Practices Bill (Joint Committee)" [--area 4]

The day sweep does this for every flagged session (tools/pack_watches.py); this is the by-hand way, for a session
nobody flagged. Needs the committee's transcript to be out (a day to three weeks after the session).
"""

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import evidencepack  # noqa: E402
from src.http import HttpClient  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--date", required=True)
    ap.add_argument("--committee", required=True, help="the committee's name, or enough of it")
    ap.add_argument("--area", type=int, help="the 5CA area to lead with")
    args = ap.parse_args(argv)
    conn = None
    store = os.path.join(ROOT, "data", "parl-monitor.db")
    if os.path.exists(store):
        import sqlite3
        conn = sqlite3.connect("file:%s?mode=ro" % store, uri=True)
    folders = evidencepack.build(args.date, args.committee, HttpClient(os.path.join(ROOT, "data", "raw")), conn=conn, area=args.area)
    for f in folders:
        print("pack: %s" % os.path.relpath(f, ROOT))
    return 0 if folders else 1


if __name__ == "__main__":
    sys.exit(main())
