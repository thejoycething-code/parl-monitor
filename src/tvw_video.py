"""Washington's House and Senate floor sessions from TVW, by name and day. Chris, 8 December 2026: "Use the access
key" -- the key TVW's own player (player.invintus.com/app.js, Invintus) carries for every visitor. It is read
from the player at run time, never kept here; we send it as the player does, with our own user agent and no
Referer of anyone else's.

  * a day's floor sessions: TVW's WordPress API, /wp-json/wp/v2/invintus_video?search=floor session&after=&before=
    -> posts titled "House Floor Session" / "Senate Floor Session", each naming its Invintus event
    (data-eventid);
  * an event: api.v3.invintus.com/v2/Event/getDetailed (clientID, eventID) -> downloadLinks.videoDownloadURI
    (the session's MP4) and captionPath (its WebVTT captions);
  * the speech: the chair's handover in the captions ("Further remarks, the good member from the 20th District,
    Representative Orcutt", "remarks Senator Hanson", "Representative Santos."), roll calls left out.

TVW's terms forbid campaign use (clip-sources.yaml, advocacy: banned): the clip carries that warning.
Measured 8 December 2026 (tests/fixtures/tvw_video/).
"""

from __future__ import annotations

import json
import re
import urllib.parse

CLIENT = "9375922947"                      # TVW's Invintus client id, in every TVW player block
PLAYER_JS = "https://player.invintus.com/app.js"
EVENT_API = "https://api.v3.invintus.com/v2/Event/getDetailed"
WP = "https://tvw.org/wp-json/wp/v2/invintus_video"
CHAMBERS = {"us-wa-house": ("House Floor Session", "Representative", "Washington House of Representatives"),
            "us-wa-sen": ("Senate Floor Session", "Senator", "Washington Senate")}

_AUTH = {}


def _get(url, data=None, headers=None):
    import urllib.request
    from src.es_video import user_agent
    h = {"User-Agent": user_agent()}
    h.update(headers or {})
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def auth(js):
    """The player's own embedder credentials from its bundle -> request headers."""
    m = re.search(r'embedderAuth:\{vendorName:"([^"]+)",vendorKey:"([^"]+)"', js or "")
    if not m:
        raise ValueError("TVW's player no longer carries its key where it did")
    return {"Content-Type": "application/json", "authorization": m.group(1), "wsc-api-key": m.group(2)}


def headers(get=_get):
    if "h" not in _AUTH:
        _AUTH["h"] = auth(get(PLAYER_JS))
    return dict(_AUTH["h"])


def day_url(day):
    q = {"search": "floor session", "after": "%sT00:00:00" % day.isoformat(),
         "before": "%sT23:59:59" % day.isoformat(), "per_page": 50}
    return WP + "?" + urllib.parse.urlencode(q)


def sessions(posts, cc):
    """[(event id, start)] of the chamber's floor sessions in a day's posts, in order."""
    title = CHAMBERS[cc][0]
    out = []
    for p in posts or []:
        if ((p.get("title") or {}).get("rendered") or "").strip().lower() != title.lower():
            continue
        ids = re.findall(r'data-eventid=\\?"(\d+)', (p.get("content") or {}).get("rendered") or "")
        if ids:
            out.append((ids[0], p.get("date") or ""))
    return sorted(out, key=lambda e: e[1])


def event(eid, get=_get):
    """(mp4, captions url) of an Invintus event, either None when it has none."""
    body = json.dumps({"clientID": CLIENT, "eventID": str(eid), "showDownloadLinks": True}).encode()
    d = (json.loads(get(EVENT_API, body, headers(get))) or {}).get("data") or {}
    return ((d.get("downloadLinks") or {}).get("videoDownloadURI"), d.get("captionPath"))


HANDOVER_CUES = {"remarks", "remark", "marks", "district"}


def marker(title):
    """A Washington chair's handover at word i: the title word just after "remarks" or "the good member from the
    Nth district", or opening a sentence that ends with the name ("Representative Santos."), or answered "Thank you, Mr. President"; never a roll call
    ("Representative Santos, how do you vote?")."""
    want = title.lower()

    def mark(words, i):
        from src import es_youtube as yt
        if yt._w(words, i).rstrip("s") != want:
            return None
        ahead = [yt._w(words, k) for k in range(i + 1, i + 6)]
        if "vote" in ahead or "voted" in ahead:
            return None
        before = {yt._w(words, k) for k in range(max(0, i - 6), i)}
        opens = i == 0 or words[i - 1][1].endswith((".", "?", ","))
        closes = any(words[k][1].endswith(".") for k in range(i + 1, min(len(words), i + 4)))
        thanked = "thank" in ahead[:4]          # "Senator Lovelett. Thank you, Mr. President."
        return (0, 3) if before & HANDOVER_CUES or (opens and closes) or thanked else None
    return mark


def heard_as(words, name):
    """The captions' spellings of the asked surname made the asked one ("Hanson" for Hansen, "Lovelet" for
    Lovelett): live captions spell names as they hear them."""
    import difflib
    from src import es_youtube as yt
    want = (yt.ev.fold(name).split() or [""])[-1]
    if len(want) < 5:
        return words
    out = []
    for t, w in words:
        bare = yt.ev.fold(w).strip(".,;:!?'\"")
        if bare != want and len(bare) >= 4 and difflib.SequenceMatcher(None, bare, want).ratio() >= 0.7:
            w = want + w[len(w.rstrip(".,;:!?'\"")):]
        out.append((t, w))
    return out


def key(cc, day, n):
    return "%s-%s-%d" % (cc, day.isoformat(), n)


def find(cc, day, name, get=_get):
    """{"sat": bool, "turns": [(from, to, mp4)]} for the member's turns in the chamber's sessions on `day`."""
    from src import es_youtube as yt
    from src import us_ca_video as cv
    found = sessions(json.loads(get(day_url(day))), cc)
    turns = []
    for eid, _start in found:
        mp4, captions = event(eid, get)
        if not mp4 or not captions:
            continue
        words = heard_as(cv.words(get(captions)), name)
        for a, b in yt.turns_en(words, name, marker=marker(CHAMBERS[cc][1])):
            turns.append((a, b, mp4))
    return {"sat": bool(found), "turns": turns}
