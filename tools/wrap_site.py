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
import json
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import home_page  # noqa: E402


# ONE READ A PAGE (28 November 2026, Chris: "Do all 5" of the deploy
# speed-ups). A wrap run's passes (member links, data inline, sidebar,
# shared blocks, menus, data) each opened all 32,000 pages again: 208,000
# reads, 70 of the step's 168 seconds. During main() a page is read once and
# kept; every write still goes straight to disk and updates the kept copy, so
# each pass sees exactly what it saw before. Pages over PAGE_CACHE_CHARS are
# read from disk each time (the 12 MB vote pages), to keep memory in bounds.
PAGE_CACHE_CHARS = 2_000_000
_PAGES = None


def _read(path):
    key = os.path.abspath(path) if _PAGES is not None else None
    if key is not None and key in _PAGES:
        return _PAGES[key]
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    if key is not None and len(text) <= PAGE_CACHE_CHARS:
        _PAGES[key] = text
    return text


def _write(path, text):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    if _PAGES is not None:
        key = os.path.abspath(path)
        if len(text) <= PAGE_CACHE_CHARS:
            _PAGES[key] = text
        else:
            _PAGES.pop(key, None)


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
            page = _read(path)
            out = home_page.wrap(expand_nav(page, site_dir), rel)
            if out == page:
                already += 1
                continue
            _write(path, out)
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


# THE WHOLE SITE (19 November 2026, Chris: "Find ways of slimming the whole
# thing down if possible"). The same sidebar, search-bar and page styles and
# scripts were still inline in every other generated page: about 165 MB of
# the 925 MB deploy (the sidebar's styles in 5,367 pages, its script in 5,404,
# the profile sheet in 3,171 more). Every page the deploy GENERATES now
# shares them too. A page committed to git keeps its blocks inline: it can be
# deployed from a fresh clone (GitHub's fallback) where /assets/ is not
# there yet, and a committed link to an asset nobody rebuilds would break it.
# /assets/ is never emptied, so a generated page left from an earlier deploy
# keeps the asset it links.
def tracked(site_dir):
    """The set of absolute paths under site_dir that git tracks, or None when
    git cannot say (then only the profile folders are shared, as before)."""
    import subprocess
    # Real paths on both sides (19 November 2026): on the Mini the runner's
    # folders are symlinks to the SSD, and macOS's temporary folder is
    # /var -> /private/var, so git's top level and the site's own path
    # differed, ls-files refused the path, and nothing was shared.
    site_dir = os.path.realpath(site_dir)
    try:
        top = subprocess.run(["git", "-C", site_dir, "rev-parse", "--show-toplevel"], capture_output=True,
                             text=True, timeout=60, check=True).stdout.strip()
        out = subprocess.run(["git", "-C", top, "ls-files", "-z", "--", os.path.relpath(site_dir, top)],
                             capture_output=True, text=True, timeout=120, check=True).stdout
    except Exception:                                       # noqa: BLE001
        return None
    top = os.path.realpath(top)
    return {os.path.normpath(os.path.join(top, p)) for p in out.split("\0") if p}


def _pages(site_dir, dirs=SHARED_DIRS, keep_inline=None):
    """The pages whose shared blocks may move: every page but keep_inline's,
    or with keep_inline None the pages under dirs."""
    pages = []
    whole = keep_inline is not None
    for base, _dirs, files in os.walk(site_dir):
        rel_base = os.path.relpath(base, site_dir).replace(os.sep, "/")
        if rel_base.split("/")[0] in _IGNORED or rel_base.startswith(ASSETS):
            continue
        if not whole and not dirs.search(rel_base + "/"):
            continue
        for n in sorted(files):
            path = os.path.join(base, n)
            if n.endswith(".html") and not (whole and os.path.realpath(path) in keep_inline):
                pages.append(path)
    return pages


def externalise(site_dir, dirs=SHARED_DIRS, at_least=SHARED_MIN, keep_inline=None):
    """Move the blocks shared by the site's pages into /assets/; (pages
    changed, assets written). keep_inline: the paths whose blocks stay inline
    (git's tracked pages; None: share only the pages under dirs)."""
    pages = _pages(site_dir, dirs, keep_inline)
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
        page = _read(path)
        out = _BLOCK.sub(swap, page)
        if out != page:
            _write(path, out)
            changed += 1
    return changed, len(written)


