"""US state committee hearings for the clip lane, from the archives that already give the floor (15 December 2026).

src/us_floor_video.py reads a chamber's own archive for its floor session. The same archives list the day's
committees beside it, so "clip <name> in the Colorado Senate Judiciary committee on 4 March 2026" needs only the day's
list and the title that matches. Nothing here asks a host the floor lane does not already ask.

  * Sliq Harmony (Colorado, Missouri's House, Delaware, West Virginia's Senate, Pennsylvania, Maine, Iowa,
    Arkansas, New Mexico, North Dakota): every event of the day, with its stream.
  * The Texas Senate's archive, Oregon's Invintus list, Arizona's archive, WisconsinEye, and Rhode Island's
    Capitol TV: the same day's list, its committees kept instead of its floor.
  * Connecticut's joint committees (CT-N, the floor's own list) and Washington's (TVW, whose captions are read,
    so nothing is transcribed).
  * Idaho's standing committees, a page each, read and heard (an hour at a time) through the US relay as its floor is.
  * Nebraska's hearings (its video site's list) and Massachusetts's (the General Court's hearing pages), both read
    through the US relay as their floors are. New Jersey's Senate committees are sound only: not here.

A committee is heard on the Mini like the floor, and the member found by the chair's call (src/us_mt_turns.py)
against the state's roster (uss_people), so a misheard name is said as such.
"""

from __future__ import annotations

import datetime
import html
import json
import re
import tempfile
import urllib.parse

from src import us_floor_video as uv

SLIQ_FLOOR = r"\bin session$|\bfloor\b|\bchamber\b|legislative (?:day|session)|daily reading|^(?:house|senate) (?:session|meeting)\b"
PLAIN = {"and", "the", "of", "on", "committee", "committees", "house", "senate", "assembly", "joint", "state", "in",
         "at", "for", "a", "s", "standing", "meeting", "hearing", "public", "session", "subcommittee", "wv"}
KINDS = {"joint", "subcommittee", "division"}
ROOM = "ommittee"
WA = {"us-wa-house": "House", "us-wa-sen": "Senate"}
CA = {"us-ca-sen": "https://www.senate.ca.gov/media-archive?start_date=%s&end_date=%s&page=%d",
      "us-ca-asm": "https://www.assembly.ca.gov/events/past?date_range=%s+to+%s&page=%d"}
CA["us-ca-house"] = CA["us-ca-asm"]
# chambers whose floor another lane reads; their committees are read here
ELSEWHERE = {"us-wa-house": "Washington House", "us-wa-sen": "Washington Senate", "us-ca-sen": "California Senate",
             "us-ca-asm": "California Assembly", "us-ca-house": "California Assembly", "us-la-house": "Louisiana House",
             "us-la-sen": "Louisiana Senate", "us-fl-house": "Florida House", "us-fl-sen": "Florida Senate",
             "us-ut-house": "Utah House", "us-ut-sen": "Utah Senate"}
UT = "https://le.utah.gov/"
FL_NAMED = re.compile(r"\bin the florida (?:state )?(?:house|senate)(?: of representatives)?(?:'s)? (.+?)"
                      r"(?=,? (?:on|from|at) (?:the )?(?:\d|mon|tue|wed|thu|fri|sat|sun|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)"
                      r"|,? (?:yesterday|today|last)\b|[.?!]|$)", re.I)
CAPTIONED = {}                  # a recording -> its words, from its own captions (TVW, Vimeo): nothing to transcribe
HEAR = {}                       # a recording's page -> what the Mini hears instead (src/heard.py's source)
PA = {"us-pa-house": ("house", "H", "/house/committees/meeting-archive?MeetingId="),
      "us-pa-sen": ("senate", "S", "/senate/committees/committee-archives/meeting-archive?MeetingId=")}
PA_LIST = "https://www.palegis.us/%s/committees/committee-archives/archive-results?year=%d&chamber=%s&searchDate=%s"
LONGEST = 240                   # a senator's question, not the twenty minutes of witnesses nobody called (Colorado, 2026)


# Legislatures that put every committee meeting on the YouTube channel that has their floor, titled with its day
# (15 December 2026): "House Committee on Judiciary 03/17/2026", "House Standing Committee on Health Services (2-26-26)"
TUBE = {"us-mi-house": "Michigan House", "us-ks-house": "Kansas House", "us-ks-sen": "Kansas Senate",
        "us-ky-house": "Kentucky House", "us-ky-sen": "Kentucky Senate", "us-nv-asm": "Nevada Assembly",
        "us-nv-sen": "Nevada Senate", "us-nh-house": "New Hampshire House", "us-sd-house": "South Dakota House",
        "us-sd-sen": "South Dakota Senate", "us-ms-house": "Mississippi House", "us-ms-sen": "Mississippi Senate",
        "us-ga-house": "Georgia House", "us-ga-sen": "Georgia Senate", "us-hi-house": "Hawaii House",
        "us-nh-sen": "New Hampshire Senate", "us-mn-sen": "Minnesota Senate", "us-va-sen": "Virginia Senate",
        "us-wy-house": "Wyoming House", "us-wy-sen": "Wyoming Senate"}
ELSEWHERE.update(TUBE)
# Legislatures whose floor is read on YouTube and whose committees have a list, or a film, of their own (15 December 2026)
OK_API = "https://sg001-harmony.sliq.net/00283/Harmony/en/api"
MD_SITE = "https://mgaleg.maryland.gov"
MD = {"us-md-house": "House", "us-md-sen": "Senate"}
VA_SITE = "https://video.house.virginia.gov"
ELSEWHERE.update({"us-ok-house": "Oklahoma House", "us-md-house": "Maryland House", "us-md-sen": "Maryland Senate",
                  "us-va-house": "Virginia House"})
