"""Put every page of the staff site into the shared sidebar.

    python3 tools/wrap_site.py [partner_site]

Christopher, 19 October 2026: "I need each page linked to load with the same
persistent sidebar with icons." The home page, the tracker, the MP vote page
and the 5CA build the sidebar in; the other pages (issue pages, petitions,
questions, bill timelines, other countries' votes, the 5CA sheets and
matrix, the edition and the archive) are written by many jobs, some mid-week,
so this runs over the whole site at the end of the Monday publish and again
in every deploy (jobs/deploy-tracker.sh, monday-publish.yml).
Wrapping is idempotent: a page that has the sidebar is left alone.
"""

from __future__ import annotations

import hashlib
import os
import re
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



# SHARED STYLES AND SCRIPTS (10 November 2026: Chris, "Go ahead with A and C").
# A Politician Profile carried the sidebar's, the search bar's, the member
# card's and its own styles and scripts inline, some 35 kB a page and 540 MB
# over 15,600 pages, all of it the same on every page. After wrapping, each
# <style> or <script> block that is identical on at least SHARED_MIN of the
# profiles moves to one file named by its content, /assets/<hash>.css|.js,
# linked in the same place, so the cascade and the order scripts run in are
# unchanged; a block that is the page's own (its data) stays inline. The
# hash in the name means a deploy uploads a changed asset under a new name
# and the pages that use it, never a stale copy.
SHARED_DIRS = re.compile(r"(^|/)politicians/")
SHARED_MIN, SHARED_BYTES = 20, 400
ASSETS = "assets"
_BLOCK = re.compile(r"<(style|script)>(.*?)</\1>", re.S)


def _digest(text):
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


def externalise(site_dir, dirs=SHARED_DIRS, at_least=SHARED_MIN):
    """Move the blocks shared by the pages under dirs into /assets/;
    (pages changed, assets written)."""
    pages = []
    for base, _dirs, files in os.walk(site_dir):
        rel_base = os.path.relpath(base, site_dir).replace(os.sep, "/")
        if not dirs.search(rel_base + "/"):
            continue
        pages += [os.path.join(base, n) for n in sorted(files) if n.endswith(".html")]
    seen = {}
    for path in pages:
        with open(path, encoding="utf-8") as handle:
            for h in {_digest(m.group(2)) for m in _BLOCK.finditer(handle.read()) if len(m.group(2)) >= SHARED_BYTES}:
                seen[h] = seen.get(h, 0) + 1
    shared = {h for h, n in seen.items() if n >= at_least}
    if not shared:
        return 0, 0
    os.makedirs(os.path.join(site_dir, ASSETS), exist_ok=True)
    written, changed = set(), 0

    def swap(m):
        kind, body = m.group(1), m.group(2)
        if len(body) < SHARED_BYTES:
            return m.group(0)
        h = _digest(body)
        if h not in shared:
            return m.group(0)
        name = "{0}.{1}".format(h, "css" if kind == "style" else "js")
        if name not in written:
            with open(os.path.join(site_dir, ASSETS, name), "w", encoding="utf-8") as handle:
                handle.write(body)
            written.add(name)
        if kind == "style":
            return '<link rel="stylesheet" href="/{0}/{1}" data-cgo-ext>'.format(ASSETS, name)
        return '<script src="/{0}/{1}" data-cgo-ext></script>'.format(ASSETS, name)

    for path in pages:
        with open(path, encoding="utf-8") as handle:
            page = handle.read()
        out = _BLOCK.sub(swap, page)
        if out != page:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(out)
            changed += 1
    return changed, len(written)


# What the deploy uploads (21 October 2026, member profiles for every country):
# Vercel's documented limits for a CLI deployment are 15,000 source files and
# 1 GB of source on Pro (100 MB on Hobby). The member profile pages added some
# 8,800 files and 99 MB, so every wrap reports the site's size and warns well
# before the file limit. The ignore list is the CLI's defaults that apply here.
#
# SIZE ONLY (3 November 2026). Since 25 October the deploy uploads one archive
# (jobs/deploy-tracker.sh, --archive=tgz), which has no file count: 20,753
# files deployed that day, and the old 13,000-file warning fired on every wrap
# while warning about nothing. The file count is still printed; the 1 GB of
# source is the limit left, so the warning is 800 MB.
SIZE_LIMIT = 10 ** 9
WARN_BYTES = 800 * 10 ** 6
_IGNORED = (".vercel", ".git", "node_modules", "__pycache__")


def site_size(site_dir):
    """(files, bytes) the CLI would upload from site_dir."""
    files = size = 0
    for base, dirs, names in os.walk(site_dir):
        dirs[:] = [d for d in dirs if d not in _IGNORED]
        for name in names:
            if name in (".DS_Store", ".env.local") or name.endswith(".swp"):
                continue
            files += 1
            size += os.path.getsize(os.path.join(base, name))
    return files, size


def size_line(site_dir):
    files, size = site_size(site_dir)
    line = "deploy size: {0:,} file(s), {1:.1f} MB (Vercel limit {2:,.0f} MB of source on Pro)".format(
        files, size / 1e6, SIZE_LIMIT / 1e6)
    if size >= WARN_BYTES:
        # Name what is actually biggest (13 November 2026): the old fixed hint
        # blamed the profiles' vote lists, 5.7 MB in all once externalised.
        line = "[gap] " + line + ": near the limit; biggest folders: " + ", ".join(
            "{0} {1:.0f} MB".format(name, b / 1e6) for name, b in biggest_folders(site_dir))
    return line


def biggest_folders(site_dir, n=5):
    """[(top-level folder, bytes)], the n largest."""
    out = []
    for name in sorted(os.listdir(site_dir)):
        path = os.path.join(site_dir, name)
        if os.path.isdir(path) and name not in _IGNORED:
            out.append((name, site_size(path)[1]))
    return sorted(out, key=lambda x: -x[1])[:n]


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    site = argv[0] if argv else os.path.join(ROOT, "partner_site")
    wrapped, already = wrap_site(site)
    print("wrap-site: {0} page(s) given the sidebar, {1} already had it".format(wrapped, already))
    changed, assets = externalise(site)
    print("wrap-site: {0} profile page(s) link {1} shared style and script file(s) in /{2}/".format(changed, assets, ASSETS))
    print(size_line(site))
    return 0


if __name__ == "__main__":
    sys.exit(main())
