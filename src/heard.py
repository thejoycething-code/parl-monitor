"""Sittings heard on request, for chambers whose video carries no words (no captions, no transcript).

Chris, 6 December 2026 (08:47): "for places where it isn't possible transcribe for me. On the Mini for now".
A request ("clip Jill Green in the New Brunswick Legislature on 4 December") for a sitting not yet heard is
queued and answered at once ("Queued: ..."); a hearer, started beside the clip lane and never inside it, hears
the queued sittings one at a time on the Mini, keeps each one's timed words for 30 days (so a second request
for the same sitting is answered at once), and drops each waiting Slack tag back into James Bot's inbox, so
the clip lane takes it again, now with the words. Nothing is paid for: Whisper runs on the Mini (MLX on its
GPU when installed, else faster-whisper on its CPU; see `engine`).
"""

import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDER = os.environ.get("HEARD_WORDS") or os.path.join(os.path.expanduser("~"), "runner", "heard")
QUEUE = os.path.join(FOLDER, "queue")
KEEP_DAYS = 30
# seconds of hearing per second of sitting, measured on the Mini (6 December 2026); used for the estimate only
SPEED = {"mlx": 0.05, "faster-whisper": 0.14}   # 30 min of the Sabor: 91 s and 245 s; the Marche: 79 s
MLX_PYTHON = os.path.join(os.path.expanduser("~"), "runner", "mlxw", "bin", "python")
MLX_MODEL = "mlx-community/whisper-large-v3-turbo"


# Hosts whose files ffmpeg's TLS cannot read straight through (22 December 2026: BC's video archive stalls ffmpeg
# 390 KB into a sitting's MP4, from the laptop and the Mini, where curl reads it at 5 MB/s): fetched whole first.
WHOLE_FIRST = ("hansard.leg.bc.ca",)
RETRY_403 = 120                     # seconds before the one retry of a YouTube download its servers refused


def _whole(url, path, chunk=1 << 20):
    """The file at `url` saved to `path` (urllib, with config/tls's intermediates) -> path."""
    import urllib.request
    from src.http import tls_context
    req = urllib.request.Request(url, headers={"User-Agent": _ua()})
    with urllib.request.urlopen(req, timeout=60, context=tls_context()) as r, open(path, "wb") as fh:
        while True:
            b = r.read(chunk)
            if not b:
                break
            fh.write(b)
    return path


class Queued(ValueError):
    """A sitting queued for hearing: the message says so, and when the clip will follow."""


def key_of(text):
    return re.sub(r"[^a-z0-9-]+", "-", (text or "").lower()).strip("-")[:120]


def path_of(key, folder=None):
    return os.path.join(folder or FOLDER, "%s.words.json" % key)


def failed(key, folder=None, now=time.time):
    """Why the sitting couldn't be heard in the last day, or None (a failure is not queued again for a day)."""
    p = os.path.join(folder or FOLDER, "%s.failed" % key)
    if not os.path.exists(p) or now() - os.path.getmtime(p) > 86400:
        return None
    with open(p, encoding="utf-8") as fh:
        return fh.read().strip() or "unknown"


def words(key, folder=None):
    """[(seconds, word)] heard, or None when the sitting has not been heard yet."""
    p = path_of(key, folder)
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as fh:
        return [tuple(w) for w in json.load(fh)["words"]]


def engine():
    """The quickest free hearer installed: "mlx" (Whisper on the Mini's GPU), else "faster-whisper"."""
    return "mlx" if os.path.exists(MLX_PYTHON) else "faster-whisper"


def waiting(folder=None):
    """The queued jobs, oldest first."""
    q = os.path.join(folder or FOLDER, "queue")
    try:
        names = sorted(n for n in os.listdir(q) if n.endswith(".json"))
    except OSError:
        return []
    out = []
    for n in names:
        try:
            with open(os.path.join(q, n), encoding="utf-8") as fh:
                out.append(json.load(fh))
        except (OSError, ValueError):
            continue
    return sorted(out, key=lambda j: j.get("queued", 0))


# seconds of fetching per second of sitting, by source: video.isilive.ca's whole-day MP4 (New Brunswick's 4
# December, 3 h 22 min and 5.5 GB, read in 25 minutes on 6 December 2026); YouTube's sound alone in seconds
FETCH = {"url": 0.125, "youtube": 0.01}


def minutes(seconds, ahead=0.0, source=None):
    fetch = FETCH["youtube" if (source or {}).get("youtube") else "url"]
    return max(5, int(round(((ahead + (seconds or 3 * 3600)) * (SPEED[engine()] + fetch) + 300) / 60.0 / 5.0)) * 5)


