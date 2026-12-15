"""US state committee hearings for the clip lane, from the archives that already give the floor (15 December 2026).

src/us_floor_video.py reads a chamber's own archive for its floor session. The same archives list the day's
committees beside it, so "clip <name> in the Colorado Senate Judiciary committee on 4 March 2026" needs only the day's
list and the title that matches. Nothing here asks a host the floor lane does not already ask.

  * Sliq Harmony (Colorado, Missouri's House, Delaware, West Virginia's Senate, Pennsylvania, Maine, Iowa,
    Arkansas, New Mexico, North Dakota): every event of the day, with its stream.
  * The Texas Senate's archive, Oregon's Invintus list, Arizona's archive, WisconsinEye, and Rhode Island's
    Capitol TV: the same day's list, its committees kept instead of its floor.
  * Nebraska's hearings (its video site's list) and Massachusetts's (the General Court's hearing pages), both read
    through the US relay as their floors are. New Jersey's Senate committees are sound only: not here.

A committee is heard on the Mini like the floor, and the member found by the chair's call (src/us_mt_turns.py)
against the state's roster (uss_people), so a misheard name is said as such.
"""

from __future__ import annotations

import html
import json
import re
import urllib.parse

from src import us_floor_video as uv

SLIQ_FLOOR = r"\bin session$|\bfloor\b|\bchamber\b|legislative (?:day|session)|daily reading|^(?:house|senate) (?:session|meeting)\b"
PLAIN = {"and", "the", "of", "on", "committee", "committees", "house", "senate", "assembly", "joint", "state", "in",
         "at", "for", "a", "s", "standing", "meeting", "hearing", "public", "session", "subcommittee", "wv"}
KINDS = {"joint", "subcommittee", "division"}
ROOM = "ommittee"
LONGEST = 240                   # a senator's question, not the twenty minutes of witnesses nobody called (Colorado, 2026)


def asked(text):
    """Whether the message asks for a committee's meeting and not the floor: "in the ... committee"."""
    return bool(re.search(r"\b(?:in|at|from|before) (?:the )?(?:[\w&.,'’/-]+ ){0,16}?(?:sub)?committee\b", text or "", re.I)
                and not re.search(r"committee of the whole", text or "", re.I))


def covers(cc):
    return cc in uv.SLIQ or cc == "us-tx-sen" or cc in uv.AZ_FLOOR or cc in uv.WI_FLOOR or cc in uv.OR_FLOOR \
        or cc in uv.RI_FLOOR or cc == "us-ne" or cc in uv.MA_FLOOR


def state(cc):
    """The state's name, from the chamber's: "Maine House of Representatives" -> "Maine"."""
    return re.sub(r"\s+(?:State\s+)?(?:House|Senate|Assembly|General|Legislature).*$", "", uv.HOUSES[cc])


# --- a day's committees on each archive: [(title, recording or a call that finds it)] ------------------------------

def _sliq(cc, day, get):
    rows = [(e.get("ActualStart") or e.get("ScheduledStart") or "", e["Id"], (e.get("Title") or "").strip())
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


def listing(cc, day, get):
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
    t = re.sub(r"^\s*WV\s+|\s+in session\s*$|\s+meeting\s*$|\s+hearing\s*$", " ", t, flags=re.I)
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
    won = pick(cc, text, listing(cc, day, get))
    name = plain(won[0][0])
    out = []
    for title, find in won:
        got = find()
        if got and got[0]:
            out.append((got[0], got[1], title))
    if not out:
        raise uv.Told("The %s %s met that day, but its archive gives no recording of it." % (state(cc), name))
    where = name if re.search(r"ommittee|ommission", name) else name + " committee"
    return "%s %s" % (state(cc), where), re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40], out


def members(conn, cc):
    """[{name, party}] of the state's legislators, both chambers: a joint committee has both."""
    if conn is None:
        return []
    try:
        return [{"name": n, "party": p} for n, p in
                conn.execute("SELECT name, party FROM uss_people WHERE state = ?", (cc.split("-")[1],))]
    except Exception:                                       # noqa: BLE001 - a store without the roster
        return []
