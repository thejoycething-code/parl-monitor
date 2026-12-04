"""The Sejm's plenary video for clips, 4 December 2026.

Chris, 4 December 2026: "Email for permission but build regardless. This is
democracy." No reuse terms for the Sejm's video are published; the
Kancelaria is being asked, and until it answers this is Chris's decision
(config/clip-sources.yaml, pl.override).

api.sejm.gov.pl (robots: allow all) times every statement to the second:

    /sejm/term10/proceedings/<sitting>/<date>/transcripts
        {"statements": [{"num": 220, "memberID": 240, "name": "Łukasz Mejza",
          "startDateTime": "2026-11-19T18:22:16", "endDateTime": "...T18:24:35"}]}
    /sejm/term10/videos/<date>
        the day's transmissions; the sitting's ("type": "posiedzenie") has a
        videoLink on sejm.c.blueonline.tv (no robots.txt) that takes
        ?start=<epoch ms>&stop=<epoch ms>

Times are Warsaw time. So a speech is fetched exactly, with a few seconds
either side, and nothing else.
"""

import datetime
import json
import subprocess
import urllib.request
import zoneinfo

API = "https://api.sejm.gov.pl/sejm/term10"
WARSAW = zoneinfo.ZoneInfo("Europe/Warsaw")
MARGIN = 8.0
CAP = 20 * 60.0


def user_agent():
    from src import http
    return http.USER_AGENT_TEMPLATE.format(contact=http.DEFAULT_CONTACT)


def _get(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": user_agent()})
    with urllib.request.urlopen(req, timeout=timeout) as fh:
        return fh.read()


def _at(stamp):
    return datetime.datetime.fromisoformat(stamp).replace(tzinfo=WARSAW)


def statement(sitting, day, num, get=_get):
    """The statement's {"start", "end", "name", "memberID"} (aware datetimes), {"unspoken": True} for one
    handed in to the record in writing and never delivered (no video), or None."""
    got = json.loads(get("%s/proceedings/%s/%s/transcripts" % (API, sitting, day.isoformat())).decode("utf-8"))
    for s in got.get("statements") or []:
        if s.get("num") == num and s.get("unspoken"):
            return {"unspoken": True, "name": s.get("name") or ""}
        if s.get("num") == num and s.get("startDateTime") and s.get("endDateTime"):
            return {"start": _at(s["startDateTime"]), "end": _at(s["endDateTime"]), "name": s.get("name") or "",
                    "memberID": s.get("memberID")}
    return None


def transmission(day, at, get=_get):
    """The plenary transmission running at `at` -> its videoLink without the query, or None."""
    for v in json.loads(get("%s/videos/%s" % (API, day.isoformat())).decode("utf-8")) or []:
        if v.get("type") != "posiedzenie" or not v.get("videoLink"):
            continue
        a, b = _at(v["startDateTime"]), _at(v["endDateTime"]) if v.get("endDateTime") else None
        if a <= at and (b is None or at <= b):
            return v["videoLink"].split("?")[0], v.get("playerLink") or ""
    return None


def window_url(link, start, end, margin=MARGIN):
    a = start - datetime.timedelta(seconds=margin)
    b = min(end + datetime.timedelta(seconds=margin), a + datetime.timedelta(seconds=CAP))
    return "%s?start=%d&stop=%d" % (link, a.timestamp() * 1000, b.timestamp() * 1000)


def fetch(url, out_path, ffmpeg):
    """The stretch the URL names, as an MP4 (ffmpeg follows the redirect and reads its segments)."""
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-user_agent", user_agent(), "-i", url, "-c", "copy",
                    "-bsf:a", "aac_adtstoasc", "-movflags", "+faststart", out_path],
                   check=True, capture_output=True, stdin=subprocess.DEVNULL, timeout=1800)
