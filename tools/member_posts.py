"""Add a member's public post by hand, for the said-versus-voted record.

    python3 tools/member_posts.py add --member 4858 --url https://x.com/.../status/123 \\
        --date 2026-11-20 --reading against --text "The words of the post" [--area 2] [--by "Chris"]
    python3 tools/member_posts.py list [--member 4858]

Chris, 22 November 2026 ("Do A and B"): during a campaign a campaigner sees
a target member post something on our ground. This records it in
config/member_posts.yaml (committed, editorial, like config/vote_tracker.yaml:
never the store, so it works from any clone with a git push), and
src/on_record.py pairs it with the member's votes like any speech.

THE READING IS THE CAMPAIGNER'S: with (our side), against, or unclear (kept,
never paired). The issue area comes from the taxonomy filter on the text, or
--area when the filter finds none (a post that names no term of ours is
refused without one). Only the words the campaigner pastes are kept, with
the link: no fetching, no scraping, nothing a platform's terms forbid.
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import filter as filt  # noqa: E402

PATH = os.path.join(ROOT, "config", "member_posts.yaml")
READINGS = {"with": 2, "against": -2, "unclear": 0}
PLATFORMS = (("x.com", "X"), ("twitter.com", "X"), ("facebook.com", "Facebook"), ("fb.com", "Facebook"),
             ("instagram.com", "Instagram"), ("threads.net", "Threads"), ("threads.com", "Threads"),
             ("bsky.app", "Bluesky"), ("tiktok.com", "TikTok"), ("youtube.com", "YouTube"),
             ("linkedin.com", "LinkedIn"))
HEADER = ("# Members' public posts added by hand (tools/member_posts.py; docs: src/on_record.py).\n"
          "# Editorial: the reading is the campaigner's. Paired with the member's votes, never fed to the 5CA.\n")


def platform_of(url):
    host = re.sub(r"^https?://(www\.|m\.|mobile\.)?", "", (url or "").lower()).split("/")[0]
    for dom, name in PLATFORMS:
        if host == dom or host.endswith("." + dom):
            return name
    return None


def load(path=PATH):
    import yaml
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as handle:
        return (yaml.safe_load(handle) or {}).get("posts") or []


def save(posts, path=PATH):
    import yaml
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(HEADER)
        yaml.safe_dump({"posts": posts}, handle, allow_unicode=True, sort_keys=False, width=100)


def member_name(conn, member_id):
    if conn is None:
        return None
    row = conn.execute("SELECT name FROM members WHERE id = ?", (member_id,)).fetchone()
    return row[0] if row else None


def make_entry(member_id, url, date, reading, text, areas=None, by=None, conn=None, tax=None, wl=None):
    """The entry to store, or raise ValueError saying why not."""
    if reading not in READINGS:
        raise ValueError("--reading must be one of: " + ", ".join(READINGS))
    platform = platform_of(url)
    if not platform:
        raise ValueError("not a recognised social media link: " + url)
    datetime.date.fromisoformat(date)
    text = " ".join((text or "").split())
    if not text:
        raise ValueError("--text: paste the words of the post")
    found = filt.filter_item(tax, wl, text) if tax is not None else None
    got = sorted(set(areas or []) | set(found.issue_areas if found and found.matched() else []))
    if not got:
        raise ValueError("no issue area: the post names no term of ours; give --area N")
    if 11 in got and len(got) == 1:
        raise ValueError("area 11 (migration) is collated, never campaigned")
    name = member_name(conn, member_id)
    if conn is not None and name is None:
        raise ValueError("member {0} is not in the store's members table".format(member_id))
    return {"url": url, "member_id": int(member_id), "member": name, "platform": platform,
            "posted": date, "reading": reading, "areas": got,
            "matched": (found.matched_terms + found.watchlist_hits)[:6] if found and found.matched() else [],
            "text": text, "added_by": by or os.environ.get("USER") or "",
            "added": datetime.date.today().isoformat()}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("--member", type=int, required=True, help="Members API id")
    a.add_argument("--url", required=True)
    a.add_argument("--date", required=True, help="YYYY-MM-DD the post was made")
    a.add_argument("--reading", required=True, choices=sorted(READINGS))
    a.add_argument("--text", required=True)
    a.add_argument("--area", type=int, action="append", default=[])
    a.add_argument("--by")
    lst = sub.add_parser("list")
    lst.add_argument("--member", type=int)
    args = ap.parse_args(argv)

    posts = load()
    if args.cmd == "list":
        for p in posts:
            if args.member and p.get("member_id") != args.member:
                continue
            print("{0} {1} {2} ({3}) {4}: {5}".format(p.get("posted"), p.get("member") or p.get("member_id"),
                                                      p.get("platform"), p.get("reading"), p.get("url"),
                                                      (p.get("text") or "")[:80]))
        return 0
    if any(p.get("url") == args.url for p in posts):
        print("already recorded: " + args.url)
        return 0
    store = os.path.join(ROOT, "data", "parl-monitor.db")
    conn = sqlite3.connect("file:{0}?mode=ro".format(store), uri=True) if os.path.exists(store) else None
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    try:
        entry = make_entry(args.member, args.url, args.date, args.reading, args.text, args.area, args.by,
                           conn, tax, wl)
    except ValueError as exc:
        ap.error(str(exc))
    posts.append(entry)
    save(posts)
    print("recorded {0}'s {1} post of {2} ({3}, areas {4}) in config/member_posts.yaml; commit and push it".format(
        entry["member"] or entry["member_id"], entry["platform"], entry["posted"], entry["reading"], entry["areas"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
