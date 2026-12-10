"""The Michigan Senate's floor sessions by name and day, from the Senate's own Castus Cloud archive
(cloud.castus.tv/vod/misenate, linked from senate.michigan.gov).

  * a day's session: the archive's own search for "Senate Session <yy-mm-dd>", the name it gives every sitting
    (a day may have more than one recording: a short opening and the session proper);
  * a recording: upload/get-captions -> a signed link to its English captions (the player's own Download
    Captions button). The captions roll, each cue repeating the lines before it, so they are unrolled to words
    first. The recordings themselves (upload/get -> outputs/<id>/Default/HLS/out.m3u8 or MP4/out_1080.mp4) are
    refused outside the United States by the host's CloudFront (403 from the UK and a UK exit, the file from a
    US exit: a country rule, 10 December 2026), so they are fetched through the US in-country route
    (config/geo_routes.yaml, docs/geo-routes.md) when it is up; without it file_clips.mi_floor answers in
    words: the stretch found, and the file asked for;
  * the speech: the President's recognition in the captions ("The President recognizes Senator Bellino"), the
    American handover src/es_youtube.turns_en reads by default.

Measured 8 December 2026 (tests/fixtures/mi_video/).
"""

from __future__ import annotations

import json
import re

USER = "61b3adc8124d7d000891ca5c"                    # the Michigan Senate's Castus account
SEARCH = "https://8o1rav21mb.execute-api.us-west-2.amazonaws.com/production/search-videos"
PAGE = "https://cloud.castus.tv/vod/misenate/video/%s"
API = "https://imd0mxanj2.execute-api.us-west-2.amazonaws.com"
# The recordings' host (upload/get's payload), US-only: routed through GEO_PROXY_US.
MEDIA = "https://dlttx48mxf9m3.cloudfront.net/outputs/%s/Default/MP4/out_1080.mp4"
CHAMBERS = {"us-mi-sen": "Michigan Senate"}


def _post(url, obj):
    import urllib.request
    from src.es_video import user_agent
    req = urllib.request.Request(url, data=json.dumps(obj).encode(), method="POST",
                                 headers={"User-Agent": user_agent(), "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def _get(url):
    import urllib.request
    from src.es_video import user_agent
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": user_agent()}), timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def title(day):
    return "Senate Session %s" % day.strftime("%y-%m-%d")


def recordings(day, post=_post):
    """[(video id, seconds)] of the Senate's recordings of `day`'s session, longest first ([] when none)."""
    want = re.compile(r"^%s\b" % re.escape(title(day)))
    out = []
    for f in (post(SEARCH, {"userId": USER, "search": title(day)}) or {}).get("files") or []:
        meta = f.get("metadata") or {}
        if want.match(meta.get("filename") or "") and f.get("transcoded", True) and f.get("_id"):
            out.append((f["_id"], float(meta.get("duration") or 0)))
    return sorted(out, key=lambda r: -r[1])


def captions_url(vid, post=_post):
    got = (post(API + "/upload/get-captions", {"file": {"_id": vid}, "user": {"_id": USER}}) or {}).get("response") or {}
    return got.get("payload") if got.get("success") else None


def media_url(vid, post=_post):
    """The recording's MP4, as the player's own upload/get names it (MEDIA's shape when it gives none)."""
    got = (post(API + "/upload/get", {"file": {"_id": vid}, "user": {"_id": USER}}) or {}).get("response") or {}
    url = ((got.get("payload") or {}).get("data") if got.get("success") else None) or ""
    return url if url.startswith("https://") else MEDIA % vid


def routed(vid=None):
    """True when the recordings' host has its US route up here (GEO_PROXY_US set)."""
    from src import geo_routes
    return bool(geo_routes.proxy_for(MEDIA % (vid or "x")))


def fetch_stretch(vid, lo, hi, out_path, ffmpeg, post=_post):
    """[lo, hi] seconds of the recording, through the US route (ffmpeg_env(url=...) gives ffmpeg the proxy)."""
    from src import be_video
    url = media_url(vid, post)
    from src import geo_routes
    if not geo_routes.proxy_for(url):
        raise ValueError("the Michigan Senate's recordings answer only from the United States, and no US route "
                         "is up here")
    be_video.fetch_stretch(url, lo, hi, out_path, ffmpeg)


def unrolled(vtt):
    """[(seconds, word)] of rolling captions: each cue's words less those carried over from the cue before."""
    from src import us_ca_video as cv
    out, prev = [], []
    for m in re.finditer(r"([\d:.]+)\s+-->\s+([\d:.]+)[^\n]*\n(.*?)(?:\n\s*\n|\Z)", vtt, re.S):
        a, b = cv._secs(m.group(1)), cv._secs(m.group(2))
        ws = m.group(3).split()
        bare = [re.sub(r"[^\w']", "", w).lower() for w in ws]
        keep = 0
        for n in range(min(len(prev), len(ws)), 0, -1):
            if prev[-n:] == bare[:n]:
                keep = n
                break
        new = ws[keep:]
        for k, w in enumerate(new):
            out.append((round(a + (b - a) * k / max(1, len(new)), 2), w))
        prev = bare
    return out


def find(cc, day, name, post=_post, get=_get):
    """{"sat": bool, "turns": [(from, to, video id)]} for the member's turns in the Senate's session on `day`."""
    from src import es_youtube as yt
    from src import tvw_video as tv
    found = recordings(day, post)
    turns = []
    for vid, _secs in found:
        url = captions_url(vid, post)
        if not url:
            continue
        words = tv.heard_as(unrolled(get(url)), name)
        for a, b in yt.turns_en(words, name):
            if not any(abs(a - x) < 5 and b == y and v == vid for x, y, v in turns):
                turns.append((a, b, vid))
    return {"sat": bool(found), "turns": turns}

