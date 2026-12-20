"""The Assembleia da República's committee meetings by name and day, from ARTV, heard on the Mini (20 December 2026).

av.parlamento.pt (src/pt_av.py) holds the plenary only. ARTV's site (canal.parlamento.pt, a Next.js page) reads its
recordings from artvapi.livextend.cloud: POST /api/v1/services/100000/videos with {"category_id": 3 (Comissões), "day",
"month", "year"} lists every committee recording that day with its committee ("program_name": "Comissão de Saúde"),
title, and the Wowza path (server_url_ssl + /_definst_/ + basedir + content_path_mp4), whose /playlist.m3u8 is an HLS.
No speaker index comes with them, so the request must name the committee; that day's recordings of it are heard on the
Mini and the deputy found by the chair's "Tem a palavra o Sr. Deputado ..." (es_youtube.mark_palavra). Fair dealing,
as Portugal's plenary (config/clip-sources.yaml `pt`).
"""

import json
import os
import re
import unicodedata
import urllib.request

API = "https://artvapi.livextend.cloud/api/v1/services/100000"
HOUSES = {"pt-com": "Assembleia da República committee"}
LANG = "pt"
BY_TEXT = True
COMMITTEES = 3                  # ARTV's category "Comissões"
RAW = os.path.join("data", "raw", "pt-artv-committees")
ROOM = re.compile(r"\b(committee|committees|comiss[aã]o|comiss[oõ]es|inqu[eé]rito|inquiry)\b", re.I)
AS_ASKED = {"health": "saude", "constitutional": "constitucionais", "foreign": "estrangeiros", "defence": "defesa",
            "defense": "defesa", "european": "europeus", "budget": "orcamento", "finance": "financas",
            "economy": "economia", "agriculture": "agricultura", "education": "educacao", "labour": "trabalho",
            "labor": "trabalho", "environment": "ambiente", "energy": "energia", "culture": "cultura",
            "infrastructure": "infraestruturas", "housing": "habitacao", "transparency": "transparencia",
            "inquiry": "inquerito", "local": "local", "fires": "incendios", "emergency": "emergencia"}
COMMON = {"comissao", "comissoes", "committee", "parlamentar", "assembleia", "republica", "portugal", "portuguese",
          "parliament", "deputados", "assembly", "december", "dezembro", "chamber"}


def user_agent():
    from src import mx_canal as mxc
    return mxc.user_agent()


def _get(url, data=None):
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None,
                                 headers={"User-Agent": user_agent(), **({"Content-Type": "application/json"} if data else {})})
    with urllib.request.urlopen(req, timeout=60) as fh:
        return fh.read().decode("utf-8", "replace")


def fold(text):
    t = unicodedata.normalize("NFKD", text or "")
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).lower().split())


def asked(text):
    return bool(ROOM.search(text or ""))


def recordings(day, get=_get):
    """The day's committee recordings, oldest first."""
    body = get(API + "/videos", {"from": 0, "numitems": 100, "category_id": COMMITTEES,
                                 "day": day.day, "month": day.month, "year": day.year})
    folder = os.path.join(RAW, day.isoformat())
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "videos.json"), "w", encoding="utf-8") as fh:
        fh.write(body)
    rows = json.loads(body).get("videos") or []
    return sorted((r for r in rows if (r.get("date") or "")[:10] == day.isoformat() and r.get("content_path_mp4")),
                  key=lambda r: r["date"])


def hls(row):
    return "%s/_definst_/%s%s/playlist.m3u8" % (row["server_url_ssl"].rstrip("/"), row.get("basedir") or "",
                                                row["content_path_mp4"])


def _words(text):
    ws = set(re.findall(r"[a-z]{4,}", fold(text)))
    return (ws | {AS_ASKED[w] for w in ws if w in AS_ASKED}) - COMMON


def sitting(cc, day, get=_get, text=""):
    """The day's recordings of the committee the request names -> [(hls, seconds, title)]; a refusal naming the day's
    committees when it names none of them."""
    rows = recordings(day, get)
    if not rows:
        return []
    want = _words(text)
    mine = [r for r in rows if want & _words(r.get("program_name"))]
    if not mine:
        from src import us_floor_video as uv
        names = sorted({r.get("program_name") or "" for r in rows})
        raise uv.Told("Which committee? The Assembleia's committees with recordings on %s: %s. Name one (\"clip <name> "
                      "at the Portuguese health committee on %s\")." % (day.strftime("%-d %B"), "; ".join(names),
                                                                        day.strftime("%-d %B")))
    return [(hls(r), None, "%s: %s" % (r.get("program_name"), " ".join((r.get("title") or "").split()))) for r in mine]


def key_of(cc, url):
    m = re.search(r"/([\w-]+)\.mp4/playlist", url or "")
    return "%s-%s" % (cc, m.group(1) if m else re.sub(r"\W+", "-", url)[-40:])


def key(cc, day, n):
    return "%s-%s-%d" % (cc, day.isoformat(), n)


def marker(cc):
    from src import es_youtube as yt
    return yt.mark_palavra