def ask(key, source, label, tag=None, seconds=None, folder=None, start=None, now=time.time, reason="has no captions"):
    """Queues the sitting (once; a second request joins the first) and raises Queued with the reply.
    `source`: {"url": a media URL ffmpeg reads} or {"youtube": video id}, with "lang" (a Whisper language)."""
    folder = folder or FOLDER
    why = failed(key, folder, now)
    if why:
        raise ValueError("I couldn't transcribe %s on the Mini (%s). Attach the video, or a link with the times."
                         % (label, why))
    q = os.path.join(folder, "queue")
    os.makedirs(q, exist_ok=True)
    path = os.path.join(q, "%s.json" % key)
    jobs = waiting(folder)
    ahead = sum((j.get("seconds") or 3 * 3600) for j in jobs if j["key"] != key)
    job = next((j for j in jobs if j["key"] == key), None) or {
        "key": key, "source": source, "label": label, "seconds": seconds, "queued": now(), "tags": []}
    if tag and tag.get("channel") and tag.get("ts") and all(t.get("ts") != tag["ts"] for t in job["tags"]):
        job["tags"].append({k: tag.get(k) for k in ("channel", "ts", "thread_ts", "text", "user")})
    with open(path + ".part", "w", encoding="utf-8") as fh:
        json.dump(job, fh, ensure_ascii=False)
    os.replace(path + ".part", path)
    (start or start_hearer)()
    raise Queued("Queued: %s %s, so I'm transcribing it on the Mini first (about %d minutes%s). "
                 "I'll cut the clip here as soon as it's heard."
                 % (label, reason, minutes(seconds, ahead, source), ", after %d other sitting%s" % (len(jobs), "" if len(jobs) == 1 else "s")
                    if [j for j in jobs if j["key"] != key] else ""))


def start_hearer():
    """Starts the hearer beside the clip lane (its own session, so the lane never waits on it); a hearer
    already at work is left to it (tools/heard.py holds a lock)."""
    os.makedirs(FOLDER, exist_ok=True)
    subprocess.Popen([sys.executable, os.path.join(ROOT, "tools", "heard.py"), "run"], cwd=ROOT,
                     stdin=subprocess.DEVNULL, stdout=open(os.path.join(FOLDER, "hearer.log"), "a"),
                     stderr=subprocess.STDOUT, start_new_session=True)


def _audio(source, wav, ffmpeg):
    """The sitting's sound as 16 kHz mono WAV."""
    url = source.get("url")
    if source.get("youtube"):
        # 8 December 2026: the stream's own address (-g) answers ffmpeg 403 (it is bound to yt-dlp's session),
        # so yt-dlp fetches the sound itself and ffmpeg reads the file
        import glob
        from src import es_youtube as yt
        folder = os.path.dirname(wav)
        fetch = ["-f", "ba/b", "-o", os.path.join(folder, "source.%(ext)s"),
                 "https://www.youtube.com/watch?v=%s" % source["youtube"]]
        try:
            yt._run(fetch, timeout=4 * 3600)
        except OSError as e:
            # 22 December 2026: YouTube's video servers answered a whole download 403 now and then (the Hessian and
            # Durango sittings, a Balearic committee), and the same download went through minutes later: once more,
            # after a pause. A bot check is never retried.
            if "HTTP Error 403" not in str(e) or "not a bot" in str(e):
                raise
            for left in glob.glob(os.path.join(folder, "source.*")):
                os.remove(left)
            time.sleep(RETRY_403)
            yt._run(fetch, timeout=4 * 3600)
        got = sorted(glob.glob(os.path.join(folder, "source.*")))
        if not got:
            raise OSError("yt-dlp fetched no sound for %s" % source["youtube"])
        url = got[0]
    elif url:
        from src import us_relay
        if us_relay.carries(url):       # New Jersey's: only a GitHub runner reaches it
            url = us_relay.sound(url, os.path.join(os.path.dirname(wav), "source.ogg"), span=source.get("span"))
        elif re.match(r"https?://([^/]+)", url) and re.match(r"https?://([^/]+)", url).group(1) in WHOLE_FIRST:
            url = _whole(url, os.path.join(os.path.dirname(wav), "source" + os.path.splitext(url.split("?")[0])[1]))
    ua = ["-user_agent", _ua()] if re.match(r"https?://", url) else []   # a local file takes no user agent
    from src.http import ffmpeg_env       # intermediates a host leaves out (config/tls): BC's video archive;
    #                                       and a routed host's in-country proxy (config/geo_routes.yaml): Ohio
    subprocess.run([ffmpeg, "-v", "error", "-y"] + ua + ["-i", url, "-vn", "-ac", "1", "-ar", "16000", wav],
                   check=True, timeout=4 * 3600, stdin=subprocess.DEVNULL, env=ffmpeg_env(url=url))


