"""Commons floor video for clips: ParlVU (parlvu.parl.gc.ca), 4 December 2026.

Chris, 3 December 2026: "With Canada find a way of downloading byte by byte",
and on 4 December: "Yes allow the ParlVU fetch on the Mini". ParlVU's
robots.txt disallows every robot; this is his decision to fetch anyway, kept
as narrow as it can be (config/clip-sources.yaml, ca.robots_override):

  * only a speech someone asks James Bot for, never a crawl or a whole sitting;
  * one request at a time, at least GAP seconds apart, under our own user agent;
  * only the segments that cover the speech; the window is deleted with the
    clip lane's other windows (30 days at most);
  * if ParlVU refuses (403, 429, a challenge page), stop and say so: no
    retrying from elsewhere, no disguise.

How ParlVU is laid out (read 4 December 2026, Harmony 5.6):

    <site>/Harmony/en/api/Data/GetContentEntityByYMD/YYYYMMDD/-1
        the day's events: {"ContentEntityDatas": [{"Id", "Title": "HoC Sitting
        No. 177", "ActualStart": "2026-12-02T14:02:28", ...}]}
    <site>/Harmony/en/api/PowerBrowserData/GetStreamData?id=<Id>
        the event's renditions; "Floor Video" is the speaker's own voice (the
        others carry the interpretation), e.g. .../46201_HoC Sitting No.
        177_14-01-58_VH.mp4/playlist.m3u8: the file name carries the
        recording's clock start (Ottawa time)
    playlist.m3u8 -> chunklist.m3u8: 10 s MPEG-TS segments, sound and picture
        together

Hansard prints a clock time every five minutes (ca_speeches.time, 'HH:MM',
'24:25' after midnight), so a speech is found by fetching from just before its
time and cutting on its own words (src/speechcut.trim_bounds via cut_file).
The Senate's SenVU (senparlvu.parl.gc.ca) runs the same software.
"""

import datetime
import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request

SITES = {"Commons": "https://parlvu.parl.gc.ca", "Senate": "https://senparlvu.parl.gc.ca"}
TITLES = {"Commons": re.compile(r"^HoC Sitting No\.", re.I), "Senate": re.compile(r"^(Senate Sitting|S[ée]ance du S[ée]nat|Sitting of the Senate)", re.I)}
GAP = 5.0                       # seconds between requests (Chris's rule: at most one every 5 s)
BEFORE = 45.0                   # fetched before the Hansard time
HANSARD_STEP = 300.0            # Hansard's timestamps are five minutes apart
PACE = 2.4                      # words a second across a committee meeting, pauses and questions included
CAP = 12 * 60.0                 # never more than twelve minutes of a sitting


class Refused(Exception):
    """ParlVU refused us: stop, and tell the person."""


def user_agent():
    from src import http
    return http.USER_AGENT_TEMPLATE.format(contact=http.DEFAULT_CONTACT)


class Polite:
    """One request at a time, GAP seconds apart. A refusal stops everything."""

    def __init__(self, gap=GAP, opener=None, sleep=time.sleep, clock=time.monotonic):
        self.gap, self.opener, self.sleep, self.clock = gap, opener or urllib.request.urlopen, sleep, clock
        self.last = None
        self.count = 0

    def __call__(self, url, timeout=60):
        if self.last is not None:
            wait = self.gap - (self.clock() - self.last)
            if wait > 0:
                self.sleep(wait)
        req = urllib.request.Request(url, headers={"User-Agent": user_agent()})
        try:
            with self.opener(req, timeout=timeout) as fh:
                body = fh.read()
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403, 429, 451):
                raise Refused("ParlVU refused the request (HTTP %d)" % exc.code)
            raise
        finally:
            self.last = self.clock()
            self.count += 1
        if body[:200].lstrip().lower().startswith(b"<!doctype html") and b"captcha" in body[:4000].lower():
            raise Refused("ParlVU answered with a challenge page")
        return body


def sitting(day, get, house="Commons"):
    """The day's sitting on ParlVU (SenVU for the Senate) -> {"id", "title", "start"} or None."""
    url = "%s/Harmony/en/api/Data/GetContentEntityByYMD/%s/-1" % (SITES[house], day.strftime("%Y%m%d"))
    got = json.loads(get(url).decode("utf-8"))
    for e in got.get("ContentEntityDatas") or []:
        if TITLES[house].search(e.get("Title") or "") and e.get("ActualStart"):
            return {"id": e["Id"], "title": e["Title"], "start": e["ActualStart"]}
    return None


def meeting(day, acronym, number, get, house="Commons"):
    """A committee meeting ("JUST Meeting No. 46", SenVU's "LCJC meeting no. 58") -> {"id", "title", "start"} or None."""
    url = "%s/Harmony/en/api/Data/GetContentEntityByYMD/%s/-1" % (SITES[house], day.strftime("%Y%m%d"))
    want = re.compile(r"^%s meeting no\. 0*%d\b" % (re.escape(acronym), int(number)), re.I)
    for e in json.loads(get(url).decode("utf-8")).get("ContentEntityDatas") or []:
        if want.search(e.get("Title") or "") and e.get("ActualStart"):
            return {"id": e["Id"], "title": e["Title"], "start": e["ActualStart"]}
    return None


