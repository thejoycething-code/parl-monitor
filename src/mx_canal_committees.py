"""The Mexican Congress's committee meetings on the Canal del Congreso, by name and day, heard on the Mini
(20 December 2026).

The Canal's VOD API (vod.canaldelcongreso.gob.mx/api/videos, src/mx_canal.py) lists every item with its day
(customCreatedAt) and title ("Comisión de Presupuesto y Cuenta Pública. XXVI Reunión ordinaria", "Sesión de la
Comisión Permanente"), and /videos/<id>/stream is the MP4. No speaker index comes with them, so a meeting is heard on
the Mini and the member found by the chair's handover ("tiene el uso de la voz/palabra la diputada ..."). One to
three committee meetings are posted a day; all of that day's are heard.
"""

import json
import re

from src import mx_canal as mxc

HOUSES = {"mx-com": "Mexican Congress committee"}
LANG = "es"
ROOM = re.compile(r"\b(committee|committees|comisi[oó]n|comisiones|reuni[oó]n ordinaria)\b", re.I)
_get = mxc._get


def asked(text):
    return bool(ROOM.search(text or ""))


BY_TEXT = True
AS_ASKED = {"budget": "presupuesto", "finance": "hacienda", "treasury": "hacienda", "health": "salud",
            "education": "educacion", "justice": "justicia", "constitutional": "constitucionales", "security": "seguridad",
            "defence": "defensa", "defense": "defensa", "foreign": "exteriores", "energy": "energia", "women": "igualdad",
            "permanent": "permanente", "standing": "permanente", "labour": "trabajo", "labor": "trabajo"}
COMMON = {"comision", "comisiones", "committee", "reunion", "ordinaria", "sesion", "camara", "diputados", "chamber",
          "deputies", "mexico", "mexican", "congress", "congreso", "parte", "december", "diciembre"}


def _words(text):
    from src import es_video as ev
    ws = set(re.findall(r"[a-z]{5,}", ev.fold(text or "")))
    return (ws | {AS_ASKED[w] for w in ws if w in AS_ASKED}) - COMMON


def sitting(cc, day, get=_get, text=""):
    """The day's committee meetings on the Canal -> [(mp4, seconds, title)], in the Canal's order; only those of the
    committee the request names when it names one of them (20 December 2026)."""
    body = get(mxc.API + "/videos")
    items = json.loads(body.decode("utf-8") if isinstance(body, bytes) else body)
    got = [v for v in items if v.get("customCreatedAt") == day.isoformat()
           and re.search(r"\bcomisi[oó]n\b", v.get("title") or "", re.I) and v.get("allowDownload") is not False]
    got.sort(key=lambda v: v["id"])
    named = [v for v in got if _words(text) & _words(v.get("title"))]
    got = named or got
    return [(mxc.stream(v["id"]), mxc.seconds(v.get("duration")) or None, " ".join(v["title"].split())) for v in got]


def key_of(cc, url):
    m = re.search(r"/videos/(\d+)/", url or "")
    return "%s-%s" % (cc, m.group(1) if m else re.sub(r"\W+", "-", url)[-40:])


def key(cc, day, n):
    return "%s-%s-%d" % (cc, day.isoformat(), n)


def marker(cc):
    from src import es_youtube as yt
    return yt.mark_voz
