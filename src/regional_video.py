"""Three chambers' own speech-by-speech video, opened by Chris's 7 December 2026 decision to ignore robots.txt
("Ignore all robots.txt for this project", 10:14; "I said all so do all", 12:03). Each names its speakers and
times its speeches itself, so a speech asked for by name and day is cut start to end with nothing heard:

  * the Bundesrat's Mediathek (de-br): a public JSON:API (the Mediathek app's own) lists the sittings
    (node/plenary_meeting, field_plenary_meeting_date) and, per sitting, its speeches (node--speech:
    field_speaker_name, field_political_party, field_role_long, and field_download_link, the speech's own MP4
    through Kaltura's playManifest, partner 10004). Played as broadcast: the Bundesrat's terms allow colour,
    crop and resize only.
  * the Hamburgische Bürgerschaft's Mediathek (de-hh): each sitting page (/sitzung/<wp>/<n>/) gives each agenda
    item's server-cut HLS (/hls/clipFrom/<ms>/clipTo/<ms>/<day>/clean_<uuid>/...) and each speech's speaker,
    party, start and duration within its item; the server cuts any range asked of it, German subtitles included.
  * the Assembleia Legislativa da Madeira (pt-ma): the meetings search the site's own page posts
    (op=1, d6=YYYYMMDD;YYYYMMDD) returns each sitting's interventions (speaker, party, the sitting's MP4 on
    media01.alram.pt, and the start); a speech ends where the next intervention in the same file starts.
  * the Landtag von Baden-Württemberg's Mediathek (de-bw, 8 December 2026): the video list's own filter
    (ajax/filterlist, startdate/enddate) gives the day's sitting pages, one per part; each page carries the
    part's MP4 (ltbw-stream.babiel.com) and its chapter list, every speaker with role, party and start
    (changeTimestamp(<s>)); a speech ends where the next chapter starts. Its terms allow excerpts for political
    reporting, credited "Landtag von Baden-Württemberg", and no other edit.
  * the Landtag von Sachsen-Anhalt (de-st, 8 December 2026): the archive page lists the current Wahlperiode's
    sitting periods (from October 2026; older video is on request); each period page has a tab per day
    ("Mittwoch, 2026-11-18") and, under it, every speech as its own video ("Gordon Köhler (AfD)",
    data-player-id), whose player (?videoSessions=videoAjax&videoId=<id>) gives the speech's MP4 at 1080p and
    its length. Its terms allow playback only: the speech whole, as broadcast.

Measured 7 December 2026 (tests/fixtures/regional_video/); Baden-Württemberg 8 December 2026.
"""

from __future__ import annotations

import datetime
import html
import json
import re
import unicodedata
import urllib.parse

BR_API = "https://media-library-production-ecdcakbreve6g5ca.z01.azurefd.net/jsonapi/node/plenary_meeting"
HH_BASE = "https://mediathek.buergerschaft-hh.de"
ALRAM_SEARCH = "https://www.alram.pt/pt/artigos/atividade-parlamentar/plenario/reunioes/?t=1"
ST_BASE = "https://www.landtag.sachsen-anhalt.de"
BW_BASE = "https://www.landtag-bw.de"
BW_LIST = (BW_BASE + "/ajax/filterlist/de/mediathek/videos/videos-508226?noFilterSet=false&noStaticItems=false"
           "&startdate={day}&startfield=dateOfIssue&enddate={day}&endfield=dateOfIssue")

ER_INDEX = "https://ctv-api.concilium.tv/v1/index?tenant=assemblea-emr"
ER_PLAYER = "https://assemblea-emr.concilium.tv/video/player/{cid}/{session}"

NW_BASE = "https://www.landtag.nrw.de"
NW_LIST = NW_BASE + "/home/mediathek/archivierte-aufzeichnungen.html?page={page}"
NW_VIDEO = NW_BASE + "/home/mediathek/video.html?kid={kid}"

AZ_BASE = "https://video.alra.pt"
AZ_SEARCH = AZ_BASE + "/Search?Pag={page}&SrcDateMin={day}&SrcDateMax={day}"
AZ_MP4 = "https://videoalra.blob.core.windows.net/alraa-assets/{id}/video.mp4"

SN_BASE = "https://www.landtag.sachsen.de"
SN_OVERVIEW = SN_BASE + "/de/mediathek-und-publikationen/videos/plenarvideos/videouebersicht?page={page}"
SN_SITTING = SN_BASE + "/de/aktuelles/sitzungskalender/sitzung/{sid}"
SN_SPEECH = SN_BASE + "/de/mediathek-und-publikationen/videos/plenarvideos/videoeinzelbeitrag/{vid}"

# Vorarlberg, Tirol and Puglia (16 December 2026): see vb_find, ti_find and pu_find
VB_API = "https://archiv.yourvideo.tv/functions/get_info.php"
VB_USER = "bzhQOThGc2ZLMXdLNkRCWFllcXpGUT09"         # the Landtag's own, on its public Video-Archiv page
VB_JSON = "https://archiv.yourvideo.tv/json/{key}.json"
VB_PAGE = "https://links.vorarlberg.at/landtag_videoarchiv/?v={key}"
TI_BASE = "https://www.tirol.gv.at"
TI_LIST = TI_BASE + "/landtag/live/archiv/seite/{page}/"
PU_BASE = "https://seduteonline.consiglio.puglia.it"
PU_HLS = "https://stream.magnetofono.it/trascrivi/_definst_/PUGLIA/{flv}.mp4/playlist.m3u8"

