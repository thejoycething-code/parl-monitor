"""The Italian Chamber of Deputies' committee meetings by name and day, heard on the Mini (20 December 2026).

webtv.camera.it's archive service (POST /ws/archivio, what its /archivio page calls) lists every recording newest
first, twenty to a page, each with its day and time, title and committee ("Commissioni; V Bilancio; Commissioni
permanenti", "Commissioni; Covid; Commissioni d'inchiesta") and a thumbnail whose name is the MP4's
(/assets/thumbs/flash_7/2026/thumb_10/AI_20261217_ch16_33181.jpg -> /download/flash_7/2026/AI_20261217_ch16_33181.mp4).
Committee speeches are not indexed by speaker (a name search matches titles only), so the request must name the
committee; that day's meetings of it are heard on the Mini and the member found by the chair's "ha la parola" /
"ne ha facoltà". Fair dealing, as the Chamber's plenary (config/clip-sources.yaml `it`).
"""

import json
import os
import re
import unicodedata
import urllib.parse
import urllib.request

SITE = "https://webtv.camera.it"
WS = SITE + "/ws/archivio"
HOUSES = {"it-cam-com": "Italian Chamber of Deputies committee"}
LANG = "it"
BY_TEXT = True
PAGES = 15                      # twenty a page, newest first: about two weeks of committees
RAW = os.path.join("data", "raw", "it-camera-committees")
ROOM = re.compile(r"\b(committee|committees|commission[ei]?)\b", re.I)
CAMERA = re.compile(r"\b(camera|chamber of deputies|deputies|montecitorio)\b", re.I)
# the request's English -> the committee's own words
AS_ASKED = {"constitutional": "costituzionali", "justice": "giustizia", "foreign": "esteri", "defence": "difesa",
            "defense": "difesa", "budget": "bilancio", "finance": "finanze", "culture": "cultura",
            "education": "cultura", "environment": "ambiente", "transport": "trasporti", "productive": "produttive",
            "industry": "produttive", "labour": "lavoro", "labor": "lavoro", "social": "sociali", "health": "sociali",
            "agriculture": "agricoltura", "european": "europea", "femicide": "femminicidio", "mafia": "antimafia",
            "covid": "covid", "schengen": "schengen", "children": "infanzia", "childhood": "infanzia"}
COMMON = {"commissione", "commissioni", "committee", "permanenti", "inchiesta", "indirizzo", "vigilanza",
          "controllo", "della", "delle", "degli", "camera", "deputati", "chamber", "deputies", "affari"}


def user_agent():
    from src import mx_canal as mxc
    return mxc.user_agent()


def _get(url, data=None):
    req = urllib.request.Request(url, data=data.encode() if isinstance(data, str) else data,
                                 headers={"User-Agent": user_agent(),
                                          **({"Content-Type": "application/x-www-form-urlencoded"} if data else {})})
    with urllib.request.urlopen(req, timeout=60) as fh:
        return fh.read().decode("utf-8", "replace")


def fold(text):
    t = unicodedata.normalize("NFKD", text or "")
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).lower().replace("'", " ").split())


def asked(text):
    return bool(ROOM.search(text or "")) and bool(CAMERA.search(text or ""))


def items(xml):
    """The service's answer, as XML (what curl gets) or JSON (what urllib gets: 20 December 2026)."""
    if xml.lstrip().startswith("{"):
        rows = json.loads(xml).get("list") or []
        return [{"id": str(r.get("id") or ""), "title": " ".join((r.get("titolo") or "").split()),
                 "at": r.get("dataora_evento") or "", "end": r.get("dataora_fine") or "",
                 "section": r.get("sezione") or "", "thumb": r.get("thumb") or ""} for r in rows if r.get("id")]
    out = []
    for it in re.findall(r"<item>(.*?)</item>", xml, re.S):
        f = lambda tag: (re.search(r"<%s>([^<]*)</%s>" % (tag, tag), it) or [None, ""])[1]
        if f("id"):
            out.append({"id": f("id"), "title": " ".join(f("titolo").split()), "at": f("dataora_evento"),
                        "end": f("dataora_fine"), "section": f("sezione"), "thumb": f("thumb")})
    return out


def mp4(item):
    """The recording's MP4, named as its thumbnail is."""
    m = re.search(r"/thumbs/(flash_\d+)/(\d{4})/thumb_\d+/(\w+)\.jpg", item.get("thumb") or "")
    return "%s/download/%s/%s/%s.mp4" % (SITE, m.group(1), m.group(2), m.group(3)) if m else None


def day_items(day, get=_get):
    """The day's committee recordings (Commissioni, section 2), paging back from the newest."""
    got, want = [], day.isoformat()
    folder = os.path.join(RAW, want)
    for page in range(1, PAGES + 1):
        body = get(WS, "filter_label_sez_2=2&page=%d" % page)
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "archivio-%d.xml" % page), "w", encoding="utf-8") as fh:
            fh.write(body)
        rows = items(body)
        got += [r for r in rows if r["at"][:10] == want and not fold(r["title"]).startswith("versione lis")]   # its signed copy
        if not rows or min(r["at"][:10] for r in rows) < want:
            break
    return sorted(got, key=lambda r: r["at"])


def _words(text):
    ws = {w for w in re.findall(r"[a-z]{4,}", fold(text))}
    return (ws | {AS_ASKED[w] for w in ws if w in AS_ASKED}) - COMMON


def committee_of(row):
    """'Commissioni; V Bilancio; Commissioni permanenti' -> 'V Bilancio'."""
    parts = [p.strip() for p in (row.get("section") or "").split(";") if p.strip()]
    return next((p for p in parts if fold(p) not in ("commissioni",) and not fold(p).startswith("commissioni ")), parts[-1] if parts else "")


def sitting(cc, day, get=_get, text=""):
    """The day's meetings of the committee the request names -> [(mp4, seconds, title)]; ValueError naming the day's
    committees when it names none of them."""
    rows = day_items(day, get)
    if not rows:
        return []
    want = _words(text)
    mine = [r for r in rows if want & _words(committee_of(r))]
    if not mine:
        names = sorted({committee_of(r) for r in rows})
        from src import us_floor_video as uv
        raise uv.Told("Which committee? The Chamber's committees that met on %s: %s. Name one (\"clip <name> at the "
                         "Camera's %s committee on %s\")." % (day.strftime("%-d %B"), "; ".join(names), names[0],
                                                               day.strftime("%-d %B")))
    out = []
    for r in mine:
        url = mp4(r)
        if not url:
            continue
        secs = None
        if r.get("end"):
            import datetime
            a = datetime.datetime.fromisoformat(r["at"])
            b = datetime.datetime.fromisoformat(r["end"])
            secs = max(0.0, (b - a).total_seconds()) or None
        out.append((url, secs, "%s: %s" % (committee_of(r), r["title"])))
    return out


def key_of(cc, url):
    m = re.search(r"_(\d+)\.mp4$", url or "")
    return "%s-%s" % (cc, m.group(1) if m else re.sub(r"\W+", "-", url)[-40:])


def key(cc, day, n):
    return "%s-%s-%d" % (cc, day.isoformat(), n)


def marker(cc):
    from src import es_youtube as yt
    return yt.mark_facolta