# THE SIDEBAR'S MENU (19 November 2026, Chris chose it on the slimming card).
# After the shared styles and scripts, the biggest repeat left was the
# sidebar's own markup: about 5 kB of links in some 23,000 pages, 118 MB. On
# every generated page the <nav> becomes one line that loads it,
# <script src="/assets/<hash>.js" data-cgo-nav>, a file that writes the same
# <nav> in place as the page parses (document.write from a same-origin,
# parser-blocking script: the old member profiles' members/shell.js has drawn
# their sidebar this way since 21 October 2026, with no flash). The menu
# differs only by edition and by which link is lit, so a few hundred files
# serve every page, and the browser caches each. Committed pages keep theirs
# inline, as with the styles. The next wrap puts the <nav> back first
# (expand_nav), so the sidebar is refreshed as before, then shares it again.
_NAV_TAG = re.compile(r'<script src="/{0}/([0-9a-f]{{12}})\.js" data-cgo-nav></script>'.format(ASSETS))
_NAV_JS = "document.write({0});\n"


def expand_nav(page, site_dir):
    """A page whose <nav> was shared (share_nav) with the <nav> back inline;
    other pages as they are."""
    def back(m):
        try:
            with open(os.path.join(site_dir, ASSETS, m.group(1) + ".js"), encoding="utf-8") as handle:
                js = handle.read()
            return json.loads(js[len("document.write("):js.rindex(")")])
        except (OSError, ValueError):
            return m.group(0)
    return _NAV_TAG.sub(back, page) if "data-cgo-nav" in page else page


def share_nav(site_dir, keep_inline, at_least=5):
    """Each generated page's sidebar <nav> to a shared /assets/<hash>.js;
    (pages changed, files written). A <nav> on fewer than at_least pages stays."""
    from src import home_page
    pages, seen = _pages(site_dir, keep_inline=keep_inline), {}
    for path in pages:
        with open(path, encoding="utf-8") as handle:
            m = home_page._NAV.search(handle.read())
        if m:
            seen[_digest(m.group(0))] = seen.get(_digest(m.group(0)), 0) + 1
    shared = {h for h, n in seen.items() if n >= at_least}
    if not shared:
        return 0, 0
    os.makedirs(os.path.join(site_dir, ASSETS), exist_ok=True)
    written, changed = set(), 0
    for path in pages:
        page = _read(path)
        m = home_page._NAV.search(page)
        h = _digest(m.group(0)) if m else None
        if h not in shared:
            continue
        if h not in written:
            with open(os.path.join(site_dir, ASSETS, h + ".js"), "w", encoding="utf-8") as handle:
                handle.write(_NAV_JS.format(json.dumps(m.group(0), ensure_ascii=False)))
            written.add(h)
        _write(path, page[:m.start()] + '<script src="/{0}/{1}.js" data-cgo-nav></script>'.format(ASSETS, h)
                         + page[m.end():])
        changed += 1
    return changed, len(written)


# THE VOTE PAGES' DATA (19 November 2026, Chris: "do all four"). A vote page
# carries its whole record in one inline script: us-votes.html 12 MB, br 3.5,
# eu 2.6, pl 2.4. Every inline <script> of at least DATA_BYTES moves, in the
# deploy's copy, to /assets/<hash>.js (a classic script, so it runs exactly
# as inline), and the browser can cache it. Committed pages included: after
# the upload, jobs/deploy-tracker.sh runs `wrap_site.py --inline-data`, which
# puts each block back (inline_data), so what the deploy commits is the page
# as built, whole, and a fresh clone still works on its own.
DATA_BYTES = 200 * 1000
_DATA_TAG = re.compile(r'<script src="/{0}/([0-9a-f]{{12}})\.js" data-cgo-data></script>'.format(ASSETS))
_BIG = re.compile(r"<script>(.*?)</script>", re.S)


