"""Spain's plenary video for clips, 4 December 2026: the Congreso de los Diputados and the
Parlamento de Cantabria, the two Spanish chambers whose video a program may fetch per speech.

Chris, 4 December 2026: "How about Spain, can we build it for Spain and all Spanish
regions". All nineteen chambers were read the same day (docs/clip-options.md). At 11:02
Chris overrode the robots exclusions of Castilla y León, Aragón, La Rioja, Andalucía and
Canarias (readers at the end of this module); the chambers that turned our requests away
stay on the attached-file route.

Congreso (terms read: reuse allowed unaltered, with the source; trim-only). Its open
data lists every intervention, rebuilt daily:

    www.congreso.es/es/opendata/intervenciones
      -> /webpublica/opendata/intervenciones/IntervencionesCronologicamente__<stamp>.json
         [{"ORADOR": "Armario González, Blanca (GVOX)", "SESION": "24/02/2026",
           "ORGANO": "Pleno", "INICIOINTERVENCION": "18:23", "FININTERVENCION": "18:29",
           "ENLACEDESCARGADIRECTA": "https://www.congreso.es/audiovisual/video/.../<id>.mp4",
           "ENLACEDIFERIDO": "https://app.congreso.es/v1/<n>I", "OBJETOINICIATIVA": ...}]

Each intervention is its own MP4 (640x360). It carries two sound tracks: the floor
("qaa", the default, first) and a Spanish interpretation ("spa"). The aviso legal bars
reusing the interpretation, so only the first track is kept. The index is 57 MB, so it
is read once a day and kept beside the clips.

Cantabria (no reuse terms published: Chris's override; permission assumed, no letter). Its videoteca
is plain pages (robots.txt allows them; the video host has none):

    parlamento-cantabria.es/videoteca/sesiones?page=<n>     cards: link, <time datetime>
    /videoteca/sesion/sesion-plenaria-ordinaria-<n>          per recording
      (data-grabacionid, its MP4 in data-ficheros), each speaker's row: alt="Surname,
      Forename", the party in the photo's file name ("... - VOX_0.jpg") and
      data-marca-time (seconds into the recording); a speech runs to the next mark.
"""

import datetime
import glob
import html
import json
import os
import re
import subprocess
import time
import unicodedata
import urllib.error
import urllib.request

CONGRESO = "https://www.congreso.es"
INDEX_PAGE = CONGRESO + "/es/opendata/intervenciones"
CANTABRIA = "https://parlamento-cantabria.es"
PAGES = 6                        # Cantabria's session list pages looked through for a day
GAP = 3.0                        # seconds between requests to the same site
GROUPS = {"GP": "PP", "GS": "PSOE", "GVOX": "Vox", "GSUMAR": "Sumar", "GR": "ERC", "GJxCAT": "Junts",
          "GEH Bildu": "EH Bildu", "GV (EAJ-PNV)": "PNV", "GMx": "Mixed Group", "GPlu": "Plural Group"}


def user_agent():
    from src import http
    return http.USER_AGENT_TEMPLATE.format(contact=http.DEFAULT_CONTACT)


def _get(url, timeout=120):
    req = urllib.request.Request(url, headers={"User-Agent": user_agent()})
    with urllib.request.urlopen(req, timeout=timeout) as fh:
        return fh.read()


MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre")


def fecha(day):
    """24 February 2026 -> '24 de febrero de 2026'."""
    return "%d de %s de %d" % (day.day, MESES[day.month - 1], day.year)


def fold(text):
    s = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z]+", " ", s).split())


def same_person(asked, listed):
    """'Blanca Armario' matches 'Armario González, Blanca': every asked word is in the listed name."""
    a, b = fold(asked).split(), set(fold(listed).split())
    return bool(a) and all(w in b for w in a)


# -- Congreso ---------------------------------------------------------------------------

