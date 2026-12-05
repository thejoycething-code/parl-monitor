"""House floor video for clips: HouseLive (live.house.gov), 3 December 2026.

Chris: "Likewise with the US we are within the rules so proceed". The Clerk's
HouseLive player reads two things from its own API (liveproxy, an Azure app
whose robots.txt is empty) and plays one stream from its CDN (azurefd.net,
no robots.txt):

    <api>/broadcastevents/YYYYMMDD   the day's recording: HLS and DASH
                                     manifests, and a WebVTT captions file
    <cdn>/<site>/<asset>/manifest.m3u8   video renditions in 2 s fMP4
                                     segments (with an init segment) and a
                                     separate AAC audio rendition

Both files say "Pursuant to Title 17 Section 105 of the United States Code,
this file is not subject to copyright protection and is in the public
domain." A speech is found in the captions: the chair recognises the member
("THE CHAIR RECOGNIZES THE GENTLEMAN FROM MARYLAND, MR. HOYER, FOR FIVE
MINUTES."), the member's turn follows, and it ends where the chair speaks
again. Only the segments covering that turn (plus a margin) are fetched, as
for Westminster (src/hlsfetch.py), never the whole day.

The Senate's floor video (www.senate.gov) refuses the Mini and GitHub's
runners alike (403 at its CDN, robots.txt included), so Senate speeches are
clipped from a file a person sends (src/file_clips.py).
"""

import json
import os
import re
import subprocess
import time
import urllib.request

API = "https://liveproxy-azapp-prod-eastus2-003.azurewebsites.net"
MARGIN = 10.0
# Measured 3 December 2026 on Steny Hoyer's speech of 2 December: "AMERICA'S ANTHEM PROCLAIMS" is captioned
# at 345.0 s into the recording and heard at 330.0 s. The window is fetched with MARGIN either side and the
# speech is then found by its words (src/speechcut.trim_bounds), so the lag need not be exact.
LAG = 14.0
# Where the chair takes the floor from the member: words in the first stretch after a speaker label.
# "WITHOUT OBJECTION" alone is not one: the member carries on after it.
HANDOVER = re.compile(r"RECOGNIZE[SD]|FOR WHAT PURPOSE|IS RECOGNIZED|TIME HAS EXPIRED|THE QUESTION IS|PURSUANT TO|"
                      r"THE CHAIR WILL|THE HOUSE WILL|MEMBERS ARE REMINDED|THE CLERK WILL|STANDS ADJOURNED|"
                      r"THE (YEAS|NAYS) ")
LABEL = "UNIDENTIFIED SPEAKER:"


def user_agent():
    from src import http
    return http.USER_AGENT_TEMPLATE.format(contact=http.DEFAULT_CONTACT)


def _get(url, timeout=60, retries=3, opener=None):
    opener = opener or urllib.request.urlopen
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(url, headers={"User-Agent": user_agent()})
        try:
            with opener(req, timeout=timeout) as fh:
                return fh.read()
        except Exception as exc:                            # noqa: BLE001
            last = exc
            time.sleep(2 * (attempt + 1))
    raise last


def day_record(day, get=_get):
    """The day's HouseLive record -> {"hls", "captions", "start", "name", "page"} or None.
    `day` is a date. A day the House did not sit answers 404 (None)."""
    try:
        got = json.loads(get("%s/broadcastevents/%s" % (API, day.strftime("%Y%m%d"))).decode("utf-8"))
    except Exception:                                       # noqa: BLE001
        return None
    if not isinstance(got, list) or not got:
        return None
    rec = got[0]
    files = (rec.get("asset") or {}).get("files") or []
    hls = next((f["url"] for f in files if (f.get("type") or "").upper() == "HLS"), None)
    vtt = next((f["url"] for f in files if (f.get("type") or "").upper() == "WEBVTT"), None)
    if not hls:
        return None
    return {"hls": hls.split("#")[0], "captions": vtt, "start": rec.get("startDate"),
            "name": rec.get("name") or "", "page": "https://live.house.gov/?date=%s" % day.isoformat()}


def _secs(stamp):
    h, m, s = stamp.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def cues(vtt_text):
    """[(start, end, text)] in VIDEO seconds: the file's NOTE CAPTIONS TIME OFFSET added."""
    offset = 0.0
    m = re.search(r"NOTE CAPTIONS TIME OFFSET:\s*([\d:.]+)", vtt_text)
    if m:
        offset = _secs(m.group(1))
    out = []
    for block in re.split(r"\n\s*\n", vtt_text):
        m = re.search(r"([\d:.]+)\s*-->\s*([\d:.]+)[^\n]*\n(.+)", block, re.S)
        if m:
            out.append((_secs(m.group(1)) + offset, _secs(m.group(2)) + offset, " ".join(m.group(3).split())))
    return out


def _surname(name):
    parts = [p for p in re.split(r"\s+", (name or "").strip()) if p and not p.endswith(".")]
    parts = [p for p in parts if p.lower().strip(",") not in ("jr", "sr", "ii", "iii", "iv")]
    return parts[-1].upper().strip(",") if parts else ""


