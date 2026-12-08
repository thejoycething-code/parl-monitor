"""US state floor sessions from the chambers' own video archives, opened by Chris's 7 December 2026 decision to
ignore robots.txt ("Ignore all robots.txt for this project", 10:14; "I said all so do all", 12:03). No archive
here names its speakers, so a session is heard on the Mini on first request (src/heard.py) and read for the
chair's recognition by name, as Louisiana's is (src/us_la_video.py).

  * Colorado's House and Senate on Sliq Harmony, the platform ParlVU also runs on. Harmony's own keyless API
    (the one its pages call) answers our user agent:
      - a day's events: /<site>/Harmony/en/api/Data/GetContentEntityByYMD/<YYYYMMDD>/-1 -> ContentEntityDatas
        [{Title "Colorado House 2026 Legislative Day 119", ActualStart, Id}];
      - an event's streams: /<site>/Harmony/en/api/PowerBrowserData/GetStreamData?id=<Id> -> [{Url (HLS),
        Duration}].
    Colorado's site is 00327; others found 8 December 2026 are in SLIQ below (North Dakota runs Harmony on its
    own domain).
  * The Texas Senate's own archive (senate.texas.gov/av-archive.php?sess=<legislature>&yr=&mo=): rows of date,
    programme ("Senate Session (Part II)") and player id; each player page gives the session's HLS on
    CloudFront (data-src). Committee hearings are left out.
  * Arizona's own archive (azleg.gov/archivedmeetings/, 8 December 2026): its filter form, posted with the
    "House Floor" or "Senate Floor" category and the day, lists each floor session with its Invintus MP4
    (m-download.invintus.com/6361162879/...).
  * Wisconsin from WisconsinEye (8 December 2026): its WordPress API names each day's "Wisconsin State Senate
    Floor Session" / "Wisconsin State Assembly Floor Session" post and its Invintus event (acf.event_id); the
    Invintus event API, read with the key the Invintus player carries (src/tvw_video.headers, as for TVW),
    gives the session's MP4. WisconsinEye forbids political use: the clip carries that warning.

Measured 7 December 2026 (tests/fixtures/us_floor_video/).
"""

from __future__ import annotations

import datetime
import html
import json
import re

SLIQ = {
    "us-co-house": ("https://sg001-harmony.sliq.net", "00327", r"^Colorado House \d{4} Legislative Day"),
    "us-co-sen": ("https://sg001-harmony.sliq.net", "00327", r"^Colorado Senate \d{4} Legislative Day"),
    # measured 8 December 2026: house.mo.gov's and legis.delaware.gov's own Harmony sites
    "us-mo-house": ("https://sg001-harmony.sliq.net", "00325", r"^\d{4} Legislative Session - Day\b"),
    "us-de-house": ("https://sg001-harmony.sliq.net", "00329", r"^House of Representatives Legislative Session\b"),
    "us-de-sen": ("https://sg001-harmony.sliq.net", "00329", r"^Senate Legislative Session\b"),
    "us-wv-sen": ("https://sg001-harmony.sliq.net", "00289", r"^Senate in Session$"),
    "us-pa-house": ("https://sg001-harmony.sliq.net", "00328", r"^House Session \("),
    "us-pa-sen": ("https://sg001-harmony.sliq.net", "00328", r"^Senate Session \("),
    "us-me-house": ("https://sg001-harmony.sliq.net", "00281", r"^House in Session$"),
    "us-me-sen": ("https://sg001-harmony.sliq.net", "00281", r"^Senate in Session$"),
    "us-ia-house": ("https://sg001-harmony.sliq.net", "00285", r"^House in Session$"),
    "us-ia-sen": ("https://sg001-harmony.sliq.net", "00285", r"^Senate in Session$"),
    "us-ar-sen": ("https://sg001-harmony.sliq.net", "00284", r"^Senate Floor Session$"),
    "us-nm-house": ("https://sg001-harmony.sliq.net", "00293", r"^House - Chamber Meeting\b"),
    "us-nm-sen": ("https://sg001-harmony.sliq.net", "00293", r"^Senate Chamber$"),
    "us-nd-house": ("https://video.ndlegis.gov", "", r"^House Floor Session$"),
    "us-nd-sen": ("https://video.ndlegis.gov", "", r"^Senate Floor Session$"),
}
TX_SEN = "https://senate.texas.gov/"
AZ_ARCHIVE = "https://www.azleg.gov/archivedmeetings/"
WI_POSTS = "https://wiseye.org/wp-json/wp/v2/posts"
WI_CLIENT = "2789595964"
WI_FLOOR = {"us-wi-sen": "Wisconsin State Senate Floor Session", "us-wi-asm": "Wisconsin State Assembly Floor Session",
            "us-wi-house": "Wisconsin State Assembly Floor Session"}
