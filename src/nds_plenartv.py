"""Niedersachsen's Landtag on Plenar-TV (plenartv.landtag-niedersachsen.de), for the clip lane by name and day.

Chris, 7 December 2026 (07:07), "Yes to all 3 and continue", answering "Accept the Niedersachsen video terms for
clipping": the site's terms notice was accepted, and clips rest on fair dealing (config `de-ni`). robots.txt
(plenartv.landtag-niedersachsen.de, plenartv.de: `User-agent: * Allow: /`; api.plenartv.de and vod.plenartv.de
answer no file; read 7 December 2026) names no agent of ours.

The player's own API (api.plenartv.de, keyless):

  /session/year/<Y>        the year's Tagungsabschnitte, each with its id
  /session/<id>            its meetings (Sitzungen), one a day, with meetingDate
  /meeting/<id>            the day's agenda items; each subject has its streamFileName, its video offset and
                           speakerTimings: name, surname, fraktion, function, start/stopTimeInStreamSecs

The stream is HLS at vod.plenartv.de/stream/<streamFileName>/index.m3u8, which the server itself trims to
&start=<s>&end=<s> in ten-second segments named index<N>.ts (segment N starts at 10*N s into the stream). Only the
stretch is fetched. Two seconds between API calls.
"""

import json
import math
import os
import re
import time
import unicodedata

API = "https://api.plenartv.de"
VOD = "https://vod.plenartv.de/stream/%s/index.m3u8?&start=%d&end=%d"
PAGE = "https://plenartv.landtag-niedersachsen.de/"
RAW = os.path.join("data", "raw", "de-ni")
PAUSE = 2.0
SEGMENT = 10
CHAIR = re.compile(r"(landtagspr[äa]sident|vizepr[äa]sident)", re.I)


def _get(url):
    from src import es_video
    return es_video._get(url)


def fold(text):
    t = unicodedata.normalize("NFKD", text or "")
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).lower().replace("-", " ").split())


def _json(day, name, url, get):
    body = get(url)
    folder = os.path.join(RAW, day.isoformat())
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, name), "wb") as fh:
        fh.write(body if isinstance(body, bytes) else body.encode())
    return json.loads(body)


def meeting(day, get=_get, sleep=time.sleep):
    """The day's meeting (agenda with speaker timings), or None when the Landtag didn't sit."""
    for s in _json(day, "sessions-%d.json" % day.year, API + "/session/year/%d" % day.year, get) or []:
        if not (s.get("sessionStart") or "") <= day.isoformat() <= (s.get("sessionEnd") or ""):
            continue
        sleep(PAUSE)
        full = _json(day, "session-%s.json" % s["id"], API + "/session/%s" % s["id"], get)
        for m in full.get("meetings") or []:
            if m.get("meetingDate") == day.isoformat():
                sleep(PAUSE)
                return _json(day, "meeting-%s.json" % m["id"], API + "/meeting/%s" % m["id"], get)
    return None


def matches(asked, first, last):
    want, got = fold(asked).split(), fold("%s %s" % (first or "", last or "")).split()
    return bool(want and got) and (set(want) <= set(got) or (len(want) == 1 and fold(last).split()[-1:] == want))


def turns(meeting_, name):
    """[{"start", "end", "stream", "offset", "who", "party", "item"}] for each speech of `name`, in order."""
    out = []
    for item in meeting_.get("items") or []:
        for subject in item.get("subjectOfItems") or []:
            stream = subject.get("streamFileName") or (subject.get("video") or {}).get("streamFileName")
            if not stream:
                continue
            offset = float((subject.get("video") or {}).get("offset") or 0)
            for t in subject.get("speakerTimings") or []:
                if CHAIR.search(t.get("function") or "") or not matches(name, t.get("name"), t.get("surname")):
                    continue
                a, b = t.get("startTimeInStreamSecs"), t.get("stopTimeInStreamSecs")
                if a is None or b is None or b <= a:
                    continue
                out.append({"start": float(a), "end": float(b), "stream": stream, "offset": offset,
                            "who": "%s %s" % (t.get("name") or "", t.get("surname") or ""),
                            "party": t.get("fraktion") or "", "item": " ".join((subject.get("title") or "").split())})
    return sorted(out, key=lambda t: t["start"])


def find(day, name, get=_get, sleep=time.sleep):
    """-> {"sat": bool, "turns": [...]}."""
    m = meeting(day, get, sleep)
    return {"sat": m is not None, "turns": turns(m, name) if m else []}


def window(turn):
    """(playlist URL, start, end): the server's own trim, a segment's margin either side; start and end in
    stream seconds."""
    a, b = turn["start"] + turn["offset"], turn["end"] + turn["offset"]
    return VOD % (turn["stream"], int(math.floor(a)) - SEGMENT, int(math.ceil(b)) + SEGMENT), a, b


def lead(playlist, start):
    """Seconds into the trimmed playlist where `start` falls: its first segment, index<N>.ts, begins at
    SEGMENT * N stream seconds (index587.ts at 5870 s, read 7 December 2026)."""
    got = re.search(r"index(\d+)\.ts", playlist)
    if not got:
        raise ValueError("no segments in the playlist")
    return start - SEGMENT * int(got.group(1))


def fetch_stretch(url, start, end, out_path, ffmpeg, get=_get, height=720):
    import subprocess
    from src.es_video import user_agent
    body = get(url)
    skip = lead(body.decode("utf-8", "replace") if isinstance(body, bytes) else body, start)
    if skip < 0:
        raise ValueError("the playlist starts after the speech")
    cmd = [ffmpeg, "-y", "-v", "error", "-user_agent", user_agent(), "-i", url, "-ss", "%.3f" % skip,
           "-t", "%.3f" % (end - start), "-vf", "scale=-2:%d" % height, "-c:v", "libx264", "-preset", "veryfast",
           "-crf", "20", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out_path]
    subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=1800, stdin=subprocess.DEVNULL)
