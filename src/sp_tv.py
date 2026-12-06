"""Holyrood's chamber video for clips by name: Scottish Parliament TV, 5 December 2026.

Chris, 5 December 2026: "Keep going on all legislatures in all countries we
operate. That includes Holyrood and the Senedd." Scotland was an attached-file
route (Chris, 4 December: trim-only, verbatim captions, no logos, the
Parliament's own end card). This finds the speech itself, so a request by name
and day needs no file.

Two open sources, read with the CitizenGO user agent:

    data.parliament.scot/api/orsplenarymeeting?year=Y
        the Official Report, one row per contribution: Person (ID, party,
        constituency), ItemOfBusiness.Heading, Detail.EditedText. Draft rows
        appear within a day. Time.Start is the meeting's start for every row,
        so it places a speech in an item, not in the video.
    www.scottishparliament.tv (no robots.txt)
        /archive?DateFrom=dd/mm/yyyy&DateTo=...   the day's items, one video each
                                                   ("general-questions-part-1-november-26-2026")
        /meeting/<slug>                           carries "eventId" for the player
        /Player/PlaybackModel/<eventId>           JSON: eventTitle, eventDescription (the
                                                   questions and who asks them),
                                                   hlsStreamUrl, audioOnlyHlsStreamUrl

So: the member's longest contribution that day in the Official Report, its
item matched to the day's videos by the item's heading, its rough place in the
item from its place in the item's text, then low-resolution sound heard in
twenty-minute stretches outward from there with a fast model until its
opening words are found. Only the speech itself is then fetched at full size.
Committees (6 December 2026, the coordinator's relay of Chris's "try to solve every remaining gap"): the
committees' Official Report (api/orscommitteemeeting, the same rows with Committee.Name) and their meetings on
the same site ("health-care-and-sport-committee-december-2-2026"), one video a meeting. A member who did not
speak in the chamber that day is looked for in the committees; the speech is placed in the whole meeting.
"""

import datetime
import json
import os
import re
import subprocess
import time
import urllib.parse
import urllib.request

OR_URL = "https://data.parliament.scot/api/orsplenarymeeting?year={0}"
COMMITTEE_URL = "https://data.parliament.scot/api/orscommitteemeeting?year={0}"
TV = "https://www.scottishparliament.tv"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "data", "cache")
OR_FRESH = 3 * 3600             # the year's report is reread at most every three hours
STRETCH = 20 * 60.0             # heard at a time when looking for the speech's opening
LOCATE_MODEL = "tiny"
CAP = 15 * 60.0                 # never more than fifteen minutes fetched at full size
WORDS_PER_S = 2.3               # Holyrood speaking pace, for the length of the fetch
STOP = {"the", "of", "for", "and", "a", "in", "on", "to", "time", "part", "bsl", "debate", "scottish",
        "government", "members", "business", "statement", "ministerial", "s"}


def user_agent():
    from src import http
    return http.USER_AGENT_TEMPLATE.format(contact=http.DEFAULT_CONTACT)


def _get(url, timeout=240):
    req = urllib.request.Request(url, headers={"User-Agent": user_agent()})
    with urllib.request.urlopen(req, timeout=timeout) as fh:
        return fh.read()


def official_report(year, get=_get, cache=CACHE, now=time.time, committees=False):
    """The year's plenary (or committees') Official Report rows, cached for three hours."""
    path = os.path.join(cache, "sp-or-%s%d.json" % ("committees-" if committees else "", year))
    if not (os.path.exists(path) and now() - os.path.getmtime(path) < OR_FRESH):
        body = get((COMMITTEE_URL if committees else OR_URL).format(year))
        os.makedirs(cache, exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "wb") as fh:
            fh.write(body)
        os.replace(tmp, path)
    with open(path, "rb") as fh:
        return json.loads(fh.read().decode("utf-8"))


def text_of(row):
    t = ((row.get("Detail") or {}).get("EditedText") or "")
    return " ".join(re.sub(r"<[^>]+>", " ", t).split())


def day_rows(rows, day):
    """The day's contributions in the order they were made."""
    got = [r for r in rows if ((r.get("Time") or {}).get("Start") or "").startswith(day.isoformat())]
    return sorted(got, key=lambda r: ((r.get("Meeting") or {}).get("ID") or 0,
                                      (r.get("Detail") or {}).get("ContributionDisplayOrder") or 0))


def heading(row):
    return ((row.get("ItemOfBusiness") or {}).get("Heading") or "").strip()


def committee(row):
    return ((row.get("Committee") or {}).get("Name") or "").strip()


def meeting(row):
    return (row.get("Meeting") or {}).get("ID")


def contribution(rows, person_id, whole_meeting=False):
    """The member's longest contribution of the day -> (row, fraction of the way through its item, or through
    the whole meeting for a committee's), or None."""
    mine = [r for r in rows if str((r.get("Person") or {}).get("ID")) == str(person_id) and text_of(r)]
    if not mine:
        return None
    best = max(mine, key=lambda r: len(text_of(r)))
    item = [r for r in rows if (meeting(r) == meeting(best) if whole_meeting else heading(r) == heading(best))]
    total = sum(len(text_of(r)) for r in item) or 1
    done = 0
    for r in item:
        if r is best:
            break
        done += len(text_of(r))
    return best, done / total