GE_BASE = "https://ge.ch"                                # Genève (16 December 2026): see ge_find
GE_YEAR = GE_BASE + "/grandconseil/sessions/videos/{year}/"
GE_VIDEO = "https://www.grandconseil-ge.ch/video/{key}.m4v"
TN_PAGE = "https://www25.consiglio.provincia.tn.it/attivita/filmati/pagine/scheda-filmato?id={id}&app=vod"   # Trento: see tn_find
TN_KNOWN = 1069                                          # 15 December 2026's sitting, where the search starts
CREDITS = {"it-tn": "Consiglio della Provincia autonoma di Trento", "at-sb": "Salzburger Landtag", "ch-ge": "Grand Conseil de la République et canton de Genève", "at-vb": "Landtag Vorarlberg", "at-ti": "Tiroler Landtag", "it-pu": "Consiglio regionale della Puglia", "de-sn": "Sächsischer Landtag", "pt-az": "Assembleia Legislativa da Região Autónoma dos Açores", "de-nw": "Landtag Nordrhein-Westfalen", "it-er": "Assemblea legislativa dell'Emilia-Romagna", "de-br": "Bundesrat", "de-hh": "Hamburgische Bürgerschaft",
           "pt-ma": "Assembleia Legislativa da Região Autónoma da Madeira", "de-bw": "Landtag von Baden-Württemberg",
           "de-st": "Landtag von Sachsen-Anhalt"}


def _fetch(url, data=None, multipart=False):
    import urllib.request
    from src.es_video import user_agent
    headers = {"User-Agent": user_agent()}
    body = None
    if data is not None:
        if multipart:
            boundary = "----citizengo-parl-monitor"
            parts = []
            for k, v in data.items():
                parts.append("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n" % (boundary, k, v))
            body = ("".join(parts) + "--%s--\r\n" % boundary).encode("utf-8")
            headers["Content-Type"] = "multipart/form-data; boundary=" + boundary
        else:
            body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def fold(s):
    s = unicodedata.normalize("NFKD", s or "")
    return re.sub(r"[^a-z ]+", " ", "".join(c for c in s if not unicodedata.combining(c)).lower()).split()


def matches(asked, name):
    a, n = fold(asked), set(fold(name))
    return bool(a) and all(w in n for w in a)


def pick(speeches, asked):
    """The speeches by the member asked for; ValueError when the name fits two different people."""
    got = [s for s in speeches if matches(asked, s["name"])]
    people = sorted({s["name"] for s in got})
    if len(people) > 1:
        exact = [s for s in got if fold(s["name"]) == fold(asked)]
        if exact:
            return exact
        raise ValueError("%s fits %s. Which one? Give the full name." % (asked, " and ".join(people)))
    return got


# -- the Bundesrat ------------------------------------------------------------------------------------------

def br_sittings(doc):
    """[(uuid, date)] from a page of node/plenary_meeting."""
    out = []
    for d in (doc or {}).get("data") or []:
        day = (d.get("attributes") or {}).get("field_plenary_meeting_date")
        if day:
            out.append((d["id"], datetime.date.fromisoformat(day[:10])))
    return out


def br_speeches(doc):
    """[{name, party, role, url, page}] from a sitting with its speeches included."""
    out = []
    for x in (doc or {}).get("included") or []:
        if x.get("type") != "node--speech":
            continue
        a = x.get("attributes") or {}
        link = a.get("field_download_link")
        if isinstance(link, str):
            m = re.search(r"'uri': '([^']+)'", link)
            link = m.group(1) if m else None
        elif isinstance(link, dict):
            link = link.get("uri")
        if not link or a.get("field_deactivate_download"):
            continue
        out.append({"name": a.get("field_speaker_name") or "", "party": a.get("field_political_party") or "",
                    "role": a.get("field_role_long") or "", "url": link, "order": a.get("field_order") or 0,
                    "title": a.get("title") or ""})
    return sorted(out, key=lambda s: s["order"])


def br_find(asked, day, get=_fetch):
    url = BR_API + "?sort=-created&page%5Blimit%5D=20"
    sittings = br_sittings(json.loads(get(url)))
    uuid = next((u for u, d in sittings if d == day), None)
    if not uuid:
        return None
    doc = json.loads(get("%s/%s?include=field_agenda.field_speeches" % (BR_API, uuid)))
    return pick(br_speeches(doc), asked)


# -- the Hamburgische Bürgerschaft ----------------------------------------------------------------------------

def hh_sittings(page):
    """[(path, date)] from /sitzungen/plenar: '/sitzung/23/33/' and its date, where the listing gives one."""
    out = []
    for m in re.finditer(r'href="(/sitzung/\d+/\d+/)"', page or ""):
        near = page[m.end():m.end() + 600]
        d = re.search(r"(\d\d)\.(\d\d)\.(\d{4})", near)
        out.append((m.group(1), datetime.date(int(d.group(3)), int(d.group(2)), int(d.group(1))) if d else None))
    seen, uniq = set(), []
    for p, d in out:
        if p not in seen:
            seen.add(p)
            uniq.append((p, d))
    return uniq


def hh_day(page):
    m = re.search(r"Bürgerschaftssitzung vom (\d\d)\.(\d\d)\.(\d{4})", page or "")
    return datetime.date(int(m.group(3)), int(m.group(2)), int(m.group(1))) if m else None


def hh_speeches(page):
    """[{name, party, url (the server's cut of the speech), seconds}] from a sitting page."""
    items = {}
    for m in re.finditer(r'id="sessionitem-([0-9a-f-]+)"\s+data-cleanStreamUrls="\[\{\'src\': \'([^\']+)\'', page or ""):
        items[m.group(1)] = html.unescape(m.group(2))
    out = []
    for m in re.finditer(r'<div class="speech[^"]*"(.*?)>', page or "", re.S):
        attrs = dict(re.findall(r'data-([A-Za-z]+)="([^"]*)"', m.group(1)))
        src = items.get(attrs.get("sessionItemId"))
        if not src or "start" not in attrs or "duration" not in attrs:
            continue
        frm = re.search(r"/clipFrom/(\d+)/clipTo/(\d+)/", src)
        if not frm:
            continue
        start = int(frm.group(1)) + int(float(attrs["start"]) * 1000)
        end = start + int(float(attrs["duration"]) * 1000)
        url = HH_BASE + src.replace(frm.group(0), "/clipFrom/%d/clipTo/%d/" % (start, end))
        out.append({"name": html.unescape(attrs.get("speakerNameWithoutFunction") or ""),
                    "party": html.unescape(attrs.get("speakerFunction") or ""), "url": url,
                    "seconds": (end - start) / 1000.0})
    return out


