"""Members' X and Facebook posts on our ground, found and read one at a time.

    python3 tools/social_posts.py                    # find new links, read up to the caps
    python3 tools/social_posts.py --backfill --batch 150 --read 200
                                                     # the next 150 accounts back to 4 July 2024
    python3 tools/social_posts.py --left             # accounts not yet backfilled, links unread
    python3 tools/social_posts.py --read 0           # find only
    python3 tools/social_posts.py --status           # what the queue holds

Chris, 22 November 2026: "build the Facebook and X post-ID finder and
fetchers but we need it to do all posts even if just one at a time", then
"Free, partial" and "Approve both oEmbeds". Neither platform gives a free
listing of an account's posts, so this FINDS post links where they are
already public and READS each one by itself. Coverage is partial and every
page that shows these posts says so (src/on_record.py, COVERAGE_NOTE).

FIND (the handles are the members' own, Parliament's Members API
member_contact kinds 'x' and 'facebook', never searched for or guessed):
  * the Wayback Machine's capture index (CDX), every x.com/twitter.com
    /<handle>/status/<id> and facebook.com/<page>/posts/... link it holds;
  * each member's own website (member_contact 'website'), the post links it
    embeds or links to. robots.txt is asked first, as for every page.
Every link goes into social_seen, the queue, once.

READ, one post at a time, the newest first, capped per run so a long
backlog drains over several weeks:
  * X: X's official oEmbed API (publish.twitter.com/oembed, listed as a
    documented API by Chris's decision): the full text, the author and the
    date. A post X no longer has (404) is recorded as gone.
  * Facebook: Facebook's oEmbed returns no text, so the post's Wayback
    capture: its og:description, the opening of the post (about 300
    characters). The date is the capture's (on or after the posting): post
    IDs carry none. A capture that is Facebook's login or security wall has
    no text and is recorded so.
KEPT: as tools/bluesky_posts.py keeps (tier 1 or a watchlist entity, not
migration only), into member_posts with no stance; the free session judge
reads them with the Bluesky queue (jobs/bluesky-posts.sh). Posts never feed
the 5CA. Every request goes through src/http.py and src/robots_guard.
"""

from __future__ import annotations

import argparse
import datetime
import html
import json
import os
import re
import sys
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]

from src import db, drain, filter as filt, robots_guard, stance  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "social-posts"
CDX = "https://web.archive.org/cdx/search/cdx"
X_OEMBED = "https://publish.twitter.com/oembed"
PARLIAMENT_START = "2024-07-04"          # the general election: posts before it are not read
X_EPOCH_MS = 1288834974657
CAPS = {"X": 2500, "Facebook": 400}      # reads per run (about 2,900 a week: the backlog drains)
RECENT_DAYS = 21                         # a weekly find looks at captures this recent
NOT_HANDLES = {"intent", "share", "home", "hashtag", "search", "i", "sharer", "sharer.php", "login",
               "profile.php", "pages", "groups", "people", "watch", "events", "story.php", "permalink.php"}


# ------------------------------------------------------------------ handles

def x_handle(value):
    v = (value or "").strip()
    m = re.search(r"(?:twitter|x)\.com/(?:#!/)?@?([A-Za-z0-9_]{1,15})(?:[/?#]|$)", v)
    h = m.group(1) if m else (v.lstrip("@") if re.fullmatch(r"@?[A-Za-z0-9_]{1,15}", v) else None)
    return h if h and h.lower() not in NOT_HANDLES else None


def fb_page(value):
    m = re.search(r"facebook\.com/([A-Za-z0-9.\-]{2,80})(?:[/?#]|$)", value or "")
    return m.group(1) if m and m.group(1).lower() not in NOT_HANDLES else None


def accounts(conn):
    """{(member_id, platform): handle} from the members' official contacts."""
    out = {}
    for mid, kind, value in conn.execute(
            "SELECT member_id, kind, value FROM member_contact WHERE kind IN ('x', 'facebook') "
            "ORDER BY member_id, kind"):
        h = x_handle(value) if kind == "x" else fb_page(value)
        if h:
            out.setdefault((mid, "X" if kind == "x" else "Facebook"), h)
    return out


