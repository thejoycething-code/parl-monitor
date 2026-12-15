"""Oireachtas TV: the Dáil's and Seanad's video, for clips (1 December 2026).

Chris, 1 December 2026: "Can the parliamentary monitor source and cut video
from the Dail in the same way it can for Westminster? Can you build it in if
not?" Westminster's clips come from parliamentlive.tv (src/hlsfetch.py,
src/livewatch.py, tools/live_clip.py). This module is Ireland's video source,
and the three places that cut clips read it:

* tools/live_clip.py watch --parliament ie: the live listener, on the
  Dáil's or Seanad's live stream;
* tools/live_clip.py serve: "Cut a clip from Parliament TV" on the staff page
  takes an Oireachtas TV link too;
* tools/country_clips.py pick ie --live / cut: a speech from the debate
  record, found in the video by its recorded time and then by its words.

WHAT OIREACHTAS TV SERVES. Measured from the laptop on 1 December 2026:

* LIVE, with a time window. https://dail.oireachtas.ie/hls.m3u8 (and
  seanad., cr1. to cr4.) is the live stream the site's player plays. Like
  parliamentlive.tv's, it honours ?start=...&end=... (ISO times; the site's
  own player sends "+00:00", "Z" is accepted too): asked for 12:02 to 12:03
  on 26 November it listed six 10-second segments. The window reaches back
  about a week (26 November answered on 1 December, 21 October did not: the
  master came back without the window). Renditions: 720p, 480p, 360p and
  audio only, audio muxed into each video rendition. The rendition names
  differ by House (the Dáil's 720p is hls_1, the Seanad's hls_3), so they are
  always read from the master.
* THE ARCHIVE, item by item. The video-on-demand day page,
  www.oireachtas.ie/en/oireachtas-tv/video-on-demand/<dail|seanad>/<date>/,
  lists the day's business as items (Leaders' Questions 12:02, a Bill's
  Second Stage ...) with each item's HLS and MP4 on video.oireachtas.ie. Each
  item's media playlist carries EXT-X-PROGRAM-DATE-TIME on every segment, so
  a clock time finds its segment exactly. From September 2025; older sittings
  are in the older video archive, which this module does not read.
* THE DEBATE RECORD (data.oireachtas.ie Akoma Ntoso, src/ie_live.py) gives
  every speech a recordedTime, to the minute and often stale (many speeches
  of one section carry the section's start). It is a locator, not a cut
  point: the window is fetched around it and the passage found by its words.

ROBOTS (the project's rule: every host, checked within 30 days).
www.oireachtas.ie: "Disallow: /*?" (and the search pages), so only the day
pages WITHOUT a query string are read, never the paginated listing or the
?video= download links. video.oireachtas.ie: robots.txt answers 403
AccessDenied (an S3 bucket, like data.oireachtas.ie): no rules (RFC 9309).
dail.oireachtas.ie and seanad.oireachtas.ie: /robots.txt answers the stream's
master playlist, which holds no rules. Every request still asks
src/robots_guard first, so a rule added later is honoured on the next run.

THE TERMS (the Oireachtas (Broadcast Proceedings) PSI Licence; config/
clip-sources.yaml `ie` and config/live-clip.yaml `ie` record them):
acknowledge the source and the Houses' copyright, "reproduced under Licence",
watermark the footage where practical; reproduce accurately and never
misleadingly; politically balanced; no light entertainment, political satire,
party political broadcasts or party promotion; no advertising or publicity;
nothing that brings the proceedings into disrepute. So every Irish clip
carries CREDIT burned in, every post POST_CREDIT, and the posting copy is a
plain report (no "claims", no framing line) unless Chris decides otherwise.
"""

from __future__ import annotations

import datetime
import html as htmlmod
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEED = "oireachtas-tv"
UA = "CitizenGO-ParlMonitor/1.0 (contact: cjoyce@citizengo.net)"