def hh_find(asked, day, get=_fetch):
    listing = hh_sittings(get(HH_BASE + "/sitzungen/plenar"))
    for path, d in listing:
        if d is not None and d != day:
            continue
        page = get(HH_BASE + path)
        if hh_day(page) == day:
            return pick(hh_speeches(page), asked), HH_BASE + path
        if d is None and hh_day(page) and hh_day(page) < day:
            break
    return None


# -- the Assembleia Legislativa da Madeira --------------------------------------------------------------------

def _clock(ts):
    m = re.search(r"T(\d\d):(\d\d):(\d\d)", ts or "")
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)) if m else None


def ma_speeches(doc):
    """[{name, party, url, from_s, to_s}] from the meetings search; each ends where the next in its file starts."""
    rows = []
    for r in ((doc or {}).get("Data") or {}).get("Results") or []:
        for i in ((r.get("Value") or {}).get("InterventionsVideo") or []):
            at = _clock(i.get("I_video_timestamp"))
            if i.get("I_referencia") and at is not None:
                rows.append((i["I_referencia"], at, i.get("P_nome_abreviado") or i.get("P_nome_completo") or "",
                             i.get("P_nome_completo") or "", i.get("Pt_sigla") or ""))
    rows = sorted(set(rows))
    out = []
    for n, (url, at, short, full, party) in enumerate(rows):
        later = [r[1] for r in rows[n + 1:] if r[0] == url and r[1] > at]
        out.append({"name": short, "full": full, "party": party, "url": url, "from_s": float(at),
                    "to_s": float(later[0]) if later else None})
    return out


def ma_find(asked, day, get=_fetch):
    d = day.strftime("%Y%m%d")
    doc = json.loads(get(ALRAM_SEARCH, {"op": "1", "n": "10", "p": "1", "d6": "%s;%s" % (d, d)}, True))
    speeches = ma_speeches(doc)
    got = [s for s in speeches if matches(asked, s["name"]) or matches(asked, s["full"])]
    people = sorted({s["name"] for s in got})
    if len(people) > 1:
        raise ValueError("%s fits %s. Which one? Give the full name." % (asked, " and ".join(people)))
    return got


# -- Baden-Württemberg --------------------------------------------------------------------------------------

def bw_pages(listing):
    """The plenary sittings' pages in the filtered list, in order (committees and events left out)."""
    out = []
    for path in re.findall(r'href="((?:https://www\.landtag-bw\.de)?/de/mediathek/videos/\d+-sitzung-vom-[a-z0-9-]+-\d+)"',
                           listing or ""):
        url = path if path.startswith("http") else BW_BASE + path
        if url not in out:
            out.append(url)
    return sorted(out, key=lambda u: int(u.rsplit("-", 1)[1]))


def bw_speeches(page):
    """[{name, party, role, url, from_s, to_s}] of one part's chapter list; each ends where the next starts (the
    last at None: the part's end)."""
    mp4 = re.search(r'https://ltbw-stream\.babiel\.com/[^"#\s]+\.mp4', page or "")
    if not mp4:
        return []
    rows = []
    for at, body in re.findall(r'changeTimestamp\((\d+)\)"[^>]*class="e-chapterList__timestampItem">(.*?)</a>',
                               page, re.S):
        texts = [html.unescape(t).strip() for t in re.findall(r'e-chapterList__timestampText[^"]*">([^<]*)<', body)]
        if not texts or "," not in texts[0]:
            continue
        last, first = [x.strip() for x in texts[0].split(",", 1)]
        bits = [b.strip() for b in (texts[1] if len(texts) > 2 else "").split("|") if b.strip()]
        rows.append({"name": "%s %s" % (first, last), "party": bits[-1] if bits else "",
                     "role": bits[0] if len(bits) > 1 else "", "url": mp4.group(0), "from_s": float(at)})
    for n, r in enumerate(rows):
        r["to_s"] = rows[n + 1]["from_s"] if n + 1 < len(rows) else None
    return rows


def bw_find(asked, day, get=_fetch):
    """(the asked member's speeches on `day`, the first sitting page) or None when the Landtag sat on no such day."""
    pages = bw_pages(get(BW_LIST.format(day=day.isoformat())))
    if not pages:
        return None
    speeches = []
    for url in pages:
        speeches += bw_speeches(get(url))
    return pick([s for s in speeches if s["to_s"] is None or s["to_s"] > s["from_s"]], asked), pages[0]


# -- Sachsen-Anhalt -----------------------------------------------------------------------------------------

def st_periods(archive):
    """The sitting periods' pages the archive lists, newest first."""
    out = []
    for path in re.findall(r'href="(/\d+-sitzungsperi[a-z0-9-]*)"', archive or ""):
        if ST_BASE + path not in out:
            out.append(ST_BASE + path)
    return sorted(out, key=lambda u: -int(re.search(r"/(\d+)-", u).group(1)))


def st_day(page, day):
    """The part of a period page under `day`'s tab, or None when the period did not sit that day."""
    m = re.search(r'aria-controls="(section-\d+)"[^>]*title="[^"]*, %s"' % day.isoformat(), page or "")
    if not m:
        return None
    start = page.find('id="%s"' % m.group(1))
    nxt = re.search(r'<section role="tabpanel" id="section-\d+"', page[start + 10:])
    return page[start:start + 10 + nxt.start()] if nxt else page[start:]


def st_speeches(section):
    """[{name, party, id}] of the speeches under a day's tab (the opening and other items without a speaker's
    party left out)."""
    out = []
    for label, vid in re.findall(r'<li class="video-list-item[^"]*"[^>]*>.*?<h3 class="no-style">\s*(.*?)\s*</h3>'
                                 r'.*?data-js-id="video-std" data-player-id="(\d+)"', section or "", re.S):
        m = re.match(r"(.+?)\s*\(([^)]+)\)$", re.sub(r"\s+", " ", html.unescape(label)).strip())
        if m:
            out.append({"name": m.group(1), "party": m.group(2), "id": vid})
    return out


