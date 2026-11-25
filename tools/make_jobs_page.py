#!/usr/bin/env python3
"""Build the staff site's job grid and effort-versus-yield table (H1, H5; src/jobs_page.py).

    python3 tools/make_jobs_page.py [partner_site] [--status PATH] [--logs DIR]
"""

from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import jobs_page  # noqa: E402


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    site = argv[0] if argv and not argv[0].startswith("--") else "partner_site"
    status_path = argv[argv.index("--status") + 1] if "--status" in argv else os.path.join(ROOT, "data", "status.json")
    logs = argv[argv.index("--logs") + 1] if "--logs" in argv else os.path.join(os.path.expanduser("~"), "runner", "logs")
    status = None
    try:
        with open(status_path, encoding="utf-8") as handle:
            status = json.load(handle)
    except (OSError, ValueError):
        pass
    path, jobs, rows = jobs_page.build(site, status, logs)
    print("jobs page: {0} job(s), {1} edition row(s)".format(jobs, rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
