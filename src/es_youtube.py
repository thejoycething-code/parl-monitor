"""Spanish chambers whose sittings James Bot takes from the chamber's own YouTube channel, 4 December 2026.

Chris, 4 December 2026 (12:48): "If they're live on YouTube we can go for those". The chambers' own sites
turn our requests away or give no speech times, so for the chambers whose OWN channel carries their sittings
the speech is found and fetched there:

    Asamblea Regional de Murcia       UCGWt3Hunyq2i8Qso_de8x5g   "20261111 SESIÓN PLENARIA"
    Parlament de les Illes Balears    UCpLm25L3R1VVOQDFiSCCmDA   "PLE DEL PARLAMENT de dia 17/11/2026 ..."
    Parlament de Catalunya            UCeaOTM-Usz7hp4t43t6Kt2A   "Plens 03/12/26 09:00"
    Cortes de Castilla-La Mancha      UCnv_UB9qXkE8YWpDOp6_p2g   "Sesión Plenaria - 3/12/2026"

(The Senado's channel UCvux6CMNQuTBRZn3aaoTH7w carries only its institutional acts, the Parlamento de
Navarra's only old television programmes, and no channel of the Parlamento de Galicia was found: those three
stay on the attached file.)

A speech is found by the chair: the sitting's automatic captions (yt-dlp, json3) carry every "tiene la
palabra" / "té la paraula", and a turn is the member's when their surname comes just before it with no
president or minister named after it; it runs to the next one. Only that stretch is fetched: the two
renditions' own URLs (yt-dlp -g) are read by ffmpeg from the second asked for, both re-encoded, so the sound
stays on the picture (not --download-sections, whose copied sound ran late: src/hlsfetch.cut_window).
"""

import datetime
import glob
import json
import os
import re
import shutil
import subprocess
import tempfile

from src import es_video as ev

CHANNELS = {
    "es-mu": ("UCGWt3Hunyq2i8Qso_de8x5g", "Asamblea Regional de Murcia", "es"),
    "es-ib": ("UCpLm25L3R1VVOQDFiSCCmDA", "Parlament de les Illes Balears", "es"),
    "es-ct": ("UCeaOTM-Usz7hp4t43t6Kt2A", "Parlament de Catalunya", "ca"),
    "es-cm": ("UCnv_UB9qXkE8YWpDOp6_p2g", "Cortes de Castilla-La Mancha", "es"),
}
NOT_THEM = {"presidente", "presidenta", "president", "consejero", "consejera", "conseller", "consellera",
            "vicepresidente", "vicepresidenta", "vicepresident", "vicepresidenta", "ministro", "ministra"}
LOOK_BACK = 25                      # words before "la palabra" in which the member is named
LISTED = 80                         # newest videos looked through on each of the channel's tabs


def yt_dlp():
    for path in (shutil.which("yt-dlp"), os.path.expanduser("~/.local/bin/yt-dlp")):
        if path and os.path.exists(path):
            return path
    raise ValueError("yt-dlp isn't installed on the Mini (tools/macmini_setup.sh step 3).")


def _base():
    cmd = [yt_dlp(), "--no-warnings", "--no-progress"]
    node = shutil.which("node") or ("/opt/homebrew/bin/node" if os.path.exists("/opt/homebrew/bin/node") else None)
    if node:
        cmd += ["--js-runtimes", "node:%s" % node]
    return cmd