def turns(cue_list, surname):
    """The member's turns on the floor: [(start, end)] in video seconds. A turn begins at the first
    speaker label after the chair names the member, and ends where the chair (or anyone answering
    as the chair) takes the floor again."""
    text, starts = "", []
    for a, _b, t in cue_list:
        starts.append((len(text), a))
        text += t + " "
    out = []
    pat = re.compile(r"(RECOGNIZE[SD]?|YIELDS?)[^.]{0,120}?\b(MR|MS|MRS|MISS)\.\s+%s\b|"
                     r"\b(MR|MS|MRS|MISS)\.\s+%s\b,?\s+IS RECOGNIZED" % (re.escape(surname), re.escape(surname)))

    def at(pos):
        best = starts[0][1]
        for p, a in starts:
            if p > pos:
                break
            best = a
        return best
    for m in pat.finditer(text):
        begin = text.find(LABEL, m.end())
        if begin < 0:
            continue
        end = begin + len(LABEL)
        while True:
            nxt = text.find(LABEL, end)
            if nxt < 0:
                end = len(text)
                break
            said = text[nxt + len(LABEL):nxt + len(LABEL) + 90]
            if HANDOVER.search(said):
                end = nxt
                break
            end = nxt + len(LABEL)
        span = (at(begin), at(end))
        if span[1] - span[0] > 15 and (not out or span[0] > out[-1][1]):
            out.append(span)
    return out


def rendition(master_text, max_height=720):
    """(video playlist, audio playlist) from the master: the tallest picture up to max_height."""
    best, best_h = None, -1
    lines = master_text.splitlines()
    for i, line in enumerate(lines):
        m = re.search(r"RESOLUTION=\d+x(\d+)", line)
        if line.startswith("#EXT-X-STREAM-INF") and m:
            h = int(m.group(1))
            uri = next((x.strip() for x in lines[i + 1:] if x.strip() and not x.startswith("#")), None)
            if uri and best_h < h <= max_height:
                best, best_h = uri, h
    audio = re.search(r'TYPE=AUDIO[^\n]*URI="([^"]+)"', master_text)
    return best, audio.group(1) if audio else None


def fetch_window(manifest_url, start_s, end_s, out_path, ffmpeg, get=_get, margin=MARGIN, log=None):
    """Write `out_path` covering [start_s - margin, end_s + margin] of the day's recording from its
    fMP4 segments, sound muxed on its own timestamps. Returns the recording time the file starts at."""
    from src import hlsfetch
    base = manifest_url.rsplit("/", 1)[0]
    master = get(manifest_url).decode("utf-8", "replace")
    v_uri, a_uri = rendition(master)
    if not v_uri or not a_uri:
        raise RuntimeError("HouseLive: no video or audio rendition in the manifest")
    lo, hi = max(0.0, start_s - margin), end_s + margin
    stem = os.path.splitext(out_path)[0]
    parts, first = {}, None
    for kind, uri in (("v", v_uri), ("a", a_uri)):
        ptext = get(base + "/" + uri).decode("utf-8", "replace")
        pbase = (base + "/" + uri).rsplit("/", 1)[0]
        segs, seg_first = hlsfetch.segments_for(ptext, lo, hi)
        if not segs:
            raise RuntimeError("HouseLive: no segments cover %.0f-%.0fs" % (lo, hi))
        if kind == "v":
            first = seg_first
        init = re.search(r'#EXT-X-MAP:URI="([^"]+)"', ptext)
        parts[kind] = "%s-%s.mp4" % (stem, kind)
        # four at a time, written in order: one by one, a five-minute speech took over eight minutes
        from concurrent.futures import ThreadPoolExecutor
        with open(parts[kind], "wb") as fh, ThreadPoolExecutor(max_workers=4) as pool:
            if init:
                fh.write(get(pbase + "/" + init.group(1)))
            for blob in pool.map(lambda s: get(pbase + "/" + s), segs):
                fh.write(blob)
        if log:
            log("  HouseLive: %d %s segment(s) from %.0fs" % (len(segs), "video" if kind == "v" else "audio",
                                                              seg_first))
    # on the streams' own timestamps (5 December 2026): without -copyts each part's start is zeroed apart,
    # and a sound fragment that begins a little before or after the picture's lands that much off it
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-copyts", "-i", parts["v"], "-copyts", "-i", parts["a"],
                    "-map", "0:v:0", "-map", "1:a:0", "-c", "copy", "-muxpreload", "0", "-muxdelay", "0",
                    "-movflags", "+faststart", out_path],
                   check=True, capture_output=True, stdin=subprocess.DEVNULL)
    for p in parts.values():
        os.remove(p)
    return first


def find_speech(day, name, get=_get):
    """The member's longest turn on the House floor that day -> {"hls", "start", "end", "page"} or
    None, with the day's turns for the answer."""
    rec = day_record(day, get=get)
    if not rec or not rec.get("captions"):
        return None
    cl = cues(get(rec["captions"]).decode("utf-8", "replace"))
    got = turns(cl, _surname(name))
    if not got:
        return dict(rec, turns=[])
    a, b = max(got, key=lambda s: s[1] - s[0])
    said = " ".join(t for x, _y, t in cl if a <= x < b).replace(LABEL, " ")
    # the live captions run behind the sound: the turn's words are heard LAG seconds before they're captioned
    return dict(rec, start=max(0.0, a - LAG), end=b - LAG, turns=got, text=" ".join(said.split()).lower())
