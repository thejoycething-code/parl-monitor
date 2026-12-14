"""Public pages of US legislatures that answer only US addresses, read through a GitHub runner.

Chris, 10 December 2026: geographic blocks on public parliamentary sites may be routed around in that country;
never bot checks or CAPTCHAs, and no paid routes. malegislature.gov and video.legislature.ne.gov time out from the
UK and refuse Tor's US exits, but answer GitHub's US runners. So one short run of .github/workflows/us-relay.yml
fetches the few pages a clip needs (a day's session list), and the Mini, which asked, reads them from the run's
artifact. Their recordings answer the UK and are cut on the Mini as usual. New Jersey's do not: for a host marked
`media`, a run also makes the sound the Mini hears, and later the stretch it clips.

Only the hosts under `github:` in config/geo_routes.yaml are ever asked. A 401, 403 or 429, a server error or a
challenge page is a failure here, as anywhere.

    fetch(["https://malegislature.gov/..."], follow=r"/Events/Sessions/Detail/\\d+") -> {url: text}   (the Mini)
    python3 -m src.us_relay run <folder>   (MODE, URLS ... in the environment)                      (the runner)
"""

import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "config", "geo_routes.yaml")
CACHE = os.environ.get("US_RELAY_CACHE") or os.path.join(os.path.expanduser("~"), "runner", "us-relay")
REPO = "thejoycething-code/parl-monitor"
WORKFLOW = "us-relay.yml"
MOST = 15                 # pages in one run
KEEP_S = 6 * 3600         # a request repeated after the sitting is heard is answered from here
WAIT_S = 300
MEDIA_WAIT_S = 1800       # a queued start, then the workflow's own 25 minutes
LONGEST_CUT = 3600
CHALLENGE = re.compile(r"captcha|cf-challenge|challenge-platform|_Incapsula_|Just a moment|validate\.perfdrive", re.I)


def hosts(path=CONFIG, media=False):
    """The hosts the relay may ask (config/geo_routes.yaml, `github:`); `media`: those whose recordings it reads."""
    import yaml
    with open(path, encoding="utf-8") as fh:
        return {str(r["host"]).lower() for r in (yaml.safe_load(fh) or {}).get("github") or []
                if not media or r.get("media")}


def allowed(url, listed=None):
    p = urllib.parse.urlsplit(url)
    return p.scheme == "https" and (p.hostname or "").lower() in (hosts() if listed is None else listed)


# --- on the runner ----------------------------------------------------------------------------------------------