TUBE_DEPTH = (600, 2000)        # the newest videos first, then further back
TUBE_FLOOR = re.compile(r"\b(?:house|senate|assembly|legislative|floor|joint) session\b|\b(?:house|senate|assembly) chamber\b|^SD (?:Senate|House of Representatives)\b|\bfloor\b|live ?stream", re.I)
HI_CODES = {"AGR": "Agriculture and Food Systems", "CPC": "Consumer Protection and Commerce", "EDN": "Education",
            "ECD": "Economic Development and Technology", "EEP": "Energy and Environmental Protection", "FIN": "Finance",
            "HED": "Higher Education", "HLT": "Health", "HSG": "Housing", "HSH": "Human Services and Homelessness",
            "JHA": "Judiciary and Hawaiian Affairs", "LAB": "Labor", "LMG": "Legislative Management", "PBS": "Public Safety",
            "TOU": "Tourism", "TRN": "Transportation", "WAL": "Water and Land"}


def asked(text):
    """Whether the message asks for a committee's meeting and not the floor: "in the ... committee"."""
    return bool(re.search(r"\b(?:in|at|from|before) (?:the )?(?:[\w&.,'’/-]+ ){0,16}?(?:sub)?committee\b", text or "", re.I)
                and not re.search(r"committee of the whole", text or "", re.I))


def covers(cc):
    return cc in uv.SLIQ or cc == "us-tx-sen" or cc in uv.AZ_FLOOR or cc in uv.WI_FLOOR or cc in uv.OR_FLOOR \
        or cc in uv.RI_FLOOR or cc == "us-ne" or cc in uv.MA_FLOOR or cc in uv.CT_FLOOR or cc in ELSEWHERE \
        or cc in uv.BY_HOUR or cc == "us-tx-house"


def state(cc):
    """The state's name, from the chamber's: "Maine House of Representatives" -> "Maine"."""
    return re.sub(r"\s+(?:State\s+)?(?:House|Senate|Assembly|General|Legislature).*$", "", uv.HOUSES.get(cc) or ELSEWHERE[cc])


# --- a day's committees on each archive: [(title, recording or a call that finds it)] ------------------------------

def _sliq(cc, day, get):
    # Iowa's "Commerce" says whose only by its room: SCR116 is the Senate's (every one read in 2025 and 2026 was)
    whose = lambda e: "Senate " if cc.startswith("us-ia-") and (e.get("Location") or "").startswith("SCR") else ""
    rows = [(e.get("ActualStart") or e.get("ScheduledStart") or "", e["Id"], whose(e) + (e.get("Title") or "").strip())
            for e in json.loads(get(uv.day_url(cc, day))).get("ContentEntityDatas") or []]
    return [(t, lambda i=i: uv.hls(json.loads(get(uv.stream_url(cc, i))))) for _s, i, t in sorted(rows)
            if t and (re.search(ROOM, t) or not re.search(SLIQ_FLOOR, t, re.I))]


def _tx(_cc, day, get):
    rows = re.findall(r"<tr><td>(\d\d/\d\d/\d{4})</td><td class=\"av-prog\">([^<]*)</td>.*?videoplayer\.php\?vid=(\d+)",
                      get(uv.tx_month_url(day)) or "")
    page = lambda vid: get("%svideoplayer.php?vid=%s&lang=en" % (uv.TX_SEN, vid))
    return sorted([(html.unescape(t).strip(), lambda v=vid: (uv.tx_hls(page(v)), None)) for d, t, vid in rows
                   if d == day.strftime("%m/%d/%Y") and re.search(ROOM, t)], key=lambda r: r[0])


def _az(_cc, day, get):
    form = [("trip-start", day.isoformat()), ("trip-end", day.isoformat()), ("startpage", "1"), ("submit", "Submit")]
    page = get(uv.AZ_ARCHIVE, urllib.parse.urlencode(form).encode()) or ""
    out = []
    for row in re.split(r"<tr\b", page):
        t = re.search(r"<td>(\d\d/\d\d/\d{4}) - ([^<]*)</td>", row)
        m = re.search(r"href='(https://m-download\.invintus\.com/[^']+\.mp4)'", row)
        if t and m and t.group(1) == day.strftime("%m/%d/%Y") and "Floor Session" not in t.group(2):
            out.append((html.unescape(t.group(2)).strip(), lambda u=m.group(1): (u, None)))
    return out[::-1]


def _wi(_cc, day, get):
    q = {"after": "%sT00:00:00" % day.isoformat(), "before": "%sT23:59:59" % day.isoformat(), "per_page": 50,
         "_fields": "id,date,title,acf"}

    def find(eid):
        body = json.dumps({"clientID": uv.WI_CLIENT, "eventID": eid, "showDownloadLinks": True}).encode()
        d = json.loads(uv._wi_event(body)).get("data") or {}
        return None if d.get("private") else ((d.get("downloadLinks") or {}).get("videoDownloadURI"), None)
    rows = [(p.get("date") or "", html.unescape((p.get("title") or {}).get("rendered") or "").strip(),
             str((p.get("acf") or {}).get("event_id") or "")) for p in json.loads(get(uv.WI_POSTS + "?" + urllib.parse.urlencode(q)))]
    return [(t, lambda e=e: find(e)) for _d, t, e in sorted(rows) if e and re.search(ROOM, t)]