def _ua():
    from src.es_video import user_agent
    return user_agent()


def hear_mlx(wav, lang):
    """Whisper large-v3-turbo on the Mini's GPU (mlx-whisper, in its own venv) -> [(seconds, word)]."""
    code = ("import json,sys,mlx_whisper as m;"
            "r=m.transcribe(sys.argv[1],path_or_hf_repo=sys.argv[2],language=sys.argv[3] or None,word_timestamps=True,"
            "condition_on_previous_text=False);"
            "print(json.dumps([[round(w['start'],2),w['word'].strip()] for s in r['segments'] for w in s.get('words',[])]))")
    got = subprocess.run([MLX_PYTHON, "-c", code, wav, MLX_MODEL, lang or ""], capture_output=True, text=True,
                         check=True, timeout=6 * 3600, stdin=subprocess.DEVNULL)
    return [tuple(w) for w in json.loads(got.stdout.strip().splitlines()[-1]) if w[1]]


def hear_fw(wav, lang, ffmpeg):
    from src import alignclip
    got = alignclip.transcribe(wav, wav + ".16k.wav", ffmpeg, model_size="small" if lang != "en" else "small.en",
                               language=lang, log=lambda *_a: None)
    return [(round(a, 2), w) for w, a, _b in got]


def hear(job, ffmpeg, folder=None, hear_fn=None):
    folder = folder or FOLDER
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "sitting.wav")
        if hear_fn is None:
            _audio(job["source"], wav, ffmpeg)
            lang = job["source"].get("lang")
            got = hear_mlx(wav, lang) if engine() == "mlx" else hear_fw(wav, lang, ffmpeg)
        else:
            got = hear_fn(job)
    record = {"key": job["key"], "label": job["label"], "source": job["source"], "engine": engine(),
              "heard_on": datetime.date.today().isoformat(), "words": got}
    p = path_of(job["key"], folder)
    with open(p + ".part", "w", encoding="utf-8") as fh:
        json.dump(record, fh, ensure_ascii=False)
    os.replace(p + ".part", p)
    return len(got)


def prune(folder=None, keep_days=KEEP_DAYS, now=None):
    folder = folder or FOLDER
    if not os.path.isdir(folder):
        return 0
    cut = (now or time.time()) - keep_days * 86400
    gone = 0
    for name in os.listdir(folder):
        p = os.path.join(folder, name)
        if name.endswith((".words.json", ".part", ".failed")) and os.path.getmtime(p) < cut:
            os.remove(p)
            gone += 1
    return gone


def inbox():
    """James Bot's inbox folder (config slack.inbox), where a tag dropped is taken again by the clip lane."""
    import yaml
    with open(os.path.join(ROOT, "config", "live-clip.yaml"), encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh) or {}
    return os.path.expanduser(((cfg.get("slack") or {}).get("inbox")) or "")


def run(ffmpeg, folder=None, hear_fn=None, drop=None, log=print):
    """Hears every queued sitting, oldest first; after each, its waiting tags go back to the inbox -> heard."""
    folder = folder or FOLDER
    prune(folder)
    heard = 0
    while True:
        jobs = waiting(folder)
        if not jobs:
            return heard
        job = jobs[0]
        t0 = time.time()
        try:
            n = hear(job, ffmpeg, folder, hear_fn)
            log("  heard %s: %d words in %d s" % (job["label"], n, time.time() - t0))
            heard += 1
        except (OSError, subprocess.SubprocessError, ValueError, IndexError) as e:
            log("  [gap] %s: not heard (%s: %s)" % (job["label"], e.__class__.__name__, str(e)[:160]))
            with open(os.path.join(folder, "%s.failed" % job["key"]), "w", encoding="utf-8") as fh:
                fh.write(e.__class__.__name__)
        try:
            os.remove(os.path.join(folder, "queue", "%s.json" % job["key"]))
        except FileNotFoundError:       # withdrawn while it was heard (22 December 2026: the hearer stopped there,
            pass                        # leaving the jobs behind it until the next request started it again)
        for tag in job.get("tags") or []:
            (drop or _drop)(tag)


def _drop(tag):
    folder = inbox()
    if not folder:
        return
    os.makedirs(folder, exist_ok=True)
    p = os.path.join(folder, "heard-%s.json" % str(tag["ts"]).replace(".", ""))
    with open(p + ".part", "w", encoding="utf-8") as fh:
        json.dump(tag, fh, ensure_ascii=False)
    os.replace(p + ".part", p)