# ------------------------------------------------------------------ post links

def x_posted(post_id):
    """The day an X post was made, from its ID (X's IDs carry their time)."""
    ms = (int(post_id) >> 22) + X_EPOCH_MS
    return datetime.datetime.fromtimestamp(ms / 1000, datetime.timezone.utc).date().isoformat()


def x_link(url, handle=None):
    """(canonical url, post id) for an X post link, or None (optionally only `handle`'s)."""
    m = re.search(r"(?:twitter|x)\.com/([A-Za-z0-9_]{1,15})/status(?:es)?/(\d{6,20})", url or "", re.I)
    if not m or (handle and m.group(1).lower() != handle.lower()):
        return None
    return "https://x.com/{0}/status/{1}".format(m.group(1), m.group(2)), m.group(2)


def fb_link(url, page=None):
    """(canonical url, post key) for a Facebook post link, or None."""
    m = re.search(r"facebook\.com/([A-Za-z0-9.\-]{2,80})/posts/([A-Za-z0-9\-]*?)/?(pfbid[A-Za-z0-9]+|\d{8,20})(?:[/?#]|$)",
                  url or "")
    if not m or (page and m.group(1).lower() != page.lower()):
        return None
    slug = (m.group(2) + "/") if m.group(2) else ""
    return "https://www.facebook.com/{0}/posts/{1}{2}/".format(m.group(1), slug, m.group(3)), m.group(3)


def remember(conn, url, key, mid, platform, handle, via, today, capture=None, posted=None):
    cur = conn.execute("INSERT OR IGNORE INTO social_seen (url, member_id, platform, account, post_id, found_via, "
                       "found_on, capture, posted) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                       (url, mid, platform, handle, key, via, today, capture, posted))
    if not cur.rowcount and capture:
        conn.execute("UPDATE social_seen SET capture = ? WHERE url = ? AND capture IS NULL", (capture, url))
    return cur.rowcount


def cdx_rows(client, query, slug):
    text = client.get_text(CDX + "?" + urllib.parse.urlencode(query), FEED, slug) or "[]"
    rows = json.loads(text) if text.strip() else []
    return rows[1:] if rows else []


def find_archive(conn, client, accts, today, since, log=print):
    """Every post link the Wayback Machine has captured since `since`. (found, gaps)
    An account read in full back to the Parliament's start is marked in social_scan."""
    found, gaps = 0, 0
    for (mid, platform), h in sorted(accts.items()):
        failed = False
        if platform == "X":
            patterns = ["x.com/{0}/status/*".format(h), "twitter.com/{0}/status/*".format(h)]
        else:
            patterns = ["facebook.com/{0}/posts/*".format(h)]
        for pat in patterns:
            q = {"url": pat, "output": "json", "fl": "original,timestamp,statuscode", "collapse": "urlkey",
                 "from": since.replace("-", ""), "limit": 5000}
            try:
                rows = cdx_rows(client, q, "cdx-{0}-{1}".format(platform.lower(), h))
            except (FetchError, ValueError) as exc:
                gaps += 1
                failed = True
                log("  [gap] {0}: archive index {1}: {2}".format(FEED, pat, getattr(exc, "cause", exc)))
                continue
            for orig, ts, status in rows:
                if platform == "X":
                    got = x_link(orig, h)
                    if got and x_posted(got[1]) >= PARLIAMENT_START:
                        found += remember(conn, got[0], got[1], mid, "X", h, "archive", today,
                                          posted=x_posted(got[1]))
                elif status == "200":
                    got = fb_link(orig, h)
                    if got and ts[:8] >= PARLIAMENT_START.replace("-", ""):
                        found += remember(conn, got[0], got[1], mid, "Facebook", h, "archive", today,
                                          capture="{0}|{1}".format(ts, orig))
        if not failed and since <= PARLIAMENT_START:
            conn.execute("INSERT OR REPLACE INTO social_scan (platform, account, member_id, back_to, scanned_on) "
                         "VALUES (?, ?, ?, ?, ?)", (platform, h, mid, PARLIAMENT_START, today))
        conn.commit()                       # account by account: a run cut short keeps what it found
    return found, gaps


def _has(conn, table):
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (table,)).fetchone())