def _or(_cc, day, get):
    d = day.isoformat()
    doc = json.loads((uv._or_search if get is uv._get else get)(json.dumps({
        "clientID": uv.OR_CLIENT, "resultMax": 100, "resultPage": 1, "terms": "*",
        "startDateTime": d + " 00:00:00", "stopDateTime": d + " 23:59:59"}).encode()))
    if (doc.get("errors") or {}).get("hasError"):
        raise OSError("Invintus: %s" % ((doc["errors"].get("message") or "")[:120]))
    rows = [(e.get("startDateTime") or "", e.get("title") or "", e.get("videoDownload") or "") for e in doc.get("data") or []
            if e.get("status") == "published"]
    return [(t, lambda u=u: (u, None)) for s, t, u in sorted(rows)
            if s.startswith(d) and u.startswith("https://") and re.search(ROOM, t)]


def _ri(_cc, day, get):
    want = "%d-%d-%d" % (day.month, day.day, day.year)
    rows = {}
    for sid, title in re.findall(r'"showId":"(\d+)","title":"((?:[^"\\]|\\.)*)"', get(uv.RI_HOME) or ""):
        title = html.unescape(json.loads('"%s"' % title)).strip()
        if re.search(r":\s*%s\b" % want, title) and re.search(ROOM + "|ommission", title):
            rows[int(sid)] = title
    return [(t, lambda s=s: ("%svod/%d-v2/vod.m3u8" % (uv.RI_HOME, s), None)) for s, t in sorted(rows.items())]


def _ne(_cc, day, get):
    doc = json.loads(uv._relayed([uv.ne_day_url(day)], "", get)(uv.ne_day_url(day)))
    return [(s["title"].strip(), lambda u=s["url"]: (u, None)) for s in doc.get("sessions") or []
            if s.get("series_title") == "Legislative Hearing" and (s.get("start_date") or "").startswith(day.isoformat())
            and (s.get("url") or "").startswith("https://") and (s.get("title") or "").strip()]


def _ma(_cc, day, get):
    """The day's hearings with a recording; the one picked is opened for it, so a day costs two pages."""
    url = uv.MA + "/Events/Hearings/List/%s/%s" % ((day.strftime("%m-%d-%Y"),) * 2)
    out = []
    for row in re.split(r"<tr\b", uv._relayed([url], "", get)(url) or ""):
        m = re.search(r'href="(/Events/Hearings/Detail/\d+)"[^>]*>\s*(?:<span[^>]*>)?([^<]+)', row)
        if m and "Archived" in row:
            def find(u=uv.MA + m.group(1)):
                got = uv.ma_videos(uv._relayed([u], "", get)(u), day)
                return (got[0][1], got[0][2]) if got else None
            out.append((re.sub(r"\s+", " ", html.unescape(m.group(2))).strip(), find))
    return out


CT_ROOM = r"\bcommittee\b.*\b(?:hearing|meeting)\b"


def _ct(cc, day, get):
    """Connecticut's committees are joint ones: the same list for either house."""
    return [(re.sub(r"\s+(?:January|February|March|April|May|June|July|August|September|October|November|December) \d+\w*"
                    r"(?=\s+(?:Public |Committee )?(?:Meeting|Hearing))", "", t), lambda u=u: (u, None))
            for u, _s, t in uv.ct_sitting(cc, day, get, want=CT_ROOM)
            if not re.search(r"oversight committee|advisory|news briefing", t, re.I)]


def _wa(_cc, day, get):
    """TVW's day: "House Capital Budget", "Senate Housing". A post names its event, which has an MP4 and captions."""
    from src import tvw_video as tv
    from src import us_ca_video as cv
    call = tv._get if get is uv._get else get
    out = []
    posts = json.loads(call(tv.WP + "?" + urllib.parse.urlencode({
        "after": "%sT00:00:00" % day, "before": "%sT23:59:59" % day, "per_page": 100})))
    for p in posts if isinstance(posts, list) else []:
        title = html.unescape((p.get("title") or {}).get("rendered") or "").strip()
        ids = re.findall(r'data-eventid=\\?"(\d+)', (p.get("content") or {}).get("rendered") or "")
        if not ids or not re.match(r"(?:House|Senate|Joint)\b", title) or re.search(r"floor session|press|caucus|republican|democrat", title, re.I):
            continue

        def find(eid=ids[0]):
            mp4, captions = tv.event(eid, call)
            if not mp4 or not captions:
                return None
            CAPTIONED[mp4] = _clean(cv.words(call(captions)))
            return mp4, None
        out.append((title, find))
    return out


def _clean(words):
    """Captions as plain words: ">>" and its "&gt;&gt;" dropped, "&nbsp;" split, so a roll call reads as one, and
    Florida's "Representative Overdorf in debate" and "you're recognized" as calls."""
    flat = [(t, p) for t, w in words for p in html.unescape(w).replace("\xa0", " ").replace("\u2019", "'").split()
            if re.search(r"\w", p)]
    out = []
    for n, (t, w) in enumerate(flat):
        low = re.sub(r"[^\w']", "", w).lower()
        before, after = (re.sub(r"\W", "", flat[k][1]).lower() if 0 <= k < len(flat) else "" for k in (n - 1, n + 1))
        if low == "in" and after == "debate":
            continue
        if low == "debate" and before == "in" and out:
            if w[-1:] in ".?!,":
                out[-1] = (out[-1][0], out[-1][1].rstrip(".?!,") + w[-1])
            continue
        out.append((t, "you" if low == "you're" else w))
    return out