HOUSES = {"dail": "Dáil Éireann", "seanad": "Seanad Éireann"}
LIVE = "https://{0}.oireachtas.ie/hls.m3u8"
VOD_DAY = "https://www.oireachtas.ie/en/oireachtas-tv/video-on-demand/{0}/{1}/"
LIVE_PAGE = "https://www.oireachtas.ie/en/oireachtas-tv/{0}-eireann-live/"
VOD_HOSTS = ("video.oireachtas.ie",)
SEGMENT_S = 10.0                 # every rendition's segment length (measured)
LIVE_WINDOW_DAYS = 6             # how far back the live stream's window reaches (about a week)
CREDIT = "Oireachtas TV. © Houses of the Oireachtas, reproduced under licence"
POST_CREDIT = ("Video: Oireachtas TV, © Houses of the Oireachtas, reproduced under the "
               "Oireachtas (Broadcast Proceedings) PSI Licence")
MAX_WINDOW_S = 20 * 60.0         # a speech window is never more than this
LEAD_S = 60.0                    # fetched before a speech's recorded minute
TAIL_S = 120.0                   # and after the next speech's

_DUBLIN = None


def dublin():
    global _DUBLIN
    if _DUBLIN is None:
        from zoneinfo import ZoneInfo
        _DUBLIN = ZoneInfo("Europe/Dublin")
    return _DUBLIN


def _utc(epoch):
    return datetime.datetime.fromtimestamp(epoch, tz=datetime.timezone.utc)


# -- links ---------------------------------------------------------------------------

def live_manifest(house):
    if house not in HOUSES:
        raise ValueError("no Oireachtas TV stream for %r" % house)
    return LIVE.format(house)


def window_url(url, start, end):
    """The live stream (master or a rendition) between two times. The origin
    reads ISO times; the site's player sends an offset, "Z" works the same."""
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    sep = "&" if "?" in url else "?"
    return "{0}{1}start={2}&end={3}".format(url, sep, start.astimezone(datetime.timezone.utc).strftime(fmt),
                                            end.astimezone(datetime.timezone.utc).strftime(fmt))


def vod_day_url(house, date):
    return VOD_DAY.format(house, date)


_LINK = re.compile(r"^https://(?:www\.)?oireachtas\.ie/(?:en|ga)/oireachtas-tv/video-on-demand/"
                   r"(dail|seanad|[a-z-]*committee[a-z-]*)/(\d{4}-\d{2}-\d{2})/?(?:[?#].*)?$")


def parse_link(link):
    """An Oireachtas TV day link -> (house, date), or (None, None).

    The day page is the only Oireachtas TV page that names a sitting without
    a query string. A clip's times are clock times on that day (Irish time),
    as the page lists each item's start ("12:02 Leaders' Questions")."""
    m = _LINK.match((link or "").strip())
    return (m.group(1), m.group(2)) if m else (None, None)


def is_committee(house):
    """Is this the name of a committee's video page ("joint-committee-on-health") rather than a House's?"""
    return "committee" in (house or "")


def committee_name(slug):
    """'joint-committee-on-foreign-affairs-and-trade' -> 'Joint Committee on Foreign Affairs and Trade'."""
    return " ".join(w if w in ("on", "of", "and", "the") else w.capitalize() for w in (slug or "").split("-"))


def is_link(link):
    return bool(parse_link(link)[0])


def clock(date, hms):
    """'2026-11-26', '12:03:10' (Irish time) -> epoch seconds, or None."""
    m = re.fullmatch(r"(\d{1,2}):(\d{2})(?::(\d{2}))?", (hms or "").strip())
    if not m:
        return None
    d = datetime.date.fromisoformat(date)
    t = datetime.datetime(d.year, d.month, d.day, int(m.group(1)), int(m.group(2)), int(m.group(3) or 0),
                          tzinfo=dublin())
    return t.timestamp()


def moment_text(epoch):
    """'12:03:10 Irish time', for a post's link line."""
    return _utc(epoch).astimezone(dublin()).strftime("%H:%M:%S")


