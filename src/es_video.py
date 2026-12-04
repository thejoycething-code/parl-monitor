"""Spain's plenary video for clips, 4 December 2026: the Congreso de los Diputados and the
Parlamento de Cantabria, the two Spanish chambers whose video a program may fetch per speech.

Chris, 4 December 2026: "How about Spain, can we build it for Spain and all Spanish
regions". The other seventeen chambers were read the same day (docs/clip-options.md):
six disallow robots on their video, ten turned our requests away or never answered,
and the Canarias index sits under a disallowed path, so they stay on the attached-file
route.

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

Cantabria (no reuse terms published: Chris's override, permission asked). Its videoteca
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
    """[lo, hi] seconds of a remote MP4 (byte ranges: only that stretch is read)."""
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-user_agent", user_agent(), "-ss", "%.2f" % max(0.0, lo),
                    "-i", url, "-t", "%.2f" % (hi - max(0.0, lo)), "-map", "0:v:0", "-map", "0:a:0", "-c", "copy",
                    "-movflags", "+faststart", out_path],
                   check=True, capture_output=True, stdin=subprocess.DEVNULL, timeout=1800)
