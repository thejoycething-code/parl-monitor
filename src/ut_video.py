"""Utah's House and Senate floor sessions by name and day, from the Legislature's own streaming archive.

  * a day: le.utah.gov/asp/audio/index.asp?Sess=<session>&House=<H|S> lists the session's days with their dates
    ("Day 45 (3/6/2026)"); the session list in the same page names each year's sessions (2026GS, 2025S2...);
  * the day's recordings: www.utleg.gov/event-streaming/floor/<session>/<H|S>/<day>, whose markers name each
    recording's Vimeo player (player.vimeo.com/video/<id>?h=<hash>) with bill and "Personal Privilege" offsets;
  * a recording: player.vimeo.com/video/<id>/config?h=<hash> -> its HLS (signed for about twelve hours, so read
    again when the clip is cut) and Vimeo's English captions;
  * the speech: the chair's handover in the captions ("Representative Dunnigan. Thank you Mr. Speaker."), the
    same handover Washington's chair gives (src/tvw_video.marker), roll calls left out.

Before 2025 the days are MP4 files on le.utah.gov (/MP4House/HiRes/...); not wired. Measured 8 December 2026
(tests/fixtures/ut_video/).
"""

from __future__ import annotations

import datetime
import json
import re

LIST = "https://le.utah.gov/asp/audio/index.asp?House={house}"
INDEX = "https://le.utah.gov/asp/audio/index.asp?Sess={sess}&Day=0&Bill=&House={house}"
STREAM = "https://www.utleg.gov/event-streaming/floor/{sess}/{house}/{day}"
CHAMBERS = {"us-ut-house": ("H", "Representative", "Utah House of Representatives"),
            "us-ut-sen": ("S", "Senator", "Utah Senate")}


def _get(url):
    import urllib.request
    from src.es_video import user_agent
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": user_agent()}), timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def sessions_in(page, year):
    """The session codes of `year` listed in an index page, newest first ("2026GS", "2025S2")."""
    return [v for v in re.findall(r'<OPTION value="(\d{4}[A-Z]{1,2}\d*)"', page or "", re.I)
            if v.startswith(str(year))]


def days(page):
    """{date: day number} of the session an index page shows."""
    out = {}
    for n, m, d, y in re.findall(r'<OPTION value="(\d+)"[^>]*>\s*Day \d+ \((\d+)/(\d+)/(\d{4})\)', page or "", re.I):
        out[datetime.date(int(y), int(m), int(d))] = int(n)
    return out


def recordings(page):
    """The day's Vimeo player links, in order, each once."""
    seen = []
    for url in re.findall(r'data-vodurl="(https://player\.vimeo\.com/video/\d+[^"]*)"', page or ""):
        url = url.replace("&amp;", "&")
        if url not in seen:
            seen.append(url)
    return seen


def config_url(vod):
    m = re.match(r"https://player\.vimeo\.com/video/(\d+)(?:\?h=([0-9a-f]+))?", vod)
    if not m:
        raise ValueError("not a Vimeo player link: %s" % vod)
    return "https://player.vimeo.com/video/%s/config%s" % (m.group(1), "?h=" + m.group(2) if m.group(2) else "")


def media(cfg):
    """(hls, captions url) of a Vimeo player config; captions None when it has none in English."""
    req = cfg.get("request") or {}
    hls = (req.get("files") or {}).get("hls") or {}
    cdns = hls.get("cdns") or {}
    pick = cdns.get(hls.get("default_cdn")) or next(iter(cdns.values()), {})
    caps = [t for t in req.get("text_tracks") or [] if (t.get("lang") or "").startswith("en")]
    return pick.get("url"), (caps[0]["url"] if caps else None)


def day_of(cc, day, get=_get):
    """(session, day number) the chamber sat on `day`, or None."""
    house = CHAMBERS[cc][0]
    for sess in sessions_in(get(LIST.format(house=house)), day.year):
        n = days(get(INDEX.format(sess=sess, house=house))).get(day)
        if n:
            return sess, n
    return None


def find(cc, day, name, get=_get):
    """{"sat": bool, "turns": [(from, to, player link)]} for the member's turns in the chamber's sitting on `day`."""
    from src import es_youtube as yt
    from src import tvw_video as tv
    from src import us_ca_video as cv
    sat = day_of(cc, day, get)
    if not sat:
        return {"sat": False, "turns": []}
    house, title = CHAMBERS[cc][:2]
    turns = []
    for vod in recordings(get(STREAM.format(sess=sat[0], house=house, day=sat[1]))):
        _hls, captions = media(json.loads(get(config_url(vod))))
        if not captions:
            continue
        words = tv.heard_as(cv.words(get(captions)), name)
        for a, b in yt.turns_en(words, name, marker=tv.marker(title)):
            if not any(abs(a - x) < 5 and b == y and v == vod for x, y, v in turns):
                turns.append((a, b, vod))
    return {"sat": True, "turns": turns}


def fetch_stretch(vod, lo, hi, out_path, ffmpeg, get=_get):
    """[lo, hi] seconds of the recording, its HLS read afresh from the player (the signed link lasts hours)."""
    from src import be_video
    hls, _ = media(json.loads(get(config_url(vod))))
    if not hls:
        raise ValueError("Vimeo gave no stream for %s" % vod)
    be_video.fetch_stretch(hls, lo, hi, out_path, ffmpeg)