AZ_FLOOR = {"us-az-house": ("House", ("6656", "5575")), "us-az-sen": ("Senate", ("5587",))}
HOUSES = {"us-co-house": "Colorado House of Representatives", "us-co-sen": "Colorado Senate",
          "us-tx-sen": "Texas Senate", "us-az-house": "Arizona House of Representatives",
          "us-az-sen": "Arizona Senate", "us-wi-sen": "Wisconsin Senate", "us-wi-asm": "Wisconsin State Assembly",
          "us-wi-house": "Wisconsin State Assembly", "us-mo-house": "Missouri House of Representatives",
          "us-de-house": "Delaware House of Representatives", "us-de-sen": "Delaware Senate",
          "us-wv-sen": "West Virginia Senate",
          "us-pa-house": "Pennsylvania House of Representatives", "us-pa-sen": "Pennsylvania Senate",
          "us-me-house": "Maine House of Representatives",
          "us-me-sen": "Maine Senate",
          "us-ia-house": "Iowa House of Representatives",
          "us-ia-sen": "Iowa Senate",
          "us-ar-sen": "Arkansas Senate",
          "us-nm-house": "New Mexico House of Representatives",
          "us-nm-sen": "New Mexico Senate",
          "us-nd-house": "North Dakota House of Representatives", "us-nd-sen": "North Dakota Senate"}


def _get(url, data=None):
    import urllib.request
    from src.es_video import user_agent
    req = urllib.request.Request(url, data=data, headers={"User-Agent": user_agent()})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


# --- Sliq Harmony (Colorado) ------------------------------------------------------------------------------------

def _api(cc):
    """A chamber's Harmony API: on Sliq's shared host by site number, or on the legislature's own domain (site
    "": North Dakota's video.ndlegis.gov)."""
    host, site, _ = SLIQ[cc]
    return "%s/%s/Harmony/en/api" % (host, site) if site else "%s/en/api" % host


def day_url(cc, day):
    return "%s/Data/GetContentEntityByYMD/%s/-1" % (_api(cc), day.strftime("%Y%m%d"))


def stream_url(cc, event_id):
    return "%s/PowerBrowserData/GetStreamData?id=%d" % (_api(cc), event_id)


def floor_events(cc, doc):
    """[(id, title)] of the chamber's floor sessions in a day's events, in order of start."""
    pat = re.compile(SLIQ[cc][2], re.I)
    rows = [(e.get("ActualStart") or e.get("ScheduledStart") or "", e["Id"], e.get("Title") or "")
            for e in (doc or {}).get("ContentEntityDatas") or [] if pat.search(e.get("Title") or "")]
    return [(i, t) for _s, i, t in sorted(rows)]


def hls(doc):
    """(url, seconds) of an event's video stream, or None."""
    for s in doc or []:
        if s.get("Enabled", True) and not s.get("AudioOnly") and s.get("Url"):
            return s["Url"], float(s.get("Duration") or 0) or None
    return None


def sliq_sitting(cc, day, get):
    out = []
    for eid, title in floor_events(cc, json.loads(get(day_url(cc, day)))):
        got = hls(json.loads(get(stream_url(cc, eid))))
        if got:
            out.append((got[0], got[1], title))
    return out


# --- the Texas Senate ------------------------------------------------------------------------------------------

def tx_legislature(day):
    """The Texas Legislature sitting in `day`'s year: the 89th in 2025 and 2026."""
    return (day.year - 1847) // 2


def tx_month_url(day):
    return "%sav-archive.php?sess=%d&yr=%d&mo=%02d&lang=en" % (TX_SEN, tx_legislature(day), day.year, day.month)