def not_backfilled(conn, accts):
    """The accounts whose archive index has not been read back to the Parliament's start."""
    done = {(p, a) for p, a in conn.execute("SELECT platform, account FROM social_scan WHERE back_to <= ?",
                                            (PARLIAMENT_START,))} if _has(conn, "social_scan") else set()
    return {k: h for k, h in accts.items() if (k[1], h) not in done}


def left(conn):
    """(accounts not yet backfilled, links still to read). Never writes: the loop
    asks it of the published store (tools/social_backfill_loop.sh)."""
    unread = 0 if not _has(conn, "social_seen") else conn.execute("SELECT COUNT(*) FROM social_seen WHERE fetched_on IS NULL "
                          "AND (platform = 'X' OR capture IS NOT NULL)").fetchone()[0]
    return len(not_backfilled(conn, accounts(conn))), unread


def find_websites(conn, client, accts, today, log=print):
    """The post links each member's own website shows. (found, gaps)"""
    found, gaps = 0, 0
    for mid, site in conn.execute("SELECT member_id, value FROM member_contact WHERE kind = 'website' "
                                  "ORDER BY member_id").fetchall():
        x_h, fb_h = accts.get((mid, "X")), accts.get((mid, "Facebook"))
        if not (x_h or fb_h) or not re.match(r"https?://", site or ""):
            continue
        try:
            page = client.get_text(site, FEED, "site-{0}".format(mid)) or ""
        except FetchError as exc:
            gaps += 1
            log("  [gap] {0}: website {1}: {2}".format(FEED, site, getattr(exc, "cause", exc)))
            continue
        for link in set(re.findall(r"https?://(?:www\.|m\.|mobile\.)?(?:twitter|x|facebook)\.com/[^\s\"'<>)]+", page)):
            link = html.unescape(link)
            got = x_link(link, x_h) if x_h else None
            if got and x_posted(got[1]) >= PARLIAMENT_START:
                found += remember(conn, got[0], got[1], mid, "X", x_h, "website", today, posted=x_posted(got[1]))
                continue
            got = fb_link(link, fb_h) if fb_h else None
            if got:
                found += remember(conn, got[0], got[1], mid, "Facebook", fb_h, "website", today)
    conn.commit()
    return found, gaps


# ------------------------------------------------------------------ reading

def _text(fragment):
    t = re.sub(r"<br\s*/?>", "\n", fragment or "")
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", t)).split())


def read_x(client, url, post_id):
    """(text, posted, author) from X's oEmbed; raises FetchError (404: gone)."""
    q = {"url": url, "omit_script": 1, "dnt": "true", "hide_thread": 1}
    data = client.get_json(X_OEMBED + "?" + urllib.parse.urlencode(q), FEED, "x-{0}".format(post_id))
    body = (data or {}).get("html") or ""
    p = re.search(r"<p[^>]*>(.*?)</p>", body, re.S)
    author = ((data or {}).get("author_url") or "").rstrip("/").rsplit("/", 1)[-1]
    return _text(p.group(1) if p else ""), x_posted(post_id), author


def read_facebook(client, capture):
    """(text, captured day) from the Wayback copy of a Facebook post, or (None, day) behind a wall."""
    ts, orig = capture.split("|", 1)
    page = client.get_text("https://web.archive.org/web/{0}id_/{1}".format(ts, orig), FEED, "fb-" + ts) or ""
    day = "{0}-{1}-{2}".format(ts[:4], ts[4:6], ts[6:8])
    m = (re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]*)"', page)
         or re.search(r'<meta[^>]+content="([^"]*)"[^>]+property="og:description"', page))
    text = _text(m.group(1)) if m else ""
    return (text or None), day


def keep(conn, row, text, posted, tax, wl, today):
    """Into member_posts if it is on our ground. True when kept."""
    url, mid, platform, handle = row
    r = filt.filter_item(tax, wl, text, title="")
    if not (r.tier == 1 or r.watchlist_hits) or set(r.issue_areas) <= set(stance.HIDDEN_AREAS):
        return False
    conn.execute(
        "INSERT OR IGNORE INTO member_posts (url, member_id, platform, account, posted, text, areas, "
        "matched_terms, tier, source, first_seen) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (url, mid, platform, handle, posted, text,
         json.dumps([a for a in r.issue_areas if a not in stance.HIDDEN_AREAS]),
         json.dumps(r.matched_terms + r.watchlist_hits), r.tier,
         "x-oembed" if platform == "X" else "facebook-archive", today))
    return True


