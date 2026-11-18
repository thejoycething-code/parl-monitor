"""Build the UK's Campaign briefs page and one page per brief (src/campaign_brief_pages.py).

    python3 tools/make_campaign_briefs.py [partner_site]

Runs in every deploy (jobs/deploy-tracker.sh), which the Monday publish queues
after tools/make_briefs.py has drafted the week's briefs, so a new brief is on
the staff site the same morning. The store (data/parl-monitor.db), when
present, supplies each brief's brief_log status; without it every brief
reads "draft".
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import campaign_brief_pages  # noqa: E402


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    site = argv[0] if argv else os.path.join(ROOT, "partner_site")
    conn = None
    store = os.path.join(ROOT, "data", "parl-monitor.db")
    if os.path.exists(store):
        from src import db
        try:
            conn = db.connect(store)
        except Exception:                               # noqa: BLE001
            conn = None
    try:
        n = campaign_brief_pages.write_uk(site, conn)
    finally:
        if conn is not None:
            conn.close()
    print("campaign-briefs: {0} UK brief(s) -> {1}".format(
        n, os.path.join(site, campaign_brief_pages.PAGE) if n else "no page (no UK briefs)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