def st_media(player):
    """(the best MP4, seconds) of a speech's player, or (None, None)."""
    t = html.unescape(player or "")
    best, height = None, -1
    for q, src in re.findall(r'"quality":"mp4_(\d+)p"[^}]*?"src":"([^"]+)"', t):
        if int(q) > height:
            best, height = src.replace("\\/", "/"), int(q)
    d = re.search(r'"duration":(\d+(?:\.\d+)?)', t)
    return best, (float(d.group(1)) if d else None)


def st_find(asked, day, get=_fetch):
    """(the asked member's speeches on `day` with their MP4 and length, the period page) or None when the
    archive has no sitting that day."""
    for url in st_periods(get(ST_BASE + "/archiv")):
        section = st_day(get(url), day)
        if section is None:
            continue
        got = pick(st_speeches(section), asked)
        for s in got:
            s["url"], s["seconds"] = st_media(get("%s?videoSessions=videoAjax&videoId=%s" % (url, s["id"])))
        return [s for s in got if s["url"] and s["seconds"]], url
    return None


# -- Emilia-Romagna -----------------------------------------------------------------------------------------
# The Assemblea legislativa's own video archive (assemblea-emr.concilium.tv, linked from www.assemblea.emr.it
# "Attività dall'Aula"; 8 December 2026): ctv-api's index lists every plenary sitting (morning and afternoon
# apart) with its HLS and its transcription, each turn named for its speaker with its start and stop in ms.

def er_sittings(index, day):
    """The index's sittings on `day` -> [{cid, session, hls, transcription, link}], in order."""
    out = []
    for x in json.loads(index or "[]"):
        m, media = x.get("meeting") or {}, x.get("media") or {}
        if str(m.get("start") or media.get("start") or "")[:10] != day.isoformat() or x.get("status") != "ok":
            continue
        if not media.get("hls") or not x.get("transcription") or x.get("emptytranscription"):
            continue
        out.append({"cid": str(m.get("id")), "session": str(media.get("session")), "hls": media["hls"],
                    "transcription": x["transcription"], "start": m.get("start") or media.get("start"),
                    "link": ER_PLAYER.format(cid=m.get("id"), session=media.get("session"))})
    return sorted(out, key=lambda s: s["start"])


def er_speeches(transcription, sitting):
    """[{name, party, url, from_s, to_s, link}]: the transcription's turns, a speaker's consecutive turns as one."""
    rows = []
    for t in json.loads(transcription or "[]"):
        name = " ".join(str(t.get("name") or "").split())
        if not name or t.get("start") is None or t.get("stop") is None:
            continue
        lo, hi = t["start"] / 1000.0, t["stop"] / 1000.0
        if rows and rows[-1]["name"] == name and lo - rows[-1]["to_s"] < 10.0:
            rows[-1]["to_s"] = max(rows[-1]["to_s"], hi)
            continue
        rows.append({"name": name, "party": "", "url": sitting["hls"], "from_s": lo, "to_s": hi,
                     "link": sitting["link"]})
    return [r for r in rows if r["to_s"] > r["from_s"]]


def er_find(asked, day, get=_fetch):
    """(the asked member's speeches on `day`, the first sitting's player page) or None when the Assemblea sat on
    no such day."""
    sittings = er_sittings(get(ER_INDEX), day)
    if not sittings:
        return None
    speeches = []
    for s in sittings:
        speeches += er_speeches(get(s["transcription"]), s)
    return pick(speeches, asked), sittings[0]["link"]


# -- Nordrhein-Westfalen ------------------------------------------------------------------------------------
# The Landtag's Mediathek (www.landtag.nrw.de/home/mediathek/archivierte-aufzeichnungen.html; 8 December 2026):
# a list of recordings, newest first, each "DD.MM.YYYY -HH:MM <n>. Plenarsitzung - Plenum"; a sitting's page
# (video.html?kid=<kid>) has the whole day's HLS and every speaker (name, Fraktion) with a link of their own
# (&top-redner-id=<n>), whose page starts and ends the player on the speech (player.offset({start, end})).

def nw_entries(listing):
    """[(date, title, kid)] of one list page, in its order."""
    out = []
    for art in re.findall(r'<article class="e-multiple-teaser">(.*?)</article>', listing or "", re.S):
        kid = re.search(r"video\.html\?kid=([0-9a-f-]+)", art)
        text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", art)).split())
        when = re.search(r"(\d{2})\.(\d{2})\.(\d{4})", text)
        if kid and when:
            out.append((datetime.date(int(when.group(3)), int(when.group(2)), int(when.group(1))), text, kid.group(1)))
    return out


def nw_speakers(page):
    """[{name, party, role, rid}] of a sitting's page, in order (the chair's turns included)."""
    rows = []
    for body, rid in re.findall(r"TEST-REDNER: Redner\{([^}]*)\}\s*-->\s*<a href=\"\?kid=[0-9a-f-]+&(?:amp;)?top-redner-id=(\d+)\"",
                                page or ""):
        f = dict(re.findall(r"(\w+)='([^']*)'", body))
        role = (f.get("funktion") or "").strip()
        party = (f.get("fraktion") or "").strip()
        rows.append({"name": " ".join(f.get("name", "").split()), "party": "" if party == "null" else party,
                     "role": "" if role == "null" else role, "rid": rid})
    return rows


def nw_offset(page):
    """(start, end) seconds of a speech's page, or None."""
    m = re.search(r"player\.offset\(\{\s*start:\s*([\d.]+),\s*end:\s*([\d.]+)", page or "")
    return (float(m.group(1)), float(m.group(2))) if m else None