def post_link(house, epoch):
    """The day's Oireachtas TV page: Oireachtas TV has no link to a moment
    without a query string, so posts give the page and the time."""
    day = _utc(epoch).astimezone(dublin()).date().isoformat()
    return vod_day_url(house, day)


# -- playlists ---------------------------------------------------------------------------

def variants(master_text):
    """[(height, uri)] of a master playlist's video renditions, best first;
    an audio-only rendition is left out."""
    out, pending = [], None
    for line in (master_text or "").splitlines():
        line = line.strip()
        if line.startswith("#EXT-X-STREAM-INF:"):
            m = re.search(r"RESOLUTION=\d+x(\d+)", line)
            pending = int(m.group(1)) if m else None
        elif line and not line.startswith("#"):
            if pending:
                out.append((pending, line))
            pending = None
    return sorted(out, key=lambda v: -v[0])


def best_variant(master_text, max_height=1080):
    for h, uri in variants(master_text):
        if h <= max_height:
            return uri
    return None


def window_honoured(master_text):
    """Did the live origin take the time window? Inside its reach the
    renditions it lists carry the window on; outside it, they come back bare."""
    vs = variants(master_text)
    return bool(vs) and all("start=" in uri for _h, uri in vs)


def _pdt(value):
    return datetime.datetime.fromisoformat(value.strip().replace("Z", "+00:00")).timestamp()


def clock_segments(playlist_text):
    """[(start epoch or None, seconds, uri)] from a media playlist. A segment
    with no EXT-X-PROGRAM-DATE-TIME of its own follows the previous one."""
    out, at, dur = [], None, None
    for line in (playlist_text or "").splitlines():
        line = line.strip()
        if line.startswith("#EXT-X-PROGRAM-DATE-TIME:"):
            try:
                at = _pdt(line.split(":", 1)[1])
            except ValueError:
                at = None
        elif line.startswith("#EXTINF:"):
            try:
                dur = float(line[8:].split(",", 1)[0])
            except ValueError:
                dur = SEGMENT_S
        elif line and not line.startswith("#"):
            out.append((at, dur if dur is not None else SEGMENT_S, line))
            at = at + (dur or SEGMENT_S) if at is not None else None
            dur = None
    return out


def stamped(segments, at):
    """Segments without a clock, timed one after another from `at`."""
    out = []
    for _none, dur, uri in segments:
        out.append((at, dur, uri))
        at += dur
    return out


def span_of(segments):
    """(first start, last end) of a clock-timed playlist, or None."""
    timed = [(a, d) for a, d, _u in segments if a is not None]
    if not timed:
        return None
    return timed[0][0], timed[-1][0] + timed[-1][1]


def pick_segments(segments, start, end):
    """The segments covering [start, end] and the clock time of the first."""
    picked = [(a, d, u) for a, d, u in segments if a is not None and a + d > start and a < end]
    return [u for _a, _d, u in picked], (picked[0][0] if picked else None)


def join(base, uri):
    if uri.startswith("http"):
        return uri
    return base.rsplit("/", 1)[0] + "/" + uri


# -- the video-on-demand day page -------------------------------------------------------

_ITEM = re.compile(r"<[^>]+\bdata-hls=\"(https://[^\"]+)\"[^>]*>", re.S)


def _attr(tag, name):
    m = re.search(r'\bdata-%s="([^"]*)"' % name, tag)
    return htmlmod.unescape(m.group(1)) if m else ""


def day_items(page):
    """[{time, title, hls, mp4}] of a day page, in the order listed, one per
    item (each item is listed twice on the page: card and playlist row)."""
    out, seen = [], set()
    for m in _ITEM.finditer(page or ""):
        tag = m.group(0)
        hls = htmlmod.unescape(m.group(1))
        if hls in seen or not any(h in hls for h in VOD_HOSTS):
            continue
        seen.add(hls)
        title = re.sub(r"<[^>]+>", "", _attr(tag, "title")).strip()
        out.append({"time": _attr(tag, "time"), "title": title, "hls": hls, "mp4": _attr(tag, "mp4")})
    return out


