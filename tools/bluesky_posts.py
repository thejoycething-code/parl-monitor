"""Members' Bluesky posts on our ground, for the said-versus-voted record.

    python3 tools/bluesky_posts.py                  # collect: every member's recent posts
    python3 tools/bluesky_posts.py --days 60        # a longer look back
    python3 tools/bluesky_posts.py --queue-out Q --limit 25   # for tools/session_judge.sh
    python3 tools/bluesky_posts.py --queue-in Q

Chris, 22 November 2026 ("Do A and B", then "Is there a free way of doing C?").
Bluesky's public AppView reads any account's public posts with no key and no
cost, within its terms. The handles are the members' own, from Parliament's
Members API (member_contact kind 'bluesky', tools/pull_profiles.py): never
searched for or guessed.

KEPT: a post on a tier-1 term of ours or naming a watchlist entity, as the
same-day alerts keep (never a tier-2 keyword alone), minus migration, into
member_posts with no stance. READ: the free session judge on the Mac Mini
(tools/session_judge.sh, the UK stance queue's format with this queue's own
marker) reads each post onto the -2..+2 scale. src/on_record.py then pairs
it with the member's votes. Posts never feed the 5CA.

Through src/http.py like every fetch (UA, throttle, retry, raw archive).
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]

from src import db, filter as filt, stance  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

API = "https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed"
QUEUE_MARKER = "<!-- member-posts-stance-queue v1 -->"
PLATFORM = "Bluesky"


def handle_of(value):
    """A bare handle from a contact value: a handle, an @handle or a profile URL."""
    v = (value or "").strip()
    m = re.search(r"bsky\.app/profile/([^/?#\s]+)", v)
    if m:
        v = m.group(1)
    v = v.lstrip("@").strip().strip("/")
    return v.lower() if re.match(r"^[a-z0-9.\-:]+$", v, re.I) else None


def post_url(handle, uri):
    rkey = (uri or "").rsplit("/", 1)[-1]
    return "https://bsky.app/profile/{0}/post/{1}".format(handle, rkey)


def members(conn):
    return [(mid, handle_of(v)) for mid, v in conn.execute(
        "SELECT member_id, value FROM member_contact WHERE kind = 'bluesky' ORDER BY member_id") if handle_of(v)]


def feed(client, handle, limit=50):
    url = "{0}?{1}".format(API, urllib.parse.urlencode({"actor": handle, "limit": limit,
                                                         "filter": "posts_no_replies"}))
    return client.get_json(url, "bluesky", "feed-{0}".format(handle))


def kept_posts(payload, handle, tax, wl, since):
    """[(url, posted, text, FilterResult)] the member's own posts since `since` on our ground."""
    out = []
    for item in payload.get("feed") or []:
        if item.get("reason"):                    # a repost: not the member's words
            continue
        post = item.get("post") or {}
        author = ((post.get("author") or {}).get("handle") or "").lower()
        if author and author != handle:
            continue
        rec = post.get("record") or {}
        text = " ".join((rec.get("text") or "").split())
        posted = (rec.get("createdAt") or post.get("indexedAt") or "")[:10]
        if not text or not posted or posted < since:
            continue
        r = filt.filter_item(tax, wl, text, title="")
        if not (r.tier == 1 or r.watchlist_hits):
            continue
        if set(r.issue_areas) <= set(stance.HIDDEN_AREAS):
            continue
        out.append((post_url(handle, post.get("uri")), posted, text, r))
    return out


