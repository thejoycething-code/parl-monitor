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

CREDITS = {"de-br": "Bundesrat", "de-hh": "Hamburgische Bürgerschaft",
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