# -- fetching ------------------------------------------------------------------------

class Refused(Exception):
    """robots.txt (or the scope rules) refuse a URL."""


def _check(url, feed=FEED):
    from src import robots_guard
    why = robots_guard.probe_refusal(url, feed)
    if why:
        raise Refused("%s: %s" % (url, why))


def get_text(url, feed=FEED, timeout=45):
    """One text fetch, robots.txt asked first."""
    from src import hlsfetch
    _check(url, feed)
    return hlsfetch._get(url, timeout=timeout).decode("utf-8", "replace")


def get_bytes(url, feed=FEED, timeout=60):
    from src import hlsfetch
    return hlsfetch._get(url, timeout=timeout)


class Day:
    """A House's day on Oireachtas TV: the archive items, each with its
    clock span, read once and kept."""

    def __init__(self, house, date, fetch=get_text, log=None):
        self.house, self.date, self.fetch, self.log = house, date, fetch, log or (lambda *a: None)
        self._items = None

    def items(self):
        if self._items is None:
            try:
                page = self.fetch(vod_day_url(self.house, self.date))
            except Exception as exc:                        # noqa: BLE001
                self.log("  Oireachtas TV day page unreadable: %s" % exc)
                page = ""
            self._items = day_items(page)
        return self._items

    def media(self, item, max_height=1080):
        """(media playlist URL, its clock segments) of one item, cached."""
        if "_segments" not in item:
            master = self.fetch(item["hls"])
            uri = best_variant(master, max_height) or "hls_1.m3u8"
            url = join(item["hls"], uri)
            item["_playlist"] = url
            item["_segments"] = clock_segments(self.fetch(url))
            at = clock(self.date, item.get("time"))
            if is_committee(self.house) and at is not None and not span_of(item["_segments"]):
                # a committee's recording carries no clock of its own (15 December 2026): it begins at the time
                # the page lists, to the minute, which the caller's alignment by words absorbs
                item["_segments"] = stamped(item["_segments"], at)
            item["_span"] = span_of(item["_segments"])
        return item["_playlist"], item["_segments"]

    def covering(self, start, end=None):
        """The archive item that holds the most of [start, end] (for a single
        moment, the one holding it), or None when nothing published holds any.

        Not simply the one holding `start`: a window opened a little before an
        item (a speech found by words starts at "12:02 Leaders' Questions", less
        a margin) would otherwise get the debate before it, which ended a minute
        in (3 December 2026: Mary Lou McDonald's 2 December question was cut
        from 60 seconds of the previous motion and failed)."""
        end = end if end is not None else start
        best = None
        for it in self.items():
            try:
                self.media(it)
            except Exception as exc:                        # noqa: BLE001
                self.log("  item %s unreadable: %s" % (it.get("time"), exc))
                continue
            sp = it.get("_span")
            if not sp:
                continue
            if end > start:
                cover = min(sp[1], end) - max(sp[0], start)
                if cover <= 0:
                    continue
            elif sp[0] <= start < sp[1]:
                cover = 0
            else:
                continue
            if best is None or cover > best[0]:
                best = (cover, it)
        return best[1] if best else None


def source_for(house, date, start, end, day=None, fetch=get_text, now=None):
    """Where [start, end] (epoch) of a House's day can be fetched:
    {kind: 'vod', playlist, segments, item} from the archive (exact clock), or
    {kind: 'live', url} from the live stream's window, or None."""
    day = day or Day(house, date, fetch=fetch)
    it = day.covering(start, end)
    if it:
        return {"kind": "vod", "playlist": it["_playlist"], "segments": it["_segments"], "item": it}
    now = now if now is not None else datetime.datetime.now(datetime.timezone.utc).timestamp()
    if is_committee(house) or now - start > LIVE_WINDOW_DAYS * 86400:    # the live window is the two Houses' only
        return None
    master = fetch(window_url(live_manifest(house), _utc(start), _utc(end)))
    if not window_honoured(master):
        return None
    return {"kind": "live", "url": window_url(live_manifest(house), _utc(start), _utc(end)), "master": master}