def collect(conn, client, tax, wl, today, days=30, log=print):
    conn.execute(db.MEMBER_POSTS_SQL)
    since = (today - datetime.timedelta(days=days)).isoformat()
    added, gaps, read = 0, 0, 0
    for mid, handle in members(conn):
        try:
            payload = feed(client, handle)
        except FetchError as exc:
            gaps += 1
            log("  [gap] bluesky {0}: {1}".format(handle, getattr(exc, "cause", exc)))
            continue
        read += 1
        for url, posted, text, r in kept_posts(payload, handle, tax, wl, since):
            cur = conn.execute(
                "INSERT OR IGNORE INTO member_posts (url, member_id, platform, account, posted, text, areas, "
                "matched_terms, tier, source, first_seen) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'bluesky', ?)",
                (url, mid, PLATFORM, handle, posted, text,
                 json.dumps([a for a in r.issue_areas if a not in stance.HIDDEN_AREAS]),
                 json.dumps(r.matched_terms + r.watchlist_hits), r.tier, today.isoformat()))
            added += cur.rowcount
    conn.commit()
    log("bluesky posts: {0} account(s) read, {1} new post(s) on our ground, {2} gap(s)".format(read, added, gaps))
    return added, gaps


def pending(conn):
    conn.execute(db.MEMBER_POSTS_SQL)
    return conn.execute("SELECT url, member_id, account, posted, text, areas FROM member_posts "
                        "WHERE stance IS NULL ORDER BY posted DESC").fetchall()


def queue_out(conn, path, today, limit, log=print):
    import stance_pass  # noqa: F401  (tools/ on sys.path; its SYSTEM_PROMPT is the UK stance reading)
    import uk_stance_judge
    from src import stance_pass as sp
    rows = pending(conn)[:max(0, limit)]
    head = uk_stance_judge.HEADER.replace("# UK stance queue", "# Members' posts stance queue")
    blocks = [head.format(today=today, marker=QUEUE_MARKER, system_prompt=sp.SYSTEM_PROMPT.strip())]
    for url, mid, account, posted, text, areas in rows:
        blocks += ["### item: {0}".format(url),
                   "- kind: social media post by member {0} (@{1}), {2} | areas: {3}".format(
                       mid, account, posted, ", ".join(str(a) for a in json.loads(areas or "[]")) or "-"),
                   "- text: {0}".format(" ".join(text.split())[:1500]),
                   "STANCE: ", "WHY: ", ""]
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(blocks))
    log("bluesky posts: session queue: {0} item(s) written to {1}; {2} unread in all.".format(
        len(rows), path, len(pending(conn))))
    return len(rows)


def queue_in(conn, path, today, log=print):
    import uk_stance_judge
    results, refused, blank = uk_stance_judge.read_queue(path, QUEUE_MARKER)
    if refused and refused[0][0] == "(file)":
        log("  [gap] session queue {0} refused: {1}".format(path, refused[0][1]))
        return None
    open_urls = {r[0] for r in pending(conn)}
    good = 0
    for res in results:
        if res.ref not in open_urls:
            refused.append((res.ref, "not an unread member post"))
            continue
        conn.execute("UPDATE member_posts SET stance = ?, stance_why = ?, stance_by = ? WHERE url = ?",
                     (max(-2, min(2, int(res.stance))), res.why or "", "claude-code-session", res.ref))
        good += 1
    conn.commit()
    for ref, why in refused:
        log("  [gap] queue item refused: {0}: {1}".format(ref, why))
    # The line tools/session_judge.sh reads.
    log("session queue: {0} item(s) scored".format(good))
    log("bluesky posts: {0} read, {1} refused, {2} left blank.".format(good, len(refused), len(blank)))
    return good


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--queue-out", metavar="PATH")
    ap.add_argument("--queue-in", metavar="PATH")
    ap.add_argument("--limit", type=int, default=25)
    args = ap.parse_args(argv)
    conn = db.connect(os.path.join(ROOT, "data", "parl-monitor.db"))
    today = datetime.date.today()
    if args.queue_out:
        queue_out(conn, args.queue_out, today.isoformat(), args.limit)
        return 0
    if args.queue_in:
        return 0 if queue_in(conn, args.queue_in, today.isoformat()) is not None else 1
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    collect(conn, HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), tax, wl, today, args.days)
    return 0


if __name__ == "__main__":
    sys.exit(main())
