"""The Council of the EU's own video site (video.consilium.europa.eu): its public sessions, cut by the
delegation that has the floor.

5 December 2026, Chris: "Ignore robots for the Council of the EU video site". The site's robots.txt
disallows /api/; the pages themselves carry everything needed, so only the pages and the streams are
fetched: one day's listing, the asked-for session's page and its two playlists, then only the stretch
cut. Fetched on request only, a few seconds apart, under our own user agent; nothing past a bot check;
the cut is kept 30 days like every clip (config/clip-sources.yaml, eu-council).

What the pages give (observed 4 December 2026, recorded in docs/api-notes.md):
- the home page's server render (`window.__remixContext`) lists archived events, filtered by type and day:
  /home/en?typeIds=<public session>&from=YYYY-MM-DD&to=YYYY-MM-DD, six to a page (`page=N`);
- an event's page (/event/en/<publicId>) embeds the event: its agenda items (`chapters`), each with its
  `interventions` (start, stop, and the speaking delegation: "Ireland", "European Commission"), and the
  stream's master playlist (`playUrl`);
- the master playlist offers the picture (360p to 1080p) and the sound as separate renditions: a01 is the
  floor ("Original", LANGUAGE mul), the others the interpretations. Each media playlist dates its first
  segment (#EXT-X-PROGRAM-DATE-TIME); the picture's starts 75 ms after the floor sound's, and the
  renditions' own timestamps keep that step, so the stretch is cut on their shared clock
  (src/avsync.cut_renditions) from times counted from the earlier start.

Speakers are delegations, not people: the site names the country or institution with the floor.
"""

import datetime
import json
import os
import re
import time

SITE = "https://video.consilium.europa.eu"
PAGE = SITE + "/event/en/%s"
PUBLIC_SESSION = "53f0bd20-a432-48e5-8a41-abc00d141cd9"    # the event type "Public session"
ENGLISH = "895faff8-037e-4aec-aa7d-0b754cb9604f"           # the site's key for English in localized fields
LINK = re.compile(r"https?://video\.consilium\.europa\.eu/(?:[a-z]{2}/)?event/(?:[a-z]{2}/)?(\d+)[^\s|>]*", re.I)
RAW = os.path.join("data", "raw", "consilium")
PAUSE = 3.0                    # seconds between the site's pages
LONGEST = 1200                 # a turn longer than this is cut to its first 20 minutes
CONTEXT = re.compile(r"\bconsilium\b|\bcouncil of the (eu|european union)\b|\beu council\b|"
                     r"\bcouncil of ministers\b|\b(agriculture( and fisheries)?|foreign affairs|general affairs|"
                     r"justice and home affairs|ecofin|employment|epsco|competitiveness|environment|transport|"
                     r"education|energy|telecommunications?|tte|eycs|agrifish|fac|gac|jha|compet) council\b", re.I)
ALIASES = {"commission": "European Commission", "the commission": "European Commission",
           "eu commission": "European Commission", "czech republic": "Czechia", "holland": "Netherlands",
           "the netherlands": "Netherlands", "high representative": "High Representative"}


def _get(url):
    from src import es_video
    return es_video._get(url)


def _archived(url, day, name, get):
    """The site's answer for `url`, kept under data/raw/consilium/<day>/<name> before it is read."""
    body = get(url)
    folder = os.path.join(RAW, day.isoformat() if hasattr(day, "isoformat") else str(day))
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, name), "wb") as fh:
        fh.write(body)
    return body


def remix(html):
    """The loader data a page's server render carries (`window.__remixContext`)."""
    text = html.decode("utf-8", "replace") if isinstance(html, bytes) else html
    m = re.search(r"window\.__remixContext\s*=\s*(\{.*?\});\s*</script>", text, re.S)
    if not m:
        raise ValueError("the page carries no event data")
    return json.loads(m.group(1))["state"]["loaderData"]


def english(field):
    """A localized field's English text (else any language's)."""
    if isinstance(field, dict):
        return (field.get(ENGLISH) or next((v for v in field.values() if v), "") or "").strip()
    return (field or "").strip()


def linked(text):
    """The event's public id when the message carries a link to one, else None."""
    m = LINK.search(text or "")
    return int(m.group(1)) if m else None


def span(text):
    """(from, to) seconds from "from 20:00 to 23:10" (or 1:20:00), else None."""
    m = re.search(r"\bfrom\s+(\d+(?::\d{2}){1,2})\s*(?:to|until|-|–)\s*(\d+(?::\d{2}){1,2})", text or "", re.I)
    if not m:
        return None

    def secs(x):
        n = 0
        for part in x.split(":"):
            n = n * 60 + int(part)
        return n
    lo, hi = secs(m.group(1)), secs(m.group(2))
    return (lo, hi) if hi > lo else None


def asked(text):
    """Whether the message asks for the Council of the EU (its site, or one of its configurations)."""
    t = text or ""
    return bool(LINK.search(t) or CONTEXT.search(t)) and not re.search(r"\bsecurity council\b", t, re.I)