def nw_find(asked, day, get=_fetch, pages=40):
    """(the asked member's speeches on `day`, the sitting's page) or None when the Mediathek has no plenary
    sitting that day. The list is read newest first until it passes the day."""
    kids = []
    for n in range(1, pages + 1):
        entries = nw_entries(get(NW_LIST.format(page=n)))
        if not entries:
            break
        kids += [kid for d, title, kid in entries if d == day and "Plenarsitzung" in title]
        if min(d for d, _t, _k in entries) < day:
            break
    if not kids:
        return None
    speeches = []
    for kid in kids:
        url = NW_VIDEO.format(kid=kid)
        hls = NW_BASE + "/videos/%s/playlist.m3u8" % kid
        for s in pick(nw_speakers(get(url)), asked):
            at = nw_offset(get(url + "&top-redner-id=" + s["rid"]))
            if at and at[1] > at[0]:
                speeches.append(dict(s, url=hls, from_s=at[0], to_s=at[1], link=url + "&top-redner-id=" + s["rid"]))
    return speeches, NW_VIDEO.format(kid=kids[0])


# -- the Azores ---------------------------------------------------------------------------------------------
# The Assembleia Legislativa's "Parlamento online" (video.alra.pt; 8 December 2026): every intervention is a video
# of its own, searchable by date (SrcDateMin/SrcDateMax, ISO), ten a page, each with its speaker ("Orador:") and
# a title naming the party ("... do Deputado X do PSD - ..."); the MP4 sits at a fixed address by the asset's id.

def az_items(page):
    """[{id, name, party, title}] of one search page."""
    out = []
    for item in re.findall(r'<div class="videosListContentItem">(.*?)</p>', page or "", re.S):
        aid = re.search(r"/Asset/Details/([0-9a-f-]{36})", item)
        who = re.search(r"Orador:</span>(.*?)</span>", item, re.S)
        title = re.search(r'<h4[^>]*><a [^>]*>(.*?)</a>', item, re.S)
        if not aid or not who:
            continue
        name = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", who.group(1))).replace("\xa0", " ").split())
        text = " ".join(html.unescape(title.group(1) if title else "").replace("\xa0", " ").split())
        party = re.search(r"\bd[oa] (CDS-PP|PSD|PCP|PPM|PAN|JPP|CDS|PS|CH|IL|BE)(?![\w-])", text)
        out.append({"id": aid.group(1), "name": name, "party": party.group(1) if party else "", "title": text})
    return out


def az_find(asked, day, get=_fetch, pages=10):
    """(the asked member's interventions on `day`, the first one's page) or None when no video is dated that day.
    Each intervention is clipped whole, so its url is the MP4 and its to_s is left to the probe."""
    items, seen = [], set()
    for n in range(1, pages + 1):
        got = [i for i in az_items(get(AZ_SEARCH.format(page=n, day=day.isoformat()))) if i["id"] not in seen]
        if not got:
            break
        seen.update(i["id"] for i in got)
        items += got
    if not items:
        return None
    mine = pick(items, asked)
    return ([dict(i, url=AZ_MP4.format(id=i["id"]), link=AZ_BASE + "/Asset/Details/" + i["id"]) for i in mine],
            AZ_BASE + "/Asset/Details/" + (mine[0]["id"] if mine else items[0]["id"]))


# -- Sachsen ------------------------------------------------------------------------------------------------
# The Sächsischer Landtag's Plenarvideos (8 December 2026; its robots.txt closes the video path, read under
# Chris's rule of 7 December 2026, "Ignore all robots.txt for this project"): the overview lists each sitting,
# "<n>. Sitzung des Plenums vom DD.MM.YYYY", with its page (sitzungskalender/sitzung/<id>); that page lists every
# speech, "Name (Fraktion)", with a direct link (videoeinzelbeitrag/<id>) whose player starts and ends the day's
# HLS on the speech (data-component-options startPosition, endPosition).

def sn_sittings(overview):
    """[(date, sitting id)] of one overview page: each sitting link with the last date printed before it."""
    out, last = [], 0
    for m in re.finditer(r"sitzung/(\d+)#video", overview or ""):
        dates = re.findall(r"Sitzung des Plenums vom (\d\d)\.(\d\d)\.(\d{4})", overview[last:m.start()])
        last = m.end()
        if dates and m.group(1) not in [sid for _d, sid in out]:
            d, mo, y = dates[-1]
            out.append((datetime.date(int(y), int(mo), int(d)), m.group(1)))
    return out


def sn_speakers(page):
    """[{name, party, vid}] of a sitting's page: the speeches with a direct link, in order."""
    rows = []
    for li in (page or "").split('<li class="xm_teaser xm_teaser--boxed')[1:]:
        head = re.search(r'<h5 class="xm_teaser__title">(.*?)</h5>', li, re.S)
        vid = re.search(r"videoeinzelbeitrag/(\d+)", li)
        if not head or not vid:
            continue
        text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", head.group(1))).split())
        m = re.match(r"(.*?)\s*\(([^)]*)\)\s*$", text)
        rows.append({"name": m.group(1) if m else text, "party": m.group(2) if m else "", "vid": vid.group(1)})
    return rows


def sn_speech(page):
    """(hls, start, end) of a speech's own page, or None."""
    at = re.search(r'"startPosition":\s*(\d+),\s*"endPosition":\s*(\d+)', page or "")
    src = re.search(r'<source src="([^"]+\.m3u8)"', page or "")
    return (src.group(1), float(at.group(1)), float(at.group(2))) if at and src else None


def sn_find(asked, day, get=_fetch, pages=15):
    """(the asked member's speeches on `day`, the sitting's page) or None when the Landtag sat on no such day."""
    sid = None
    for n in range(1, pages + 1):
        rows = sn_sittings(get(SN_OVERVIEW.format(page=n)))
        if not rows:
            break
        sid = next((i for d, i in rows if d == day), None)
        if sid or min(d for d, _i in rows) < day:
            break
    if not sid:
        return None
    url = SN_SITTING.format(sid=sid)
    speeches, seen = [], set()
    for s in pick(sn_speakers(get(url)), asked):
        if s["vid"] in seen:
            continue
        seen.add(s["vid"])
        got = sn_speech(get(SN_SPEECH.format(vid=s["vid"])))
        if got and got[2] > got[1]:
            speeches.append(dict(s, url=got[0], from_s=got[1], to_s=got[2], link=SN_SPEECH.format(vid=s["vid"])))
    return speeches, url


