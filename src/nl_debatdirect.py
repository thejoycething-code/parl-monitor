"""The Tweede Kamer's plenary and committee video by name and day, from Debat Direct (20 December 2026).

Debat Direct's own API (cdn.debatdirect.tweedekamer.nl/api, the app's source, keyless) gives each day's agenda
(every debate in every room: the Plenaire zaal and the committee rooms, "Commissiedebat", "Procedurevergadering",
"Rondetafelgesprek"), the day's politicians (id, first and last name) and, per debate, its events: each turn
("speaker", "interrupter", "chairman") with the wall-clock moment it began. The room's recording is HLS on
livestreaming.b67v2.tweedekamer.nl/<date>/<room>/index.m3u8, and the player asks for a window of it by UTC time
("&start=2026-12-16T12:01:38Z&end=..."): asked without one, the server answers a "nomeeting" placeholder. So a turn
is fetched as its own short window, nothing more. The player shifts the picture by the debate's video.pdtOffset
(two seconds), as here.
"""

import datetime
import json
import os
import time
import unicodedata
import urllib.parse

API = "https://cdn.debatdirect.tweedekamer.nl/api"
RAW = os.path.join("data", "raw", "nl-debatdirect")
LONGEST = 900                     # a turn is held to fifteen minutes
MARGIN = 20.0                     # seconds of the window either side of the turn
PAUSE = 1.0


def _get(url):
    from src import es_video
    return es_video._get(url)


def fold(text):
    t = unicodedata.normalize("NFKD", text or "")
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).lower().replace("-", " ").split())


def _json(url, day, name, get):
    body = get(url)
    folder = os.path.join(RAW, day.isoformat())
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, name), "wb") as fh:
        fh.write(body if isinstance(body, bytes) else body.encode("utf-8"))
    return json.loads(body)


def _when(stamp):
    return datetime.datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%S%z")


def debates(day, get=_get):
    """The day's debates that took place, in order: [{id, name, locationId, locationName, debateType, ...}]."""
    agenda = _json("%s/agenda/%s" % (API, day.isoformat()), day, "agenda.json", get)
    out = [d for d in agenda.get("debates") or [] if d.get("startedAt") and d.get("endedAt")]
    return sorted(out, key=lambda d: d["startedAt"])


def plenary(debate):
    return debate.get("locationId") == "plenaire-zaal" or "plenair" in fold(debate.get("locationName"))


def politicians(day, name, get=_get):
    """The day's politicians the asked name can be: the full name, or the surname (with its prefix) alone."""
    people = _json("%s/actors/%s" % (API, day.isoformat()), day, "actors.json", get).get("politicians") or []
    want = fold(name)
    out = [p for p in people if want == fold(p.get("name"))]
    if not out and len(want.split()) == 1 or not out and want.split()[0] in ("van", "de", "der", "den", "ter", "ten"):
        out = [p for p in people if want == fold(p.get("lastName")) or fold(p.get("name")).endswith(" " + want)]
    if not out:                   # a first name given another way ("Bart van Kent" for "Bart van Kent")
        last = want.split()[-1]
        first = want.split()[0]
        out = [p for p in people if fold(p.get("lastName")).split()[-1:] == [last]
               and fold(p.get("firstName")).startswith(first[:3])]
    return out


def turns(detail, ids):
    """[(start, end)] wall-clock datetimes of each turn of the politicians `ids` in a debate: a "speaker" turn runs
    to the next speaker's (the chair's word and interruptions inside it are kept), held to fifteen minutes."""
    events = sorted((e for e in detail.get("events") or [] if e.get("eventStart")), key=lambda e: e["eventStart"])
    end_of = _when(detail["endedAt"]) if detail.get("endedAt") else None
    out = []
    for i, e in enumerate(events):
        if e.get("eventType") != "speaker" or e.get("objectId") not in ids:
            continue
        if out and i and _prev_speaker(events, i) in ids:
            continue                                    # the same member again after the chair: one turn
        a = _when(e["eventStart"])
        nxt = next((_when(x["eventStart"]) for x in events[i + 1:]
                    if x.get("eventType") in ("speaker", "debate_end") and x.get("objectId") not in ids), end_of)
        b = min(nxt or a + datetime.timedelta(seconds=LONGEST), a + datetime.timedelta(seconds=LONGEST))
        if b > a:
            out.append((a, b))
    return out


def _prev_speaker(events, i):
    return next((x.get("objectId") for x in reversed(events[:i]) if x.get("eventType") == "speaker"), None)


def window(detail, a, b, margin=MARGIN):
    """The room's recording from `a` - margin to `b` + margin, as the player asks for it; and the turn's seconds
    into that window, the picture's lag (video.pdtOffset) allowed for."""
    video = detail.get("video") or {}
    url = video.get("vodUrl") or (video.get("catchup") or {}).get("vodUrl")
    if not url:
        return None
    lag = float(video.get("pdtOffset") or 0) / 1000.0
    lo = (a - datetime.timedelta(seconds=margin)).astimezone(datetime.timezone.utc)
    hi = (b + datetime.timedelta(seconds=margin + lag)).astimezone(datetime.timezone.utc)
    q = urllib.parse.urlencode({"start": lo.strftime("%Y-%m-%dT%H:%M:%SZ"), "end": hi.strftime("%Y-%m-%dT%H:%M:%SZ")})
    return url + ("&" if "?" in url else "?") + q, margin + lag, margin + lag + (b - a).total_seconds()


def find(day, name, committees_first=False, get=_get, sleep=time.sleep):
    """[{debate, turns, person}] for each debate that day where `name` held the floor: the plenary's first, then the
    committees' (or the other way round when a committee was asked for)."""
    people = politicians(day, name, get)
    if not people:
        return []
    ids = {p["id"] for p in people}
    listed = debates(day, get)
    order = ([d for d in listed if not plenary(d)] + [d for d in listed if plenary(d)] if committees_first
             else [d for d in listed if plenary(d)] + [d for d in listed if not plenary(d)])
    out = []
    for d in order:
        if d.get("politicianIds") is not None and not ids & set(d["politicianIds"]):
            continue
        sleep(PAUSE)
        detail = _json("%s/debates/%s" % (API, d["id"]), day, "debate-%s.json" % d["id"][:8], get)
        if not ids & set(detail.get("politicianIds") or ids):
            continue
        ts = turns(detail, ids)
        if ts:
            person = next(p for p in people if any(e.get("objectId") == p["id"] for e in detail.get("events") or []))
            out.append({"debate": detail, "turns": ts, "person": person})
    return out
