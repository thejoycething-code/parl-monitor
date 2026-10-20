"""Put every page of the staff site into the shared sidebar.

    python3 tools/wrap_site.py [partner_site]

Christopher, 19 October 2026: "I need each page linked to load with the same
persistent sidebar with icons." The home page, the tracker, the MP vote page
and the 5CA build the sidebar in; the other pages (issue pages, petitions,
questions, bill timelines, other countries' votes, the 5CA sheets and
matrix, the edition and the archive) are written by many jobs, some mid-week,
so this runs over the whole site at the end of the Monday publish and again
in every deploy (.github/workflows/deploy-tracker.yml, monday-publish.yml).
Wrapping is idempotent: a page that has the sidebar is left alone.
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import home_page  # noqa: E402


def wrap_site(site_dir):
    """Returns (wrapped, already) counts."""
    from src import country_site
    country_site.use_site(site_dir)       # the country sidebars link the pages this site has
    wrapped = already = 0
    for base, _dirs, files in os.walk(site_dir):
        if os.path.relpath(base, site_dir).startswith((".vercel", "logos", "brand")):
            continue
        for name in sorted(files):
            if not name.endswith(".html"):
                continue
            path = os.path.join(base, name)
            rel = os.path.relpath(path, site_dir).replace(os.sep, "/")
            with open(path, encoding="utf-8") as handle:
                page = handle.read()
            out = home_page.wrap(page, rel)
            if out == page:
                already += 1
                continue
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(out)
            wrapped += 1
    return wrapped, already


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    site = argv[0] if argv else os.path.join(ROOT, "partner_site")
    wrapped, already = wrap_site(site)
    print("wrap-site: {0} page(s) given the sidebar, {1} already had it".format(wrapped, already))
    return 0


if __name__ == "__main__":
    sys.exit(main())
