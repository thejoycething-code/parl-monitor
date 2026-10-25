#!/usr/bin/env python3
"""Rebuild the staff site's Home (home.html, and index.html from it) from the
latest edition, every weekday deploy (Christopher, 25 October 2026: "the home
page doesn't appear to be live yet").

    python3 tools/make_home.py [partner_site]

Home was built only by the Monday run, so its live script (past days drop
out, today marked, NEW since the reader's last visit) and anything the store
learned during the week waited for the next Monday. This redoes what
run_monday.py does for Home, from the latest committed edition: redact it as
the partner edition, then home_page.build with the store, then make it
index.html.
"""

from __future__ import annotations

import datetime
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, home_page, intel, partner  # noqa: E402


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    site = argv[0] if argv else os.path.join(ROOT, "partner_site")
    editions = sorted(glob.glob(os.path.join(ROOT, "editions", "parliamentary-monitor-*.md")))
    if not editions:
        print("home page: no edition to build from")
        return 0
    with open(editions[-1], encoding="utf-8") as handle:
        markdown = handle.read()
    store = os.path.join(ROOT, "data", "parl-monitor.db")
    conn = db.connect(store)
    try:
        names = partner.owners_from_store(conn)
    finally:
        conn.close()
    tracked = None
    items = os.path.join(site, "tracker", "items.csv")
    if os.path.exists(items):
        with open(items, encoding="utf-8") as handle:
            tracked = max(0, sum(1 for _ in handle) - 1)
    path = home_page.build(site, partner.redact(markdown, extra_names=names),
                           counts={"tracked": tracked, "archive": len(editions), "issues": len(
                               [a for a in intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml"))
                                if a not in partner.HIDDEN_AREAS])},
                           built=datetime.date.today().strftime("%a %d %b %Y").replace(" 0", " "), db=store)
    partner.write_home(site)
    print("home page: {0} from {1}".format(path, os.path.basename(editions[-1])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
