"""Build the Bills section (src/bills_page.py) from the store and the latest
edition: partner_site/bills.html and partner_site/bills/<slug>.html.

    python3 tools/make_bills_page.py [partner_site] [--db PATH]

Runs in every deploy (jobs/deploy-tracker.sh), after the debate packs and
vote briefs it links to. The edition is redacted as Home's is (partner.redact)
before its Bills table is read. 26 October 2026.
"""

from __future__ import annotations

import argparse
import datetime
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import bills_page, db, intel, partner  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("site", nargs="?", default=os.path.join(ROOT, "partner_site"))
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.connect(args.db)
    editions = sorted(glob.glob(os.path.join(ROOT, "editions", "parliamentary-monitor-*.md")))
    markdown, when = None, None
    if editions:
        with open(editions[-1], encoding="utf-8") as handle:
            markdown = partner.redact(handle.read(), extra_names=partner.owners_from_store(conn))
        try:
            when = datetime.date.fromisoformat(os.path.basename(editions[-1])[-13:-3])
        except ValueError:
            when = None
    paths = bills_page.write(args.site, conn, intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml")),
                             markdown=markdown, edition_date=when,
                             built=datetime.date.today().strftime("%a %d %b %Y").replace(" 0", " "))
    print("bills pages: {0} and {1} bill page(s){2}".format(paths[0], len(paths) - 1,
                                                          " from " + os.path.basename(editions[-1]) if editions else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