def day_events(day, get=_get, sleep=time.sleep):
    """The day's public sessions, earliest first: [{publicId, title, start}]."""
    out, page = [], 1
    while page <= 5:
        url = "%s/home/en?typeIds=%s&from=%s&to=%s%s" % (SITE, PUBLIC_SESSION, day.isoformat(),
                                                         (day + datetime.timedelta(days=1)).isoformat(),
                                                         "&page=%d" % page if page > 1 else "")
        data = remix(_archived(url, day, "home-%d.html" % page, get))["routes/home.$locale"]["archivedEvents"]
        rows = data.get("results") or []
        for e in rows:
            if (e.get("scheduledStart") or "")[:10] == day.isoformat() and e.get("eventType") in (None, PUBLIC_SESSION):
                out.append({"publicId": e["publicId"], "title": english(e.get("title")),
                            "start": e.get("scheduledStart") or ""})
        if len(rows) < (data.get("size") or 6) or len(out) >= (data.get("total") or 0):
            break
        page += 1
        sleep(PAUSE)
    return sorted({e["publicId"]: e for e in out}.values(), key=lambda e: e["start"])


def event(public_id, get=_get, day=None):
    """An event's page data: {publicId, title, category, day, play, chapters: [{item, turns: [(who, start,
    stop)]}]}, times as datetimes (UTC)."""
    html = _archived(PAGE % public_id, day or "events", "event-%s.html" % public_id, get)
    v = remix(html)["routes/event.$locale.$publicId"]
    e = v["event"]
    chapters = []
    for c in e.get("chapters") or []:
        turns = []
        for i in c.get("interventions") or []:
            who = english((i.get("speaker") or {}).get("localizedName")) or (i.get("speaker") or {}).get("name")
            if who and i.get("start") and i.get("stop"):
                turns.append((who, _when(i["start"]), _when(i["stop"])))
        chapters.append({"item": english(c.get("localizedName")), "turns": turns})
    return {"publicId": e.get("publicId") or public_id, "title": v.get("eventTitle") or english(e.get("title")),
            "category": v.get("categoryName") or "", "day": _when(e.get("programStart") or e["scheduledStart"]).date(),
            "play": v.get("playUrl") or "", "chapters": chapters}


def _when(stamp):
    return datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00"))


def delegations(ev):
    """Every delegation that has the floor in the event."""
    return sorted({who for c in ev["chapters"] for who, _a, _b in c["turns"]})


def named(text, names):
    """The delegation the message names (a country, the Commission), else None. The longest name first, so
    "European Commission" is not read as a bare word."""
    t = " " + re.sub(r"\s+", " ", (text or "").lower()) + " "
    for alias, name in ALIASES.items():
        if name in names and re.search(r"\b%s\b" % re.escape(alias), t):
            return name
    for name in sorted(names, key=len, reverse=True):
        if re.search(r"\b%s\b" % re.escape(name.lower()), t):
            return name
    return None


def turns(ev, who):
    """(item, start, stop) of each of `who`'s turns, in order."""
    return [(c["item"], a, b) for c in ev["chapters"] for w, a, b in c["turns"] if w == who]


def renditions(play, get=_get, day=None, public_id="", sleep=time.sleep):
    """{"video": the 720p playlist (else the nearest below), "audio": the floor's, "zero": the earlier of
    their first segments' dates} from the master playlist."""
    master = _archived(play, day or "events", "index-%s.m3u8" % public_id, get).decode("utf-8", "replace")
    base = play.rsplit("/", 1)[0] + "/"

    def full(u):
        return u if "://" in u else base + u

    audio = None
    for line in master.splitlines():
        if line.startswith("#EXT-X-MEDIA:TYPE=AUDIO") and ('NAME="Original"' in line or 'LANGUAGE="mul"' in line):
            audio = full(re.search(r'URI="([^"]+)"', line).group(1))
            break
    variants, lines = [], master.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("#EXT-X-STREAM-INF") and i + 1 < len(lines):
            h = re.search(r"RESOLUTION=\d+x(\d+)", line)
            variants.append((int(h.group(1)) if h else 0, full(lines[i + 1].strip())))
    if not variants:
        variants = [(int(m.group(1)), full(u)) for u in lines if (m := re.match(r"(\d+)p\.m3u8", u.strip()))]
    under = [v for v in variants if v[0] <= 720] or variants
    if not under:
        raise ValueError("the stream offers no picture")
    video = max(under)[1]
    zero = []
    for name, url in (("720p", video), ("a01", audio)):
        if not url:
            continue
        sleep(1.0)
        pl = _archived(url, day or "events", "%s-%s.m3u8" % (name, public_id), get).decode("utf-8", "replace")
        m = re.search(r"#EXT-X-PROGRAM-DATE-TIME:(\S+)", pl)
        if m:
            zero.append(_when(m.group(1)))
    return {"video": video, "audio": audio, "zero": min(zero) if zero else None}


def credit(day):
    return "© European Union, %d – Source: Council of the EU" % day.year


def find(day, text, get=_get, sleep=time.sleep, public_id=None):
    """The sessions (the linked one, else the day's) where the delegation the message names has the floor
    -> [{event, who, turns}], the session whose configuration the message names first. Empty when no
    delegation is named or none of them spoke."""
    ids = [public_id] if public_id else [e["publicId"] for e in day_events(day, get, sleep)]
    out = []
    for n, pid in enumerate(ids):
        if n or not public_id:
            sleep(PAUSE)
        ev = event(pid, get, day)
        who = named(text, delegations(ev))
        ts = turns(ev, who) if who else []
        if ts:
            out.append({"event": ev, "who": who, "turns": ts})
    t = (text or "").lower()
    out.sort(key=lambda f: 0 if f["event"]["category"] and f["event"]["category"].lower() in t else 1)
    return out