def _get(url, listed):
    """One page, redirects followed only to listed hosts."""
    import urllib.request
    from src.es_video import user_agent

    class Redirects(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            if not allowed(newurl, listed):
                raise OSError("redirected off the listed hosts")
            return super().redirect_request(req, fp, code, msg, headers, newurl)
    req = urllib.request.Request(url, headers={"User-Agent": user_agent()})
    with urllib.request.build_opener(Redirects).open(req, timeout=40) as r:
        text = r.read(8_000_000).decode("utf-8", "replace")
    if len(text) < 15000 and CHALLENGE.search(text):
        raise OSError("a challenge page")
    return text


def run(urls, follow, out, listed=None, get=None, pause=1.0):
    """Fetches the URLs, and the links on them matching `follow`, into `out`; a host that refuses is left."""
    listed = hosts() if listed is None else listed
    os.makedirs(out, exist_ok=True)
    pat = re.compile(follow) if follow else None
    seeds, queue, index, stopped = list(urls), list(urls), {}, set()
    while queue and len(index) < MOST:
        url = queue.pop(0)
        host = urllib.parse.urlsplit(url).hostname
        if url in index:
            continue
        if not allowed(url, listed) or host in stopped:
            index[url] = {"error": "host stopped" if host in stopped else "not a listed host"}
            continue
        if index:
            time.sleep(pause)
        read_ = get or (lambda u: _get(u, listed))
        try:
            try:
                text = read_(url)
            except OSError as e:          # a slow answer is asked for once more; a refusal never is
                if not (isinstance(e, TimeoutError) or "timed out" in str(e)):
                    raise
                time.sleep(pause)
                text = read_(url)
        except (OSError, ValueError) as e:
            index[url] = {"error": str(e)[:200] or type(e).__name__}
            if getattr(e, "code", None) in (401, 403, 429) or "challenge" in str(e):
                stopped.add(host)
            continue
        name = "%03d" % len(index)
        with open(os.path.join(out, name), "w", encoding="utf-8") as fh:
            fh.write(text)
        index[url] = {"file": name}
        if pat and url in seeds:
            for href in re.findall(r'href\s*=\s*["\']([^"\'#]+)', text):
                link = urllib.parse.urljoin(url, html.unescape(href.strip()))
                if pat.search(link) and allowed(link, listed) and link not in queue and link not in index:
                    queue.append(link)
    with open(os.path.join(out, "index.json"), "w", encoding="utf-8") as fh:
        json.dump(index, fh)
    return index


def run_media(mode, url, lo, hi, out, listed=None, sh=subprocess.run):
    """One recording's sound (all of it, or [lo, hi]), or the cut [lo, hi], made here into `out`."""
    if not allowed(url, hosts(media=True) if listed is None else listed):
        raise ValueError("%s is not a listed recording" % url)
    os.makedirs(out, exist_ok=True)
    if mode == "sound":
        from src.es_video import user_agent
        part = []
        if lo and hi:
            if not 0 <= float(lo) < float(hi) <= float(lo) + LONGEST_CUT:
                raise ValueError("a sound runs from lo to hi, an hour at most")
            part = ["-ss", "%.3f" % float(lo), "-t", "%.3f" % (float(hi) - float(lo))]
        sh(["ffmpeg", "-v", "error", "-y", "-user_agent", user_agent()] + part + ["-i", url, "-vn", "-ac", "1", "-ar", "16000",
            "-c:a", "libopus", "-b:a", "24k", os.path.join(out, "sound.ogg")], check=True, stdin=subprocess.DEVNULL)
        return
    lo, hi = float(lo), float(hi)
    if not 0 <= lo < hi <= lo + LONGEST_CUT:
        raise ValueError("a cut runs from lo to hi, an hour at most")
    if sound_only(url):
        sh(sound_picture(url, lo, hi, os.path.join(out, "cut.mp4")), check=True, stdin=subprocess.DEVNULL)
        return
    from src import be_video
    be_video.fetch_stretch(url, lo, hi, os.path.join(out, "cut.mp4"), "ffmpeg", relay=False)


SOUND_ONLY = {"webservices.ncleg.gov"}      # an archive of MP3s: North Carolina's House


def sound_only(url):
    return (urllib.parse.urlsplit(url).hostname or "").lower() in SOUND_ONLY


def sound_picture(url, lo, hi, out_path, ffmpeg="ffmpeg"):
    """The command that cuts [lo, hi] of a recording with no picture into an MP4: its waveform on a plain ground."""
    from src.es_video import user_agent
    return [ffmpeg, "-v", "error", "-y", "-user_agent", user_agent(), "-ss", "%.3f" % lo, "-t", "%.3f" % (hi - lo),
            "-i", url, "-filter_complex",
            "color=c=0x14213d:s=1280x720:r=25[bg];[0:a]aformat=channel_layouts=mono,"
            "showwaves=s=1280x320:mode=cline:rate=25:scale=cbrt:draw=full:colors=white,format=rgba,"
            "colorkey=black:0.1:0[w];[bg][w]overlay=0:200:shortest=1[v]",
            "-map", "[v]", "-map", "0:a", "-t", "%.3f" % (hi - lo), "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out_path]


# --- on the Mini ------------------------------------------------------------------------------------------------

def read(folder, optional=()):
    """{url: text} of a run's artifact; an OSError when a page did not answer. One of the `optional` addresses
    answering 400 is a page that does not exist (a special session never called), and comes back as ""."""
    with open(os.path.join(folder, "index.json"), encoding="utf-8") as fh:
        index = json.load(fh)
    out = {}
    for url, row in index.items():
        if row.get("file") and re.match(r"^\d{3}$", row["file"]):
            with open(os.path.join(folder, row["file"]), encoding="utf-8") as fh:
                out[url] = fh.read()
    bad = {u: r["error"] for u, r in index.items() if r.get("error")}
    for url in [u for u, e in bad.items() if u in optional and "HTTP Error 400" in e]:
        del bad[url]
        out[url] = ""
    if bad:          # a missing page could be a missing part of the session: never half an answer
        raise OSError("through GitHub: %s" % "; ".join(sorted(set(bad.values()))))
    return out


def _gh(args, timeout=600):
    got = subprocess.run(["gh"] + args + ["--repo", REPO], capture_output=True, text=True, timeout=timeout,
                         stdin=subprocess.DEVNULL)
    if got.returncode:
        raise OSError("gh: %s" % (got.stderr.strip().splitlines() or ["failed"])[-1][:160])
    return got.stdout


def _ask(fields, use, wait, gh=None, sleep=time.sleep, now=time.time):
    """Dispatches one run, waits for it and gives its artifact's folder to `use`."""
    gh = gh or _gh
    token = uuid.uuid4().hex[:12]
    args = ["workflow", "run", WORKFLOW, "--ref", "main", "-f", "token=" + token]
    for k, v in fields.items():
        args += ["-f", "%s=%s" % (k, v)]
    try:
        gh(args)
        run_, began = None, now()
        while now() - began < wait:
            sleep(5)
            rows = json.loads(gh(["run", "list", "--workflow", WORKFLOW, "-L", "10", "--json",
                                  "databaseId,displayTitle,status,conclusion"]) or "[]")
            run_ = next((r for r in rows if token in (r.get("displayTitle") or "")), None)
            if run_ and run_.get("status") == "completed":
                break
        else:
            raise OSError("the GitHub run did not finish in %d seconds" % wait)
        if run_.get("conclusion") != "success":
            raise OSError("the GitHub run ended '%s'" % run_.get("conclusion"))
        with tempfile.TemporaryDirectory() as tmp:
            gh(["run", "download", str(run_["databaseId"]), "-n", "relay-out", "-D", tmp])
            return use(tmp)
    except (subprocess.SubprocessError, FileNotFoundError) as e:
        raise OSError("gh: %s" % e)


def carries(url):
    """A recording only the relay can read: on a listed host marked `media`."""
    return (urllib.parse.urlsplit(url).hostname or "").lower() in hosts(media=True)


def _file(name, out_path):
    def use(folder):
        shutil.copyfile(os.path.join(folder, name), out_path)
        return out_path
    return use


def sound(url, out_path, span=None, **kw):
    """The recording's sound, or the `span` (lo, hi) seconds of it, made on a runner, at `out_path` (Opus in Ogg)."""
    if not carries(url):
        raise ValueError("%s is not a recording the GitHub relay reads" % url)
    part = {"lo": "%.3f" % span[0], "hi": "%.3f" % span[1]} if span else {}
    return _ask(dict({"mode": "sound", "urls": url}, **part), _file("sound.ogg", out_path), MEDIA_WAIT_S, **kw)


def cut(url, lo, hi, out_path, **kw):
    """[lo, hi] seconds of the recording, cut on a runner as src/be_video.fetch_stretch cuts it, at `out_path`."""
    if not carries(url):
        raise ValueError("%s is not a recording the GitHub relay reads" % url)
    return _ask({"mode": "cut", "urls": url, "lo": "%.3f" % lo, "hi": "%.3f" % hi}, _file("cut.mp4", out_path),
                MEDIA_WAIT_S, **kw)


def fetch(urls, follow="", gh=None, cache=None, sleep=time.sleep, now=time.time, optional=()):
    """{url: text} of the pages, read by one GitHub run; kept for six hours."""
    for u in urls:
        if not allowed(u):
            raise ValueError("%s is not a host the GitHub relay reads" % u)
    cache = cache or CACHE
    kept = os.path.join(cache, hashlib.sha1(json.dumps([sorted(urls), follow]).encode()).hexdigest()[:20] + ".json")
    if os.path.exists(kept) and now() - os.path.getmtime(kept) < KEEP_S:
        with open(kept, encoding="utf-8") as fh:
            return json.load(fh)
    out = _ask({"mode": "pages", "urls": " ".join(urls), "follow": follow}, lambda d: read(d, optional), WAIT_S, gh, sleep, now)
    os.makedirs(cache, exist_ok=True)
    for name in os.listdir(cache):          # nothing here outlives a week
        p = os.path.join(cache, name)
        if now() - os.path.getmtime(p) > 7 * 86400:
            os.remove(p)
    with open(kept + ".part", "w", encoding="utf-8") as fh:
        json.dump(out, fh)
    os.replace(kept + ".part", kept)
    return out


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "run":
        sys.exit("usage: URLS=... FOLLOW=... python3 -m src.us_relay run FOLDER")
    mode_, urls_ = os.environ.get("MODE") or "pages", os.environ.get("URLS", "").split()
    if mode_ in ("sound", "cut"):
        run_media(mode_, urls_[0], os.environ.get("LO"), os.environ.get("HI"), sys.argv[2])
    else:
        for u_, r_ in run(urls_, os.environ.get("FOLLOW", ""), sys.argv[2]).items():
            print(u_, r_)
