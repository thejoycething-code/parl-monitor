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
  * Connecticut from CT-N (8 December 2026): ct-n.com's date listings answer an empty body, but each player page
    (ctnplayer.asp?odID=<n>) names its programme ("Connecticut House of Representatives April 29th Session",
    "Connecticut State Senate April 29th Session"), "Recorded On: 4/29/2026" and the HLS (video.ct-n.com, Wowza).
    The ids rise with the date (about eight a day), so a day is found by stepping from an estimate and reading
    the pages around it. CT-N forbids use in political advertising or communication: the clip carries that
    warning.
  * Rhode Island from Capitol TV on Cablecast (8 December 2026): capitoltvri.cablecast.tv's home page lists every
    show in an embedded list ({"showId": "12318", "title": "Rhode Island Senate: 6-9-2026", ...}; the House's
    are "House of Representatives: 12-1-2026"); a show's HLS is /vod/<id>-v2/vod.m3u8. The show pages sit behind
    AWS WAF's challenge and are not read.

Measured 7 December 2026 (tests/fixtures/us_floor_video/).
  * Massachusetts and Nebraska (11 December 2026): the sites answer only US addresses, so the day's session list
    is read by a GitHub runner (src/us_relay.py); the recordings (Massachusetts' MP4s on Azure, Nebraska's HLS on
    CloudFront) answer the UK. malegislature.gov lists a day's sessions, and each session's page its recordings
    with start and length; Nebraska's archive has its own API. Nebraska asks that its video not be used for
    political purposes: the clip carries that warning. New Jersey's recordings (Wowza) refuse the UK too: their
    sound and their cut are made on the runner.
  * Oregon (11 December 2026): the Legislature's own Invintus event list ("House Chamber Convenes ..."), asked with
    the key its player carries (Chris, 11 December 2026: use it for Oregon as for Washington). It and the MP4s
    answer the UK; each session's MP3 is what the Mini hears.
  * The Texas House (14 December 2026): house.texas.gov meets the UK with Cloudflare's block page, in an ordinary
    browser too, and answers GitHub's US runners under this project's own client, so the list its archive page
    reads (/api/GetVideoEvents/<legislature>/<R or the special session>/published/floor, every floor video
    since January 2005) comes through src/us_relay.py. The recordings (HLS on CloudFront) answer the UK.
  * Montana (14 December 2026, found by Chris: the video needs no login): the Legislature's own keyless API
    (bearbeta.legmt.gov, the one its Media Explorer calls) lists each session's committees, the floor among them
    (CWH and CWS, "Committee of the Whole"), their meetings by time and each meeting's recordings; the public
    player's API (streaming-api.legmt.gov/api/media/item/<id>) gives a recording's HLS and length. Standing,
    joint and interim committees come the same way ("in the Montana Senate Judiciary committee on ..."). The
    captions it publishes drop too many words to find a speaker by, so the Mini hears the audio rendition.