def fetch_clock_window(src, start, end, out_path, ffmpeg, margin=8.0, fetch_bytes=get_bytes,
                       fetch=get_text, log=None):
    """Write `out_path` (mp4) covering at least [start - margin, end + margin]
    and return the clock time (epoch) at which the file begins, so for a time
    t inside the file the clock time is t + the return value.

    From the archive the segments are picked by their own clock stamps and
    copied byte for byte (audio is muxed into every rendition, so there is
    nothing to line up). From the live stream the window is asked of the
    origin and the file is taken to begin at the window's start; the first
    segment can begin up to one segment (10 s) earlier, which the caller's
    alignment by words absorbs (as for Westminster's live stream)."""
    lo, hi = start - margin, end + margin
    if src["kind"] == "vod":
        uris, first = pick_segments(src["segments"], lo, hi)
        if not uris:
            raise RuntimeError("no archive segment covers %s to %s" % (moment_text(lo), moment_text(hi)))
        base = src["playlist"]
    else:
        master = fetch(window_url(live_manifest_of(src["url"]), _utc(lo), _utc(hi)))
        uri = best_variant(master)
        if not uri:
            raise RuntimeError("the live stream listed no video for that window")
        base = join(src["url"], uri)
        segs = clock_segments(fetch(base))
        uris, first = [u for _a, _d, u in segs], lo
        if not uris:
            raise RuntimeError("the live stream has nothing for that window")
    if log:
        log("  %d segment(s) from Oireachtas TV (%s)" % (len(uris), src["kind"]))
    ts = os.path.splitext(out_path)[0] + "-src.ts"
    with open(ts, "wb") as fh:
        for u in uris:
            fh.write(fetch_bytes(join(base, u)))
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", ts, "-map", "0:v:0", "-map", "0:a:0?", "-c", "copy",
                    "-movflags", "+faststart", out_path], check=True, capture_output=True, stdin=subprocess.DEVNULL)
    os.remove(ts)
    return first


SCHEDULE = {"dail": "https://api.oireachtas.ie/api/schedule?type=dailNow&locale=en_IE",
            "seanad": "https://api.oireachtas.ie/api/schedule?type=seanad&locale=en_IE"}


def on_air(house, fetch=get_text):
    """Is the House sitting on camera now? The live pages' own "now on" feed
    ({title, time, isLive}; api.oireachtas.ie robots.txt allows everything,
    1 December 2026). None when it cannot be read."""
    import json
    try:
        return bool(json.loads(fetch(SCHEDULE[house])).get("isLive"))
    except Exception:                                      # noqa: BLE001
        return None


def live_manifest_of(url):
    """The bare live master from a windowed live URL."""
    return url.split("?", 1)[0]


# -- speeches from the debate record --------------------------------------------------

