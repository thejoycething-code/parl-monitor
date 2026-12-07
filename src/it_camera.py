"""The Italian Chamber of Deputies' plenary video (webtv.camera.it), for the clip lane.

Fair dealing (Chris, 5 December 2026, 11:42: "Clip all under fair dealing: ... Italy"): config/clip-sources.yaml
`it`. robots.txt shuts out one named crawler only. The Assemblea page lists the latest sittings ("AULA, Seduta
757", /evento/<id>, with the day); a sitting's page carries its MP4 (/download/flash/assemblea19/
L19_S<n>_<YYYYMMDDhhmmss>.mp4, the site's own "scarica", the file's start in its name) and its index of
speeches, each with the speaker ("RAMPELLI Fabio"), the wall-clock start (`data-dataora_c`) and its length
(`data-tc_start`, `data-tc_end`, seconds). A speech's offset into its file is its start less the file's.
Only the stretch is fetched; a few seconds between pages.
"""

import datetime
import html
import os
import re
import time
import unicodedata

SITE = "https://webtv.camera.it"
RAW = os.path.join("data", "raw", "it-camera")
PAUSE = 3.0
LONGEST = 900
LEAD = 1.0
MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre",
        "novembre", "dicembre")
CHAIR = re.compile(r"\b(presidente|vice presidente|segretario)\b", re.I)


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


def sittings(day, get=_get):
    """[(event id, title)] of the day's sittings on the Assemblea page."""
    page = _archived(SITE + "/assemblea", day, "assemblea.html", get)
    want = "%02d %s %d" % (day.day, MESI[day.month - 1], day.year)
    out = []
    for block in re.split(r'<div class="col-md-6 bordered', page)[1:]:
        when = re.search(r'<div class="data">\s*\w+\s+(\d{2} \w+ \d{4})\s*</div>', block)
        link = re.search(r'<a href="/evento/(\d+)"\s*>([^<]+)</a>', block)
        if when and link and when.group(1).lower() == want:
            out.append((int(link.group(1)), html.unescape(link.group(2)).strip()))
    return out


def sitting(event_id, day, get=_get):
    """{id, title, files: [(url, start datetime)], speeches: [(speaker, role, start, seconds, group)]}."""
    page = _archived(SITE + "/evento/%d" % event_id, day, "evento-%d.html" % event_id, get)
    title = re.search(r"<h\d[^>]*>\s*(AULA[^<]*)</h\d>", page)
    files = []
    for path in dict.fromkeys(re.findall(r'(/download/flash/[^"\']+?_(\d{14})\.mp4)', page)):
        files.append((SITE + path[0], datetime.datetime.strptime(path[1], "%Y%m%d%H%M%S")))
    speeches = []
    for a in re.finditer(r'<a id="ora_indice_\d+"([^>]*)>([^<]*)</a>', page):
        attrs = dict(re.findall(r'data-([\w_]+)="([^"]*)"', a.group(1)))
        try:
            at = datetime.datetime.strptime(attrs["dataora_c"], "%Y-%m-%d %H:%M:%S")
            secs = int(attrs["tc_end"]) - int(attrs["tc_start"])
        except (KeyError, ValueError):
            continue
        label = html.unescape(a.group(2)).strip()
        who = html.unescape(attrs.get("etichetta") or "")
        i = label.find(who) if who else -1
        role = label[:i].strip() if i >= 0 else label
        group = re.search(r"\(([^)]*)\)?\s*$", label[i + len(who):]) if i >= 0 else None
        speeches.append((who, role, at, secs, group.group(1).strip() if group else ""))
    return {"id": event_id, "title": html.unescape(title.group(1)).strip() if title else "", "files": sorted(files, key=lambda f: f[1]),
            "speeches": speeches}


def speaker_name(label):
    """'RAMPELLI Fabio' -> 'Fabio Rampelli'; 'DELLA VEDOVA Benedetto' -> 'Benedetto Della Vedova'."""
    words = (label or "").split()
    sur = [w for w in words if w.isupper() and len(w) > 1]
    given = [w for w in words if w not in sur]
    return " ".join(given + [w.capitalize() for w in sur])


def group_name(group):
    """'PARTITO DEMOCRATICO - ITALIA DEMOCRATICA E PROGRESSISTA' -> 'Partito Democratico - Italia Democratica e
    Progressista'."""
    if not group.isupper():
        return group
    small = {"e", "di", "del", "della", "per", "la", "il", "ed", "con", "a"}
    words = group.lower().split()
    return " ".join(w if (i and w in small) else w[:1].upper() + w[1:] for i, w in enumerate(words))


def turns(s, name):
    """[(file url, from, to, speaker, role, group)] seconds into the file for each of `name`'s speeches (not the chair's)."""
    want = set(fold(name).split())
    out = []
    for who, role, at, secs, group in s["speeches"]:
        got = set(fold(who).split())
        if not want or not (want <= got or len(want & got) >= 2) or CHAIR.match(role):
            continue
        part = [f for f in s["files"] if f[1] <= at]
        if not part:
            continue
        url, start = part[-1]
        lo = (at - start).total_seconds() - LEAD
        out.append((url, max(0.0, lo), lo + LEAD + min(secs, LONGEST), speaker_name(who), role, group))
    return out


def find(day, name, get=_get, sleep=time.sleep):
    out = []
    for n, (eid, _title) in enumerate(sittings(day, get)):
        sleep(PAUSE)
        s = sitting(eid, day, get)
        ts = turns(s, name)
        if ts:
            out.append({"sitting": s, "turns": ts})
    return out
