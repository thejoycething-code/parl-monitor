"""Swiss cantonal parliaments on Recapp's "shareparl" archive (Zürich's Kantonsrat, Bern's and Basel-Stadt's
Grosser Rat; since 16 December 2026 St. Gallen's Kantonsrat, Thurgau's Grosser Rat, Valais's Grand Conseil, the
Parlement jurassien and Glarus's Landrat), for the clip lane by name and day. Basel-Landschaft, Aargau and
Appenzell Innerrhoden are on it too but publish sound only; Luzern and Schwyz ask for a login.

Each canton's archive viewer (zh.recapp.ch, www.tagblatt.gr.be.ch, ratsprotokolle.grosserrat.bs.ch; robots.txt
blocks only GPTBot and /editor, read 6 December 2026) answers its own player's JSON under
/viewer/api/shareparl/:

  navigation/entry?entryYear=Y&entryMonth=M         the month's sittings (videoDate in ms, entryKey, entryTitle)
  navigation/object?videoDate=..&entryKey=..&entryTitle=..   a sitting's agenda items (agendaItemUid)
  segments?agendaItemUid=..&ios=false&language=de   an item's speaker turns: deputyFullname, politicalGroup,
                                                     deputyRole, segmentStartTime/EndTime (seconds into the
                                                     sitting's MP4) and mediaURL (that MP4, public, byte ranges)

The editors mark each turn by hand, so a turn is the speech: no hearing needed. Only the stretch is fetched
(ffmpeg reads byte ranges; src/be_video.fetch_stretch). Two seconds between calls.
"""

import datetime
import json
import os
import time
import unicodedata

HOSTS = {"ch-zh": "https://zh.recapp.ch", "ch-be": "https://www.tagblatt.gr.be.ch",
         "ch-bs": "https://ratsprotokolle.grosserrat.bs.ch", "ch-sg": "https://sg.recapp.ch",
         "ch-tg": "https://tg.recapp.ch", "ch-vs": "https://vs.recapp.ch", "ch-ju": "https://ju.recapp.ch",
         "ch-gl": "https://gl.recapp.ch"}
SURNAME_FIRST = {"ch-vs", "ch-ju", "ch-gl"}              # "Hildbrand Matthias"
API = "/viewer/api/shareparl/"
RAW = os.path.join("data", "raw", "recapp")
PAUSE = 2.0
PAD = 0.5


def _get(url):
    from src import es_video
    return es_video._get(url)


def fold(text):
    t = unicodedata.normalize("NFKD", text or "")
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).lower().replace("-", " ").split())


def _url(cc, path, **params):
    from urllib.parse import urlencode
    return HOSTS[cc] + API + path + ("?" + urlencode(params) if params else "")


def _json(cc, day, name, url, get):
    body = get(url)
    folder = os.path.join(RAW, cc, day.isoformat())
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, name), "wb") as fh:
        fh.write(body if isinstance(body, bytes) else body.encode())
    return json.loads(body)


def sittings(cc, day, get=_get):
    """The archive's sittings that day (morning and afternoon are separate), earliest first."""
    got = _json(cc, day, "entries.json", _url(cc, "navigation/entry", entryYear=day.year, entryMonth=day.month), get)
    on = [e for e in got or [] if datetime.datetime.fromtimestamp(int(e["videoDate"]) / 1000,
                                                                  datetime.timezone.utc).date() == day]
    return sorted(on, key=lambda e: int(e["videoDate"]))


def items(cc, day, entry, get=_get):
    return _json(cc, day, "object-%s.json" % entry["entryKey"],
                 _url(cc, "navigation/object", videoDate=entry["videoDate"], entryKey=entry["entryKey"],
                      entryTitle=entry["entryTitle"]), get) or []


def segments(cc, day, uid, get=_get):
    return _json(cc, day, "segments-%s.json" % uid,
                 _url(cc, "segments", agendaItemUid=uid, ios="false", language="de"), get) or []


def shown(cc, full):
    """The member's name in the usual order, whatever the canton's."""
    words = (full or "").split()
    return " ".join(words[-1:] + words[:-1]) if cc in SURNAME_FIRST else " ".join(words)


def matches(asked, full):
    """Every word asked is in the member's name, or the asked surname is the name's last word."""
    want, got = fold(asked).split(), fold(full).split()
    return bool(want and got) and (set(want) <= set(got) or (len(want) == 1 and want[0] == got[-1]))


def item_title(seg):
    import re
    t = (seg.get("objectTitle") or {}).get("de") or ""
    return " ".join(re.sub(r"<[^>]+>", " ", t).split())


def find(cc, day, name, get=_get, sleep=time.sleep):
    """{"sat": bool, "turns": [segment, ...]} for `name` that day: each speaker turn of theirs, in order."""
    found, sat = [], False
    for entry in sittings(cc, day, get):
        sat = True
        for item in items(cc, day, entry, get):
            sleep(PAUSE)
            for s in segments(cc, day, item["agendaItemUid"], get):
                if s.get("type") == "speaker" and matches(name, shown(cc, s.get("deputyFullname"))) and s.get("mediaURL"):
                    found.append(s)
    return {"sat": sat, "turns": found}


def stretch(seg):
    """(from, to) seconds into the sitting's MP4, a breath either side."""
    return max(0.0, float(seg["segmentStartTime"]) - PAD), float(seg["segmentEndTime"]) + PAD
