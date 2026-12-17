"""Build the staff site's Debate packs library and one page per pack (src/debate_packs.py).

    python3 tools/make_debate_packs.py [partner_site]

Runs in every deploy (jobs/deploy-tracker.sh), before the
pages are wrapped, so a pack made mid-week shows up at the next deploy.
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import debate_packs  # noqa: E402


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    site = argv[0] if argv else os.path.join(ROOT, "partner_site")
    changed = debate_packs.apply_all()          # onside choices made on the site (items 1 and 2)
    if changed:
        print("debate-packs: {0} onside choice(s) from the site written into checklists".format(changed))
    path = debate_packs.write(site)
    pages = debate_packs.write_pages(site)
    debate_packs.write_today(site)                 # /debate-today.json: the "today" box and badge (8A, 8C)
    debate_packs.write_today_page(site)            # the debate-day screen (8B)
    debate_packs.write_clips_page(site)            # every clip, for good (17 December 2026)
    print("debate-packs: {0} UK pack(s) -> {1} and {2} pack page(s)".format(len(debate_packs.packs()), path, len(pages)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