"""

from __future__ import annotations

import datetime
import html
import json
import re
import time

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
    "us-ar-house": ("https://sg001-harmony.sliq.net", "00284", r"^House Meeting$"),     # 8 December 2026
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
CTN = "https://ct-n.com/ctnplayer.asp?odID=%d"
CT_FLOOR = {"us-ct-house": r"^Connecticut House of Representatives .*\bSession\b",
            "us-ct-sen": r"^Connecticut State Senate .*\bSession\b"}
CT_ANCHORS = ((25900, datetime.date(2026, 2, 10)), (26200, datetime.date(2026, 3, 19)),
              (26421, datetime.date(2026, 4, 29)), (26500, datetime.date(2026, 5, 15)))
CT_PER_DAY = 8.0
RI_HOME = "https://capitoltvri.cablecast.tv/"
RI_FLOOR = {"us-ri-house": "House of Representatives", "us-ri-sen": "Rhode Island Senate"}
MA = "https://malegislature.gov"
MA_FLOOR = {"us-ma-house": "House", "us-ma-sen": "Senate"}
NJ = "https://www.njleg.state.nj.us"
NJ_MEDIA = "https://5b73e41adb3b9.streamlock.net/archive/_definst_/"
NJ_FLOOR = {"us-nj-sen": "S", "us-nj-asm": "A", "us-nj-house": "A"}
OR_CLIENT = "4879615486"
OR_SEARCH = "https://api.v3.invintus.com/v2/Search/general"
OR_FLOOR = {"us-or-house": "House Chamber", "us-or-sen": "Senate Chamber"}
THANKED_FLOOR = {"us-co-house", "us-co-sen", "us-nm-sen"}     # "Senator Pope. Thank you, Mr. President"
NE = "https://video.legislature.ne.gov/api"
MT = "https://bearbeta.legmt.gov"
MT_ITEM = "https://streaming-api.legmt.gov/api/media/item/"
MT_FLOOR = {"us-mt-house": ("HOUSE", "CWH"), "us-mt-sen": ("SENATE", "CWS")}
HOUSES = {"us-mt-house": "Montana House of Representatives", "us-mt-sen": "Montana Senate",
          "us-ma-house": "Massachusetts House of Representatives", "us-ma-sen": "Massachusetts Senate",
          "us-or-house": "Oregon House of Representatives", "us-or-sen": "Oregon Senate",
          "us-ne": "Nebraska Legislature", "us-nj-sen": "New Jersey Senate",
          "us-nj-asm": "New Jersey General Assembly", "us-nj-house": "New Jersey General Assembly",
          "us-ri-house": "Rhode Island House of Representatives", "us-ri-sen": "Rhode Island Senate",
          "us-ar-house": "Arkansas House of Representatives",
          "us-ct-house": "Connecticut House of Representatives", "us-ct-sen": "Connecticut State Senate",
          "us-co-house": "Colorado House of Representatives", "us-co-sen": "Colorado Senate",
          "us-tx-sen": "Texas Senate", "us-tx-house": "Texas House of Representatives",
          "us-az-house": "Arizona House of Representatives",
          "us-az-sen": "Arizona Senate", "us-wi-sen": "Wisconsin Senate", "us-wi-asm": "Wisconsin State Assembly",
          "us-wi-house": "Wisconsin State Assembly", "us-mo-house": "Missouri House of Representatives",
          "us-de-house": "Delaware House of Representatives", "us-de-sen": "Delaware Senate",
          "us-wv-sen": "West Virginia Senate",
          "us-nc-house": "North Carolina House of Representatives",
          "us-id-house": "Idaho House of Representatives", "us-id-sen": "Idaho Senate",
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


TXH_LIST = "https://www.house.texas.gov/api/GetVideoEvents/%d/%s/published/floor"
TXH_CALLED = ("R", "1", "2", "3", "4")          # the regular session and the special ones; four at most so far


def txh_sitting(day, get, kind="floor"):
    """The Texas House's sessions on `day`, in order. Its site refuses the UK, so its own page's list of a
    legislature's floor videos is read by a GitHub runner (src/us_relay.py); the recordings answer the UK. A
    special session that was never called answers 400 and is left out."""
    urls = [(TXH_LIST % (tx_legislature(day), s)).replace("/floor", "/" + kind) for s in TXH_CALLED]
    read, out = _relayed(urls, "", get, optional=urls[1:]), {}
    for url in urls:
        for r in json.loads(read(url) or "[]"):
            m = re.match(r"(\d\d?)/(\d\d)/(\d\d)$", r.get("date") or "")
            if not m or not r.get("videoUrl"):
                continue
            month, d, yy = (int(x) for x in m.groups())
            if (2000 + yy, month, d) == (day.year, day.month, day.day):
                at = re.match(r"(\d\d?):(\d\d)\s*([AP])M", r.get("time") or "")
                mins = (int(at.group(1)) % 12 + (12 if at.group(3) == "P" else 0)) * 60 + int(at.group(2)) if at else 0
                long = [int(x) for x in re.findall(r"\d+", r.get("duration") or "")]
                secs = float(long[0] * 3600 + long[1] * 60 + long[2]) if len(long) == 3 else None
                out[r["videoUrl"]] = (mins, r["id"], (r["videoUrl"], secs or None, (r.get("name") or "").strip()))
    return [v[2] for v in sorted(out.values(), key=lambda v: v[:2])]


def txh_place(words, name, lo):
    """The county by which the chair told members of one surname apart just before `lo` ("Representative Bell of
    Montgomery" -> "Montgomery"), or "" when the surname was given alone."""
    from src import es_video as ev
    surname = ev.fold(name).replace("-", " ").split()[-1]
    bare = lambda w: ev.fold(w).strip(".,;:?! ")
    for k in range(len(words) - 2, -1, -1):
        if words[k][0] > lo + 3 or words[k][0] < lo - 12 or bare(words[k][1]) != surname:
            continue
        if bare(words[k + 1][1]) == "of" and not re.search(r"[.,;:?!]$", words[k][1]):
            said = [w.strip(".,;:?!") for _t, w in words[k + 2:k + 4]]
            two = " ".join(said).title()
            return two if two in ("El Paso", "Fort Bend", "Van Zandt", "San Jacinto", "San Patricio", "Jim Wells",
                                  "Deaf Smith", "Tom Green", "Palo Pinto", "Val Verde") else said[0].title()
    return ""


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


# --- Oregon (Invintus) ------------------------------------------------------------------------------------------

def _or_search(body):
    from src import tvw_video as tv
    return tv._get(OR_SEARCH, body, tv.headers())


def or_sitting(cc, day, search=_or_search):
    """The Legislature's own event list, asked as its page's Invintus listing asks."""
    d = day.isoformat()
    doc = json.loads(search(json.dumps({"clientID": OR_CLIENT, "resultMax": 50, "resultPage": 1, "terms": "*",
                                        "startDateTime": d + " 00:00:00", "stopDateTime": d + " 23:59:59"}).encode()))
    if (doc.get("errors") or {}).get("hasError"):
        raise OSError("Invintus: %s" % ((doc["errors"].get("message") or "")[:120]))
    rows = [e for e in doc.get("data") or [] if (e.get("title") or "").startswith(OR_FLOOR[cc])
            and (e.get("startDateTime") or "").startswith(d) and e.get("status") == "published"
            and (e.get("videoDownload") or "").startswith("https://")]
    return [(e["videoDownload"], None, e["title"]) for e in sorted(rows, key=lambda e: e["startDateTime"])]


# --- Connecticut (CT-N) ----------------------------------------------------------------------------------------

def ct_guess(day):
    """An odID near the day: between the measured anchors, or on from the nearest at about eight a day."""
    a = CT_ANCHORS
    for (i0, d0), (i1, d1) in zip(a, a[1:]):
        if d0 <= day <= d1:
            return int(i0 + (i1 - i0) * (day - d0).days / max(1, (d1 - d0).days))
    i, d = a[0] if day < a[0][1] else a[-1]
    return int(i + (day - d).days * CT_PER_DAY)


def ct_page(page):
    """(recorded date, title, hls) of a CT-N player page, or None when it has no programme."""
    t = re.search(r"<title>CT-N Video Player:\s*(.*?)</title>", page, re.S)
    r = re.search(r"Recorded On:(?:&nbsp;|\s)*(\d{1,2})/(\d{1,2})/(\d{4})", page)
    h = re.search(r"file:\s*'(https://video\.ct-n\.com/[^']+?\.m3u8)'", page)
    if not (t and r):
        return None
    return (datetime.date(int(r.group(3)), int(r.group(1)), int(r.group(2))),
            html.unescape(t.group(1)).strip(), h.group(1) if h else None)


def ct_sitting(cc, day, get, hops=8, around=14, want=None):
    """The chamber's floor sessions on the day (or the programmes whose titles fit `want`): step from the estimate by the dates the pages give, then read
    the pages around the first one on the day."""
    seen = {}

    def read(n):
        if n not in seen:
            if get is _get:
                time.sleep(1)        # one page a second: CT-N is a small public-affairs site
            try:
                seen[n] = ct_page(get(CTN % n))
            except OSError:
                seen[n] = None
        return seen[n]

    n = ct_guess(day)
    for _ in range(hops):
        got = read(n) or read(n + 1)
        if not got:
            n += 2
            continue
        off = (day - got[0]).days
        if off == 0:
            break
        n += int(off * CT_PER_DAY) or (1 if off > 0 else -1)
    else:
        if not any(v and v[0] == day for v in seen.values()):
            return []
    hits = [k for k, v in seen.items() if v and v[0] == day] or [n]
    lo, hi = min(hits) - around, max(hits) + around
    pat = re.compile(want or CT_FLOOR[cc], re.I)
    out = []
    for k in range(lo, hi + 1):
        v = read(k)
        if v and v[0] == day and v[2] and pat.search(v[1]):
            out.append((v[2], None, v[1]))
    return out


# --- Rhode Island (Capitol TV) ---------------------------------------------------------------------------------

def ri_shows(page, cc, day):
    """[(show id, title)] of the chamber's floor sessions on the day in the show list Capitol TV's home page
    carries ({"showId": "12318", "title": "Rhode Island Senate: 6-9-2026", ...}; its tiles show only some)."""
    # typed by hand: "House of Representative: 5-12-2026", "House Of Representatives:" (seen 15 December 2026)
    want = r"%ss?:\s*%d-%d-%d" % (re.escape(RI_FLOOR[cc].rstrip("s")), day.month, day.day, day.year)
    out = []
    for sid, title in re.findall(r'"showId":"(\d+)","title":"((?:[^"\\]|\\.)*)"', page):
        title = html.unescape(title).strip()
        if re.match(want + r"(?:\b|$)", title, re.I) and (sid, title) not in out:
            out.append((sid, title))
    return sorted(out, key=lambda r: int(r[0]))


def mark_thanks(words, i):
    """Massachusetts, New Jersey, Oregon, Colorado and New Mexico's Senate (heard 11 December 2026): the chair says little more than the name, and the
    member thanks the chair. "Mr. Cusack of Braintree. Thank you, Madam Speaker", "Senator Johnson. Thank you,
    Senate President", "Senator Stack, why do you rise? Thank you, ...": the name is looked for in the sentence
    before the thanks only. "The chair recognizes Ms. Gregoire of Marlboro" too. A member's closing thanks, which
    follow no name, end the turn."""
    w = lambda k: re.sub(r"[^a-z']", "", words[k][1].lower()) if 0 <= k < len(words) else ""
    if w(i).startswith("recogni") and (w(i - 1) == "chair" or w(i - 1) in ("are", "you're")):
        return (3, 0) if w(i).endswith("ed") else (0, 5)
    n = i + 4 if w(i + 2) == "very" and w(i + 3) == "much" else i + 2
    if not (w(i) == "thank" and w(i + 1) == "you" and w(n) in ("mr", "madam", "senate")
            and w(n + 1) in ("speaker", "president", "chair", "chairman")):
        return None
    b = 1                               # "Senator Weber. Good morning and thank you, Mr. President"
    while b <= 4 and w(i - b) in ("well", "good", "morning", "afternoon", "evening", "and", "i"):
        b += 1
    while b < 8 and i - b - 1 >= 0 and not (words[i - b - 1][1][-1:] in ".?!" and
                                            w(i - b - 1) not in ("mr", "ms", "mrs", "rep", "sen")):
        b += 1
    return (b, 0)


def mark_from(words, i):
    """New Mexico's House (heard 11 December 2026): "Let's go next, the gentleman from Bernalillo, Representative
    De La Cruz. Are you ready on item number 22?" A bill's passing, or a call by county alone, ends the turn."""
    w = lambda k: re.sub(r"[^a-z]", "", words[k][1].lower()) if 0 <= k < len(words) else ""
    called = lambda k: w(k + 1) == "from" and (w(k).startswith("gentle") or w(k) in ("lady", "general", "men", "man"))
    if w(i) == "representative" and any(called(k) for k in range(i - 8, i - 1)):
        return (0, 4)
    if called(i) and not any(w(k) == "representative" for k in range(i + 2, i + 9)) and any(
            w(k) == "ready" for k in range(i + 2, i + 8)):
        return (0, 0)
    if w(i) == "passed" and w(i + 1) == "this" and w(i + 2) == "house":
        return (0, 0)
    return None


def marker(cc):
    """The chair's handover to look for in a heard session: Connecticut's bare "Senator Cohen." and Rhode
    Island's "Representative Knight, please." as well."""
    from src import es_youtube as yt
    if cc == "us-ne":       # "Thank you, Senator Storm. Senator Kauth, you're recognized": only the last named is
        return lambda ws, k: (3, 0) if yt.mark_recognised(ws, k) else None
    if cc == "us-nm-house":
        return mark_from
    if cc == "us-pa-house":     # "recognizes the maker of the bill, the gentlelady from Delaware County, Representative O'Mara"
        return lambda ws, k: (8, 14) if yt.mark_recognised(ws, k) else None
    if cc in MA_FLOOR or cc in NJ_FLOOR or cc in OR_FLOOR or cc in THANKED_FLOOR:
        return mark_thanks
    return yt.mark_recognised_or_bare if cc in CT_FLOOR or cc in RI_FLOOR else None


def hear_url(url):
    """The address the Mini hears a session from. Capitol TV's HLS is byte ranges of one fragmented MP4 per
    rendition, and ffmpeg reading it from the start stops after the first five seconds (8 December 2026; a cut,
    which seeks, reads it whole): its sound is heard from the audio rendition's own file instead."""
    m = re.match(r"(%svod/\d+-v2/)vod\.m3u8$" % re.escape(RI_HOME), url)
    if m:
        return m.group(1) + "1080p_audio.mp4"
    m = re.match(r"(https://m-download\.invintus\.com/\d+/\w+)\.mp4$", url)
    if m:                               # Invintus keeps each session's sound too (Oregon, Wisconsin, Arizona)
        return m.group(1) + "_audio.mp3"
    if url.startswith("https://streaming-content.legmt.gov/") and "/bitmovin-hls/" in url:    # Montana's sound alone
        return re.sub(r"[^/]+\.m3u8$", "audio-eng-64kbps.m3u8", url)
    if url.startswith(NJ_MEDIA):        # the smallest picture: only the sound is wanted
        return url.replace(".mp4/playlist.m3u8", "_360p.mp4/playlist.m3u8")
    return url


def ri_sitting(cc, day, get):
    return [("%svod/%s-v2/vod.m3u8" % (RI_HOME, sid), None, title) for sid, title in ri_shows(get(RI_HOME), cc, day)]


# --- Massachusetts and Nebraska: the day's list through GitHub's US runners (src/us_relay.py) --------------------

def _relayed(urls, follow, get, optional=()):
    """A reader of the pages: the relay's, or the one given (tests, and anything that reaches the site itself)."""
    if get is not _get:
        return get
    from src import us_relay
    pages = us_relay.fetch(urls, follow, **({"optional": optional} if optional else {}))

    def read(url):
        if url not in pages:
            raise OSError("%s was not read" % url)
        return pages[url]
    return read


def ma_list_url(day):
    """The sessions of the day and the two after: a Senate session that runs over days has one page, under its
    last day, with every day's recordings on it."""
    last = day + datetime.timedelta(days=2)
    return MA + "/Events/Sessions/List/%s/%s" % (day.strftime("%m-%d-%Y"), last.strftime("%m-%d-%Y"))


def ma_events(page, cc):
    """The paths of the chamber's sessions with a recording in a list page."""
    out = []
    for row in re.split(r"<tr>", page or ""):
        if "Archived video" in row and re.search(r"<td>\s*%s Chamber\s*</td>" % MA_FLOOR[cc], row):
            m = re.search(r'href="(/Events/Sessions/Detail/\d+)"', row)
            if m and m.group(1) not in out:
                out.append(m.group(1))
    return out


def ma_videos(page, day):
    """[(start, url, seconds, title)] of the recordings a session page dates to the day."""
    out = []
    for name, start, length, url in re.findall(
            r"<td>([^<]+)</td>\s*<td>([^<]+)</td>\s*<td>\s*([\d:]*)\s*</td>\s*<td[^>]*>\s*<button[^>]*?"
            r"switchVideo\('(https://[^']+)'", page or ""):
        try:
            at = datetime.datetime.strptime(start.strip(), "%m/%d/%Y %I:%M %p")
        except ValueError:
            continue
        secs = 0
        for n in [x for x in length.split(":") if x]:
            secs = secs * 60 + int(n)
        if at.date() == day:
            out.append((at, html.unescape(url), float(secs) or None, html.unescape(name).strip()))
    return out


def ma_sitting(cc, day, get):
    url = ma_list_url(day)
    get = _relayed([url], r"/Events/Sessions/Detail/\d+$", get)
    found = {}
    for path in ma_events(get(url), cc):
        for at, video, secs, title in ma_videos(get(MA + path), day):
            found.setdefault(video, (at, title, video, secs))
    return [(video, secs, title) for _at, title, video, secs in sorted(found.values(), key=lambda v: v[:2])]


def ne_day_url(day):
    return NE + "/sessions?keyword=&date=%s&page=1&limit=20" % day.isoformat()


def ne_sitting(day, get):
    doc = json.loads(_relayed([ne_day_url(day)], "", get)(ne_day_url(day)))
    rows = [s for s in doc.get("sessions") or [] if s.get("series_title") == "Unicameral"
            and (s.get("start_date") or "").startswith(day.isoformat()) and (s.get("url") or "").startswith("https://")]
    return [(s["url"], None, s.get("title") or "") for s in sorted(rows, key=lambda s: s["start_date"])]


def nj_list_url(cc, day):
    """The chamber's sessions in the Legislature's two years, named by the first (even) year."""
    return NJ + "/api/videoRetrieval/getCommitteeParams/%s/%d" % (NJ_FLOOR[cc], day.year - day.year % 2)


def nj_sitting(cc, day, get):
    url = nj_list_url(cc, day)
    doc = json.loads(_relayed([url], "", get)(url))
    out = {}
    for group in doc if isinstance(doc, list) else []:
        for r in group if isinstance(group, list) else []:
            name = r.get("Archive_Name") or ""
            if (r.get("Agenda_Type") == "S" and r.get("Audio_Video") == "V" and str(r.get("Media_Version")) in "23"
                    and (r.get("Agenda_Date_Parameter") or "").startswith(day.isoformat())
                    and re.match(r"^\d{4}/%s/[\w-]+\.mp4$" % NJ_FLOOR[cc], name)):
                out[name] = (r["Agenda_Date_Parameter"], NJ_MEDIA + name + "/playlist.m3u8")
    return [(u, None, "Session") for _at, u in sorted(out.values())]


# --- Idaho: the list and the recordings (one MP4 a day) through GitHub; heard an hour at a time ------------------

ID = "https://lso.legislature.idaho.gov/MediaArchive/ShowCommitteeOrMedia.do?year=%d&category=%s%%20Chambers"
BY_HOUR = {"us-id-house", "us-id-sen"}      # an hour's sound takes a GitHub runner 13 minutes


def id_sitting(cc, day, get):
    url = ID % (day.year, "Senate" if cc == "us-id-sen" else "House")
    page = _relayed([url], "", get)(url)
    out = []
    for row in re.findall(r"(?s)<tr>.*?</tr>", page):
        m = re.search(r'<td>\s*(\w+ \d{1,2}, \d{4})\s*</td>', row)
        if m and datetime.datetime.strptime(m.group(1), "%B %d, %Y").date() == day:
            for u in re.findall(r'href="(https://insession\.idaho\.gov/[^"]+\.mp4)"', row):
                if u not in out:
                    out.append(u)
    return [(u, None, "Session") for u in out]


# --- North Carolina's House: the sound of every sitting since 2009, through GitHub --------------------------------

NC = "https://www.ncleg.gov"
NC_FOLDER = NC + "/Documents/9/%d"          # the House's document site; a folder a year
NC_YEARS = {2009: 1510, 2010: 1511, 2011: 1515, 2012: 1516, 2013: 1520, 2014: 1521, 2015: 1538, 2016: 1539,
            2017: 1543, 2018: 1544, 2019: 1548, 2020: 1549, 2021: 1553, 2022: 1554, 2023: 17224, 2024: 17225,
            2025: 17898, 2026: 23165}
NC_FILE = re.compile(r'href="(https://webservices\.ncleg\.gov/ViewDocSiteFile/\d+)"[^>]*>(?:\s*<i[^>]*></i>)?\s*'
                     r'(\d\d)-(\d\d)-(\d{4})([^<]*)\.mp3', re.I)


def nc_sitting(day, get):
    """The day's MP3s ("08-05-2026 (Part 2 - Chamber).mp3"), in order. A year not known yet is looked up from the
    current session's page."""
    folder = NC_YEARS.get(day.year)
    if folder is None and day.year > max(NC_YEARS):
        url = NC + "/AudioArchives"
        years = {int(y): int(n) for n, y in
                 re.findall(r"navigateToFolder\(9, (\d+), '(\d{4})'\)", _relayed([url], "", get)(url))}
        folder = years.get(day.year)
    if folder is None:
        return []
    url = NC_FOLDER % folder
    out = []
    for link, month, d, year, rest in NC_FILE.findall(_relayed([url], "", get)(url)):
        if (int(year), int(month), int(d)) == (day.year, day.month, day.day):
            out.append((rest.strip().lower(), link))
    return [(link, None, "Session") for _rest, link in sorted(out)]


# --- Montana: the Legislature's own API --------------------------------------------------------------------------

class Told(ValueError):
    """A refusal already worded for the person asking."""


def _mt_call(path, body=None):
    """The API's answer as JSON: a GET, or a search posted as JSON."""
    import urllib.request
    from src.es_video import user_agent
    req = urllib.request.Request(path if path.startswith("https:") else MT + path,
                                 data=None if body is None else json.dumps(body).encode(),
                                 headers={"User-Agent": user_agent(), "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def _mt_rows(call, path, body):
    """Every page of a search. The API's `offset` is the page number, as its own site counts it."""
    out, page, pages = [], 0, 1
    while page < pages and page < 40:
        doc = call("%s?limit=150&offset=%d" % (path, page), body)
        out += doc.get("content") or []
        pages, page = doc.get("totalPages") or 1, page + 1
    return out


def _mt_name(committee):
    name = ((committee.get("committeeDetails") or {}).get("committeeCode") or {}).get("name") or ""
    return re.sub(r"^\([HS]\)\s*", "", name).strip()


def _mt_code(committee):
    return ((committee.get("committeeDetails") or {}).get("committeeCode") or {}).get("code") or ""


def _mt_sessions(day, call):
    """(sessions begun by `day`, [the session `day` falls in, and one that opens within two months]): a new
    session's rules and ethics committees meet the month before it (7 December 2026, for January)."""
    every = sorted((s for s in call("/legislators/v1/sessions") if s.get("startDate")), key=lambda s: s["startDate"])
    iso = lambda d: d.isoformat()
    sessions = [s for s in every if s["startDate"][:10] <= iso(day)]
    soon = [s for s in every if iso(day) < s["startDate"][:10] <= iso(day + datetime.timedelta(days=60))]
    return sessions, sessions[-1:] + soon


def mt_committees(day, call=_mt_call):
    """[(committee, kind)] of the session and the legislature `day` falls in."""
    sessions, sitting_ = _mt_sessions(day, call)
    out = []
    for s in sitting_:
        out += [(c, "standing") for c in call("/committees/v1/standingCommittees/findBySessionId?sessionId=%d" % s["id"])]
    legs = [s["legislature"] for s in sessions if s.get("legislature")]
    if legs:
        leg = max(legs, key=lambda x: x.get("startDate") or "")
        out += [(c, "nonStanding") for c in
                call("/committees/v1/nonStandingCommittees/findByLegislatureId?legislatureId=%d" % leg["id"])]
    return out


def mt_members(day, call=_mt_call):
    """[{name, party}] of everyone who sat in the session `day` falls in, or is about to open: both chambers,
    since the API gives a member's chamber as it is now."""
    sessions = _mt_sessions(day, call)[1]
    if not sessions:
        return []
    return [{"name": ("%s %s" % (m.get("firstName") or "", m.get("lastName") or "")).strip(),
             "party": (m.get("politicalParty") or {}).get("code") or ""}
            for m in _mt_rows(call, "/legislators/v1/legislators/search", {"sessionIds": [s["id"] for s in sessions]})]


MT_PLAIN = {"and", "the", "of", "on", "committee", "committees", "interim", "joint", "subcommittee", "montana",
            "house", "senate", "legislature", "legislative", "in", "at", "for", "a", "s"}


def mt_pick(cc, text, rows):
    """The committee the message names among the chamber's own, the joint and the interim ones -> [(committee,
    kind)], more than one when two sessions both have it, or ValueError. "Interim" and "joint" in the message choose those kinds; a chamber's own comes first."""
    said = set(re.findall(r"[a-z]+", text.lower()))
    chamber = MT_FLOOR[cc][0]
    best = []
    for c, kind in rows:
        if _mt_code(c) in ("CWH", "CWS") or kind == "standing" and c.get("chamber") not in (chamber, "JOINT"):
            continue
        name = _mt_name(c)
        words = set(re.findall(r"[a-z]+", name.lower()))
        own = kind == "standing" and c.get("chamber") == chamber
        key_ = words - MT_PLAIN or words - {"committee", "the", "on", "of"}
        hit = key_ & said
        if not hit:
            continue
        special = {"interim", "joint", "budget", "subcommittee"}
        best.append((len(hit) - 0.5 * len(key_ - said) - 2 * len((words & special) ^ (said & special)), own, name, c, kind))
    if not best:
        raise Told("Which Montana committee? Name it as the Legislature does (\"Senate Judiciary committee\", "
                   "\"Economic Affairs Interim Committee\").")
    top = max(b[:2] for b in best)      # the score, then the chamber's own
    won = [b for b in best if b[:2] == top]
    if len({b[2] for b in won}) > 1:
        raise Told("Which committee: %s?" % " or ".join(sorted({b[2] for b in won})[:6]))
    return [(b[3], b[4]) for b in won]


def mt_recordings(committee, kind, day, call=_mt_call):
    """[(hls, seconds, title)] of the committee's recordings on the day, in order of start."""
    meetings = [m["id"] for m in _mt_rows(call, "/committees/v1/%sCommitteeMeetings/search" % kind,
                                          {"%sCommitteeIds" % kind: [committee["id"]]})
                if (m.get("meetingTime") or "").startswith(day.isoformat())]
    if not meetings:
        return []
    links = _mt_rows(call, "/media/v1/meetingMediaLinks/search", {"%sCommitteeMeetingIds" % kind: meetings})
    out, seen, signed = [], set(), False
    for link in sorted(links, key=lambda x: (x.get("actualStartDate") or "", x.get("id") or 0)):
        uid = link.get("nomadAssetUuid")
        if not uid or uid in seen or link.get("captureType") != "VIDEO":
            continue
        seen.add(uid)
        item = call(MT_ITEM + uid)
        url = (item.get("video") or {}).get("fullHlsUrl")
        if url and "?" in url:      # 2 of some 60 (14 December 2026): its player alone is given short-lived addresses
            signed = True
        elif url:
            out.append((url, float(item.get("duration") or 0) or None, item.get("title") or ""))
    if signed and not out:
        raise Told("Montana hasn't put that meeting's recording among its open files, so I can't cut it. It plays at "
                   "https://streaming-video.legmt.gov; attach the file to clip it.")
    return out


def mt_page(url):
    """The public page of a recording, from its file's address."""
    m = re.search(r"//streaming-content\.legmt\.gov/.*?/([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})/", url or "")
    return "https://streaming-video.legmt.gov/browse/item/%s?videoPlayback=true" % m.group(1) if m else url


def mt_sitting(cc, day, text="", call=_mt_call):
    """(where, key part, recordings): the floor, or the committee the message names."""
    rows = mt_committees(day, call)
    if re.search(r"\b(sub)?committee\b", text or "", re.I) and not re.search(r"committee of the whole", text, re.I):
        won = mt_pick(cc, text, rows)
        c = won[0][0]
        where = _mt_name(c)
        if won[0][1] == "standing" and c.get("chamber") != "JOINT":
            where = "%s %s" % (MT_FLOOR[cc][0].title(), where)
        where += "" if re.search(r"committee|council|commission", where, re.I) else " committee"
        return where, _mt_code(c).lower() or "c%d" % c["id"], [r for c, k in won for r in mt_recordings(c, k, day, call)]
    return "", "", [r for c, k in rows if k == "standing" and _mt_code(c) == MT_FLOOR[cc][1]
                    for r in mt_recordings(c, k, day, call)]


def hour_asked(text):
    """Which hour of a sitting to hear, from 1: "hour 2", "the third hour"."""
    m = re.search(r"\bhour (\d{1,2})\b|\b(\d{1,2})(?:st|nd|rd|th) hour\b|\b(first|second|third|fourth|fifth) hour\b",
                  text or "", re.I)
    if not m:
        return 1
    word = (m.group(3) or "").lower()
    n = ("first", "second", "third", "fourth", "fifth").index(word) + 1 if word else int(m.group(1) or m.group(2))
    return max(1, n)


# --- both ------------------------------------------------------------------------------------------------------

def sitting(cc, day, get=_get):
    """[(hls url, seconds or None, title)] of the chamber's floor sessions on `day`, in order."""
    if cc in SLIQ:
        return sliq_sitting(cc, day, get)
    if cc == "us-tx-sen":
        return tx_sitting(day, get)
    if cc == "us-tx-house":
        return txh_sitting(day, get)
    if cc in AZ_FLOOR:
        return az_sitting(cc, day, get)
    if cc in WI_FLOOR:
        return wi_sitting(cc, day, get)
    if cc in OR_FLOOR:
        return or_sitting(cc, day)
    if cc in CT_FLOOR:
        return ct_sitting(cc, day, get)
    if cc in RI_FLOOR:
        return ri_sitting(cc, day, get)
    if cc in MA_FLOOR:
        return ma_sitting(cc, day, get)
    if cc == "us-ne":
        return ne_sitting(day, get)
    if cc in NJ_FLOOR:
        return nj_sitting(cc, day, get)
    if cc in BY_HOUR:
        return id_sitting(cc, day, get)
    if cc in MT_FLOOR:
        return mt_sitting(cc, day)[2]
    if cc == "us-nc-house":
        return nc_sitting(day, get)
    raise KeyError(cc)


def key(cc, day, n):
    return "%s-%s-%d" % (cc, day.isoformat(), n)