# -- Vorarlberg ---------------------------------------------------------------------------------------------
# The Landtag's Video-Archiv (2009 on) runs on Kavedo: one list of every sitting ("8. Landtagssitzung am
# 18.11.2026"), and per sitting a JSON of its agenda and speakers ("Klubobfrau Claudia Gamon — NEOS", start_sec,
# stop_sec), counted from `offset_start` into the HLS (checked on screen: her name stands at 11,310 + 856 s).

_AT_ROLE = re.compile(r"^(?:(?:Abg(?:e|eordneter?)?|KO(?:-?Stv)?|Klubob(?:mann|frau)(?:-Stellvertreter(?:in)?)?|LR(?:in)?|LH(?:in)?|LHStv(?:in)?|LT?V?P(?:in)?|"
                      r"BR(?:in)?|Landes(?:hauptmann|hauptfrau|rat|rätin|statthalter(?:in)?)(?:-?[Ss]tellvertreter(?:in)?)?|"
                      r"Landtags(?:vize)?präsident(?:in)?|Dr|Mag|DI|Ing|MMag)\.?\s+)+")


def _bare(name):
    return _AT_ROLE.sub("", name.strip())


def with_sound(master, url):
    """The best variant of a master playlist that carries its own sound (Vorarlberg's first, AV1, carries none)."""
    best = (0, None)
    for attrs, path in re.findall(r"#EXT-X-STREAM-INF:([^\n]*)\n\s*([^\s#]+)", master or ""):
        width = re.search(r"RESOLUTION=(\d+)x", attrs)
        if "mp4a" in attrs and int(width.group(1) if width else 1) > best[0]:
            best = (int(width.group(1) if width else 1), path)
    return urllib.parse.urljoin(url, best[1]) if best[1] else url


def vb_sittings(listing, day):
    """The day's recordings' keys; [] when none. ValueError while the Landtag is still sitting."""
    stamp = "%d.%d.%d" % (day.day, day.month, day.year)
    rows = [v for v in json.loads(listing or "[]")
            if re.sub(r"\b0(\d)", r"\1", v.get("video_title") or "").endswith("am " + stamp)]
    if rows and all(v.get("video_is_live") for v in rows):
        raise ValueError("The Landtag is still sitting: ask again when its recording is up.")
    return [v.get("ck_hash") or v["hash"] for v in rows if not v.get("video_is_live")]


def vb_speeches(doc):
    """[{name, party, url, from_s, to_s}] of one sitting; votes and the list's sound-only entries left out."""
    doc = json.loads(doc) if isinstance(doc, str) else doc
    videos = {v["playlist_index"]: v for v in doc.get("videos") or []}
    rows = []
    for it in doc.get("items") or []:
        video = videos.get(it.get("playlist_index"))
        if it.get("option") != "speaker" or not video or " — " not in (it.get("text") or ""):
            continue
        name, party = it["text"].split(" — ", 1)
        at = float(video.get("offset_start") or 0)
        rows.append({"name": _bare(name), "party": party.strip(), "url": video["streaming_url"],
                     "from_s": at + it["start_sec"], "to_s": at + it["stop_sec"]})
    return [r for r in rows if r["to_s"] > r["from_s"]]


def vb_find(asked, day, get=_fetch):
    """(the asked member's speeches on `day`, the sitting's page) or None when the Landtag sat on no such day."""
    keys = vb_sittings(get(VB_API, {"getAllVideosOfUser": "true", "id_user": VB_USER}), day)
    if not keys:
        return None
    got = []
    for key in keys:
        got += [dict(s, link=VB_PAGE.format(key=key)) for s in vb_speeches(get(VB_JSON.format(key=key)))]
    got = pick(got, asked)
    sound = {u: with_sound(get(u), u) for u in {s["url"] for s in got}}
    return [dict(s, url=sound[s["url"]]) for s in got], VB_PAGE.format(key=keys[0])


# -- Salzburg -----------------------------------------------------------------------------------------------
# The Landtag's video is Kavedo's (sbgltg.kavedo.com, the player linked from salzburg.gv.at's "Videoarchiv"): its
# getinfo.php, given a day ("16_12_2026") and the room ("plenar"), lists the agenda items and every speaker with
# their title and party ("Klubvorsitzender LAbg. Hofrat Dr. Markus Maurer MBA (SPÖ)"), each with its start and stop
# in seconds into the day's recording, whose 720p HLS it names. 2013 to now (20 December 2026: the salzburg.gv.at
# pages list only 2013-2022, but the player holds every sitting since).

SB_INFO = "https://sbgltg.kavedo.com/getinfo.php"
SB_PAGE = "https://sbgltg.kavedo.com/local.html?d={d}&r=plenar"
_SB_ROLE = {"labg", "abg", "klubvorsitzender", "klubvorsitzende", "klubobmann", "klubobfrau", "hofrat", "hofrätin",
            "kommerzialrat", "kommerzialrätin", "landtagspräsident", "landtagspräsidentin", "zweiter", "zweite", "dritter",
            "dritte", "präsident", "präsidentin", "landeshauptmann", "landeshauptfrau", "landesrat", "landesrätin",
            "landeshauptmann-stellvertreter", "landeshauptmann-stellvertreterin", "landesstatthalter", "ökonomierat",
            "bürgermeister", "bürgermeisterin", "regierungsrat", "schulrat", "oberschulrat", "professor", "prof",
            "landeshauptfrau-stellvertreter", "landeshauptfrau-stellvertreterin", "landeshauptmann-stv", "dritte"}
_SB_DEGREE = re.compile(r"^(BA|MA|MBA|BEd|MEd|BSc|MSc|MAS|PhD|MPA|LL\.?M\.?|DI|DDr|MMag|Bakk|MBL|MLS|MSD|MIM|MMSc|BEng|MEng|MBA|MSc|MA|BSc)$")


