"""Mexico's plenary video for clips: the Canal del Congreso VOD, 4 December 2026.

Chris, 4 December 2026: "Yes build Mexico". The Reglamento del Canal de
Televisión del Congreso General, art. 6: "La señal y los contenidos del Canal
serán públicos. Podrán ser empleados por cualquier medio de comunicación,
mencionando la fuente y respetando el logotipo del Canal" (read in the 2005
DOF text; the 2017 consolidation is quoted the same in search results, but its
official copies time out from the UK). So: credit "Fuente: Canal del
Congreso", the Canal's logo left on screen (no crop: the whole picture,
letterboxed), our logo clear of it.

vod.canaldelcongreso.gob.mx (no robots rules of its own) is a keyless API:

    /api/videos                         every item: id, title ("19/11/2026 Sesión
                                        Ordinaria de la H. Cámara de Diputados."),
                                        duration "HH:MM:SS:FF", customCreatedAt
    /api/videos/<id>/stream?resolution= an MP4 that answers byte ranges, so
                                        ffmpeg reads only the stretch it seeks to

The Canal publishes whole sessions with no speaker index. The Cámara's
Crónica (tools/mx_chamber.py, in the raw archive) gives every turn of the
session in order, so a speech's place in the record's text is its rough place
in the video. A wide stretch of low-resolution sound around that place is
heard with a fast model to find the speech's opening words; then only the
speech itself is fetched at 720p and cut on its own words.
"""

import datetime
import glob
import gzip
import json
import os
import re
import subprocess
import urllib.request

API = "https://vod.canaldelcongreso.gob.mx/api"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
HALF = 15 * 60.0                # heard either side of the estimate
LOCATE_MODEL = "tiny"           # fast: only to find the opening, the cut hears it again with "small"
CAP = 15 * 60.0                 # never more than fifteen minutes of a session fetched at full size


def user_agent():
    from src import http
    return http.USER_AGENT_TEMPLATE.format(contact=http.DEFAULT_CONTACT)


def _get(url, timeout=120):
    req = urllib.request.Request(url, headers={"User-Agent": user_agent()})
    with urllib.request.urlopen(req, timeout=timeout) as fh:
        return fh.read()


def seconds(duration):
    """'03:10:28:28' (hours, minutes, seconds, frames) -> 11428.0"""
    parts = [int(p) for p in (duration or "0").split(":")]
    while len(parts) < 4:
        parts.insert(0, 0)
    h, m, s, _f = parts[-4:]
    return float(h * 3600 + m * 60 + s)


def session(day, get=_get, chamber="Diputados"):
    """The day's plenary on the Canal -> {"id", "title", "duration"} or None (the longest if several)."""
    items = json.loads(get(API + "/videos").decode("utf-8"))
    want = re.compile(r"Diputados" if chamber == "Diputados" else r"Senado", re.I)
    got = [v for v in items if v.get("customCreatedAt") == day.isoformat() and re.search(r"Sesi[oó]n", v.get("title") or "")
           and want.search(v.get("title") or "") and v.get("allowDownload") is not False]
    if not got:
        return None
    v = max(got, key=lambda v: seconds(v.get("duration")))
    return {"id": v["id"], "title": v["title"].strip(), "duration": seconds(v.get("duration"))}


def stream(video_id, resolution="720p"):
    return "%s/videos/%s/stream?resolution=%s" % (API, video_id, resolution)


def place(day, n, text_start, raw=RAW):
    """Where turn `n` sits in the day's Crónica, as a fraction of the record's text, or None.
    The raw page is matched by the turn's own opening words."""
    from tools import mx_chamber as mc
    head = " ".join((text_start or "").split()[:8])
    for path in sorted(glob.glob(os.path.join(raw, "*", "mx-chamber_doc-%s*.json.gz" % day.isoformat()))):
        try:
            page = gzip.decompress(open(path, "rb").read()).decode("latin-1")
            turns = mc.speeches(page)
        except Exception:                                   # noqa: BLE001 - another layout: try the next
            continue
        total = sum(len(t.get("text") or "") for t in turns) or 1
        done = 0
        for t in turns:
            if t.get("n") == n and (not head or " ".join((t.get("text") or "").split()[:8]) == head):
                return done / total
            done += len(t.get("text") or "")
    return None


def cut_stretch(url, lo, hi, out_path, ffmpeg, audio_only=False):
    """Write [lo, hi] seconds of the remote MP4 to `out_path`: ffmpeg seeks with byte ranges."""
    cmd = [ffmpeg, "-y", "-loglevel", "error", "-user_agent", user_agent(), "-ss", "%.2f" % max(0.0, lo),
           "-i", url, "-t", "%.2f" % (hi - max(0.0, lo))]
    cmd += (["-vn", "-ac", "1", "-ar", "16000"] if audio_only else ["-map", "0:v:0", "-map", "0:a:0", "-c", "copy",
                                                                    "-movflags", "+faststart"])
    subprocess.run(cmd + [out_path], check=True, capture_output=True, stdin=subprocess.DEVNULL, timeout=3600)


def locate(video_id, estimate, speech_text, ffmpeg, workdir, log=None, half=HALF):
    """Seconds into the session where the speech's opening words are heard, or None."""
    from src import alignclip
    os.makedirs(workdir, exist_ok=True)
    lo = max(0.0, estimate - half)
    wav = os.path.join(workdir, "locate-%s-%d.wav" % (video_id, int(lo)))
    cut_stretch(stream(video_id, "360p"), lo, estimate + half, wav, ffmpeg, audio_only=True)
    words = alignclip.transcribe(wav, wav + ".16k.wav", ffmpeg, model_size=LOCATE_MODEL,
                                 words_json=wav + ".words.json", log=lambda *_a: None, language="es")
    head = " ".join((speech_text or "").split()[:30])
    got = alignclip.align([tuple(w) for w in words], head, min_ratio=0.45) if words else None
    if log:
        log("  Canal del Congreso: heard %.0f-%.0fs, %s" % (lo, estimate + half,
                                                           "found at %.0fs" % (lo + got[0]) if got else "not found"))
    return lo + got[0] if got else None
