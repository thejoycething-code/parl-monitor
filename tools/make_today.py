#!/usr/bin/env python3
"""Build the staff site's Today page (A1, src/today_feed.py).

    python3 tools/make_today.py partner_site [--status PATH]

Reads the last seven days of data/today/ and the jobs status feed. The deploy
(jobs/deploy-tracker.sh) writes a fresh feed first with tools/status_feed.py
--out, so the page's health card is as of the deploy, not yesterday's 07:30.
Prunes day folders older than 45 days.
"""

from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import today_feed  # noqa: E402


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    site = next((a for a in argv if not a.startswith("--")), "partner_site")
    status_path = os.path.join(ROOT, "data", "status.json")
    if "--status" in argv:
        status_path = argv[argv.index("--status") + 1]
    status = None
    try:
        with open(status_path, encoding="utf-8") as handle:
            status = json.load(handle)
    except (OSError, ValueError):
        pass
    gone = today_feed.prune()
    path = today_feed.build(site, status=status)
    print("today page: {0} ({1} message(s), {2} old day folder(s) pruned)".format(
        os.path.relpath(path, ROOT) if path.startswith(ROOT) else path, len(today_feed.load()), gone))
    return 0


if __name__ == "__main__":
    sys.exit(main())