def tx_sessions(page, day):
    """[(player id, programme)] of the Senate's floor sessions on `day` in an archive month, parts in order."""
    rows = re.findall(r"<tr><td>(\d\d/\d\d/\d{4})</td><td class=\"av-prog\">([^<]*)</td>.*?videoplayer\.php\?vid=(\d+)",
                      page or "")
    want = day.strftime("%m/%d/%Y")
    got = [(int(vid), html.unescape(prog).strip()) for d, prog, vid in rows
           if d == want and re.match(r"Senate Session\b", html.unescape(prog).strip())]
    roman = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8}
    part = lambda p: roman.get((re.search(r"\(Part ([IVX]+)\)", p) or [None, ""])[1], 0)
    return sorted(got, key=lambda g: (part(g[1]), g[0]))


def tx_hls(player):
    """A player page -> its HLS URL, or None."""
    m = re.search(r'data-src="(https://[^"]+\.m3u8)"', player or "")
    return html.unescape(m.group(1)) if m else None


def tx_sitting(day, get):
    out = []
    for vid, prog in tx_sessions(get(tx_month_url(day)), day):
        url = tx_hls(get("%svideoplayer.php?vid=%d&lang=en" % (TX_SEN, vid)))
        if url:
            out.append((url, None, prog))
    return out


# --- Arizona ---------------------------------------------------------------------------------------------------

def az_form(cc, day):
    """The archive's filter, as its own form posts it: the chamber's floor categories and the one day."""
    import urllib.parse
    pairs = [("subject[]", c) for c in AZ_FLOOR[cc][1]]
    pairs += [("trip-start", day.isoformat()), ("trip-end", day.isoformat()), ("startpage", "1"), ("submit", "Submit")]
    return urllib.parse.urlencode(pairs).encode()


def az_sessions(page, cc, day):
    """[(mp4, title)] of the chamber's floor sessions on `day` in an archive page, in its order (newest first,
    so reversed)."""
    want = "%s - %s Floor Session" % (day.strftime("%m/%d/%Y"), AZ_FLOOR[cc][0])
    rows = re.findall(r"<td>(\d\d/\d\d/\d{4} - [^<]*)</td>.*?href='(https://m-download\.invintus\.com/[^']+\.mp4)'",
                      page or "", re.S)
    return [(mp4, html.unescape(t)) for t, mp4 in reversed(rows) if html.unescape(t).strip().startswith(want)]


def az_sitting(cc, day, get):
    return [(mp4, None, title) for mp4, title in az_sessions(get(AZ_ARCHIVE, az_form(cc, day)), cc, day)]


# --- Wisconsin --------------------------------------------------------------------------------------------------

def wi_day_url(day):
    import urllib.parse
    q = {"search": "floor session", "after": "%sT00:00:00" % day.isoformat(), "before": "%sT23:59:59" % day.isoformat(),
         "per_page": 20, "_fields": "id,date,title,acf"}
    return WI_POSTS + "?" + urllib.parse.urlencode(q)


def wi_events(posts, cc):
    """[event id] of the chamber's floor sessions in a day's WisconsinEye posts, in order of start."""
    want = WI_FLOOR[cc].lower()
    rows = [(p.get("date") or "", str((p.get("acf") or {}).get("event_id") or "")) for p in posts or []
            if html.unescape((p.get("title") or {}).get("rendered") or "").strip().lower() == want]
    return [e for _d, e in sorted(rows) if e]


def _wi_event(body):
    from src import tvw_video as tv
    return tv._get(tv.EVENT_API, body, tv.headers())


def wi_sitting(cc, day, get, event=_wi_event):
    out = []
    for eid in wi_events(json.loads(get(wi_day_url(day))), cc):
        body = json.dumps({"clientID": WI_CLIENT, "eventID": eid, "showDownloadLinks": True}).encode()
        d = json.loads(event(body)).get("data") or {}
        mp4 = (d.get("downloadLinks") or {}).get("videoDownloadURI")
        if mp4 and not d.get("private"):
            out.append((mp4, None, d.get("title") or WI_FLOOR[cc]))
    return out


# --- both ------------------------------------------------------------------------------------------------------

def sitting(cc, day, get=_get):
    """[(hls url, seconds or None, title)] of the chamber's floor sessions on `day`, in order."""
    if cc in SLIQ:
        return sliq_sitting(cc, day, get)
    if cc == "us-tx-sen":
        return tx_sitting(day, get)
    if cc in AZ_FLOOR:
        return az_sitting(cc, day, get)
    if cc in WI_FLOOR:
        return wi_sitting(cc, day, get)
    raise KeyError(cc)


def key(cc, day, n):
    return "%s-%s-%d" % (cc, day.isoformat(), n)
