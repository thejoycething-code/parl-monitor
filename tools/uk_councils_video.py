"""UK council meetings on camera: find each meeting's recording, time its moments, read what was said.

    python3 tools/uk_councils_video.py                 # after the daily pull: meetings of the last 21 days
    python3 tools/uk_councils_video.py --days 60 --only kirklees,kent
    python3 tools/uk_councils_video.py --no-captions   # links and Public-i times only (no yt-dlp here)

22 December 2026 (council video first, "for named speakers and clips"). Runs on the Mac Mini after
tools/uk_councils_pull.py, for meetings it has read that were webcast or have moments on our ground:

  1. The recording. The Modern.gov meeting page names it (its media player list: YouTube, Vimeo, Public-i...)
     and, for Public-i councils, links every agenda item to its place in the webcast. Some hosted Modern.gov
     sites (*.moderngov.co.uk) answer 403 to their HTML pages though their web service answers: for those, and
     wherever the page names nothing, the council's YouTube channel (config/uk_councils.yaml `youtube`) is
     listed and the video whose title carries the meeting's date and a word of the committee's name is taken.
  2. Times. A minutes moment gets the Public-i start of its agenda item, or on YouTube the second at which one
     of its matched terms is first heard in the automatic captions.
  3. What was said. Each ~40 seconds of a YouTube meeting's captions goes through the issue filter; a passage
     on our ground is a moment of its own (source_kind video_captions) with its start second, and its speaker
     when the chair named "Councillor <surname>" in the three minutes before and one attendee has that surname.

Writes uk_council_videos (one row per recording read) and uk_council_moments. Exit 0, or 3 when a council
failed (gaps rows, feed 'uk-councils').
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.ingest import uk_councils as ukc  # noqa: E402
import uk_councils_pull as pull  # noqa: E402

FEED = "uk-councils"
SPOKEN_PER_MEETING = 5
_ORD = {1: "st", 2: "nd", 3: "rd", 21: "st", 22: "nd", 23: "rd", 31: "st"}
_GENERIC = {"committee", "sub", "board", "panel", "meeting", "the", "and", "of", "for", "&", "-", "special",
            "extraordinary", "annual", "ordinary"}


def day_forms(day):
    """The ways council channels date a meeting: "23 September 2026", "23rd September 2026", "23/09/2026",
    "23.09.26", "2026-09-23"."""
    from src import es_youtube as ey
    month = day.strftime("%B")
    nth = "%d%s" % (day.day, _ORD.get(day.day, "th"))
    return ey.uk_date_forms(day) | {"%s %s %d" % (nth, m, day.year) for m in (month, month[:3])} | {
        day.strftime("%d.%m.%y"), day.strftime("%d/%m/%y"), "%d/%d/%d" % (day.day, day.month, day.year)}


def title_matches(title, day, committee):
    t = " ".join((title or "").split())
    if not any(re.search(r"(?<![\d/.-])%s(?![\d]|[/.-]\d)" % re.escape(f), t, re.I) for f in day_forms(day)):
        return False
    words = [w for w in re.findall(r"[a-z]+", (committee or "").lower()) if w not in _GENERIC and len(w) > 2]
    return not words or any(re.search(r"\b%s" % re.escape(w), t, re.I) for w in words)


def channel_listing(url, depth=120):
    """[(id, title)] of a channel's newest live streams and uploads, by its own URL (@handle, /user/, /channel/);
    or of a playlist (".../playlist?list=", Devon's council and committee recordings); or of several (a list)."""
    from src import es_youtube as ey
    if isinstance(url, (list, tuple)):
        return [hit for one in url for hit in channel_listing(one, depth)]
    if "list=" in url:
        try:
            text = ey._run(["--flat-playlist", "-I", "1:%d" % depth, "--print", "%(id)s\t%(title)s", url], lang="en")
        except OSError:
            return []
        return [tuple(line.split("\t", 1)) for line in text.splitlines() if "\t" in line]
    base = re.sub(r"/(?:videos|streams|featured)?/?$", "", url.split("?")[0])
    out = []
    for tab in ("streams", "videos"):
        try:
            text = ey._run(["--flat-playlist", "-I", "1:%d" % depth, "--print", "%(id)s\t%(title)s",
                            "%s/%s" % (base, tab)], lang="en")
        except OSError:
            continue
        out += [tuple(line.split("\t", 1)) for line in text.splitlines() if "\t" in line]
    return out


def same_day(video_id, dated, slack=3):
    """Was the video streamed or posted within `slack` days after the meeting (or the day before)?"""
    from src import es_youtube as ey
    try:
        day, _secs = ey.video_facts(video_id, lang="en")
    except (OSError, ValueError):
        return False
    if day is None:
        return False
    delta = (day - datetime.date.fromisoformat(dated)).days
    return -1 <= delta <= slack


def wanted_meetings(conn, since, only=None, moments_only=False, retry_none=False):
    """Meetings to look at, newest first. moments_only keeps those with moments on our ground (the history
    backfill: a recording matters most where there is something to time). retry_none looks again at meetings
    where no recording was found (after a council's YouTube channel is added to config/uk_councils_overrides.yaml)."""
    rows = conn.execute(
        "SELECT m.council, m.meeting_id, m.committee_id, m.committee, m.dated, m.webcast, m.url, m.moments "
        "FROM uk_council_meetings m WHERE m.dated >= ? AND m.minutes_published = 1 "
        "AND (m.webcast = 1 OR m.moments > 0) AND NOT EXISTS (SELECT 1 FROM uk_council_videos v "
        "WHERE v.council = m.council AND v.meeting_id = m.meeting_id" + (" AND v.kind != 'none'" if retry_none else "")
        + ") ORDER BY m.dated DESC",
        (since,)).fetchall()
    return [r for r in rows if (not only or r[0] in only) and (not moments_only or (r[7] or 0) > 0)]


def minutes_moments(conn, council, meeting_id):
    return conn.execute("SELECT moment_id, matched_terms FROM uk_council_moments WHERE council=? AND "
                        "meeting_id=? AND source_kind='minutes'", (council, meeting_id)).fetchall()


def spoken(council, meeting, ref, video_url, words, attendees, tax, wl):
    """Moment rows for the passages of a meeting's captions on our ground."""
    picked = []
    for start, end, text in ukc.spoken_windows(words):
        res = filt.filter_item(tax, wl, text, title="")
        if res.issue_areas and (res.tier == 1 or res.watchlist_hits):
            picked.append((start, text, res))
    picked.sort(key=lambda p: (-len(p[2].matched_terms + p[2].watchlist_hits), p[0]))
    out = []
    for start, text, res in sorted(picked[:SPOKEN_PER_MEETING], key=lambda p: p[0]):
        who = ukc.heard_speaker(words, start, attendees)
        name = re.sub(r"^(?:Councillor|Cllr\.?|County Councillor)\s+", "", who.name) if who else None
        terms = []
        for t in list(res.matched_terms) + list(res.watchlist_hits):
            if t not in terms:
                terms.append(t)
        sec = int(start)
        out.append(dict(
            moment_id="ukc:{0}:{1}:v{2}".format(council["slug"], ref["meeting_id"], sec),
            council=council["slug"], council_name=council["name"], body=ref["committee"],
            meeting_id=ref["meeting_id"], meeting_date=ref["dated"], item_title=None,
            source_kind="video_captions", source_url=ref["url"],
            speaker=("Councillor " + name) if name else None, party=(who.party or None) if who else None,
            role=(who.role or None) if who else None, quote=ukc.quote_of(text),
            areas=json.dumps(sorted(res.issue_areas)), matched_terms=json.dumps(terms),
            video_url=video_url, start_seconds=sec))
    return out


def save_video(conn, council, meeting_id, media, words, note, now):
    if media:
        # a recording found on a second look replaces the first look's "none"
        conn.execute("DELETE FROM uk_council_videos WHERE council = ? AND meeting_id = ? AND kind = 'none'",
                     (council, meeting_id))
    conn.execute(
        "INSERT INTO uk_council_videos (council, meeting_id, kind, url, video_id, caption_words, note, read_at) "
        "VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(council, meeting_id, url) DO UPDATE SET kind=excluded.kind, "
        "video_id=excluded.video_id, caption_words=excluded.caption_words, note=excluded.note, "
        "read_at=excluded.read_at",
        (council, meeting_id, media.kind if media else "none", media.url if media else "",
         (media.video_id or None) if media else None, words, note, now))


def do_meeting(conn, client, council, row, tax, wl, captions, folder, listings, now):
    slug, mid, cid, committee, dated, webcast, url, _n = row
    ref = dict(meeting_id=mid, committee=committee, dated=dated, url=url)
    found, bounces, note = [], {}, ""
    try:
        found, bounces = ukc.parse_media(client.get_text(url, FEED, "{0}-page-m{1}".format(slug, mid),
                                                         archive=False))
    except FetchError as exc:
        note = "page refused" if "403" in str(exc) else "page unreadable"
    media = next((m for m in found if m.kind == "youtube"), None) or (found[0] if found else None)
    if media is not None and media.kind == "youtube" and captions and not same_day(media.video_id, dated):
        # a page can still list an earlier meeting's recording (Portsmouth, 22 December 2026: one video on
        # two meetings' pages): a YouTube video is taken only when it was streamed or posted within days
        note = "page's video is from another day"
        media = next((m for m in found if m.kind != "youtube"), None)
    if media is None and council.get("youtube") and captions:
        if slug not in listings:
            listings[slug] = channel_listing(council["youtube"])
        day = datetime.date.fromisoformat(dated)
        hits = [(i, t) for i, t in listings[slug] if title_matches(t, day, committee)]
        if len(hits) == 1 or (hits and len({t for _i, t in hits}) == 1):
            media = ukc.Media("youtube", "https://www.youtube.com/watch?v=" + hits[0][0], hits[0][1], hits[0][0])
            note = (note + "; " if note else "") + "found on the council's channel"
    timed = 0
    for moment_id, terms in minutes_moments(conn, slug, mid):
        item = int(moment_id.split(":")[3]) if moment_id.count(":") >= 4 else None
        if item in bounces:
            try:
                where, sec = ukc.public_i_start(client.get_text(bounces[item], FEED,
                                                                "{0}-pi-{1}".format(slug, item), archive=False))
            except FetchError:
                where, sec = None, None
            conn.execute("UPDATE uk_council_moments SET video_url=?, start_seconds=? WHERE moment_id=?",
                         ((where + "/start_time/%d" % (sec * 1000)) if where else bounces[item], sec, moment_id))
            timed += sec is not None
    words = []
    if media is not None and media.kind == "youtube" and captions:
        from src import es_youtube as ey
        try:
            words = ey.captions(media.video_id, "en", folder)
        except OSError as exc:
            note = (note + "; " if note else "") + "captions: " + str(exc)[:120]
        if words:
            watch = "https://www.youtube.com/watch?v=" + media.video_id
            for moment_id, terms in minutes_moments(conn, slug, mid):
                at = ukc.first_heard(words, json.loads(terms or "[]"))
                conn.execute("UPDATE uk_council_moments SET video_url=?, start_seconds=? WHERE moment_id=?",
                             (watch, int(at) if at is not None else None, moment_id))
                timed += at is not None
            try:
                meeting = ukc.parse_meeting(client.get_text(ukc.meeting_url(council["base"], mid), FEED,
                                                            "{0}-m{1}".format(slug, mid)))
            except FetchError:
                meeting = None
            rows = spoken(council, meeting, ref, watch, words, meeting.attendees if meeting else [], tax, wl)
            pull.save(conn, [], rows, now)
    elif media is not None:
        for moment_id, _t in minutes_moments(conn, slug, mid):
            conn.execute("UPDATE uk_council_moments SET video_url=COALESCE(video_url, ?) WHERE moment_id=?",
                         (media.url, moment_id))
    save_video(conn, slug, mid, media, len(words), note or None, now)
    conn.commit()
    return media, len(words), timed


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--days", type=int, default=21)
    ap.add_argument("--only", help="comma list of council slugs")
    ap.add_argument("--no-captions", action="store_true", help="no yt-dlp: links and Public-i times only")
    ap.add_argument("--limit", type=int, default=400, help="meetings per run")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--gaps-ok", action="store_true")
    ap.add_argument("--from", dest="since", help="YYYY-MM-DD: meetings from this date (in place of --days)")
    ap.add_argument("--moments-only", action="store_true", help="only meetings with moments on our ground")
    ap.add_argument("--retry-none", action="store_true", help="look again where no recording was found")
    ap.add_argument("--budget-seconds", type=int, default=0,
                    help="stop taking new meetings after this long (0: no limit); the next run carries on")
    args = ap.parse_args(argv)
    councils = {c["slug"]: c for c in pull.load_councils()}
    only = set(args.only.split(",")) if args.only else None
    conn = db.init_db(db.connect(args.db))
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    client = HttpClient(os.path.join(ROOT, "data", "raw"))
    since = args.since or (datetime.date.today() - datetime.timedelta(days=args.days)).isoformat()
    rows = [r for r in wanted_meetings(conn, since, only, args.moments_only, args.retry_none) if r[0] in councils][:args.limit]
    stop_at = time.monotonic() + args.budget_seconds if args.budget_seconds else None
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print("uk-councils video: {0} meeting(s) to look at".format(len(rows)))
    stats = dict(meetings=0, youtube=0, publici=0, other=0, none=0, captioned=0, timed=0, spoken=0)
    gaps, listings = [], {}
    before = conn.execute("SELECT COUNT(*) FROM uk_council_moments WHERE source_kind='video_captions'").fetchone()[0]
    with tempfile.TemporaryDirectory() as folder:
        for row in rows:
            if stop_at and time.monotonic() > stop_at:
                print("  [gap] uk-councils video: stopped at its {0} s budget; the next run carries on"
                      .format(args.budget_seconds))
                break
            try:
                media, words, timed = do_meeting(conn, client, councils[row[0]], row, tax, wl,
                                                 not args.no_captions, folder, listings, now)
            except Exception as exc:  # one meeting's surprise must not stop the rest
                gaps.append("{0} meeting {1} video: {2!r}".format(row[0], row[1], exc)[:400])
                continue
            stats["meetings"] += 1
            kind = media.kind if media else "none"
            stats["youtube" if kind == "youtube" else "publici" if kind == "public-i" else
                  "none" if kind == "none" else "other"] += 1
            stats["captioned"] += words > 0
            stats["timed"] += timed
    stats["spoken"] = conn.execute("SELECT COUNT(*) FROM uk_council_moments WHERE source_kind='video_captions'"
                                   ).fetchone()[0] - before
    if gaps:
        db.record_gaps(conn, FEED, gaps)
        for g in gaps[:20]:
            print("  [gap] " + g)
    print("uk-councils video: {meetings} meeting(s): {youtube} on YouTube ({captioned} captioned), {publici} "
          "Public-i, {other} other, {none} with no recording found; {timed} minutes moment(s) timed, "
          "{spoken} new moment(s) from what was said".format(**stats))
    return 3 if gaps and not args.gaps_ok else 0


if __name__ == "__main__":
    sys.exit(main())