def congreso_index(cache_dir, get=_get, today=None):
    """Today's list of interventions (read once a day, kept in cache_dir)."""
    today = today or datetime.date.today()
    os.makedirs(cache_dir, exist_ok=True)
    path = os.path.join(cache_dir, "es-congreso-intervenciones-%s.json" % today.isoformat())
    if not os.path.exists(path):
        page = get(INDEX_PAGE).decode("utf-8", "replace")
        m = re.search(r'href="([^"]*IntervencionesCronologicamente__\d+\.json)"', page)
        if not m:
            raise ValueError("The Congreso's list of speeches has moved; I can't find it on its open data page.")
        if get is _get:
            time.sleep(GAP)
        body = get(m.group(1) if m.group(1).startswith("http") else CONGRESO + m.group(1))
        with open(path + ".tmp", "wb") as fh:
            fh.write(body)
        os.replace(path + ".tmp", path)
        for old in glob.glob(os.path.join(cache_dir, "es-congreso-intervenciones-*.json")):
            if old != path:
                os.remove(old)
    with open(path, encoding="utf-8-sig") as fh:
        return json.load(fh)


def minutes(hhmm):
    h, m = (int(x) for x in hhmm.split(":"))
    return h * 60 + m


def speaker(orador):
    """'Armario González, Blanca (GVOX)' -> ('Blanca Armario González', 'Vox')."""
    m = re.match(r"\s*(.*?)\s*(?:\(([^)]*)\))?\s*$", orador or "")
    name, group = m.group(1), (m.group(2) or "").strip()
    if "," in name:
        last, first = [p.strip() for p in name.split(",", 1)]
        name = "%s %s" % (first, last)
    return name, GROUPS.get(group, group)


def congreso_speeches(rows, name, first, last):
    """The member's interventions with video between two days, longest first."""
    out = []
    for r in rows:
        try:
            day = datetime.datetime.strptime(r.get("SESION") or "", "%d/%m/%Y").date()
            length = minutes(r["FININTERVENCION"]) - minutes(r["INICIOINTERVENCION"])
        except (ValueError, KeyError):
            continue
        if first <= day <= last and r.get("ENLACEDESCARGADIRECTA") and same_person(name, r.get("ORADOR")):
            out.append(dict(r, day=day, length=length))
    return sorted(out, key=lambda r: (-r["length"], r["day"]))


def fetch_floor(mp4_url, out_path, ffmpeg):
    """The intervention's MP4 with the floor sound only (first track; never the interpretation)."""
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-user_agent", user_agent(), "-i", mp4_url,
                    "-map", "0:v:0", "-map", "0:a:0", "-c", "copy", "-movflags", "+faststart", out_path],
                   check=True, capture_output=True, stdin=subprocess.DEVNULL, timeout=1800)


# -- Cantabria --------------------------------------------------------------------------

def cantabria_sittings(day, get=_get, pages=PAGES):
    """The plenary sittings on `day` -> [url]."""
    out = []
    for n in range(pages):
        page = get("%s/videoteca/sesiones?page=%d" % (CANTABRIA, n)).decode("utf-8", "replace")
        cards = re.findall(r'href="(/videoteca/sesion/[^"]+)"[^>]*>(?:(?!href="/videoteca/sesion/).)*?'
                           r'<time datetime="(\d{4}-\d\d-\d\d)T', page, re.S)
        if not cards:
            break
        for link, when in cards:
            if when == day.isoformat() and "plenaria" in link and CANTABRIA + link not in out:
                out.append(CANTABRIA + link)
        if min(w for _l, w in cards) < day.isoformat():
            break
        if get is _get:
            time.sleep(GAP)
    return out


def cantabria_marks(page):
    """A sitting page -> [{"name", "party", "at", "end", "mp4"}] in order; a speech ends at the next mark
    (any mark, an agenda item's or a speaker's) of the same recording, or with the recording.
    The page lists every mark twice (by agenda item inside its recording, then again by person), so a
    mark is kept once, by its id, where it first appears, and ends come from the recording's own times."""
    files, marks, rec, party, seen = {}, [], None, "", set()
    for m in re.finditer(r'data-grabacionid="(\d+)"|data-grabacion-id="(\d+)"\s+data-ficheros=\'([^\']*)\''
                         r'|alt="([^"]+)"|data-marca-id="(\d+)"\s+data-marca-time="(\d+)"|src="[^"]*?-%20([^"/]+?)_\d+\.(?:jpe?g|png)"',
                         page):
        if m.group(1):
            rec = m.group(1)
        elif m.group(2):
            try:
                got = json.loads(html.unescape(m.group(3)))
                files[m.group(2)] = next((f["src"] for f in got if str(f.get("src", "")).endswith(".mp4")), None)
            except ValueError:
                pass
        elif m.group(7):
            party = urllib.request.unquote(m.group(7))
        elif m.group(4) and "," in m.group(4):
            last, first = [p.strip() for p in html.unescape(m.group(4)).split(",", 1)]
            marks.append({"name": "%s %s" % (first, last), "party": party, "rec": rec, "at": None})
            party = ""
        elif m.group(5):
            mid, at = m.group(5), float(m.group(6))
            waiting = marks and marks[-1]["at"] is None
            if mid in seen:
                if waiting:
                    marks.pop()                                      # the by-person list: seen already
                continue
            seen.add(mid)
            if waiting:
                marks[-1]["at"] = at
            else:
                marks.append({"name": "", "rec": rec, "at": at})        # an agenda item's own mark
    marks = [k for k in marks if k["at"] is not None]
    times = {}
    for k in marks:
        times.setdefault(k["rec"], set()).add(k["at"])
    out = []
    for k in marks:
        if not k["name"]:
            continue
        nxt = sorted(t for t in times[k["rec"]] if t > k["at"])
        out.append({"name": k["name"], "party": k["party"], "at": k["at"], "end": nxt[0] if nxt else None,
                    "mp4": files.get(k["rec"])})
    return out