REFUSED_ONCE = "refused once"     # still unread, at the back of the queue
NEWEST_FIRST = ("ORDER BY (outcome IS NOT NULL), "
                "COALESCE(posted, substr(capture, 1, 4) || '-' || substr(capture, 5, 2) || '-' || "
                "substr(capture, 7, 2)) DESC, url")


def _fetch(client, plat, url, key, capture):
    """One link's read: ('ok', text, posted, author) or ('err', FetchError)."""
    try:
        if plat == "X":
            text, posted, author = read_x(client, url, key)
        else:
            text, posted = read_facebook(client, capture)
            author = None
        return ("ok", text, posted, author)
    except FetchError as exc:
        return ("err", exc)


# FASTER BACKFILL READS (28 November 2026, Chris: "find a much quicker way of
# doing the backfill"). The loop read one X link at a time, about 0.5 s each,
# and three refusals in a row ended the pass: 600 to 800 reads, then some 8
# minutes of lane set-up, save and publish before the next pass began, about
# 0.84 links a second in all. With `workers`, that many reads are in flight
# at once (the client still spaces the starts on a host, 0.2 s apart); with
# `pauses`, three refusals in a row wait `pause_s` and carry on, up to
# `pauses` times, instead of ending the platform's reads. The weekly job
# passes neither and reads as before.
PAUSE_S = 180.0