def in_roll(words, at):
    """Whether the call before a turn is the last of a roll: "Representative Olds. Aye. Representative Souza. Aye. Thank
    you, chair. Recommendation's adopted" was cut as Souza's speech (Hawaii, 12 February 2026; Connecticut the same).
    The member's answer comes just before it: "Senator Sundareshan? Mr. Chair, explain" (Arizona) is a turn."""
    from src import us_mt_turns as mt
    before = [re.sub(r"\W", "", w).lower() for t, w in words if at - 40 <= t < at - 0.001]
    ayes = mt.ROLL | {"i", "hi", "ay", "yeah"}
    if before and before[-1] in ayes and sum(w in mt.TITLES for w in before) >= 3:
        return True
    # the answer itself taken for the first word: "Representative Souza. I. Thank you chair. Recommendations adopted"
    said = [re.sub(r"\W", "", w).lower() for t, w in words if at - 2.5 <= t < at + 12]
    put = [i for i, w in enumerate(said) if w in ("adopted", "carried", "carries")]
    return bool(put and put[0] <= 14 and ayes & set(said[:put[0]]) and any(w.startswith(("recommendation", "motion", "measure")) for w in said[:put[0]]))


def sat_as(words):
    """"senate" | "house" | "" by how the members are addressed: Mississippi's titles don't say whose committee it was,
    and its Senate's "Senator Barrett" was nearly cut as the House's Shane Barnett (3 February 2026)."""
    said = [re.sub(r"\W", "", w).lower() for _t, w in words]
    sen, rep = (sum(w in k for w in said) for k in (("senator", "senators"), ("representative", "representatives")))
    return "senate" if sen > 2 * rep and sen > 2 else "house" if rep > 2 * sen and rep > 2 else ""


def opens(words, at):
    """Whether the words from `at` open as a member's own turn does ("Thank you, Mr. Chair"). California's captioner puts
    a full stop after a name spoken to as well: "where you're coming from, Senator Choi. I just unfortunately feel" was
    Senator Durazo's (14 April 2026). Nor is a vote called ("Representative Garcia. Any with reservations?", Hawaii) or a
    joke ("can you wake up Senator Lucas?", Georgia) a turn."""
    said = [re.sub(r"\W", "", w).lower() for t, w in words if at - 0.01 <= t < at + 8]
    said = [w for w in said if w not in ("uh", "um", "yes", "yeah", "okay", "well", "so", "and")][:4]
    return bool({"thank", "thanks", "chair", "good", "mr", "mister", "madam"} & set(said))


def other_house(words, at, chamber):
    """Whether the chair called a member of the other chamber: "Senator Steel" (Steele) in the Georgia Senate's
    Judicial committee (25 February 2026) is not Representative O'Steen, however near the names sound."""
    said = [re.sub(r"\W", "", w).lower() for t, w in words if at - 8 <= t < at - 0.001][-6:]
    title = next((w for w in reversed(said) if w in ("senator", "sen", "representative", "rep", "delegate")), "")
    return bool(title and chamber) and (title in ("senator", "sen")) != (chamber == "senate")


def _ca_words(words, lag):
    """The captioner's words on the sound's clock, "Assembly Member Dixon" told as the title the call-reader knows."""
    out = []
    for n, (t, w) in enumerate(words):
        bare = re.sub(r"\W", "", w).lower()
        before = re.sub(r"\W", "", words[n - 1][1]).lower() if n else ""
        if bare == "member" and before == "assembly":
            out.pop()
            w = "Representative"
        elif re.match(r"assembly(?:member|man|woman)$", bare):
            w = "Representative" + w[len(w.rstrip(".,?!")):]
        out.append((max(0.0, t - lag), w))
    return out


def _ca(cc, day, get):
    """California's media archives, asked for one day: each hearing's page names its MP4 and the captioner's WebVTT."""
    from src import us_ca_video as cv
    base = re.match(r"https://[^/]+", CA[cc]).group(0)
    seen = {}
    for n in range(6):                      # twelve or so to a page
        page = get(CA[cc] % (day.isoformat(), day.isoformat(), n)) or ""
        new = [(u, re.sub(r"<[^>]+>", " ", t)) for t, u in re.findall(
            r'<td[^>]*views-field-title"[^>]*>(.*?)</td>.*?href="(/media/[^"?]+-%s[^"?]*)"' % day.strftime("%Y%m%d"), page, re.S) if u not in seen]
        if not new:
            break
        seen.update(new)

    def find(u):
        m = re.search(r"https://vod\.(?:senate|assembly)\.ca\.gov/videos/[^\s\"'<>]+?\.mp4", re.sub(r"[^\s\"'<>]+_audio\.mp4", "", get(base + u) or ""))
        if not m:
            return None
        try:
            CAPTIONED[m.group(0)] = _ca_words(_clean(cv.words(get(m.group(0)[:-4] + ".vtt") or "")), cv.LAG)
        except OSError:
            pass                            # not captioned: the Mini hears it
        return m.group(0), None
    return [(re.sub(r"\s+", " ", html.unescape(t)).strip(), lambda u=u: find(u)) for u, t in seen.items()
            if not re.search(r"floor session", t, re.I)]