def cantabria_speeches(day, name, get=_get):
    """The member's turns on `day` -> [{"name", "party", "at", "end", "mp4", "page"}], longest first."""
    out = []
    for url in cantabria_sittings(day, get):
        if get is _get:
            time.sleep(GAP)
        for k in cantabria_marks(get(url).decode("utf-8", "replace")):
            if k["mp4"] and same_person(name, k["name"]):
                out.append(dict(k, page=url))
    return sorted(out, key=lambda k: -((k["end"] or k["at"] + 600) - k["at"]))


def cut_stretch(url, lo, hi, out_path, ffmpeg):
    """[lo, hi] seconds of a remote MP4 (byte ranges: only that stretch is read), encoded afresh: a copied
    stretch starts between keyframes and its first seconds break into blocks (Cantabria, 4 December 2026)."""
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-user_agent", user_agent(), "-ss", "%.2f" % max(0.0, lo),
                    "-i", url, "-t", "%.2f" % (hi - max(0.0, lo)), "-map", "0:v:0", "-map", "0:a:0",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "aac", "-b:a", "160k",
                    "-movflags", "+faststart", out_path],
                   check=True, capture_output=True, stdin=subprocess.DEVNULL, timeout=1800)


# -- Regions under Chris's override (4 December 2026) -------------------------------------
#
# Chris, 4 December 2026 (11:02): "Assume permission we don't need to email". Their robots.txt files
# exclude the speaker indexes, so the Canada rule holds: only a speech a person asks for, one request at a
# time with a pause between, our own user agent, the source deleted after 30 days, and a site that turns
# us away is left alone.
#
# Mediateca (one platform, Castilla y León, Aragón, La Rioja and Andalucía):
#     /api/people.json?name=<surname>&all=true&snapshoot=false     -> people [{"id", "displayname"}]
#     /library/people/<id>[?page=n]                                -> sittings, newest first: watch link,
#                                                                     "dd/mm/yyyy HH:MM", open_graphic(<item>)
#     /api/items/<item>/markers.json                               -> markers: "speech" ones carry speaker
#                                                                     {id, givenname, surname, politics},
#                                                                     tm_start and tm_end in seconds
#     /watch?id=<id>                                               -> the sitting's HLS playlist (.m3u8)
# (Each marker's own "download" link wants a login, so it is not used.)
#
# Canarias (parcan.es):
#     /video/archivo/YYYY/MM/DD/                 -> the day's recordings /video/jornada/<j>/<g>/
#     /api2/grabaciones/actividad/<g>/           -> turns [{"hora": "10:40:11", "texto": "Surname, Forename"}]
#     /video/jornada/<j>/<g>/                    -> START_TIME (seconds after midnight) and the MP4

MEDIATECA = {"es-cl": "https://mediateca.ccyl.es", "es-ar": "https://multimedia.cortesaragon.es",
             "es-ri": "https://mediateca.parlamento-larioja.org", "es-an": "https://videoteca.parlamentodeandalucia.es",
             "es-as": "https://videoteca.jgpa.es", "es-vc": "https://mediateca.cortsvalencianes.es"}