def _run(args, timeout=300):
    got = subprocess.run(_base() + args, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    if got.returncode != 0:
        raise OSError((got.stderr or "yt-dlp failed").strip().splitlines()[-1][:200])
    return got.stdout


def date_forms(day):
    """The ways the channels write a sitting's day in its title."""
    return {day.strftime("%Y%m%d"), day.strftime("%d/%m/%Y"), "%d/%d/%d" % (day.day, day.month, day.year),
            "%d/%02d/%d" % (day.day, day.month, day.year), day.strftime("%d/%m/%y"), day.strftime("%d-%m-%Y")}


def on_day(listing, day):
    """[(id, title)] -> those whose title carries the day, sittings (pleno, ple, plenaria) first."""
    forms = date_forms(day)
    got = [(i, t) for i, t in listing if any(re.search(r"(?<![\d/])%s(?![\d/])" % re.escape(f), t) for f in forms)]
    return sorted(got, key=lambda it: 0 if re.search(r"\bple(no|ns|naria)?\b", it[1], re.I) else 1)


def listing(channel):
    out = []
    for tab in ("streams", "videos"):
        try:
            text = _run(["--flat-playlist", "-I", "1:%d" % LISTED, "--print", "%(id)s\t%(title)s",
                         "https://www.youtube.com/channel/%s/%s" % (channel, tab)])
        except OSError:
            continue
        out += [tuple(line.split("\t", 1)) for line in text.splitlines() if "\t" in line]
    return out


def words_of(json3):
    """A json3 caption file -> [(seconds, word)]."""
    out = []
    for e in json3.get("events") or []:
        t0 = e.get("tStartMs", 0)
        for s in e.get("segs") or []:
            for w in (s.get("utf8") or "").split():
                out.append(((t0 + s.get("tOffsetMs", 0)) / 1000.0, w))
    return out


def turns(words, name):
    """The member's turns [(from, to)] in seconds: from each "tiene la palabra" given to them to the next.
    Every surname word asked for named just before it ("Martínez Alpañez", not "Martínez Nieto"), or the last
    one alone ("Gracias, señor Antelo"); the first surname alone only when neither is ever heard."""
    marks = [i for i in range(1, len(words) - 1)
             if ev.fold(words[i][1]) == "la" and ev.fold(words[i + 1][1]) in ("palabra", "paraula")
             and ev.fold(words[i - 1][1]) in ("tiene", "tienen", "te", "ten", "tens")]
    names = [w for w in ev.fold(name).split() if len(w) > 2]
    surnames = names[1:] or names
    found = set()
    for k, need in enumerate((surnames, surnames[-1:], surnames[:1])):
        if k == 2 and found:
            break
        for n, i in enumerate(marks):
            since = marks[n - 1] + 2 if n else 0          # never back past the floor given before
            before = [ev.fold(w) for _t, w in words[max(since, i - LOOK_BACK):i]]
            hits = [k for k, w in enumerate(before) if w in need]
            if not hits or not all(w in before for w in need) or set(before[hits[-1]:]) & NOT_THEM:
                continue
            start = words[i + 1][0] + 1.0
            end = words[marks[n + 1]][0] if n + 1 < len(marks) else start + 600
            found.add((start, end))
    return sorted(found)


def captions(video, lang, folder):
    _run(["--skip-download", "--write-auto-subs", "--sub-langs", "%s-orig,%s" % (lang, lang), "--sub-format", "json3",
          "-o", os.path.join(folder, "%(id)s.%(ext)s"), "https://www.youtube.com/watch?v=%s" % video])
    files = sorted(glob.glob(os.path.join(folder, "%s.*.json3" % video)))
    if not files:
        return []
    with open(files[0], encoding="utf-8") as fh:
        return words_of(json.load(fh))


def speeches(cc, day, name, list_fn=listing, captions_fn=captions):
    """The member's turns on `day` on the chamber's channel -> [{"video", "title", "at", "end"}], longest first."""
    channel, _house, lang = CHANNELS[cc]
    out = []
    with tempfile.TemporaryDirectory() as folder:
        for video, title in on_day(list_fn(channel), day):
            for a, b in turns(captions_fn(video, lang, folder), name):
                out.append({"video": video, "title": title, "at": a, "end": b})
    return sorted(out, key=lambda k: -(k["end"] - k["at"]))


def channel_of(video):
    return _run(["--print", "%(channel_id)s", "--skip-download", "https://www.youtube.com/watch?v=%s" % video]).strip()


def linked(text):
    """A YouTube link with times -> (video, from_s, to_s), or None when the message has no YouTube link."""
    m = re.search(r"https?://(?:www\.|m\.)?(?:youtube\.com/(?:watch\?v=|live/)|youtu\.be/)([\w-]{11})[^\s|>]*",
                  text or "")
    if not m:
        return None
    rest = (text[:m.start()] + " " + text[m.end():]).replace("|", " ")
    times = [ev.offset(t) for t in re.findall(r"(?<![\d:])(\d{1,2}:\d\d(?::\d\d)?)(?![\d:])", rest)]
    start = re.search(r"[?&]t=(\d+)s?", m.group(0))
    if len(times) >= 2:
        lo, hi = times[0], times[1]
    elif len(times) == 1 and start:
        lo, hi = float(start.group(1)), times[0]
    else:
        raise ValueError("Which stretch? Give the times into the video (\"clip <link> from 1:15:30 to 1:18:00\").")
    if not 0 < hi - lo <= 1800:
        raise ValueError("The end has to come after the start, and within half an hour of it.")
    return m.group(1), lo, hi


def fetch_stretch(video, lo, hi, out_path, ffmpeg, height=720):
    """[lo, hi] seconds of the video: its picture and sound renditions read from `lo`, both re-encoded."""
    urls = _run(["-g", "-f", "bv*[height<=%d][vcodec^=avc1]+ba[ext=m4a]/bv*[height<=%d]+ba/b" % (height, height),
                 "https://www.youtube.com/watch?v=%s" % video]).split()
    cmd = [ffmpeg, "-y", "-loglevel", "error"]
    for u in urls[:2]:
        cmd += ["-ss", "%.2f" % max(0.0, lo), "-i", u]
    cmd += ["-t", "%.2f" % (hi - max(0.0, lo)), "-map", "0:v:0", "-map", "%d:a:0" % (1 if len(urls) > 1 else 0),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "aac", "-b:a", "160k",
            "-movflags", "+faststart", out_path]
    subprocess.run(cmd, check=True, capture_output=True, stdin=subprocess.DEVNULL, timeout=1800)


def linked_quietly(text):
    """True when the message carries a YouTube link (times or not)."""
    return bool(re.search(r"https?://(?:www\.|m\.)?(?:youtube\.com/(?:watch\?v=|live/)|youtu\.be/)", text or ""))
