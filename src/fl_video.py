"""Florida's House and Senate floor sessions by name and day, from The Florida Channel.

  * a day's session: thefloridachannel.org/videos/<m>-<d>-<yy>-house-session/ (or -senate-session; a long day
    in parts, -part-1...), whose Kaltura player names the recording (partner 2593311, entry_id/1_...);
  * a recording: Kaltura's public playManifest -> the HLS (signed for about a day, so read again when the clip
    is cut) and the broadcast's English captions, a WebVTT playlist of five-minute segments on the session's
    own clock;
  * the speech: the chair's recognition in the captions ("Representative Eskamani, you are recognized"), the
    American handover src/es_youtube.turns_en reads by default.

The Florida Channel's terms forbid political, campaign or advocacy use (clip-sources.yaml, advocacy: banned):
the clip carries that warning. Measured 8 December 2026 (tests/fixtures/fl_video/).
"""

from __future__ import annotations

import re
import time

PARTNER = "2593311"
PAGE = "https://thefloridachannel.org/videos/%s/"
MANIFEST = ("https://cdnapisec.kaltura.com/p/%s/sp/%s00/playManifest/entryId/%%s/format/applehttp/protocol/https/a.m3u8"
            % (PARTNER, PARTNER))
CHAMBERS = {"us-fl-house": ("house", "Florida House of Representatives"),
            "us-fl-sen": ("senate", "Florida Senate")}
PARTS = 4


def _get(url):
    import urllib.request
    from src.es_video import user_agent
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": user_agent()}), timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def slug(cc, day, part=0):
    base = "%d-%d-%s-%s-session" % (day.month, day.day, day.strftime("%y"), CHAMBERS[cc][0])
    return base + ("-part-%d" % part if part else "")


def entry(page):
    m = re.search(r"entry_id(?:/|=)(1_[0-9a-z]{8})", page or "")
    return m.group(1) if m else None


def entries(cc, day, get=_get):
    """The Kaltura entries of the chamber's session on `day`, in order ([] when the Channel has none)."""
    out = []
    for part in range(PARTS + 1):
        try:
            got = entry(get(PAGE % slug(cc, day, part)))
        except OSError:
            got = None
        if got and got not in out:
            out.append(got)
        elif part:              # parts run 1, 2, 3...: the first missing ends them
            break
    return out


def media(manifest):
    """(best HLS rendition, captions playlist url or None) of a playManifest."""
    subs = re.search(r'TYPE=SUBTITLES[^\n]*LANGUAGE="en"[^\n]*URI="([^"]+)"', manifest or "")
    best, height = None, -1
    for h, url in re.findall(r"#EXT-X-STREAM-INF:[^\n]*RESOLUTION=\d+x(\d+)[^\n]*\n(\S+)", manifest or ""):
        if int(h) > height:
            best, height = url, int(h)
    return best, (subs.group(1) if subs else None)


def captions(playlist_url, get=_get, pause=0.2, sleep=time.sleep):
    """The captions playlist's segments joined: WebVTT on the session's clock."""
    base = playlist_url[:playlist_url.rindex("/") + 1]
    out = []
    for seg in re.findall(r"(?m)^(?!#)(\S+\.vtt)\s*$", get(playlist_url)):
        out.append(get(seg if seg.startswith("http") else base + seg))
        if pause:
            sleep(pause)
    return "\n\n".join(out)


def find(cc, day, name, get=_get):
    """{"sat": bool, "turns": [(from, to, entry)]} for the member's turns in the chamber's session on `day`."""
    from src import es_youtube as yt
    from src import tvw_video as tv
    from src import us_ca_video as cv
    found = entries(cc, day, get)
    turns = []
    for eid in found:
        _hls, subs = media(get(MANIFEST % eid))
        if not subs:
            continue
        words = tv.heard_as(cv.words(captions(subs, get)), name)
        for a, b in yt.turns_en(words, name):
            if not any(abs(a - x) < 5 and b == y and e == eid for x, y, e in turns):
                turns.append((a, b, eid))
    return {"sat": bool(found), "turns": turns}


def fetch_stretch(eid, lo, hi, out_path, ffmpeg, get=_get):
    """[lo, hi] seconds of the recording, its HLS read afresh from Kaltura (the signed link lasts about a day)."""
    from src import be_video
    hls, _ = media(get(MANIFEST % eid))
    if not hls:
        raise ValueError("Kaltura gave no stream for %s" % eid)
    be_video.fetch_stretch(hls, lo, hi, out_path, ffmpeg)
