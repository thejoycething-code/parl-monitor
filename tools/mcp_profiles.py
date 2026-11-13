#!/usr/bin/env python3
"""Member profiles for the MCP: UK, devolved, US, Ireland, Australia
(src/mcp_profiles.py), into data/mcp-profiles/<cc>/ for tools/mcp_sync.py.

    python3 tools/mcp_profiles.py                  # data/mcp-profiles
    python3 tools/mcp_profiles.py --out /tmp/p --db /tmp/s.db

Run by jobs/mcp-sync.sh before the sync. Read-only on the store; no fetch.
Exit 0, or 1 when nothing could be built (the sync then keeps last night's).
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, mcp_profiles  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--out", default=os.path.join(ROOT, "data", "mcp-profiles"))
    ap.add_argument("--site", default=os.path.join(ROOT, "partner_site"))
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    args = ap.parse_args(argv)
    if not os.path.exists(args.db):
        print("mcp-profiles: no store at {0}".format(args.db))
        return 1
    try:
        done = mcp_profiles.write(args.out, db.connect(args.db), datetime.date.fromisoformat(args.date), args.site)
    except Exception:                                       # noqa: BLE001
        traceback.print_exc()
        print("  [gap] mcp-profiles: not built; the MCP keeps the last copy")
        return 1
    return 0 if done else 1


if __name__ == "__main__":
    sys.exit(main())
