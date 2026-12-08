"""The Vlaams Parlement's plenaries from its own open data (ws.vlpar.be/e/opendata/, in
robots_guard.DOCUMENTED_APIS), for clips by name: each plenary names its YouTube video (video-youtube-id), so a
day's sitting is found without listing the parliament's YouTube channel (which YouTube may refuse with a 429).
The speech is then found in the sitting's heard words as before (src/es_youtube.py, "be-vl").

The website itself (vlaamsparlement.be) sits behind a Cloudflare challenge, which is not passed; the open-data
host answers plainly. Measured 7 December 2026 (tests/fixtures/vl_video/).
"""

from __future__ import annotations

import datetime
import json

LIST = "https://ws.vlpar.be/e/opendata/verg/vorige?type=plen&dagen=%d"


def _get(url):
    import urllib.request
    from src.es_video import user_agent
    req = urllib.request.Request(url, headers={"User-Agent": user_agent(), "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def plenaries(data):
    """A /verg/vorige reply -> [(youtube id, "dd-mm-yyyy - plenaire vergadering")], sittings with a video only:
    titled as the channel titles its sittings, so es_youtube's day and sitting tests read them unchanged."""
    out = []
    for it in (data or {}).get("items") or []:
        v = it.get("vergadering") or {}
        video, when = v.get("video-youtube-id"), v.get("datumbegin") or v.get("datumagendering") or ""
        if not video or len(when) < 10:
            continue
        day = datetime.date.fromisoformat(when[:10])
        out.append((video, "%s - plenaire vergadering" % day.strftime("%d-%m-%Y")))
    return out


def listing(day, today=None, get=None):
    """The plenaries from a few days before `day` to today -> [(youtube id, title)]."""
    today = today or datetime.date.today()
    days = max(7, (today - day).days + 7)
    return plenaries(json.loads((get or _get)(LIST % days)))
