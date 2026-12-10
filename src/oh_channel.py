"""Ohio's House and Senate floor sessions from The Ohio Channel, by name and day (10 December 2026).

ohiochannel.org (and ohiohouse.gov, ohiosenate.gov) answer only from the United States: our UK connection and a
UK Tor exit time out, a US exit gets the real site with no challenge. It is routed through the US in-country route
(config/geo_routes.yaml, docs/geo-routes.md), so every request here goes through src/http.py, and every ffmpeg
child that reads its media gets its environment from src.http.ffmpeg_env(url=...).

The site is a single-page app over a keyless public API (the one its own pages call):

  * a series' programmes in a date window:
      /api/public/programming/programs?series=<id>&releaseDateStart=...&releaseDateEnd=...&isInVideoLibrary=true
    -> {"records": [{"id": 213033, "name": "12-2-2026", "releaseDate": "2026-12-02 00:00:00", "duration": 15180}]}
    The House is series 26 ("Ohio House of Representatives"), the Senate series 25 ("Ohio Senate"). A floor
    session is named by its date ("12-2-2026"), a continuation "12-2-2026 Part 2" (or "Ohio Senate - 11-19-2025
    part 3"); other programmes in the series ("12-8-2026 - House Farewell Event", "State of the State Address")
    are left out. A continuation can be released the next day, so the window runs two days on.
  * a programme: /api/public/programming/programs/<id> -> videoUrl720p (an MP4 on the same host), audioUrl.
  * its markers: /api/public/programming/markers/findByProgramId?programId=<id> -> the Channel's own log of the
    session, in seconds from the start: each order of business ("Third Consideration", HOUSE_BILL 125) with a
    child marker for every member given the floor ({"time": 6845, "person": {"displayName": "Andrew Brenner"}}).

So a member's speech is found by name in the markers, with no hearing: from their marker to the next one. The
Channel bars use of its footage "for political purposes": every clip carries that warning (clip-sources.yaml).

Measured 10 December 2026 through the US route (tests/fixtures/oh_channel/).
"""

from __future__ import annotations

import datetime
import json
import os
import re
import urllib.parse

BASE = "https://www.ohiochannel.org"
API = BASE + "/api/public/programming"
SERIES = {"us-oh-house": 26, "us-oh-sen": 25}
HOUSES = {"us-oh-house": "Ohio House of Representatives", "us-oh-sen": "Ohio Senate"}
FEED = "clips-oh"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_client = None


def _get(url):
    """A page through src/http.py: the US in-country route, the honest user agent, the throttle, the raw archive."""
    global _client
    if _client is None:
        from src.http import HttpClient
        _client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=2.0)
    from src.http import slugify
    return _client.get_text(url, FEED, slugify(urllib.parse.urlsplit(url).path + "-" + urllib.parse.urlsplit(url).query))


def programs_url(cc, day):
    q = [("sort", "releaseDate"), ("direction", "asc"), ("series", SERIES[cc]),
         ("releaseDateStart", "%s 00:00:00" % day.isoformat()),
         ("releaseDateEnd", "%s 23:59:59" % (day + datetime.timedelta(days=2)).isoformat()),
         ("start", 1), ("pageSize", 50), ("isInVideoLibrary", "true")]
    return API + "/programs?" + urllib.parse.urlencode(q)


def program_url(pid):
    return "%s/programs/%d" % (API, pid)


def markers_url(pid):
    return "%s/markers/findByProgramId?programId=%d" % (API, pid)


_NAME = re.compile(r"^(?:Ohio (?:Senate|House of Representatives)\s*-\s*)?(\d{1,2})-(\d{1,2})-(\d{4})"
                   r"(?:\s*-?\s*part\s*(\d+))?\s*$", re.I)


def floor_programs(doc, day):
    """[(id, name, seconds)] of the floor session's parts on `day` in a programme listing, in order."""
    out = []
    for r in (doc or {}).get("records") or []:
        m = _NAME.match((r.get("name") or "").strip())
        if not m:
            continue
        try:
            when = datetime.date(int(m.group(3)), int(m.group(1)), int(m.group(2)))
        except ValueError:
            continue
        if when == day:
            out.append((int(m.group(4) or 1), int(r["id"]), r["name"].strip(), float(r.get("duration") or 0) or None))
    return [(i, n, s) for _p, i, n, s in sorted(out)]


def media(program):
    """The programme's MP4 (720p, else 1080p or 480p), absolute, or None."""
    for k in ("videoUrl720p", "videoUrl1080p", "videoUrl480p", "videoUrl360p"):
        if (program or {}).get(k):
            return urllib.parse.urljoin(BASE + "/", program[k])
    return None


def _fold(text):
    from src.es_video import fold
    return fold(text)


def same_member(asked, person):
    """'Brenner', 'Andrew Brenner' and 'Senator Brenner' match {"firstName": "Andrew", "lastName": "Brenner"};
    'Hicks-Hudson' matches Paula Hicks-Hudson; 'Kent Smith' doesn't match another Smith."""
    words = [w for w in _fold(asked).split() if w not in ("senator", "sen", "representative", "rep", "the")]
    last = _fold(person.get("lastName") or "").split()
    if not words or not last:
        return False
    if words[-len(last):] != last:
        return False
    rest = words[:-len(last)]
    if not rest:
        return True
    first = _fold(person.get("firstName") or "").split()
    shown = _fold(person.get("displayName") or "").split()
    return all(w in first or w in shown or (len(w) == 1 and any(f.startswith(w) for f in first)) for w in rest)


def _flat(records):
    for r in records or []:
        yield r
        yield from _flat(r.get("children"))


def turns(doc, name, seconds=None):
    """[(from, to)] of the member's turns in a programme's markers: from their marker to the next marker of any
    kind, turns that run on into each other joined; none past the programme's end."""
    marks = [m for m in _flat((doc or {}).get("records")) if isinstance(m.get("time"), (int, float))]
    if seconds:
        marks = [m for m in marks if m["time"] < seconds]
    times = sorted({float(m["time"]) for m in marks})
    out = []
    for t in sorted({float(m["time"]) for m in marks if m.get("person") and same_member(name, m["person"])}):
        later = [x for x in times if x > t]
        end = later[0] if later else (seconds or t + 300.0)
        if out and abs(out[-1][1] - t) < 0.5:
            out[-1] = (out[-1][0], end)
        else:
            out.append((t, end))
    return out


def speaker(doc, name):
    """The member's name as the markers give it ("Catherine D. Ingram"), or None."""
    for m in _flat((doc or {}).get("records")):
        if m.get("person") and same_member(name, m["person"]):
            return m["person"].get("displayName") or None
    return None


def sitting(cc, day, get=_get):
    """[(id, mp4, seconds, name)] of the chamber's floor session's parts on `day`."""
    out = []
    for pid, title, secs in floor_programs(json.loads(get(programs_url(cc, day))), day):
        mp4 = media(json.loads(get(program_url(pid))))
        if mp4:
            out.append((pid, mp4, secs, title))
    return out


def find(cc, day, name, get=_get):
    """{"sat": bool, "turns": [(from, to, mp4)], "who": the member as the markers name them, or None} for the
    member's turns in the chamber's floor session on `day`."""
    parts = sitting(cc, day, get)
    got, who = [], None
    for pid, mp4, secs, _title in parts:
        doc = json.loads(get(markers_url(pid)))
        who = who or speaker(doc, name)
        got += [(a, b, mp4) for a, b in turns(doc, name, secs)]
    return {"sat": bool(parts), "turns": got, "who": who}