def read_queue(conn, client, tax, wl, today, caps=None, log=print, workers=1, pauses=0,
               pause_s=PAUSE_S, sleep=None):
    """Read unread links, NEWEST FIRST (22 November 2026, Chris: recent posts
    matter most for said versus voted), up to each platform's cap.

    A post X or the archive refuses (403, 5xx, a timeout) goes to the back of
    the queue ("refused once"); refused a second time it is recorded as
    unavailable (a protected account, a capture that will not load). Three
    refusals in a row stop that platform's reads for the run: then it is the
    host refusing us, not one post, so those three (the whole run of refusals)
    are put back as they were: neither moved back nor recorded unavailable
    (28 November 2026, Chris: "yes, fix it": a day of X refusing every first
    request marked 144 readable posts unavailable). With `pauses`, the run waits `pause_s`
    and goes on instead, that many times; a host robots.txt refuses always
    stops. A read the client never sent (the host closed) leaves the link as
    it was. {platform: tally}"""
    caps = CAPS if caps is None else caps
    sleep = sleep or time.sleep
    workers = max(1, int(workers or 1))
    out = {}
    pool = None
    if workers > 1:
        from concurrent.futures import ThreadPoolExecutor
        pool = ThreadPoolExecutor(max_workers=workers)
    try:
        for platform, cap in caps.items():
            tally = {"kept": 0, "not ours": 0, "gone": 0, "no text": 0, "wrong author": 0, "unavailable": 0,
                     "gap": 0}
            rows = conn.execute(
                "SELECT url, member_id, platform, account, post_id, capture, outcome FROM social_seen "
                "WHERE platform = ? AND fetched_on IS NULL AND (? = 'X' OR capture IS NOT NULL) "
                + NEWEST_FIRST + " LIMIT ?", (platform, platform, max(0, cap))).fetchall()
            refused, left_pauses, done = 0, max(0, int(pauses or 0)), 0
            streak = []                                  # (url, outcome before, recorded unavailable)
            i = 0
            while i < len(rows):
                # THE JOB'S CLOCK (22 December 2026): the weekly hit mini_run's two-hour limit on
                # 15 and 22 December mid-read and raised a failure alert, though its reads were
                # staged. Stop short of JOB_DEADLINE (src/drain.py) and leave the rest unread.
                if drain.past_deadline():
                    log("  {0}: the job's time limit is near; {1} link(s) left unread for the next "
                        "run".format(platform, len(rows) - i))
                    break
                chunk = rows[i:i + workers]
                i += len(chunk)

                def one(r):
                    return _fetch(client, r[2], r[0], r[4], r[5])
                results = list(pool.map(one, chunk)) if pool else [one(r) for r in chunk]
                stop, hard = False, False
                for (url, mid, plat, handle, key, capture, before), res in zip(chunk, results):
                    if res[0] == "err":
                        exc = res[1]
                        if getattr(exc, "host_closed", False):
                            stop = True                   # never sent: the link stays as it was
                            continue
                        if "404" in str(getattr(exc, "cause", "")) or "Not Found" in str(exc):
                            text, posted, outcome = None, None, "gone"
                        else:
                            tally["gap"] += 1
                            refused += 1
                            log("  [gap] {0}: {1}: {2}".format(FEED, url, getattr(exc, "cause", exc)))
                            if before == REFUSED_ONCE:
                                tally["unavailable"] += 1
                                conn.execute("UPDATE social_seen SET fetched_on = ?, outcome = 'unavailable' "
                                             "WHERE url = ?", (today, url))
                            else:
                                conn.execute("UPDATE social_seen SET outcome = ? WHERE url = ?",
                                             (REFUSED_ONCE, url))
                            streak.append((url, before, before == REFUSED_ONCE))
                            if getattr(exc, "host_skipped", False) and not getattr(exc, "host_closed", False):
                                stop = hard = True        # robots.txt refuses us: no pause helps
                            elif refused >= 3:
                                stop = True
                            if stop:
                                _undo_streak(conn, streak, tally)
                                streak = []
                            continue
                    else:
                        _ok, text, posted, author = res
                        outcome = "wrong author" if plat == "X" and author and author.lower() != handle.lower() \
                            else (None if plat == "X" or text else "no text")
                    refused, streak = 0, []
                    if outcome is None:
                        outcome = "kept" if text and keep(conn, (url, mid, plat, handle), text, posted, tax, wl,
                                                          today) else "not ours"
                    tally[outcome] += 1
                    conn.execute("UPDATE social_seen SET fetched_on = ?, outcome = ?, posted = COALESCE(posted, ?) "
                                 "WHERE url = ?", (today, outcome, posted, url))
                    done += 1
                    if done % 200 == 0:
                        conn.commit()
                if not stop:
                    continue
                if hard or not left_pauses:
                    break                             # the host refuses us: the rest wait for next run
                left_pauses -= 1
                conn.commit()
                log("  {0}: {1} refused in a row; waiting {2:.0f}s and going on ({3} pause(s) left)".format(
                    platform, refused or "host closed,", pause_s, left_pauses))
                sleep(pause_s)
                refused = 0
                reopen = getattr(client, "reopen_host", None)
                if callable(reopen):
                    reopen(chunk[0][0])
                # the reads the closed host never answered go round again
                unsent = [r for r, res in zip(chunk, results)
                          if res[0] == "err" and getattr(res[1], "host_closed", False)]
                rows = rows[:i] + unsent + rows[i:]
            conn.commit()
            out[platform] = tally
    finally:
        if pool:
            pool.shutdown(wait=True)
    return out


def _undo_streak(conn, streak, tally):
    """The host refused us, not these posts: put each back as it was before
    this run of refusals (still unread, its outcome as it stood)."""
    for url, before, was_marked in streak:
        if was_marked:
            tally["unavailable"] -= 1
        conn.execute("UPDATE social_seen SET fetched_on = NULL, outcome = ? WHERE url = ?", (before, url))


def requeue_unavailable(conn, since, platform="X"):
    """Links recorded unavailable on or after `since` go back in the queue as
    refused once (28 November 2026: X refusing every first request marked
    readable posts unavailable). The number put back."""
    cur = conn.execute("UPDATE social_seen SET fetched_on = NULL, outcome = ? WHERE platform = ? "
                       "AND outcome = 'unavailable' AND fetched_on >= ?", (REFUSED_ONCE, platform, since))
    conn.commit()
    return cur.rowcount


