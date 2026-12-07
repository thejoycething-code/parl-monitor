"""The Croatian Sabor's sittings heard overnight, for the clip lane.

Chris, 6 December 2026 (06:50, answering "How should Croatia's Sabor clips work, with no captions?"):
"Transcribe nightly". The Sabor's own YouTube channel streams each sitting day whole ("4 12 2026 - 13. sjednica
Hrvatskoga sabora, 11. saziv"), with no captions at all. Whisper's multilingual "small" model hears the chair's
handover ("Za povredu poslovnika se javio kolega Ivo Zelić. Izvolite."); "base" does not (measured 5 December
2026: 10 minutes of the 1 December sitting heard in 80 seconds on the Mini, so a sitting of six hours takes
about 50 minutes). So jobs/hr-sabor-transcribe.sh hears each new sitting overnight and keeps its timed words
here, outside any clone, for 30 days; a request ("clip Ivo Zelić in the Sabor on 1 December") is then answered
from them at once (src/es_youtube.py, cc "hr"). Only the sitting's sound is read, through YouTube, under our
own user agent's tooling; nothing is fetched for a sitting already heard.
"""

import datetime
import json
import os
import re
import shutil
import subprocess
import tempfile
import time

CHANNEL = "UCZPtjvmbCqm2Wbl2FCsXb4Q"
SITTING = r"sjednica Hrvatskoga sabora"
MODEL = "small"
LANGUAGE = "hr"
KEEP_DAYS = 30
LOOK_BACK_DAYS = 7          # sittings this recent are heard, the newest first
FOLDER = os.environ.get("HR_SABOR_WORDS") or os.path.join(os.path.expanduser("~"), "runner", "hr-sabor-words")


def day_of(title):
    """'4 12 2026 - 13. sjednica ...' -> date(2026, 12, 4); None for a title not so dated."""
    m = re.match(r"\s*(\d{1,2})\s+(\d{1,2})\s+(\d{4})\b", title or "")
    if not m:
        return None
    try:
        return datetime.date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    except ValueError:
        return None


def path_of(video, folder=None):
    return os.path.join(folder or FOLDER, "%s.words.json" % video)


def words(video, folder=None):
    """[(seconds, word)] heard in the sitting, or None when it has not been heard yet."""
    p = path_of(video, folder)
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as fh:
        return [tuple(w) for w in json.load(fh)["words"]]


def due(listed, today, folder=None, look_back=LOOK_BACK_DAYS):
    """[(video, title, day)] of the listed sittings of the last `look_back` days not yet heard, newest first."""
    out = []
    for video, title in listed:
        if not re.search(SITTING, title or "", re.I):
            continue
        day = day_of(title)
        if day is None or not (today - datetime.timedelta(days=look_back) <= day <= today):
            continue
        if not os.path.exists(path_of(video, folder)):
            out.append((video, title, day))
    return sorted(out, key=lambda v: v[2], reverse=True)


def model():
    """Whisper large-v3-turbo on the Mini's GPU where mlx-whisper is installed (src/heard.py), else "small" on its
    CPU. Measured 6 December 2026 on 30 minutes of the 4 December sitting: turbo heard it in 91 s and 13 of the
    chair's "Izvolite" handovers, small in 245 s and 12, with the names less well."""
    from src import heard
    return "mlx-" + heard.MLX_MODEL.split("/")[-1] if heard.engine() == "mlx" else MODEL


def _hear(video, ffmpeg):
    """The sitting's sound -> [(seconds, word)], with Whisper's multilingual model in Croatian."""
    from src import es_youtube as yt
    from src import heard
    url = yt._run(["-g", "-f", "ba/b", "https://www.youtube.com/watch?v=%s" % video]).split()[0]
    if heard.engine() == "mlx":
        with tempfile.TemporaryDirectory() as tmp:
            wav = os.path.join(tmp, "sitting.wav")
            heard._audio({"url": url}, wav, ffmpeg)
            return heard.hear_mlx(wav, LANGUAGE)
    from src import alignclip
    with tempfile.TemporaryDirectory() as tmp:
        got = alignclip.transcribe(url, os.path.join(tmp, "sitting.wav"), ffmpeg, model_size=MODEL,
                                   language=LANGUAGE, log=lambda *_a: None)
    return [(round(a, 2), w) for w, a, _b in got]


def hear(video, title, day, ffmpeg, folder=None, hear_fn=None):
    """Hears one sitting and keeps its words (written whole, then moved into place)."""
    folder = folder or FOLDER
    os.makedirs(folder, exist_ok=True)
    got = (hear_fn or _hear)(video, ffmpeg)
    record = {"video": video, "title": title, "day": day.isoformat(), "model": model() if hear_fn is None else MODEL,
              "heard_on": datetime.date.today().isoformat(), "words": got}
    tmp = path_of(video, folder) + ".part"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(record, fh, ensure_ascii=False)
    os.replace(tmp, path_of(video, folder))
    return len(got)


def prune(folder=None, keep_days=KEEP_DAYS, now=None):
    """Removes transcripts older than `keep_days` (by when they were written) -> how many."""
    folder = folder or FOLDER
    if not os.path.isdir(folder):
        return 0
    cut = (now or time.time()) - keep_days * 86400
    gone = 0
    for name in os.listdir(folder):
        p = os.path.join(folder, name)
        if name.endswith((".words.json", ".part")) and os.path.getmtime(p) < cut:
            os.remove(p)
            gone += 1
    return gone


def nightly(today=None, folder=None, ffmpeg=None, list_fn=None, hear_fn=None, budget=None, log=print,
            clock=time.monotonic):
    """Hears each new sitting of the last week, newest first, while the budget (seconds) lasts; prunes old
    transcripts -> (heard, left). A sitting's hearing is never cut short: one is begun only while there is
    budget left, and the job's own time limit is the backstop."""
    from src import es_youtube as yt
    today = today or datetime.date.today()
    gone = prune(folder)
    if gone:
        log("  pruned %d transcript(s) over %d days old" % (gone, KEEP_DAYS))
    listed = (list_fn or (lambda: yt.listing(CHANNEL)))()
    todo = due(listed, today, folder)
    ffmpeg = ffmpeg or shutil.which("ffmpeg") or "ffmpeg"
    start, heard = clock(), 0
    for n, (video, title, day) in enumerate(todo):
        if budget is not None and clock() - start > budget:
            log("  [gap] %d sitting(s) left for tomorrow: out of time" % (len(todo) - n))
            return heard, len(todo) - n
        t0 = clock()
        try:
            count = hear(video, title, day, ffmpeg, folder, hear_fn)
        except (OSError, subprocess.SubprocessError, ValueError, IndexError) as e:
            log("  [gap] %s (%s): not heard (%s)" % (title, video, e.__class__.__name__))
            continue
        heard += 1
        log("  heard %s (%s): %d words in %d s" % (title, video, count, clock() - t0))
    if not todo:
        log("  no new sitting to hear")
    return heard, 0