# Chambers whose recordings James Bot cuts from a link with the times given (Chris, 4 December 2026, 11:48:
# "Find alternatives for all the blocks"): the Asamblea de Madrid's Mediateca answers but wants a login for its
# speech times, and the Parlamento Vasco's own site does not answer while the Basque Government's Irekia
# carries its sittings whole.
LINKED = {"mediateca.asambleamadrid.es": ("es-md", "Asamblea de Madrid"),
          "www.irekia.euskadi.eus": ("es-pv", "Parlamento Vasco")}
LINKED.update({h.split("//", 1)[1]: (cc, None) for cc, h in MEDIATECA.items()})
CANARIAS = "https://www.parcan.es"


def _pause(get):
    if get is _get:
        time.sleep(GAP)


def mediateca_people(host, name, get=_get):
    """People whose name matches the one asked for -> [(id, "Forename Surname")]."""
    words = name.split()
    q = urllib.request.quote(words[-1] if words else name)
    got = json.loads(get("%s/api/people.json?name=%s&all=true&snapshoot=false" % (host, q)).decode("utf-8"))
    out = []
    for p in ((got.get("data") or {}).get("list") or {}).get("people") or []:
        if same_person(name, p.get("displayname") or ""):
            out.append((p["id"], "%s %s" % ((p.get("givenname") or "").strip(), (p.get("surname") or "").strip())))
    return out


def mediateca_items(page):
    """A person's page -> [(item_id, date, watch_url)] in the page's order (newest first)."""
    out, watch, day = [], None, None
    for m in re.finditer(r'href="([^"]*/watch\?id=[^"&]+)"|(\d\d/\d\d/\d{4}) \d\d:\d\d|open_graphic\((\d+)', page):
        if m.group(1):
            watch = m.group(1)
        elif m.group(2):
            day = datetime.datetime.strptime(m.group(2), "%d/%m/%Y").date()
        elif day and watch:
            out.append((int(m.group(3)), day, watch))
            day = None
    return out


def mediateca_turns(got, person_id):
    """An item's markers -> the person's speeches [{"name", "party", "at", "end", "watch"}]."""
    out = []
    for k in ((got.get("data") or {}).get("list") or {}).get("markers") or []:
        who = k.get("speaker") or {}
        if k.get("markeable_type") != "speech" or who.get("id") != person_id or k.get("tm_start") is None:
            continue
        at = float(k["tm_start"])
        end = float(k["tm_end"]) if k.get("tm_end") is not None else at + float(k.get("duration") or 600)
        out.append({"name": "%s %s" % ((who.get("givenname") or "").strip(), (who.get("surname") or "").strip()),
                    "party": re.sub(r"^Grupo Parlamentario\s+", "", (who.get("politics") or "").strip()), "at": at, "end": end,
                    "watch": re.sub(r"&start=\d+.*$", "", k.get("href") or "")})
    return out


def mediateca_stream(page):
    """A watch page -> its HLS playlist."""
    m = re.search(r'(https?://[^"\'\s]+?playlist\.m3u8)', page)
    if not m:
        raise ValueError("The recording's page no longer names its video.")
    return m.group(1)


def mediateca_speeches(host, day, name, get=_get, pages=PAGES):
    """The member's speeches on `day` -> [{"name", "party", "at", "end", "watch", "page"}], longest first."""
    out = []
    for pid, _full in mediateca_people(host, name, get):
        for n in range(1, pages + 1):
            _pause(get)
            url = "%s/library/people/%d" % (host, pid) + ("?page=%d" % n if n > 1 else "")
            try:
                items = mediateca_items(get(url).decode("utf-8", "replace"))
            except urllib.error.HTTPError as e:
                if e.code != 404:                    # a person with no page of sittings
                    raise
                break
            for item, when, _watch in items:
                if when == day:
                    _pause(get)
                    got = json.loads(get("%s/api/items/%d/markers.json" % (host, item)).decode("utf-8"))
                    out += [dict(t, page=url) for t in mediateca_turns(got, pid)]
            if not items or min(w for _i, w, _x in items) < day:
                break
    return sorted(out, key=lambda k: -(k["end"] - k["at"]))


def _secs(hms):
    h, m, s = (int(x) for x in hms.split(":"))
    return h * 3600 + m * 60 + s


def canarias_recordings(page):
    """A day's page -> [(jornada, grabacion)] in order."""
    out = []
    for j, g in re.findall(r'href="/video/jornada/(\d+)/(\d+)/"', page):
        if (j, g) not in out:
            out.append((j, g))
    return out