def floor_stream(event_id, get, house="Commons"):
    """The sitting's floor-sound video playlist and the recording's clock start -> (url, datetime)."""
    url = "%s/Harmony/en/api/PowerBrowserData/GetStreamData?id=%s" % (SITES[house], event_id)
    streams = json.loads(get(url).decode("utf-8"))
    floor = [s for s in streams if not s.get("AudioOnly") and (s.get("Tag") or "").lower().startswith("floor video")]
    # 'Floor Video' (1080p) before 'Floor Video SD'
    pick = sorted(floor, key=lambda s: (s.get("Tag") or "").lower().endswith(" sd"))[0] if floor else None
    if pick is None:
        return None, None
    m = re.search(r"_(\d{2})-(\d{2})-(\d{2})_V[HL]\.mp4", urllib.parse.unquote(pick["Url"]))
    day = re.search(r"/(\d{4}-\d{2}-\d{2})/", pick["Url"])
    start = None
    if m and day:
        start = datetime.datetime.strptime("%s %s:%s:%s" % (day.group(1), *m.groups()), "%Y-%m-%d %H:%M:%S")
    return pick["Url"], start


def clock_offset(day, hhmm, rec_start):
    """Seconds into the recording of a Hansard 'HH:MM' on `day` ('24:25' is after midnight)."""
    h, m = (int(x) for x in hhmm.split(":"))
    at = datetime.datetime.combine(day, datetime.time(0)) + datetime.timedelta(hours=h, minutes=m)
    return (at - rec_start).total_seconds()


def segments(chunklist_text):
    """[(start_s, dur_s, uri)] from a media playlist."""
    out, t, dur = [], 0.0, None
    for line in chunklist_text.splitlines():
        line = line.strip()
        if line.startswith("#EXTINF:"):
            dur = float(line[8:].split(",")[0])
        elif line and not line.startswith("#") and dur is not None:
            out.append((t, dur, line))
            t += dur
            dur = None
    return out


def window(seg_list, lo, hi):
    return [s for s in seg_list if s[0] + s[1] > lo and s[0] < hi]


def fetch_window(playlist_url, lo, hi, out_path, ffmpeg, get, log=None):
    """Write `out_path` covering [lo, hi] seconds of the recording from its segments, fetched one by
    one through `get` (Polite). Returns the recording time the file starts at."""
    base = playlist_url.split("?")[0].rsplit("/", 1)[0]
    master = get(playlist_url).decode("utf-8", "replace")
    media = next((x.strip() for x in master.splitlines() if x.strip() and not x.startswith("#")), None)
    if not media:
        raise RuntimeError("ParlVU: no media playlist in the stream")
    chunk = get(media if media.startswith("http") else base + "/" + media).decode("utf-8", "replace")
    segs = window(segments(chunk), max(0.0, lo), hi)
    if not segs:
        raise RuntimeError("ParlVU: no segments cover %.0f-%.0fs" % (lo, hi))
    ts = os.path.splitext(out_path)[0] + ".ts"
    with open(ts, "wb") as fh:
        for _a, _d, uri in segs:
            fh.write(get(uri if uri.startswith("http") else base + "/" + uri))
    if log:
        log("  ParlVU: %d segment(s) from %.0fs" % (len(segs), segs[0][0]))
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", ts, "-map", "0:v:0", "-map", "0:a:0", "-c", "copy",
                    "-bsf:a", "aac_adtstoasc", "-movflags", "+faststart", out_path],
                   check=True, capture_output=True, stdin=subprocess.DEVNULL)
    os.remove(ts)
    return segs[0][0]


def speech_window(day, hhmm, words, get, house="Commons"):
    """Where a Hansard speech is on ParlVU -> {"hls", "start_s", "end_s", "page", "event"} or None.
    The speech begins somewhere in the five minutes after its Hansard time; its length is guessed
    from its words (2.5 a second) and capped."""
    sit = sitting(day, get, house)
    if not sit:
        return None
    url, rec_start = floor_stream(sit["id"], get, house)
    if not url or not rec_start:
        return None
    at = clock_offset(day, hhmm, rec_start)
    est = min(max(words / 2.5, 60.0), CAP - HANSARD_STEP)
    return {"hls": url, "start_s": max(0.0, at - BEFORE), "end_s": at + HANSARD_STEP + est, "event": sit["id"],
            "page": "%s/Harmony/en/PowerBrowser/PowerBrowserV2/%s/-1/%s" % (SITES[house], day.strftime("%Y%m%d"),
                                                                           sit["id"])}


def committee_window(day, acronym, number, hhmm, words, get, house="Commons", spoken_before=None):
    """Where a committee speech is -> {"hls", "start_s", "end_s", "page", "event"} or None.

    The Commons' evidence prints a clock time every five minutes, like Hansard. The Senate's prints only the
    meeting's opening, so a speech there is placed by the words spoken before it (`spoken_before`) at a spoken
    pace, with room on both sides that grows the further in it is."""
    event = meeting(day, acronym, number, get, house)
    if not event:
        return None
    url, rec_start = floor_stream(event["id"], get, house)
    if not url or not rec_start:
        return None
    at, length = clock_offset(day, hhmm, rec_start), min(max(words / 2.5, 60.0), CAP - HANSARD_STEP)
    lo, hi = at - BEFORE, at + HANSARD_STEP + length
    if spoken_before is not None:
        into = spoken_before / PACE
        room = min(60.0 + 0.1 * into, (CAP - length) / 2)         # still within Chris's twelve minutes
        lo, hi = at + into - room, at + into + length + room
    return {"hls": url, "start_s": max(0.0, lo), "end_s": hi, "event": event["id"],
            "page": "%s/Harmony/en/PowerBrowser/PowerBrowserV2/%s/-1/%s" % (SITES[house], day.strftime("%Y%m%d"),
                                                                           event["id"])}


GET = Polite()                  # one for the clip lane, so lookups and segments share the 5 s gap
