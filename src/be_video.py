"""The Belgian Chamber's plenary video (media.lachambre.be), for the clip lane.

Fair dealing (Chris, 5 December 2026, 11:42: "Clip all under fair dealing: ... Belgium"): config/clip-sources.yaml
`be`. The Chamber's own video archive API (media.lachambre.be/api/archive, the site's player's source) lists
each meeting newest first, fifty to a page (`continueKey`), with its MP4 (www1.lachambre.be/broadcast_lq_x/<stream>,
the site's own "Download video") and, per meeting, an event table: each speaker's turn as an offset into that
MP4 ("Wouter VERMEERSCH", "min. Annelies VERLINDEN", "1M Bart DE WEVER", "Voorzitter - Président"). A turn runs
to the next event. Only the stretch is fetched (ffmpeg reads byte ranges). Five seconds between the API's
pages (the Crawl-delay robots.txt gave on 11 October 2026; it now answers 403, read as no rules).
"""

import json
import os
import re
import time
import unicodedata

API = "https://media.lachambre.be/api/archive"
MP4 = "https://www1.lachambre.be/broadcast_lq_x/%s"
RAW = os.path.join("data", "raw", "be-video")
PAUSE = 5.0
LONGEST = 900
LAG = 6.0          # 3 December 2026: Sophie Thémont at the rostrum 5 s before her event's mark
CHAIR = re.compile(r"\b(voorzitter|voorzitster|president|presidente)\b", re.I)


def _get(url):
    from src import es_video
    return es_video._get(url)


def fold(text):
    t = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in t if not unicodedata.combining(c)).lower().replace("-", " ")


def _archived(url, day, name, get):
    body = get(url)
    folder = os.path.join(RAW, day.isoformat())
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, name), "wb") as fh:
        fh.write(body)
    return body


def plenaries(day, get=_get, sleep=time.sleep, pages=6, kinds=("P",)):
    """The Chamber's meetings that day of the kinds asked (P: plenary; U: a committee, 20 December 2026), earliest
    first."""
    out, cont = [], None
    for n in range(pages):
        if n:
            sleep(PAUSE)
        url = API + "?limit=50" + ("&continueKey=" + cont if cont else "")
        listing = json.loads(_archived(url, day, "archive-%d.json" % n, get))
        items = listing.get("items") or []
        for m in items:
            if m.get("meetingType") in kinds and (m.get("startTime") or "")[:10] == day.isoformat():
                out.append(m)
        cont = listing.get("continueKey")
        if not cont or not items or any((m.get("startTime") or "")[:10] < day.isoformat() for m in items):
            break                   # newest first: a page reaching past the day holds all of it
    return sorted(out, key=lambda m: m.get("startTime") or "")


def meeting(key, day, get=_get):
    return json.loads(_archived(API + "/" + key, day, "meeting-%s.json" % key, get))


def _secs(t):
    h, m, s = (t or "0:0:0").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def speaker_name(label):
    """'min. Annelies VERLINDEN' -> 'Annelies Verlinden'; '1M Bart DE WEVER' -> 'Bart De Wever'."""
    t = re.sub(r"\s*\(.*?\)\s*", " ", label or "")
    t = re.sub(r"^(min\.|1m|ss\.|vp\.?)\s+", "", t.strip(), flags=re.I)
    return " ".join(w.capitalize() if w.isupper() and len(w) > 1 else w for w in t.split())


def turns(meeting_, name):
    """[(start, end, label, party)] seconds into the meeting's MP4 for each turn of `name`, in order."""
    events = [e for t in (meeting_.get("eventTable") or {}).get("topics") or [] for e in t.get("events") or []
              if e.get("time")]
    events.sort(key=lambda e: _secs(e["time"]))
    want = set(fold(name).split())
    out = []
    for i, e in enumerate(events):
        label = e.get("speaker") or ""
        got = set(fold(speaker_name(label)).split())
        if not want or not got or CHAIR.search(fold(label)) or not (want <= got or (len(want & got) >= 2)):
            continue
        a = _secs(e["time"])
        # the next event is marked as that speaker reaches the rostrum, a few seconds after this one stops
        b = _secs(events[i + 1]["time"]) - LAG if i + 1 < len(events) else a + LONGEST
        if min(b, a + LONGEST) > a:         # a committee's chair can be marked a second before the speaker
            out.append((a, min(b, a + LONGEST), label, e.get("party") or ""))
    return out


def find(day, name, get=_get, sleep=time.sleep, kinds=("P",)):
    """[{meeting, turns}] for each meeting that day of the kinds asked where `name` spoke. A committee's table
    gives "Dillen Marijke" and the chair as "président"."""
    out = []
    for m in plenaries(day, get, sleep, kinds=kinds):
        sleep(PAUSE)
        full = meeting(m["key"], day, get)
        ts = turns(full, name)
        if ts:
            out.append({"meeting": full, "turns": ts})
    return out


def title(meeting_, language="fr"):
    for t in meeting_.get("title") or []:
        if t.get("language") == language and t.get("value"):
            return t["value"]
    return ""


def fetch_stretch(mp4, lo, hi, out_path, ffmpeg, height=720, relay=True):
    """[lo, hi] seconds of the meeting's MP4, re-encoded; the file is one input, picture and sound on one clock.

    5 December 2026: the lane's bundled ffmpeg (macOS SecureTransport) cannot agree TLS with www1.lachambre.be
    ("Unable to negotiate TLS/SSL session: -9806"); an ffmpeg built on OpenSSL can. A TLS refusal is tried
    again with the system's ffmpeg. A recording only a GitHub runner reaches (New Jersey's) is cut there."""
    import shutil
    import subprocess
    from src.es_video import user_agent
    from src.http import ffmpeg_env
    if relay:
        from src import us_relay
        if us_relay.carries(mp4):
            us_relay.cut(mp4, lo, hi, out_path)
            return
    pre = max(0.0, lo - 4.0)
    tail = ["-y", "-v", "error", "-user_agent", user_agent(), "-ss", "%.3f" % pre, "-i", mp4,
            "-ss", "%.3f" % (lo - pre), "-t", "%.3f" % (hi - lo), "-vf", "scale=-2:%d" % height,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "160k",
            "-movflags", "+faststart", out_path]
    others = [p for p in (shutil.which("ffmpeg"), "/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg")
              if p and os.path.exists(p) and os.path.realpath(p) != os.path.realpath(ffmpeg)]
    for n, ff in enumerate([ffmpeg] + list(dict.fromkeys(others))):
        got = subprocess.run([ff] + tail, capture_output=True, text=True, timeout=1800, stdin=subprocess.DEVNULL,
                             env=ffmpeg_env(url=mp4))   # config/tls intermediates (BC); a routed host's proxy (Ohio)
        if got.returncode == 0:
            return
        if "TLS" not in got.stderr or n == len(others):
            raise subprocess.CalledProcessError(got.returncode, [ff] + tail, got.stdout, got.stderr)