def _la(cc, day, get):
    """Louisiana's month page: a row a meeting (its name, then "Apr 14, 9:00 AM, HCR-4") with the player's path."""
    from src import us_la_video as la
    page = get(la.month_page(cc, day)) or ""
    marks = list(re.finditer(r'<span id="[^"]*dtlLabel[^"]*">(.*?)</span>', page, re.S))
    text = lambda m: " ".join(html.unescape(re.sub(r"<[^>]+>", " ", m.group(1))).split())
    out = {}
    for n, m in enumerate(marks[1:], 1):
        when = re.match(r"(\w{3})\w* (\d{1,2}), [\d:]+ [AP]M, (.+)$", text(m))
        if not when or (when.group(1), int(when.group(2))) != (day.strftime("%b"), day.day) or when.group(3) == la.HOUSES[cc][2]:
            continue
        stop = marks[n + 1].start() if n + 1 < len(marks) else len(page)
        for v in dict.fromkeys(re.findall(r"VideoArchivePlayer\.aspx\?v=([A-Za-z0-9_/]+)", page[m.end():stop])):
            out[v] = text(marks[n - 1])
    return [(t, lambda v=v: (la.mp4(cc, v), None)) for v, t in out.items()]


def _fl(cc, day, get, text):
    """The Florida Channel names a page by day and committee ("2-3-26-senate-committee-on-judiciary",
    "1-21-26-house-health-human-services-committee") and lists none by day: the one asked for is looked for by name."""
    from src import fl_video as fv
    from src import us_ca_video as cv
    m = FL_NAMED.search(text)
    said = re.sub(r"[^a-z0-9]+", "-", (m.group(1) if m else "").lower().replace("&", " and ")).strip("-")
    if not said:
        return []
    base = re.sub(r"^(?:appropriations-)?committee-on-(?:the-)?|-?(?:sub)?committee$", "", said)
    whole = ["%s-%s" % (base, k) for k in ("committee", "subcommittee")]
    if cc == "us-fl-sen":
        whole = ["committee-on-" + base, "appropriations-committee-on-" + base] + whole
    start = "%d-%d-%s-%s-" % (day.month, day.day, day.strftime("%y"), fv.CHAMBERS[cc][0])
    slugs = dict.fromkeys(start + v for w in whole for v in (w.replace("-and-", "-"), w))
    out = []
    for slug in slugs:
        for part in ("", "-part-1", "-part-2", "-part-3"):
            try:
                eid = fv.entry(get(fv.PAGE % (slug + part)))
            except OSError:             # no such page
                eid = None
            if eid:
                out.append(eid)
            elif part:
                break
        if out:
            break

    def find(eid):
        hls, subs = fv.media(get(fv.MANIFEST % eid))
        if subs:
            CAPTIONED[fv.MANIFEST % eid] = _clean(cv.words(fv.captions(subs, get)))
        HEAR[fv.MANIFEST % eid] = {"url": hls}
        return (fv.MANIFEST % eid, None) if hls else None
    title = (m.group(1)[:1].upper() + m.group(1)[1:]) if m else ""
    return [("%s %s" % (fv.CHAMBERS[cc][0].title(), title), lambda e=e: find(e)) for e in dict.fromkeys(out)]


def _ut(cc, day, get):
    """Utah's standing, interim and appropriations committees: the one asked for has its year's meetings read, and that
    day's streaming page names the recording, on Vimeo with captions, as the floor's does."""
    from src import ut_video as ut

    def find(code):
        doc = json.loads(get(UT + "committee/getMeetingInfo.jsp?com=%s&yr=%d" % (code, day.year)))
        want = re.compile(r"\b%s %d," % (day.strftime("%b"), day.day))
        for m in doc.get("meetings") or []:
            if want.search(m.get("mtgTimeStr") or "") and m.get("status") != "C":
                vods = ut.recordings(get("https://www.utleg.gov/event-streaming/committee/%s" % m["mtgid"]))
                if vods:
                    return _vimeo(vods[0], get)
        return None
    rows = json.loads(get(UT + "ajax/ajaxLoadCommittees.jsp?yr=%d" % day.year)).get("committees") or []
    return [(c["description"].strip(), lambda k=c["ownerid"]: find(k)) for c in rows]


def tube_title(cc, title):
    """The committee in a channel's title, without its day, hour, room and part."""
    t = re.sub(r"\b\d{4}-\d\d-\d\d\b|\(?\b\d{1,2}([./-])\d{1,2}\1\d{2,4}\b\)?", " ", title)
    t = re.sub(r"\b(?:(?:mon|tue|wed|thu|fri|sat|sun)\w*,? )?(?:%s)\w*\.? \d{1,2},? \d{4}|\b\d{1,2} (?:%s)\w*,? \d{4}"
               % (("jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec",) * 2), " ", t, flags=re.I)
    t = re.sub(r"@?\s*\b\d{1,2}:\d\d\s*(?:[ap]\.?m\b\.?)?(?:\s*HST|/?[CM]T)?|-?\s*\broom \w+\b|\(?\bp(?:art|t\.?) \d+\)?|\b\d{4} RS\b"
               r"|\bpublic hearing\b|\bupon adjournment.*$", " ", t, flags=re.I)
    t = re.sub(r"\(\s*\)?|[|;@]|\[\w+\]|^\s*Senate of Virginia:|\bon\s+(?=\[|$)", " ", t)
    if cc.startswith("us-hi-"):
        t = re.sub(r"\b[A-Z]{3}\b", lambda m: HI_CODES.get(m.group(0), m.group(0)), t)
    t = re.sub(r",?\s+-\s*[ap]m\s*$", "", t.strip(), flags=re.I)
    t = re.sub(r"(?:\s+[-,])+\s*$|^\s*(?:[-,]\s*)+", "", re.sub(r"\s+", " ", t).strip())
    return t.strip(" -,.:")