def _local(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def speech_times(xml_text):
    """{(section eId, member code): [(turn start, next speech's start)]} from
    a day's Akoma Ntoso record: each of a member's turns in a section, by its
    recordedTime and the first LATER recorded time after it (times repeat
    within a section, so the next different one bounds the turn)."""
    import xml.etree.ElementTree as ET
    root = ET.fromstring(xml_text.encode("utf-8") if isinstance(xml_text, str) else xml_text)
    codes = {}
    for el in root.iter():
        if _local(el.tag) == "TLCPerson":
            href = el.get("href") or ""
            codes[el.get("eId")] = href.rsplit("/", 1)[-1] if "/member/id/" in href else None
    seq = []                                              # (section, code, time) in document order
    for sec in root.iter():
        if _local(sec.tag) != "debateSection":
            continue
        for sp in sec:
            if _local(sp.tag) != "speech":
                continue
            t = None
            for el in sp.iter():
                if _local(el.tag) == "recordedTime" and el.get("time"):
                    try:
                        t = _pdt(el.get("time"))
                    except ValueError:
                        t = None
                    break
            seq.append((sec.get("eId"), codes.get((sp.get("by") or "").lstrip("#")), t))
    seq.sort(key=lambda s: (s[2] is None, s[2] or 0))  # stable: document order within a minute
    out = {}
    for n, (sec, code, t) in enumerate(seq):
        if not code or t is None:
            continue
        nxt = next((x[2] for x in seq[n + 1:] if x[2] is not None and x[2] > t), None)
        out.setdefault((sec, code), []).append((t, nxt))
    return out


def turn_windows(times):
    """[(start, end)] fetch windows for a member's turns, merged where they
    overlap, each at most MAX_WINDOW_S."""
    wins = []
    for t, nxt in sorted(times):
        a = t - LEAD_S
        b = min((nxt or t + 300.0) + TAIL_S, a + MAX_WINDOW_S)
        if wins and a <= wins[-1][1] and max(b, wins[-1][1]) - wins[-1][0] <= MAX_WINDOW_S:
            wins[-1] = (wins[-1][0], max(b, wins[-1][1]))
        elif not wins or b > wins[-1][1]:
            wins.append((a, b))
    return wins


def day_rows(date, client, conn=None, houses=("dail", "seanad"), log=print):
    """The day's Dáil and Seanad speeches on our ground, with their full text
    and their recorded times, for tools/country_clips.py (in memory: nothing is
    stored). The classification is tools/ie_debates.py's, as in src/ie_live.py,
    so a clip pack and the feed agree on what a speech on our ground is."""
    from src import ie_live
    from src import filter as filt
    deb = ie_live._collector()
    roll = deb.roll
    tax = filt.load_taxonomy(deb.TAXONOMY)
    wl = roll.empty_watchlist()
    parties = None
    if conn is not None:
        try:
            parties = roll.PartyBook(conn)
        except Exception:                                  # noqa: BLE001
            parties = None
    try:
        bills = deb.Bills(conn, tax, wl, watch=ie_live._watch())
    except Exception:                                      # noqa: BLE001
        bills = None
    rows = []
    for house in houses:
        url = ie_live.RECORD.format(house, date)
        try:
            raw = client.get_text(url, FEED, "{0}-{1}".format(house, date))
        except Exception as exc:                           # noqa: BLE001
            log("  [{0}] no record for {1}: {2}".format(house, date, str(exc)[:120]))
            continue
        rec = ie_live.record_from_akn(raw, house, date)
        times = speech_times(raw)
        for sp in deb.speeches_in(rec):
            if bills is not None:
                try:
                    sp["bill_key"] = bills.key(sp["record_uri"], sp["section"], sp["section_bill"])
                except Exception:                          # noqa: BLE001
                    sp["bill_key"] = sp["section_bill"]
            else:
                sp["bill_key"] = sp["section_bill"]
            try:
                _own, areas, _src, terms, tier, excerpt = deb.classify_speech(tax, wl, sp, bills)
            except Exception:                              # noqa: BLE001 - no bills table to hand
                continue
            if not roll.on_our_ground(areas):
                continue
            party = parties.at(sp["member_code"], date, sp["house_key"]) if parties else None
            rows.append({"speech_id": "{0}/{1}/{2}/{3}".format(house, date, sp["section"], sp["member_code"]),
                         "doc_id": "{0}/{1}".format(house, date), "date": date, "chamber": HOUSES[house],
                         "house": house, "debate_id": "{0}/{1}/{2}".format(house, date, sp["section"]),
                         "debate": sp["title"] or "(untitled)", "speaker": sp["speaker"], "party": party,
                         "role": sp["role"] or "member", "person_id": sp["member_code"], "excerpt": excerpt,
                         "text": sp["text"], "url": sp["url"], "areas": list(areas),
                         "matched_terms": list(terms or []), "tier": tier,
                         "time": [[a, b] for a, b in times.get((sp["section"], sp["member_code"]), [])]})
    return rows