def inline_data(site_dir, paths=None):
    """Put every block share_data moved back into its page; pages changed."""
    changed = 0
    for path in paths or _all_pages(site_dir):
        page = _read(path)
        if "data-cgo-data" not in page:
            continue

        def back(m):
            try:
                with open(os.path.join(site_dir, ASSETS, m.group(1) + ".js"), encoding="utf-8") as h:
                    return "<script>" + h.read() + "</script>"
            except OSError:
                return m.group(0)
        out = _DATA_TAG.sub(back, page)
        if out != page:
            _write(path, out)
            changed += 1
    return changed


def share_data(site_dir, at_least=DATA_BYTES):
    """Each inline script of at least at_least bytes to /assets/<hash>.js;
    (pages changed, bytes moved)."""
    os.makedirs(os.path.join(site_dir, ASSETS), exist_ok=True)
    changed = moved = 0
    for path in _all_pages(site_dir):
        if os.path.getsize(path) < at_least:
            continue
        page = _read(path)
        count = [0]

        def swap(m):
            body = m.group(1)
            if len(body.encode("utf-8")) < at_least:
                return m.group(0)
            h = _digest(body)
            target = os.path.join(site_dir, ASSETS, h + ".js")
            if not os.path.exists(target):
                with open(target, "w", encoding="utf-8") as out:
                    out.write(body)
            count[0] += len(body.encode("utf-8"))
            return '<script src="/{0}/{1}.js" data-cgo-data></script>'.format(ASSETS, h)
        out = _BIG.sub(swap, page)
        if out != page:
            _write(path, out)
            changed += 1
            moved += count[0]
    return changed, moved


def _all_pages(site_dir):
    out = []
    for base, dirs, names in os.walk(site_dir):
        dirs[:] = [d for d in dirs if d not in _IGNORED and d != ASSETS]
        out += [os.path.join(base, n) for n in sorted(names) if n.endswith(".html")]
    return out


# THE OLD MEMBER PAGES' LINKS (19 November 2026, Chris: "remove old pages
# entirely and fix all links"). make_politicians retires the old
# /<edition>/members/ page of every member with a Politician Profile and
# writes where each went (src/country_pages.MOVED_FILE). Every page of the
# site, committed ones too, then has each link to a retired page pointed at
# the profile; a link to one with no profile (a member the vote pages never
# recorded) becomes plain text, and the same address inside a page's data
# (a vote card's profile link) is pointed there or emptied.
_MEMBER_URL = re.compile(r"/[a-z]{2,6}/members/[\w.%/-]+?\.html")
_MEMBER_A = re.compile(r'<a\b[^>]*?href="(/[a-z]{2,6}/members/[\w.%/-]+?\.html)(#[^"]*)?"[^>]*>(.*?)</a>', re.S)


def fix_member_links(site_dir):
    """Pages changed (see above); 0 when nothing was retired."""
    from src import country_pages
    try:
        with open(os.path.join(site_dir, country_pages.MOVED_FILE), encoding="utf-8") as handle:
            got = json.load(handle)
    except (OSError, ValueError):
        return 0
    moved, gone = got.get("moved") or {}, set(got.get("gone") or ())
    if not gone:
        return 0

    def anchor(m):
        url = m.group(1)
        if url not in gone:
            return m.group(0)
        if url in moved:
            return m.group(0).replace(url + (m.group(2) or ""), moved[url], 1)
        return m.group(3)

    def bare(m):
        url = m.group(0)
        return moved.get(url, "") if url in gone else url
    changed = 0
    for base, dirs, names in os.walk(site_dir):
        dirs[:] = [d for d in dirs if d not in _IGNORED and d != ASSETS]
        for name in names:
            if not name.endswith(".html"):
                continue
            path = os.path.join(base, name)
            page = _read(path)
            if "/members/" not in page:
                continue
            out = _MEMBER_URL.sub(bare, _MEMBER_A.sub(anchor, page))
            if out != page:
                _write(path, out)
                changed += 1
    return changed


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
#
# MEASURED HERE ONLY (23 November 2026). tools/member_photos.py pack printed
# this line too, before the slimming above, and called the site 2,022 MB "near
# the limit" while 738 MB went up; it no longer does. The measure stays the
# uncompressed source, the cautious reading: Vercel's limits page (updated
# 16 September 2026) still says 1 GB of source for a CLI deploy on Pro without
# saying compressed or not, though its changelog of 17 June 2026 says the
# CLI-specific limits were removed, and the archive itself was 136 MB.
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