def _ok(_cc, day, get):
    """The Oklahoma House's own Harmony site: its committees with their rooms, and its floor, which is in "House"."""
    rows = [(e.get("ActualStart") or e.get("ScheduledStart") or "", e["Id"], (e.get("Title") or "").strip())
            for e in json.loads(get("%s/Data/GetContentEntityByYMD/%s/-1" % (OK_API, day.strftime("%Y%m%d")))).get("ContentEntityDatas") or []
            if (e.get("Location") or "").strip() != "House"]
    # "Rules REVISED: HJR1040 - Removed | HJR1084 - Added", "Appropriations and Budget 2nd Revision: HB1782 (Moore) laid over"
    name = lambda t: re.sub(r"\s+(?:\d\w\w\s+)?(?:REVISED|Revision)\b.*$", "", t, flags=re.I)
    return [(name(t), lambda i=i: uv.hls(json.loads(get("%s/PowerBrowserData/GetStreamData?id=%d" % (OK_API, i)))))
            for _s, i, t in sorted(rows) if t and not re.match(r"House of Representatives\b", t)]


def _md(cc, day, get):
    """Maryland's own archive (2019 on): every meeting of the year by committee, and a page each with its film."""
    code = "_%d_%d_%d_meeting_" % (day.month, day.day, day.year)
    doc = json.loads(get("%s/mgawebsite/api/Searches/GetMediaResult?year=%d" % (MD_SITE, day.year)))
    joint = [c for c in doc.get("Other") or [] if re.search(r"\bjoint\b", c.get("Title") or "", re.I)]
    out = []
    for c in (doc.get(MD[cc]) or []) + joint:
        for room in [c] + (c.get("SubCommittees") or []):
            rows = [h["Value"] for h in room.get("Hearings") or [] if code in h["Value"]]

            def find(value, cmte=room["Id"]):
                page = get("%s/mgawebsite/Committees/Media/false?%s" % (MD_SITE, urllib.parse.urlencode(
                    {"cmte": cmte, "clip": value, "ys": "%drs" % day.year})))
                film = re.search(r'src="(/MediaContent/[\w-]+\.mp4)"', page or "")
                return (MD_SITE + film.group(1), None) if film else None
            out += [(room["Title"].strip(), lambda v=v, f=find: f(v)) for v in
                    sorted(rows, key=lambda v: int(v.rsplit("_", 1)[1]))]
    return out


def _vah(cc, day, get):
    """The House of Delegates' own video site, newest first, twenty to a page: the day's pages are found by halving.
    Its recordings are on YouTube, heard or read there as the Senate's are."""
    def page(n):
        body = get("%s/videos?session=%02d1&page=%d" % (VA_SITE, day.year % 100, n)) or ""
        rows = []
        for a in body.split("<article")[1:]:
            m = re.search(r'aria-label="([^"]*)" href="/videos/([\w-]{11})"', a)
            d = re.search(r"\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w*) (\d{1,2}), (\d{4})\b", re.sub(r'aria-label="[^"]*"', "", a))
            if m and d:
                rows.append((datetime.datetime.strptime("%s %s %s" % (d.group(1)[:3], d.group(2), d.group(3)), "%b %d %Y").date(),
                             re.sub(r"\s+", " ", html.unescape(m.group(1))).strip(), m.group(2), "Floor Sessions" in a))
        return rows, max([int(n) for n in re.findall(r"[?&;]page=(\d+)", body)] or [1])
    first, last = page(1)
    seen = {1: first}
    lo, hi = 1, last                        # the first page that reaches back to the day
    while lo < hi:
        mid = (lo + hi) // 2
        seen[mid] = seen.get(mid) or page(mid)[0]
        lo, hi = (lo, mid) if seen[mid] and seen[mid][-1][0] <= day else (mid + 1, hi)
    rows = []
    for n in range(lo, last + 1):
        got = seen.get(n) or page(n)[0]
        rows += [r for r in got if r[0] == day]
        if not got or got[-1][0] < day:
            break
    return [(t, lambda v=v: _watch(cc, v)) for _d, t, v, floor in rows[::-1] if not floor]


def _watch(cc, video, lang="en"):
    """A YouTube recording, its own captions read where it has them and else heard on the Mini."""
    from src import es_youtube as yt
    url = "https://www.youtube.com/watch?v=" + video
    HEAR[url] = {"youtube": video}
    try:
        with tempfile.TemporaryDirectory() as folder:
            words = _clean(yt.captions(video, lang, folder))
    except OSError:
        words = []
    if words:
        CAPTIONED[url] = _ca_words(words, 0.0) if cc.startswith("us-nv-") else words    # "Assemblywoman Cohen"
    return url, None


def _tube(cc, day):
    """That day's committee meetings on the legislature's own channel, read from YouTube's captions where it has them
    and heard on the Mini where it doesn't."""
    from src import es_youtube as yt
    channel, _name, lang = yt.CHANNELS[cc]
    got = []
    for depth in TUBE_DEPTH:
        listed = yt.listing(channel, lang, depth, ("streams",))
        if not listed:
            raise OSError("YouTube gave no list of the channel's videos")
        got = yt.on_day(listed, day, "us-")             # not the chamber's own code: a shared channel's is floor only
        if got:
            break

    part = lambda t: int((re.search(r"\bp(?:art|t\.?) (\d+)", t, re.I) or [0, 1])[1])
    return [(tube_title(cc, t), lambda v=v: _watch(cc, v, lang)) for v, t in sorted(got, key=lambda g: part(g[1])) if not TUBE_FLOOR.search(t)]