def sb_name(text):
    """("Markus Maurer", "SPÖ") from "Klubvorsitzender LAbg. Hofrat Dr. Markus Maurer MBA (SPÖ)"."""
    m = re.search(r"\(([^)]+)\)\s*$", text or "")
    party = m.group(1).strip() if m else ""
    bare = (text or "")[:m.start()] if m else (text or "")
    words = [w.strip(",") for w in bare.split()]
    words = [w for w in words if w and not w.endswith(".") and w.lower() not in _SB_ROLE and not _SB_DEGREE.match(w)]
    return " ".join(words), party


def sb_speeches(rows):
    """[{name, party, url, from_s, to_s}] of the day's list: the speakers, not the agenda items."""
    out = []
    for r in rows or []:
        text = (r.get("text") or "").strip()
        url = ((r.get("streaming_urls") or {}).get("720p") or (r.get("streaming_urls") or {}).get("m3u8") or "")
        if not text or not url or re.match(r"^\d", text) or text.startswith("Beginn der") or r.get("empty") == "true":
            continue
        if r.get("option") not in ("s", None) or r.get("option") is None and not (r.get("link") or "(" in text):
            continue                                        # "t": an agenda item, not a speaker
        name, party = sb_name(text)
        lo, hi = float(r.get("start_sec") or 0), float(r.get("stop_sec") or 0)
        if not name or len(name.split()) < 2 or hi - lo < 5:
            continue
        out.append({"name": name, "party": party, "url": "https:" + url if url.startswith("//") else url,
                    "from_s": lo, "to_s": hi})
    return out


def sb_find(asked, day, get=_fetch):
    """(the asked member's speeches on `day`, the day's player) or None when the Landtag sat on no such day."""
    raw = get(SB_INFO, {"date": day.strftime("%d_%m_%Y"), "room": "plenar"})
    rows = json.loads(raw) if raw and raw.strip()[:1] == "[" else []
    if not rows:
        return None
    return pick(sb_speeches(rows), asked), SB_PAGE.format(d=day.strftime("%d_%m_%Y"))


# -- Tirol --------------------------------------------------------------------------------------------------
# The Landtag's archive (2012 on) lists each half-day ("05.11.2026 - Vormittag"); its page carries the video's
# address and, under each agenda item, every speaker with a start ("KO Gebi Mair", data-timestamp). A speech ends
# where the next entry starts. The list gives no parties.

def ti_days(listing):
    """[(date, page path)] of one page of the archive."""
    return [(datetime.date.fromisoformat(d), path) for d, path in re.findall(
        r'<time datetime="(\d{4}-\d\d-\d\d)">(?:(?!<time).)*?href="(/landtag/live/archiv/video/[^"]+)"', listing or "", re.S)]


def ti_speeches(page):
    src = re.search(r'video_source\s*=\s*"([^"]+)/[^"/]+\.mpd"', page or "")
    marks = [(float(t), " ".join(html.unescape(n).split()))
             for t, n in re.findall(r'data-timestamp="(\d+)"[^>]*>([^<]*)<', page or "")]
    if not src:
        return []
    rows = []
    for n, (at, name) in enumerate(marks):
        if not _AT_ROLE.match(name):
            continue                                        # "TOP 34", "Aktuelle Stunde", "Berichterstatter/in"
        rows.append({"name": _bare(name), "party": "", "url": urllib.parse.urljoin(TI_BASE, src.group(1)) + "/playlist.m3u8",
                     "from_s": at, "to_s": next((t for t, _n in marks[n + 1:] if t > at), None)})
    return rows


def ti_find(asked, day, get=_fetch, pages=12):
    """(the asked member's speeches on `day`, the day's page) or None when the Landtag sat on no such day."""
    paths = []
    for n in range(1, pages + 1):
        rows = ti_days(get(TI_LIST.format(page=n)))
        paths += [p for d, p in rows if d == day and p not in paths]
        if not rows or min(d for d, _p in rows) < day:
            break
    if not paths:
        return None
    got = []
    for path in paths:
        got += [dict(s, link=TI_BASE + path) for s in ti_speeches(get(TI_BASE + path))]
    return pick(got, asked), TI_BASE + paths[0]


# -- Puglia -------------------------------------------------------------------------------------------------
# The Consiglio's SeduteOnline (Cedat 85): each sitting whole, with its stenographic text under the video, every
# phrase carrying its second (class "sec4224") and every turn its speaker's surname ("DE SANTIS.", "LEO, assessore
# al bilancio e al personale."). A turn runs to the next speaker's; the chair's few words inside one ("Prego.")
# don't end it.

PU_ASIDE = 15.0             # seconds: the chair's words within a speech


def pu_turns(page):
    """[[surname as printed, from, to]] of a sitting, in order."""
    rows = []
    for part in re.split(r'<span class="speakerTitle">Speaker :</span>', page or "")[1:]:
        head = " ".join(html.unescape(part.split("</span>", 1)[0]).split()).rstrip(".")
        secs = [int(x) for x in re.findall(r'class="segment sec(\d+)"', part)]
        if secs:
            rows.append([head.split(",")[0].strip(), float(secs[0]), float(secs[-1])])
    for n, r in enumerate(rows):
        r[2] = rows[n + 1][1] if n + 1 < len(rows) else r[2] + 5.0
    out = []
    for r in rows:
        if len(out) > 1 and out[-2][0] == r[0] and out[-1][0] == "PRESIDENTE" and out[-1][2] - out[-1][1] <= PU_ASIDE:
            out.pop()
            out[-1][2] = r[2]
        else:
            out.append(list(r))
    return out


