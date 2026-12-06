"""The Italian Senate's plenary video, for the clip lane, from Radio Radicale's record of each sitting.

Fair dealing (Chris, 5 December 2026, 11:42: "Clip all under fair dealing: ... Italy"; 17:36: "Try and solve
ways around ... the Italian Senate"): config/clip-sources.yaml `it-sen`. webtv.senato.it's archive answers our
user agent with an empty 202, a bot check: not used. The Senate's YouTube channel carries only its live
channels (SENATO 1 to 8), no sittings. Radio Radicale records every public sitting of the Senate whole, under
CC BY-NC-SA 4.0 ("Salvo dove diversamente specificato"), and indexes each speech: its Videoparlamento page for
the Senate lists the sittings by day ("26 NOVEMBRE 2026 Seduta 481ª (XIX legislatura)", /scheda/<id>/...);
a sitting's page lists each speech (speaker, group or office, length) and its player settings give each
speech's offset into the sitting's video ("int5127969": {"file": 0, "offset": 19210}) and the videos'
HLS playlists (video.radioradicale.it, no robots.txt). robots.txt: Crawl-delay 10, honoured; /archivio,
/trascrizioni, /api and the JSON paths are disallowed and never read.
"""

import datetime
import html
import json
import os
import re
import time
import unicodedata

SITE = "https://www.radioradicale.it"
LIST = SITE + "/videoparlamento/senato"
RAW = os.path.join("data", "raw", "it-senato")
PAUSE = 10.0                    # robots.txt's Crawl-delay
LONGEST = 900
LEAD = 1.0
MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre",
        "novembre", "dicembre")
CHAIR = re.compile(r"president[ea]?\s+del\s+senato|^\s*,?\s*presidente\s*$", re.I)


def _get(url):
    from src import es_video
    return es_video._get(url)


def fold(text):
    t = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in t if not unicodedata.combining(c)).lower().replace("-", " ")


def _archived(url, day, name, get):
    body = get(url)
    folder = os.path.join(RAW, day.isoformat())
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, name), "wb") as fh:
        fh.write(body)
    return body.decode("utf-8", "replace")


def _text(fragment):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment or "")).split())


def sittings(day, get=_get):
    """[(scheda id, path, title)] of the Senate's sittings that day on Radio Radicale's Videoparlamento page."""
    page = _archived(LIST, day, "videoparlamento-senato.html", get)
    want = "%d %s %d" % (day.day, MESI[day.month - 1], day.year)
    out = []
    for when, path, sid, title in re.findall(
            r"<div class='data_seduta'>\s*([^<]+?)\s*<a href=\"(/scheda/(\d+)/[^\"#]+)\">([^<]+)</a>", page):
        if " ".join(when.lower().split()).lstrip("0") == want:
            out.append((int(sid), path, html.unescape(title).strip()))
    return out


def _secs(t):
    parts = [int(p) for p in (t or "0").split(":")]
    while len(parts) < 3:
        parts.insert(0, 0)
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


def sitting(sid, path, day, get=_get):
    """{id, title, link, files: [m3u8], speeches: [(name, label, file, offset, seconds)]} of one sitting."""
    page = _archived(SITE + path, day, "scheda-%d.html" % sid, get)
    files = []
    m = re.search(r'"playlist":(\[.*?\])\s*,\s*"vtt"', page, re.S)
    if m:
        try:
            for item in json.loads(m.group(1)):
                src = next((s.get("src") for s in item.get("sources") or [] if "m3u8" in (s.get("src") or "")), None)
                files.append(src)
        except ValueError:
            files = []
    where = {i: (int(f), int(o)) for i, f, o in re.findall(r'"int(\d+)":\{"file":(\d+),"offset":(\d+)', page)}
    speeches = []
    for iid, block in re.findall(r'<li class="[^"]*\bintervento int(\d+)"[^>]*>(.*?)</li>', page, re.S):
        subject = re.search(r'<span class="subject">\s*<a [^>]*>(.*?)</a>(.*?)</span>\s*<div', block, re.S)
        length = re.search(r'<span class="duration">([\d:]+)</span>', block)
        if not subject or not length or iid not in where:
            continue
        name, rest = _text(subject.group(1)), _text(subject.group(2))
        named = re.match(r"^([^(,]+?)\s*(\(.*\)|,.*)$", rest)
        if named and not re.search(r"\(|,", name):     # "<a>Sull'ordine dei lavori</a>Nicola Irto (PD-IDP)"
            name, rest = named.group(1), named.group(2)
        label = rest.strip(" ,")
        party = re.match(r"^\((.*)\)", label)
        label = party.group(1) if party else label.split(",")[0].strip()
        f, off = where[iid]
        speeches.append((name, label, f, off, _secs(length.group(1))))
    title = re.search(r"<title>([^<|]+)", page)
    return {"id": sid, "title": _text(title.group(1)) if title else "", "link": SITE + "/scheda/%d" % sid,
            "files": files, "speeches": speeches}


def turns(s, name):
    """[(m3u8, from, to, speaker, group or office)] seconds into the file, for each of `name`'s speeches."""
    want = set(fold(name).split())
    out = []
    for who, label, f, off, secs in s["speeches"]:
        got = set(fold(who).split())
        if not want or not (want <= got or len(want & got) >= 2) or CHAIR.search(label):
            continue
        if f >= len(s["files"]) or not s["files"][f]:
            continue
        lo = max(0.0, off - LEAD)
        out.append((s["files"][f], lo, off + min(secs, LONGEST), who, label))
    return out


def find(day, name, get=_get, sleep=time.sleep):
    out = []
    for sid, path, _title in sittings(day, get):
        sleep(PAUSE)
        s = sitting(sid, path, day, get)
        ts = turns(s, name)
        if ts:
            out.append({"sitting": s, "turns": ts})
    return out