def canarias_turns(rows, name):
    """The recording's turns -> the member's [(name, from, to)] in seconds after midnight; a turn runs to the
    next entry (anyone's, or an agenda item's) or ten minutes when it is the last."""
    times = sorted(_secs(r["hora"]) for r in rows if re.match(r"\d\d:\d\d:\d\d$", r.get("hora") or ""))
    out = []
    for r in rows:
        text = (r.get("texto") or "").strip()
        if not re.match(r"[^\d,][^,]{1,60},\s*[^,]{1,40}$", text) or not same_person(name, text):
            continue
        at = _secs(r["hora"])
        nxt = [t for t in times if t > at]
        last, first = [p.strip() for p in text.split(",", 1)]
        out.append(("%s %s" % (first, last), at, nxt[0] if nxt else at + 600))
    return out


def canarias_recording(page):
    """A recording's page -> (START_TIME, MP4)."""
    s = re.search(r"START_TIME\s*=\s*(\d+)", page)
    v = re.search(r'(https://www\.parcan\.es/static/grabaciones_v2/[^"\'\s]+\.mp4)', page)
    if not (s and v):
        raise ValueError("The Parlamento de Canarias recording's page no longer names its video.")
    return int(s.group(1)), v.group(1)


def canarias_speeches(day, name, get=_get):
    """The member's turns on `day` -> [{"name", "party", "at", "end", "mp4", "page"}], longest first."""
    out = []
    page = get("%s/video/archivo/%04d/%02d/%02d/" % (CANARIAS, day.year, day.month, day.day)).decode("utf-8", "replace")
    for j, g in canarias_recordings(page):
        _pause(get)
        turns = canarias_turns(json.loads(get("%s/api2/grabaciones/actividad/%s/" % (CANARIAS, g)).decode("utf-8")),
                               name)
        if not turns:
            continue
        _pause(get)
        url = "%s/video/jornada/%s/%s/" % (CANARIAS, j, g)
        start, mp4 = canarias_recording(get(url).decode("utf-8", "replace"))
        out += [{"name": who, "party": "", "at": float(a - start), "end": float(b - start), "mp4": mp4, "page": url}
                for who, a, b in turns if a >= start]
    return sorted(out, key=lambda k: -(k["end"] - k["at"]))


def offset(text):
    """'1:02:03' -> 3723.0; '2:03' -> 123.0 (minutes and seconds)."""
    parts = [int(x) for x in text.split(":")]
    return float(parts[0] * 3600 + parts[1] * 60 + parts[2]) if len(parts) == 3 else float(parts[0] * 60 + parts[1])


def linked(text):
    """A message carrying a link to a recording James Bot cuts by its times -> (host, url, from_s, to_s), or None.
    Times are offsets into the recording ("from 1:15:30 to 1:18:00"); a Mediateca link copied from the
    player at a moment carries its own start (&start=<seconds>), so one time is then enough: the end."""
    m = re.search(r"https?://([a-z0-9.-]+)(?::\d+)?/[^\s|>]*", text or "", re.I)
    if not m or m.group(1).lower() not in LINKED:
        return None
    url = html.unescape(m.group(0))
    rest = (text[:m.start()] + " " + text[m.end():]).replace("|", " ")
    times = [offset(t) for t in re.findall(r"(?<![\d:])(\d{1,2}:\d\d(?::\d\d)?)(?![\d:])", rest)]
    start = re.search(r"[?&]start=(\d+)", url)
    if len(times) >= 2:
        lo, hi = times[0], times[1]
    elif len(times) == 1 and start:
        lo, hi = float(start.group(1)), times[0]
    else:
        raise ValueError("Which stretch? Give the times into the recording (\"clip <link> from 1:15:30 to 1:18:00\").")
    if not 0 < hi - lo <= 1800:
        raise ValueError("The end has to come after the start, and within half an hour of it.")
    return m.group(1).lower(), re.sub(r"[?&]start=\d+", "", url), lo, hi


def linked_video(host, page):
    """The recording's page -> the video to cut (a Mediateca's HLS, or Irekia's MP4)."""
    if host == "www.irekia.euskadi.eus":
        m = re.search(r'(https://bideoak\d*\.euskadi\.eus/[^"\'\s]+\.mp4)', page)
        if not m:
            raise ValueError("The Irekia page no longer names its video.")
        return m.group(1)
    return mediateca_stream(page)
