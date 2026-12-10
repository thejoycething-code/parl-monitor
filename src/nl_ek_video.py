"""The Eerste Kamer's speech videos for clips, 4 December 2026.

Chris, 4 December 2026: "Email for permission but build regardless. This is
democracy." The Eerste Kamer's colofon asks permission before image material
is republished. Chris, 10 December 2026: complete, clipped under UK fair
dealing; its press office's answer of 7 December is noted and no reply is
planned (config/clip-sources.yaml, nl-ek).

Every spreekbeurt has its own page and its own MP4 (robots.txt allows both;
the video host has no robots.txt):

    www.eerstekamer.nl/plenair/<YYYYMMDD>/<surname>     the member's first turn
    .../<surname>_2, _3 ...                             later turns that day
      -> "/debat_gemist_video?vergaderingid=..&guid=..&sprkguid=.."
      -> debatgemistaccount.blob.core.windows.net/eerstekamer/Vergaderingen/
         <vergaderingid>/<guid>/<sprkguid>.mp4          the speech alone

So the speech is fetched whole (it is one file of tens of megabytes) and cut
like a sent file.
"""

import html
import re
import subprocess
import unicodedata
import urllib.error
import urllib.request

SITE = "https://www.eerstekamer.nl"
TURNS = 6                        # _2 .. _6 tried after the first


def user_agent():
    from src import http
    return http.USER_AGENT_TEMPLATE.format(contact=http.DEFAULT_CONTACT)


def _get(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": user_agent()})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as fh:
            return fh.read()
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise


def slug(name):
    """'De Bruijn-Wezeman' -> 'de_bruijn_wezeman' (the site's page names)."""
    s = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]+", "_", s).strip("_")


def candidates(name):
    """Page names to try for a name as written: the whole name, then without the first name,
    then the last word ('Theo Oplaat' -> theo_oplaat, oplaat)."""
    words = (name or "").split()
    out = [slug(name)]
    if len(words) > 1:
        out += [slug(" ".join(words[1:])), slug(words[-1])]
    return [c for i, c in enumerate(out) if c and c not in out[:i]]


def video_of(page_html):
    """The speech's video page link on its plenair page, or None."""
    m = re.search(r'href="(/debat_gemist_video\?[^"]+?)(?:&#38;autostart=1)?"', page_html or "")
    return SITE + html.unescape(m.group(1)) if m else None


def mp4_of(video_html):
    m = re.search(r"https://debatgemistaccount\.blob\.core\.windows\.net/[^\"' ]+\.mp4", video_html or "")
    return m.group(0) if m else None


def title_of(page_html):
    m = re.search(r"<title>(.*?)</title>", page_html or "", re.S)
    return html.unescape(" ".join(m.group(1).split())).replace(" - Eerste Kamer der Staten-Generaal", "") if m else ""


def speeches(day, name, get=_get):
    """The member's turns that day -> [{"page", "title", "mp4"}], first turn first."""
    for c in candidates(name):
        out = []
        for i in range(1, TURNS + 1):
            page = "%s/plenair/%s/%s%s" % (SITE, day.strftime("%Y%m%d"), c, "" if i == 1 else "_%d" % i)
            body = get(page)
            if body is None:
                break
            text = body.decode("utf-8", "replace")
            vid = video_of(text)
            mp4 = mp4_of((get(vid) or b"").decode("utf-8", "replace")) if vid else None
            if mp4:
                out.append({"page": page, "title": title_of(text), "mp4": mp4})
        if out:
            return out
    return []


def fetch(mp4_url, out_path, ffmpeg):
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-user_agent", user_agent(), "-i", mp4_url, "-c", "copy",
                    "-movflags", "+faststart", out_path],
                   check=True, capture_output=True, stdin=subprocess.DEVNULL, timeout=1800)