# THE COMMITTED PAGES TOO, IN THE DEPLOY'S COPY ONLY (27 November 2026,
# Chris: "move the shared styles and scripts into shared files"). The 4,228
# pages git tracks are 288 MB of the upload and kept their shared blocks
# inline (116 MB of styles and scripts, 25 MB of sidebar menus), so a fresh
# clone works on its own. The deploy now shares them as well, after saving
# each one exactly as built (stash_dir), and puts every saved page back once
# the upload is done (restore_committed), so what the deploy commits is the
# page as built, byte for byte. Some committed archive pages already link
# /assets/; a saved copy, not a re-inlining, is what makes the restore exact.
def share_committed(site_dir, keep, stash_dir):
    """(committed pages changed, asset files written, menus shared); each
    changed page's previous bytes are under stash_dir at its site path."""
    if not keep:
        return 0, 0, 0
    pages = [p for p in _all_pages(site_dir) if os.path.realpath(p) in keep]
    before = {}
    for path in pages:
        with open(path, "rb") as handle:
            before[path] = handle.read()
    _, assets = externalise(site_dir, keep_inline=set())
    _, navs = share_nav(site_dir, set())
    changed = 0
    for path in pages:
        with open(path, "rb") as handle:
            if handle.read() == before[path]:
                continue
        dest = os.path.join(stash_dir, os.path.relpath(path, site_dir))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "wb") as handle:
            handle.write(before[path])
        changed += 1
    return changed, assets, navs


def restore_committed(site_dir, stash_dir):
    """Every page share_committed saved, back as it was; pages restored."""
    restored = 0
    for base, _dirs, names in os.walk(stash_dir):
        for name in names:
            src = os.path.join(base, name)
            dest = os.path.join(site_dir, os.path.relpath(src, stash_dir))
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copyfile(src, dest)
            restored += 1
    return restored


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "--restore-committed":
        site, stash = argv[1], argv[2]
        print("wrap-site: {0} committed page(s) back as built".format(restore_committed(site, stash)))
        return 0
    if argv and argv[0] == "--inline-data":
        site = argv[1] if len(argv) > 1 else os.path.join(ROOT, "partner_site")
        print("wrap-site: {0} page(s) have their data inline again".format(inline_data(site)))
        return 0
    stash = None
    if "--share-committed" in argv:
        i = argv.index("--share-committed")
        stash = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    site = argv[0] if argv else os.path.join(ROOT, "partner_site")
    global _PAGES
    _PAGES = {}
    try:
        return _wrap_all(site, stash)
    finally:
        _PAGES = None


def _wrap_all(site, stash):
    fixed = fix_member_links(site)
    if fixed:
        print("wrap-site: {0} page(s) had links to retired member pages pointed at the Politician Profiles".format(fixed))
    inline_data(site)                   # a page left from an earlier run, whole again before it is wrapped
    wrapped, already = wrap_site(site)
    print("wrap-site: {0} page(s) given the sidebar, {1} already had it".format(wrapped, already))
    keep = tracked(site)
    changed, assets = externalise(site, keep_inline=keep)
    print("wrap-site: {0} {1} page(s) link {2} shared style and script file(s) in /{3}/{4}".format(
        changed, "generated" if keep is not None else "profile", assets, ASSETS,
        " (pages committed to git keep theirs inline)" if keep is not None else ""))
    if keep is not None:
        changed, navs = share_nav(site, keep)
        print("wrap-site: {0} generated page(s) load the sidebar's menu from {1} shared file(s) in /{2}/".format(
            changed, navs, ASSETS))
    pages, moved = share_data(site)
    print("wrap-site: {0} page(s) load their data from /{1}/ ({2:.1f} MB)".format(pages, ASSETS, moved / 1e6))
    if stash and keep:
        changed, assets, navs = share_committed(site, keep, stash)
        print("wrap-site: {0} committed page(s) share their styles, scripts and menus in this copy "
              "({1} style/script and {2} menu file(s)); saved in {3} to go back after the upload".format(
                  changed, assets, navs, stash))
    print(size_line(site))
    return 0


if __name__ == "__main__":
    sys.exit(main())
