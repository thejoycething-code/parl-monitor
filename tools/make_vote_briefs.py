"""Build the UK's Vote briefs page and one page per brief (src/vote_brief_pages.py).

    python3 tools/make_vote_briefs.py [partner_site]

Runs in every deploy (.github/workflows/deploy-tracker.yml) and in the
Monday publish (run_monday.py), before the pages are wrapped, so a division
briefed mid-week shows up at the next deploy. The country editions' Vote
briefs pages are built with their other pages (src/country_pages.build).
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import vote_brief_pages  # noqa: E402


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    site = argv[0] if argv else os.path.join(ROOT, "partner_site")
    n = vote_brief_pages.write_uk(site)
    print("vote-briefs: {0} UK brief(s) -> {1}".format(
        n, os.path.join(site, vote_brief_pages.PAGE) if n else "no page (no UK briefs)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