def status(conn):
    return conn.execute("SELECT platform, COALESCE(outcome, 'unread'), COUNT(*) FROM social_seen "
                        "GROUP BY 1, 2 ORDER BY 1, 2").fetchall()


def run(conn, client, tax, wl, today, backfill=False, read=True, caps=None, batch=None, log=print,
        workers=1, pauses=0):
    """One run. With `backfill`, only the next `batch` accounts not yet read back to
    the Parliament's start (all of them when `batch` is None)."""
    conn.execute(db.SOCIAL_SEEN_SQL)
    conn.execute(db.SOCIAL_SCAN_SQL)
    conn.execute(db.MEMBER_POSTS_SQL)
    accts = accounts(conn)
    if backfill:
        todo = not_backfilled(conn, accts)
        keys = sorted(todo)[:batch] if batch else sorted(todo)
        accts = {k: todo[k] for k in keys}
        log("social posts: backfill batch of {0} account(s); {1} more after it".format(
            len(accts), len(todo) - len(accts)))
    since = PARLIAMENT_START if backfill else (
        datetime.date.fromisoformat(today) - datetime.timedelta(days=RECENT_DAYS)).isoformat()
    a_found, a_gaps = find_archive(conn, client, accts, today, since, log=log)
    w_found, w_gaps = find_websites(conn, client, accts, today, log=log)
    log("social posts: {0} account(s); {1} new link(s) from the archive, {2} from members' websites; "
        "{3} gap(s)".format(len(accts), a_found, w_found, a_gaps + w_gaps))
    tallies = read_queue(conn, client, tax, wl, today, caps, log=log, workers=workers,
                         pauses=pauses) if read else {}
    for platform, t in tallies.items():
        log("  {0}: read {1}: {2}".format(platform, sum(v for k, v in t.items() if k != "gap"),
                                          ", ".join("{0} {1}".format(v, k) for k, v in t.items() if v)))
    acc_left, unread = left(conn)
    log("social posts: {0} link(s) still to read; {1} account(s) still to backfill".format(unread, acc_left))
    return tallies


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--backfill", action="store_true", help="find links back to " + PARLIAMENT_START)
    ap.add_argument("--read", type=int, metavar="N", help="read at most N per platform this run (0: find only)")
    ap.add_argument("--read-facebook", type=int, metavar="N", help="Facebook's cap when it differs from --read")
    ap.add_argument("--batch", type=int, metavar="N", help="with --backfill: only the next N accounts")
    ap.add_argument("--workers", type=int, default=1, metavar="N",
                    help="reads in flight at once (the backfill; default 1)")
    ap.add_argument("--pauses", type=int, default=0, metavar="N",
                    help="on three refusals in a row, wait and go on, up to N times (default 0: stop)")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--requeue-unavailable", metavar="DAY",
                    help="put X links recorded unavailable on or after DAY back in the queue, then run")
    ap.add_argument("--left", action="store_true", help="print: accounts not backfilled, links unread")
    args = ap.parse_args(argv)
    path = os.path.join(ROOT, "data", "parl-monitor.db")
    if args.left:
        import sqlite3
        print("{0} {1}".format(*left(sqlite3.connect("file:{0}?mode=ro".format(path), uri=True))))
        return 0
    conn = db.connect(path)
    conn.execute(db.SOCIAL_SEEN_SQL)
    if args.status:
        for row in status(conn):
            print("{0:9} {1:13} {2}".format(*row))
        return 0
    if args.requeue_unavailable:
        datetime.date.fromisoformat(args.requeue_unavailable)
        print("social posts: {0} X link(s) recorded unavailable since {1} put back in the queue".format(
            requeue_unavailable(conn, args.requeue_unavailable), args.requeue_unavailable))
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    client = robots_guard.guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), FEED)
    caps = None if args.read is None else {p: args.read for p in CAPS}
    if caps is not None and args.read_facebook is not None:
        caps["Facebook"] = args.read_facebook
    run(conn, client, tax, wl, datetime.date.today().isoformat(), backfill=args.backfill,
        read=bool(caps is None or any(caps.values())), caps=caps, batch=args.batch,
        workers=args.workers, pauses=args.pauses)
    return 0


if __name__ == "__main__":
    sys.exit(main())