def _txh(day, get):
    """The Texas House's own list, by way of a US runner as its floor's is; the recordings answer the UK."""
    return [(t, lambda u=u, s=s: (u, s)) for u, s, t in uv.txh_sitting(day, get, kind="committee")]


def _pa(cc, day, get):
    """Pennsylvania's own archive of committee meetings (palegis.us, 2019 on): each meeting's page embeds its recording,
    the House's on YouTube and the Senate's on Vimeo, with captions. Its Sliq site has only the floor and the budget."""
    chamber_, letter, page = PA[cc]
    out = []
    for row in (get(PA_LIST % (chamber_, day.year, letter, day.isoformat())) or "").split("meetingRow")[1:]:
        who, when = re.search(r'data-attendees="([^"]*)"', row), re.search(r'data-date="([^"]*)"', row)
        mid = re.search(r"MeetingId=(\d+)", row)
        if not (who and when and mid) or when.group(1) != day.isoformat():
            continue
        title = re.sub(r"\s+", " ", html.unescape(who.group(1))).strip().title()
        title = re.sub(r"\b(And|Of|On|The)\b", lambda m: m.group(1).lower(), title)

        def find(u="https://www.palegis.us" + page + mid.group(1)):
            body = html.unescape(get(u) or "")
            tube = re.search(r"youtube(?:-nocookie)?\.com/embed/([\w-]{11})", body)
            if tube:
                url = "https://www.youtube.com/watch?v=" + tube.group(1)
                HEAR[url] = {"youtube": tube.group(1)}
                return url, None
            vod = re.search(r"https://player\.vimeo\.com/video/\d+(?:\?h=[0-9a-f]+)?", body)
            return _vimeo(vod.group(0), get) if vod else None
        out.append((title, find))
    return out


def _vimeo(vod, get):
    from src import us_ca_video as cv
    from src import ut_video as ut
    hls, captions = ut.media(json.loads(get(ut.config_url(vod))))
    if captions:
        CAPTIONED[vod] = _clean(cv.words(get(captions)))
    HEAR[vod] = {"url": hls}
    return (vod, None) if hls else None


# Idaho's Media Archive has a page a year for each standing committee, by number (read 15 December 2026)
ID_ROOMS = {"us-id-house": {11: "Agricultural Affairs", 12: "Appropriations", 13: "Business", 14: "Commerce & Human Resources",
                            15: "Education", 16: "Environment, Energy & Technology", 144: "Ethics and House Policy",
                            17: "Health & Welfare", 18: "Judiciary, Rules & Administration", 19: "Local Government",
                            20: "Resources & Conservation", 21: "Revenue & Taxation", 22: "State Affairs",
                            23: "Transportation & Defense", 24: "Ways & Means"},
            "us-id-sen": {1: "Agricultural Affairs", 2: "Commerce & Human Resources", 3: "Education", 4: "Finance",
                          5: "Health & Welfare", 6: "Judiciary & Rules", 7: "Local Government & Taxation",
                          8: "Resources & Environment", 9: "State Affairs", 10: "Transportation"}}
ID_PAGE = "https://lso.legislature.idaho.gov/MediaArchive/ShowMediaByCommittee.do?year=%d&category=%s%%20Standing%%20Committees" \
          "&committeeId=%d"


def _id(cc, day, get):
    """Every standing committee of the chamber: only the one asked for has its page opened, for that day's recording."""
    house = "Senate" if cc == "us-id-sen" else "House"

    def find(n):
        url = ID_PAGE % (day.year, house, n)
        page = uv._relayed([url], "", get)(url) or ""
        for row in re.findall(r"(?s)<tr.*?</tr>", page):
            when = re.search(r"<td>\s*(\w+) (\d{1,2}), (\d{4})\s*</td>", row)
            media = re.search(r'href="(https://insession\.idaho\.gov/[^"]+\.mp4)"', row)
            if when and media and " ".join(when.groups()) == "%s %d %d" % (day.strftime("%B"), day.day, day.year):
                return urllib.parse.quote(html.unescape(media.group(1)), safe=":/%,&"), None
        return None
    return [("%s %s" % (house, t), lambda n=n: find(n)) for n, t in ID_ROOMS[cc].items()]


def listing(cc, day, get, text=""):
    if not covers(cc):                  # never another state's reader by falling through (Hawaii's Senate, 16 December 2026)
        raise OSError("no committee archive is read for %s" % cc)
    if cc in TUBE:
        return _tube(cc, day)
    own = _ok if cc == "us-ok-house" else _md if cc in MD else _vah if cc == "us-va-house" else None
    if own:
        return own(cc, day, lambda u: (lambda b: b.decode("utf-8", "replace") if isinstance(b, bytes) else b)(get(u)))
    if cc.startswith("us-fl-"):
        return _fl(cc, day, lambda u: (lambda b: b.decode("utf-8", "replace") if isinstance(b, bytes) else b)(get(u)), text)
    if cc in uv.BY_HOUR:
        return _id(cc, day, get)
    if cc in WA:
        return _wa(cc, day, get)
    if cc in CA or cc.startswith("us-la-"):
        call = lambda u: (lambda b: b.decode("utf-8", "replace") if isinstance(b, bytes) else b)(get(u))
        return (_ca if cc in CA else _la)(cc, day, call)
    if cc == "us-tx-house":
        return _txh(day, get)
    if cc.startswith("us-ut-"):
        return _ut(cc, day, lambda u: (lambda b: b.decode("utf-8", "replace") if isinstance(b, bytes) else b)(get(u)))
    if cc in PA:
        return _pa(cc, day, get)
    if cc in uv.CT_FLOOR:
        return _ct(cc, day, get)
    if cc in uv.SLIQ:
        return _sliq(cc, day, get)
    if cc == "us-tx-sen":
        return _tx(cc, day, get)
    if cc == "us-ne":
        return _ne(cc, day, get)
    if cc in uv.MA_FLOOR:
        return _ma(cc, day, get)
    read = _az if cc in uv.AZ_FLOOR else _wi if cc in uv.WI_FLOOR else _or if cc in uv.OR_FLOOR else _ri
    return read(cc, day, get)


