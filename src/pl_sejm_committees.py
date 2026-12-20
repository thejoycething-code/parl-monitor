"""The Sejm's committee meetings by name and day, heard on the Mini (20 December 2026).

The Sejm's API (api.sejm.gov.pl/sejm/term10/videos?since=&till=) lists each day's recordings with their type
("komisja", "podkomisja"), the committees' codes ("ZDR", "OSZ, RRW") and an HLS by time window
(sejm.c.blueonline.tv/stream/<encoder>/<unid>/playlist.m3u8?start=<ms>&stop=<ms>). It gives no speaker marks
(the player page answers a "Loading" redirect loop, left alone), so a meeting is heard on the Mini and the
member found by the chair's handover ("Proszę, pan poseł Kowalski", "Głos ma pani poseł Nowak", "udzielam
głosu"). Only the meetings of committees the member sits on (/committees/<code>: members) are heard.
"""

import datetime
import json
import os
import re
import unicodedata

API = "https://api.sejm.gov.pl/sejm/term10"
HOUSES = {"pl-kom": "Sejm committee"}
LANG = "pl"
BY_MEMBER = True
BY_TEXT = True                  # and only the committee named, where the request names one (20 December 2026)
AS_ASKED = {"health": "zdrowia", "finance": "finansow", "budget": "finansow", "justice": "sprawiedliwosci",
            "foreign": "zagranicznych", "defence": "obrony", "defense": "obrony", "education": "edukacji",
            "culture": "kultury", "environment": "srodowiska", "infrastructure": "infrastruktury",
            "agriculture": "rolnictwa", "energy": "energii", "family": "rodziny", "social": "spolecznej",
            "petitions": "petycji", "administration": "administracji", "digital": "cyfryzacji", "economy": "gospodarki",
            "legislative": "ustawodawcza", "children": "dzieci", "sport": "sportu", "european": "europejskiej"}
COMMON = {"komisja", "komisji", "committee", "sejm", "polish", "poland", "spraw", "stala", "podkomisja"}


def _words(text):
    ws = set(re.findall(r"[a-z]{4,}", fold(text)))
    return (ws | {AS_ASKED[w] for w in ws if w in AS_ASKED}) - COMMON
RAW = os.path.join("data", "raw", "pl-sejm-committees")
ROOM = re.compile(r"\b(committee|committees|komisj\w*|podkomisj\w*|subcommittee)\b", re.I)
TITLES = {"pan", "pani", "posel", "poslanka", "posla", "poslanki", "panie", "pania", "przewodniczacy",
          "przewodniczaca"}


def _get(url, data=None):
    from src import es_video
    body = es_video._get(url)
    return body.decode("utf-8", "replace") if isinstance(body, bytes) else body


def fold(text):
    t = unicodedata.normalize("NFKD", (text or "").replace("ł", "l").replace("Ł", "L"))
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).lower().replace("-", " ").split())


def asked(text):
    return bool(ROOM.search(text or ""))


def _keep(body, day, name):
    folder = os.path.join(RAW, day.isoformat())
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, name), "w", encoding="utf-8") as fh:
        fh.write(body)
    return body


def recordings(day, get=_get):
    """The day's committee and subcommittee recordings, in order."""
    url = "%s/videos?since=%s&till=%s&limit=200" % (API, day.isoformat(), (day + datetime.timedelta(days=1)).isoformat())
    rows = json.loads(_keep(get(url), day, "videos.json"))
    return sorted((r for r in rows if r.get("type") in ("komisja", "podkomisja") and r.get("videoLink")
                   and (r.get("startDateTime") or "")[:10] == day.isoformat()), key=lambda r: r["startDateTime"])


def committees_of(name, codes, day, get=_get):
    """The codes among `codes` whose committee has `name` as a member -> (codes, the member's name and club)."""
    want = fold(name).split()
    mine, who = [], None
    for code in sorted(codes):
        try:
            c = json.loads(_keep(get("%s/committees/%s" % (API, code)), day, "committee-%s.json" % code))
        except (OSError, ValueError):
            continue
        for m in c.get("members") or []:
            got = fold("%s %s" % (m.get("firstName"), m.get("lastName"))).split()
            if got == want or (len(want) == 1 and got[-1:] == want) or (len(want) > 1 and got[-1:] == want[-1:]
                                                                         and got[0][:3] == want[0][:3]):
                mine.append(code)
                who = ("%s %s" % (m.get("firstName"), m.get("lastName")), m.get("club") or "")
    return mine, who


def codes_of(row):
    return [c.strip() for c in (row.get("committee") or "").split(",") if c.strip()]


def sitting(cc, day, get=_get, asked=None, text=""):
    """The day's meetings of the asked member's committees -> [(hls, seconds, title)]."""
    rows = recordings(day, get)
    if not asked:
        return []
    mine, _who = committees_of(asked, {c for r in rows for c in codes_of(r)}, day, get)
    rows = [r for r in rows if set(codes_of(r)) & set(mine)]
    named = [r for r in rows if _words(text) & _words(r.get("title"))]
    out = []
    for r in named or rows:
        a = datetime.datetime.fromisoformat(r["startDateTime"])
        b = datetime.datetime.fromisoformat(r["endDateTime"]) if r.get("endDateTime") else None
        secs = (b - a).total_seconds() if b else None
        out.append((r["videoLink"], secs, " ".join((r.get("title") or "").split())))
    return out


def key_of(cc, url):
    m = re.search(r"/([0-9A-F]{32})/", url or "")
    return "%s-%s" % (cc, m.group(1) if m else re.sub(r"\W+", "-", url)[-40:])


def key(cc, day, n):
    return "%s-%s-%d" % (cc, day.isoformat(), n)


def _w(words, k):
    return fold(str(words[k][1])).strip(".,;:!?'\"»«") if 0 <= k < len(words) else ""


def mark_glos(words, i):
    """A Sejm committee chair's handover: "Proszę, pan poseł Kowalski", "pani poseł Nowak, proszę bardzo",
    "Głos ma pan poseł Kowalski", "udzielam głosu panu posłowi"; "proszę państwa" is none."""
    w = _w(words, i)
    if w == "prosze":
        if _w(words, i + 1) == "panstwa":
            return None
        return (6, 6) if any(_w(words, k) in TITLES for k in range(i - 3, i + 4) if k != i) else None
    if w == "glos" and _w(words, i + 1) == "ma":
        return (0, 6)
    if w == "glosu" and _w(words, i - 1) in ("udzielam", "oddaje"):
        return (0, 6)
    return None


def marker(cc):
    return mark_glos
