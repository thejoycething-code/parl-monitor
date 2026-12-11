"""Public pages of US legislatures that answer only US addresses, read through a GitHub runner.

Chris, 10 December 2026: geographic blocks on public parliamentary sites may be routed around in that country;
never bot checks or CAPTCHAs, and no paid routes. malegislature.gov and video.legislature.ne.gov time out from the
UK and refuse Tor's US exits, but answer GitHub's US runners. So one short run of .github/workflows/us-relay.yml
fetches the few pages a clip needs (a day's session list), and the Mini, which asked, reads them from the run's
artifact. The recordings themselves answer the UK and are cut on the Mini as usual.

Only the hosts under `github:` in config/geo_routes.yaml are ever asked. A 401, 403 or 429, a server error or a
challenge page is a failure here, as anywhere.

    fetch(["https://malegislature.gov/..."], follow=r"/Events/Sessions/Detail/\\d+") -> {url: text}   (the Mini)
    python3 -m src.us_relay run <folder>   (URLS and FOLLOW in the environment)                     (the runner)
"""

import hashlib
import html
import json
import os
import re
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
CHALLENGE = re.compile(r"captcha|cf-challenge|challenge-platform|_Incapsula_|Just a moment|validate\.perfdrive", re.I)


def hosts(path=CONFIG):
    """The hosts the relay may ask (config/geo_routes.yaml, `github:`)."""
    import yaml
    with open(path, encoding="utf-8") as fh:
        return {str(r["host"]).lower() for r in (yaml.safe_load(fh) or {}).get("github") or []}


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
        try:
            text = (get or (lambda u: _get(u, listed)))(url)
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


# --- on the Mini ------------------------------------------------------------------------------------------------

def read(folder):
    """{url: text} of a run's artifact; an OSError when its first page did not answer."""
    with open(os.path.join(folder, "index.json"), encoding="utf-8") as fh:
        index = json.load(fh)
    out = {}
    for url, row in index.items():
        if row.get("file") and re.match(r"^\d{3}$", row["file"]):
            with open(os.path.join(folder, row["file"]), encoding="utf-8") as fh:
                out[url] = fh.read()
    bad = {u: r["error"] for u, r in index.items() if r.get("error")}
    if bad:          # a missing page could be a missing part of the session: never half an answer
        raise OSError("through GitHub: %s" % "; ".join(sorted(set(bad.values()))))
    return out


def _gh(args, timeout=90):
    got = subprocess.run(["gh"] + args + ["--repo", REPO], capture_output=True, text=True, timeout=timeout,
                         stdin=subprocess.DEVNULL)
    if got.returncode:
        raise OSError("gh: %s" % (got.stderr.strip().splitlines() or ["failed"])[-1][:160])
    return got.stdout


def fetch(urls, follow="", gh=None, cache=None, sleep=time.sleep, now=time.time):
    """{url: text} of the pages, read by one GitHub run; kept for six hours."""
    for u in urls:
        if not allowed(u):
            raise ValueError("%s is not a host the GitHub relay reads" % u)
    gh, cache = gh or _gh, cache or CACHE
    kept = os.path.join(cache, hashlib.sha1(json.dumps([sorted(urls), follow]).encode()).hexdigest()[:20] + ".json")
    if os.path.exists(kept) and now() - os.path.getmtime(kept) < KEEP_S:
        with open(kept, encoding="utf-8") as fh:
            return json.load(fh)
    token = uuid.uuid4().hex[:12]
    try:
        gh(["workflow", "run", WORKFLOW, "--ref", "main", "-f", "urls=" + " ".join(urls), "-f", "follow=" + follow,
            "-f", "token=" + token])
        run_, began = None, now()
        while now() - began < WAIT_S:
            sleep(5)
            rows = json.loads(gh(["run", "list", "--workflow", WORKFLOW, "-L", "10", "--json",
                                  "databaseId,displayTitle,status,conclusion"]) or "[]")
            run_ = next((r for r in rows if token in (r.get("displayTitle") or "")), None)
            if run_ and run_.get("status") == "completed":
                break
        else:
            raise OSError("the GitHub run did not finish in %d seconds" % WAIT_S)
        if run_.get("conclusion") != "success":
            raise OSError("the GitHub run ended '%s'" % run_.get("conclusion"))
        with tempfile.TemporaryDirectory() as tmp:
            gh(["run", "download", str(run_["databaseId"]), "-n", "relay-out", "-D", tmp])
            out = read(tmp)
    except (subprocess.SubprocessError, FileNotFoundError) as e:
        raise OSError("gh: %s" % e)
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
    for u_, r_ in run(os.environ.get("URLS", "").split(), os.environ.get("FOLLOW", ""), sys.argv[2]).items():
        print(u_, r_)
