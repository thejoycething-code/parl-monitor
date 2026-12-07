"""Each MEP's plenary speeches timed to the millisecond, from the European Parliament's open data
(data.europarl.europa.eu/api/v2, in robots_guard.DOCUMENTED_APIS): /speeches?sitting-date=&person-id= gives
each speech's activity_start_date and activity_end_date, and /meps/show-current names the MEPs. Read since the
EP's Multimedia Centre refuses us (Akamai 403, an access check not passed): the times place a speech in the
EbS item that broadcast it (src/ebs.py), so it is cut start to end with nothing heard.

Measured 7 December 2026 (tests/fixtures/ep_speeches/).
"""

from __future__ import annotations

import datetime
import json
import re
import unicodedata
import urllib.parse

API = "https://data.europarl.europa.eu/api/v2/"
MEPS = API + "meps/show-current?format=application%2Fld%2Bjson&limit=1000"


def _get(url):
    import urllib.request
    from src.es_video import user_agent
    req = urllib.request.Request(url, headers={"User-Agent": user_agent(), "Accept": "application/ld+json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def fold(s):
    s = unicodedata.normalize("NFKD", s or "")
    return re.sub(r"[^a-z ]+", " ", "".join(c for c in s if not unicodedata.combining(c)).lower()).split()


def mep_ids(reply, name):
    """The ids of the current MEPs whose label holds every word of `name` (a surname alone if it is unique)."""
    want = fold(name)
    got = [m.get("identifier") for m in (reply or {}).get("data") or []
           if want and all(w in fold(m.get("label")) for w in want)]
    return [g for g in got if g]


def speeches_url(day, person):
    return API + "speeches?" + urllib.parse.urlencode({"sitting-date": day.isoformat(), "person-id": person,
                                                        "format": "application/ld+json", "limit": 100})


def _when(stamp):
    return datetime.datetime.fromisoformat(stamp).astimezone(datetime.timezone.utc)


def times(reply):
    """A /speeches reply -> [(start, end)] as UTC datetimes, in order."""
    out = []
    for s in (reply or {}).get("data") or []:
        a, b = s.get("activity_start_date"), s.get("activity_end_date")
        if a and b and "T" in a:
            out.append((_when(a), _when(b)))
    return sorted(out)


def timed(day, name, get=_get):
    """The asked MEP's speeches on `day` -> [(start, end)] in UTC; [] when the name isn't one MEP's."""
    ids = mep_ids(json.loads(get(MEPS)), name)
    if len(ids) != 1:
        return []
    return times(json.loads(get(speeches_url(day, ids[0]))))


def in_item(media, start, end):
    """(from, to) seconds into an EbS item that broadcast the whole of [start, end], or None."""
    begun = media.get("startDateTime")
    length = float(media.get("duration") or 0.0)
    if not begun or not length:
        return None
    t0 = _when(begun.replace("Z", "+00:00"))
    lo, hi = (start - t0).total_seconds(), (end - t0).total_seconds()
    return (lo, hi) if 0.0 <= lo < hi <= length else None