# --- which committee ----------------------------------------------------------------------------------------------

def plain(title):
    """The committee's name without the archive's additions: "WV Senate Judiciary Committee in Session",
    "House Judiciary [Mar 04, 2026 - Upon Adjournment]", "... (Part II)", "... 03/04/2025 3:00 PM"."""
    t = re.sub(r"\[[^\]]*\]|\((?:Part|Day)[^)]*\)|\s-\s*Room \w+\s*$|:?\s*\d{1,2}[/-]\d{1,2}[/-]\d{4}.*$", " ", title)
    t = re.sub(r"\s+-\s*\d\w\w meeting\s*$", "", t, flags=re.I)
    t = re.sub(r"^\s*WV\s+|\s+in session\s*$|\s+meeting\s*$|(?:\s+public)?\s+hearing\s*$", " ", t, flags=re.I)
    t = re.sub(r"\bcommittee on\b", "Committee on", t, flags=re.I)
    return re.sub(r"\s+", " ", t).strip(" -:,")


def chamber(title):
    m = re.match(r"\s*(?:WV\s+)?(Senate|House|Assembly|Joint)\b", title, re.I)
    return m.group(1).lower() if m else ""


def _words(t):
    return set(re.findall(r"[a-z]+", t.lower().replace("k-", "k")))


def pick(cc, text, rows):
    """The rows of the one committee the message names, or uv.Told with the day's own names to choose from."""
    said = _words(text)
    house = "senate" if re.search(r"\bsenat", text, re.I) else \
            "assembly" if re.search(r"\bassembly\b", text, re.I) else "house" if re.search(r"\bhouse\b", text, re.I) else ""
    joint = bool(re.search(r"\bjoint\b", text, re.I))
    open_ = [(t, r) for t, r in rows if not house or joint or chamber(t) in (house, "", "joint")]
    best = []
    for t, r in open_:
        words = _words(plain(t))
        key = words - PLAIN
        hit = key & said
        if hit:
            best.append((len(hit) - 0.5 * len(key - said) - len((words & KINDS) ^ (said & KINDS)), plain(t), t, r))
    if not best:
        names = list(dict.fromkeys(plain(t) for t, _r in open_))
        where = "%s's video archive" % state(cc)
        raise uv.Told("I couldn't find that committee in %s that day. It has: %s." % (where, "; ".join(names[:20]))
                      if names else "%s has no committee meeting that day." % where)
    top = max(b[0] for b in best)
    won = [b for b in best if b[0] == top]
    if len({b[1].lower() for b in won}) > 1:
        raise uv.Told("Which committee: %s?" % " or ".join(sorted({b[1] for b in won})[:8]))
    return [(b[2], b[3]) for b in won]


def sitting(cc, day, text, get=uv._get):
    """(where, key part, [(url, seconds, title)]) of the committee the message names, its parts in order."""
    rows = listing(cc, day, get, text)
    if not rows and cc.startswith("us-fl-"):
        raise uv.Told("The Florida Channel has no page for that committee on that day. Give its full name (\"the Florida House "
                      "Health and Human Services committee\", \"the Florida Senate Committee on Judiciary\").")
    won = pick(cc, text, rows)
    name = plain(won[0][0])
    out = []
    for title, find in won:
        got = find()
        if got and got[0]:
            out.append((got[0], got[1], title))
    if not out:
        raise uv.Told("The %s %s %s" % (state(cc), name, "has no recording in the archive for that day." if cc in uv.BY_HOUR or cc.startswith("us-ut-")
                                       else "met that day, but its archive gives no recording of it."))
    where = name if re.search(r"ommittee|ommission", name) else name + " committee"
    return "%s %s" % (state(cc), where), re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40], out


def members(conn, cc):
    """[{name, party, chamber}] of the state's legislators, both chambers: a joint committee has both."""
    if conn is None:
        return []
    try:
        return [{"name": n, "party": p, "chamber": {"upper": "senate", "lower": "house"}.get(c, "")} for n, p, c in
                conn.execute("SELECT name, party, chamber FROM uss_people WHERE state = ?", (cc.split("-")[1],))]
    except Exception:                                       # noqa: BLE001 - a store without the roster
        return []


def sitting_members(roster, cc, where, name):
    """The roster a committee's calls are read against: its own chamber's when the member asked for sits there
    ("Senator Howard" in Georgia is one of three Howards, and one senator), else everyone's."""
    if re.search(r"\bjoint\b|\binterim\b|\bconference\b", where, re.I):
        return roster
    house = "senate" if re.search(r"\bsenate\b", where, re.I) or cc.endswith("-sen") else "house"
    own = [m for m in roster if m.get("chamber") == house]
    from src import us_mt_turns as mt
    return own if any(mt._letters(m["name"]) == mt._letters(name) for m in own) else roster