def words(text):
    """Comparable words of a heading or a slug: lower case, no apostrophes, no plural s."""
    t = re.sub(r"[’'`]", "", (text or "").lower())
    out = set()
    for w in re.findall(r"[a-z0-9]+", t):
        if re.fullmatch(r"\d+|january|february|march|april|may|june|july|august|september|october|november|"
                        r"december", w):
            continue
        w = w[:-1] if len(w) > 3 and w.endswith("s") else w
        if w not in STOP:
            out.add(w)
    return out


def items(day, get=_get):
    """The day's videos on Scottish Parliament TV, BSL versions left out -> [slug, ...]."""
    stamp = day.strftime("%d/%m/%Y")
    seen = []
    for page in range(1, 6):
        q = urllib.parse.urlencode({"DateFrom": stamp, "DateTo": stamp, "Page": page})
        html = get("%s/archive?%s" % (TV, q), 60).decode("utf-8", "replace")
        new = [s for s in re.findall(r'href="/meeting/([^"?#]+)"', html) if s not in seen]
        if not new:
            break
        seen += new
    return [s for s in seen if "-bsl-" not in s and not s.endswith("-bsl")]


def ranked(head, slugs):
    """The day's videos most like the item's heading first; those sharing no word left out."""
    want = words(head)
    scored = [(len(want & words(s)), -i, s) for i, s in enumerate(slugs)]
    return [s for n, _i, s in sorted(scored, reverse=True) if n]


def model(slug, get=_get):
    """A video's player model: eventTitle, eventDescription, hlsStreamUrl, audioOnlyHlsStreamUrl."""
    html = get("%s/meeting/%s" % (TV, slug), 60).decode("utf-8", "replace")
    m = re.search(r'"eventId"\s*:\s*"([0-9a-f-]{36})"', html)
    if not m:
        return None
    return json.loads(get("%s/Player/PlaybackModel/%s" % (TV, m.group(1)), 60).decode("utf-8"))


def duration(url, ffmpeg):
    """Seconds in a stream, from ffmpeg's own header line."""
    got = subprocess.run([ffmpeg, "-hide_banner", "-user_agent", user_agent(), "-i", url], capture_output=True,
                         text=True, stdin=subprocess.DEVNULL, timeout=120)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", got.stderr or "")
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else None


def cut_stretch(url, lo, hi, out_path, ffmpeg, audio_only=False):
    """Write [lo, hi] seconds of the HLS stream to `out_path`: only the segments covering it are read."""
    cmd = [ffmpeg, "-y", "-loglevel", "error", "-user_agent", user_agent(), "-ss", "%.2f" % max(0.0, lo),
           "-i", url, "-t", "%.2f" % (hi - max(0.0, lo))]
    cmd += (["-vn", "-ac", "1", "-ar", "16000"] if audio_only else
            ["-map", "0:v:0", "-map", "0:a:0", "-c", "copy", "-bsf:a", "aac_adtstoasc", "-movflags", "+faststart"])
    subprocess.run(cmd + [out_path], check=True, capture_output=True, stdin=subprocess.DEVNULL, timeout=3600)


def order(estimate, length, stretch=STRETCH):
    """The stretches to hear, the one holding the estimate first, then outward either side."""
    n = max(1, int(-(-length // stretch)))
    first = min(n - 1, int(max(0.0, estimate) // stretch))
    out = [first]
    for k in range(1, n):
        for i in (first + k, first - k):
            if 0 <= i < n:
                out.append(i)
    return [(i * stretch, min(length, (i + 1) * stretch + 30)) for i in out]


def locate(audio_url, length, estimate, speech_text, ffmpeg, workdir, log=None, transcribe=None, cut=None):
    """Seconds into the video where the speech's opening words are heard, or None."""
    from src import alignclip
    transcribe = transcribe or alignclip.transcribe
    cut = cut or cut_stretch
    os.makedirs(workdir, exist_ok=True)
    head = " ".join((speech_text or "").split()[:30])
    for lo, hi in order(estimate, length):
        wav = os.path.join(workdir, "locate-sp-%d.wav" % int(lo))
        cut(audio_url, lo, hi, wav, ffmpeg, audio_only=True)
        heard = transcribe(wav, wav + ".16k.wav", ffmpeg, model_size=LOCATE_MODEL, words_json=wav + ".words.json",
                           log=lambda *_a: None, language="en")
        got = alignclip.align([tuple(w) for w in heard], head, min_ratio=0.5) if heard else None
        if log:
            log("  Scottish Parliament TV: heard %.0f-%.0fs, %s" % (lo, hi, "found at %.0fs" % (lo + got[0])
                                                                     if got else "not found"))
        if got:
            return lo + got[0]
    return None


def speech_seconds(text):
    return min(CAP, len((text or "").split()) / WORDS_PER_S + 45)