def pu_find(asked, day, get=_fetch):
    """(the asked member's turns on `day`, the sitting's page) or None when no sitting of that day is listed."""
    flvs = []
    for url in (PU_BASE + "/index.php",
                PU_BASE + "/result.php?" + urllib.parse.urlencode({"startDate": day.strftime("%d/%m/%Y"), "endDate": day.strftime("%d/%m/%Y")})):
        flvs = sorted(set(re.findall(r"play\.php\?flv=(PUGLIA_\w+_%s)\b" % day.strftime("%Y%m%d"), get(url))))
        if flvs:
            break
    if not flvs:
        return None
    want, got = fold(asked), []
    for flv in flvs:
        link = PU_BASE + "/play.php?flv=" + flv
        for head, a, b in pu_turns(get(link)):
            name = fold(head)
            # the record prints surnames: "DE LEONARDIS" is Giovanni De Leonardis, when the request ends so
            if name and name != ["presidente"] and (want[-len(name):] == name or name[-len(want):] == want):
                got.append({"name": asked if len(want) > len(name) else head.title(), "party": "",
                            "url": PU_HLS.format(flv=flv), "from_s": a, "to_s": b, "link": link})
    return got, PU_BASE + "/play.php?flv=" + flvs[0]


# -- Genève -------------------------------------------------------------------------------------------------
# The Grand Conseil lists every sitting since 2014 by year ("Jeudi 29 octobre à 17h", /sessions/video/030406/28/);
# each one's page carries a table of contents (var TOC) with every speaker's name, party, start and end on the
# clock, and the clock time the film ends (VIDEO_END): its own player counts back from there by the film's length.

_MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre")


def ge_sittings(listing, day):
    """The day's sittings' page paths, in order."""
    return [path for d, mois, path in re.findall(
        r'memoSeanceListing">\s*\w+\s+(\d+)(?:er)?\s+(\S+)\s(?:(?!memoSeanceListing).)*?href="(/grandconseil/sessions/video/\d+/\d+/)"',
        html.unescape(listing or ""), re.S) if int(d) == day.day and mois.lower() == _MOIS[day.month - 1]]


def ge_speeches(page, path, probe):
    """[{name, party, url, from_s, to_s}] of one sitting; the chair's own words left out."""
    toc = re.search(r"var TOC = (\[.*?\]);\s*var VIDEO_END = (\d+)", page or "", re.S)
    key = re.search(r"/video/(\d+)/(\d+)/", path)
    if not toc:
        return []
    url = GE_VIDEO.format(key="%s_%s" % key.groups())
    rows = [s for part in json.loads(toc.group(1)) for s in part.get("speakers") or [] if s.get("idSpeaker", -1) != -1]
    length = probe(url) if rows else None
    if not length:
        return []
    start = int(toc.group(2)) - int(length)
    return [{"name": re.sub(r"^(?:M\.|Mme|Mmes|MM\.)\s+", "", s["name"]), "party": s.get("parti") or "", "url": url,
             "from_s": float(s["start"] - start), "to_s": float(s["end"] - start)}
            for s in rows if s["end"] > s["start"] >= start]


def ge_find(asked, day, get=_fetch, probe=None):
    """(the asked member's speeches on `day`, the first sitting's page) or None when the Grand Conseil sat on no such day."""
    if probe is None:
        from src.file_clips import _probe_seconds as probe
    paths = ge_sittings(get(GE_YEAR.format(year=day.year)), day)
    if not paths:
        return None
    got = []
    for path in paths:
        page = get(GE_BASE + path)
        if any(matches(asked, n) for n in re.findall(r'"name":"((?:[^"\\]|\\.)*)"', page) for n in [json.loads('"%s"' % n)]):
            got += [dict(s, link=GE_BASE + path) for s in ge_speeches(page, path, probe)]
    return pick(got, asked), GE_BASE + paths[0]


# -- Trento -------------------------------------------------------------------------------------------------
# The Consiglio della Provincia autonoma's "Filmati delle sedute" has a page per sitting, numbered in date order
# (scheda-filmato?id=1067 is 11 December 2026), whose own structured data (schema.org VideoObject) gives the film
# and a Clip per speech: "Intervento DALDOSS CARLO (La Civica)", from and to in seconds.

def tn_film(page):
    """(day, hls, [{name, party, from_s, to_s}]) of a sitting's page, or None."""
    for block in re.findall(r"(?s)<script type='application/ld\+json'>(.*?)</script>", page or ""):
        try:
            film = json.loads(block)
        except ValueError:
            continue
        if film.get("@type") != "VideoObject" or not film.get("contentUrl"):
            continue
        day = datetime.date.fromisoformat((film.get("uploadDate") or "")[:10])
        got = []
        for part in film.get("hasPart") or []:
            m = re.match(r"Intervento (.+?)(?: \((.*)\))?$", html.unescape(part.get("name") or ""))
            if m and part.get("endOffset", 0) > part.get("startOffset", 0):
                got.append({"name": _tn_name(m.group(1)), "party": (m.group(2) or "").strip(), "url": film["contentUrl"],
                            "from_s": float(part["startOffset"]), "to_s": float(part["endOffset"]), "link": part.get("url") or ""})
        return day, film["contentUrl"], got
    return None


def _tn_name(text):
    """"DE BERTOLINI ANDREA" -> "Andrea De Bertolini"."""
    words = text.title().split()
    return " ".join(words[-1:] + words[:-1])


def tn_find(asked, day, get=_fetch):
    """(the asked member's speeches on `day`, the sitting's page) or None when the Consiglio sat on no such day: the
    pages are in date order, so the day's is found by halving."""
    seen = {}

    def film(n):
        if n not in seen:
            seen[n] = tn_film(get(TN_PAGE.format(id=n)))
        return seen[n]
    low, high = 0, TN_KNOWN
    while (film(high) or (datetime.date.max,))[0] < day and high < TN_KNOWN + 2000:
        low, high = high, high + 40                      # past the newest, a page holds no film
    while high - low > 1:
        mid = (low + high) // 2
        at = next((film(k) for k in range(mid, high) if film(k)), None)
        if at is None or at[0] >= day:
            high = mid
        else:
            low = mid
    for n in (high, high + 1, high + 2):
        if film(n) and film(n)[0] == day:
            return pick(film(n)[2], asked), TN_PAGE.format(id=n)
    return None
