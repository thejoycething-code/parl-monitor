"""The South Carolina Senate's and House's floor sessions, for the clip lane by name and day.

Chris, 6 December 2026 (07:11): "Try and solve for all these now: * US Senate floor and about 13 state chambers".
The Legislative Services Agency lists every recording in a podcast feed per house
(rest.scstatehouse.gov/api/v1/rss/{senate,house}/video: the floor session's item is titled "Senate" or "House",
its enclosure the whole MP4 on video.scstatehouse.gov, its guid carrying key and part) and posts a machine
transcript of each part (rest.scstatehouse.gov/api/v1/transcripts/<key>-<part>, schema
lsa-transcribe/composite@2: entries with start, end, text and a diarized speaker_label). robots.txt
(www.scstatehouse.gov: images, dashboard, votehistory and the like only; rest. and video. answer no file; read
6 December 2026) names no agent.

The chair's recognitions are in the chair's own entries ("Senator from Anderson, Senator Cash is recognized.",
"Senator from Berkeley. Senator Grooms, what purpose do you rise?"), and the diarization keeps the member at the
well as one voice, so a member's turn is the first run of another voice lasting LEAST seconds after the chair
names them, to the chair's next entry. Only the RSS and the transcript are read whole (archived to
data/raw/us-sc); the video is cut by byte ranges from the stretch found.
"""

import collections
import difflib
import json
import os
import re
import unicodedata
from email.utils import parsedate_to_datetime

FEED = "https://rest.scstatehouse.gov/api/v1/rss/%s/video"
TRANSCRIPT = "https://rest.scstatehouse.gov/api/v1/transcripts/%s-%s"
PAGE = "https://www.scstatehouse.gov/video/archives.php?key=%s&part=%s"
HOUSES = {"us-sc-sen": ("senate", "Senate"), "us-sc-house": ("house", "House")}
RAW = os.path.join("data", "raw", "us-sc")
LONGEST = 1200.0
LEAST = 20.0        # a run shorter than this is an answer from the desk ("To be heard on the bill.")
AHEAD = 180.0       # how far past the recognition the speech may begin
LEAD = 1.0
PAD = 1.5
CHAIR_WORDS = re.compile(r"\b(recogni[sz]ed|what purpose|(senator|representative|member|gentleman|lady|"
                         r"gentlewoman) from)\b", re.I)


def _get(url):
    from src import es_video
    return es_video._get(url)


def _archive(day, name, body):
    folder = os.path.join(RAW, day.isoformat())
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, name), "wb") as fh:
        fh.write(body if isinstance(body, bytes) else body.encode())


def sessions(cc, day, get=_get):
    """[{"mp4", "key", "part"}] for the house's floor session that day, parts in order."""
    slug, title = HOUSES[cc]
    body = get(FEED % slug)
    text = body.decode("utf-8", "replace") if isinstance(body, bytes) else body
    out = []
    for item in re.findall(r"<item>(.*?)</item>", text, re.S):
        t = re.search(r"<title>(.*?)</title>", item, re.S)
        if not t or t.group(1).strip() != title:
            continue
        when = re.search(r"<pubDate>(.*?)</pubDate>", item)
        enc = re.search(r'<enclosure url="([^"]+)"', item)
        guid = re.search(r"key=(\d+)&amp;part=(\d+)", item)
        if not (when and enc and guid):
            continue
        if parsedate_to_datetime(when.group(1).strip()).date() != day:
            continue
        out.append({"mp4": enc.group(1), "key": guid.group(1), "part": int(guid.group(2))})
    if out:
        _archive(day, "%s-feed.xml" % slug, text)
    return sorted(out, key=lambda s: s["part"])


def transcript(day, key, part, get=_get):
    body = get(TRANSCRIPT % (key, part))
    _archive(day, "transcript-%s-%s.json" % (key, part), body)
    doc = json.loads(body)
    if not str(doc.get("schema", "")).startswith("lsa-transcribe/"):
        raise ValueError("unexpected transcript schema %r" % doc.get("schema"))
    return doc


def _bare(word):
    t = unicodedata.normalize("NFKD", word or "")
    return re.sub(r"[^A-Z'-]", "", "".join(c for c in t if not unicodedata.combining(c)).upper())


def chair(entries):
    """The label whose entries give the floor most often."""
    c = collections.Counter(e.get("speaker_label") for e in entries if CHAIR_WORDS.search(e.get("text") or ""))
    return c.most_common(1)[0][0] if c else None


TITLES = {"SENATOR", "REPRESENTATIVE", "MR", "MRS", "MS", "DR", "LEADER"}


def _is(w, surname):
    return w == surname or (len(surname) >= 5 and difflib.SequenceMatcher(None, w, surname).ratio() >= 0.85)


def named(text, surname):
    """The chair's entry gives the member the floor: the last member it names by title ("Thank you, Senator from
    Anderson. Senator Cash. Senator from Berkeley. Senator Grooms, what purpose ...": Grooms), or, when it names
    none by title, their surname as a word; a letter's slip allowed."""
    ws = [_bare(x) for x in (text or "").split()]
    titled = _titled(text)
    if titled:
        return _is(titled[-1], surname)
    return any(_is(w, surname) for w in ws)


ROLL = re.compile(r"\b(Mrs?|Ms)\.")


def _floor(e, head):
    """An entry of the member holding the floor: not the chair's, and not the clerk calling the roll."""
    return e.get("speaker_label") != head and len(ROLL.findall(e.get("text") or "")) < 4


def _titled(text):
    ws = [_bare(x) for x in (text or "").split()]
    return [ws[i + 1] for i in range(len(ws) - 1) if ws[i] in TITLES and ws[i + 1] and ws[i + 1] != "FROM"]


def _resumed(entries, i, x, head):
    """The stretch is the member who held the floor before the chair spoke at entries[i], going on (the
    member named asked more minutes for them): the same voice, which had held it LEAST seconds."""
    k = i - 1
    while k >= 0 and not _floor(entries[k], head):
        k -= 1
    if k < 0 or entries[k].get("speaker_label") != x.get("speaker_label"):
        return False
    first = k
    while first - 1 >= 0 and _floor(entries[first - 1], head):
        first -= 1
    return entries[k]["end"] - entries[first]["start"] >= LEAST


def turns(doc, name):
    """The member's turns -> [(start_s, end_s)] in the part's MP4: after the chair gives them the floor, the
    first stretch of entries not the chair's lasting LEAST seconds (the diarization may split one voice into
    several labels, so any label counts), to the chair's next entry. The search stops where the chair gives
    the floor to someone else."""
    want = [_bare(w) for w in (name or "").split() if _bare(w)]
    entries = sorted(doc.get("entries") or [], key=lambda e: e.get("start") or 0)
    head = chair(entries)
    if not want or head is None:
        return []
    surname = want[-1]
    out, i = [], 0
    while i < len(entries):
        e = entries[i]
        if e.get("speaker_label") != head or not named(e.get("text"), surname):
            i += 1
            continue
        j, found = i + 1, None
        while j < len(entries) and entries[j]["start"] - e["end"] <= AHEAD:
            x = entries[j]
            if not _floor(x, head):
                names = _titled(x.get("text"))
                if x.get("speaker_label") == head and CHAIR_WORDS.search(x.get("text") or "") and names \
                        and not _is(names[-1], surname):
                    break
                j += 1
                continue
            k = j
            while k + 1 < len(entries) and _floor(entries[k + 1], head):
                k += 1
            if entries[k]["end"] - x["start"] >= LEAST and not _resumed(entries, i, x, head):
                found = (j, k)
                break
            j = k + 1
        if found:
            a = max(0.0, entries[found[0]]["start"] - LEAD)
            b = entries[found[1]]["end"] + PAD
            if found[1] + 1 < len(entries):
                b = min(b, entries[found[1] + 1]["start"])
            if not out or a > out[-1][1]:
                out.append((a, min(b, a + LONGEST)))
            i = found[1] + 1
        else:
            i += 1
    return out


def find(cc, day, name, get=_get):
    """-> {"sat": bool, "turns": [(start, end, mp4, page)]} over the session's parts (page: the archive's own
    player page for that part)."""
    parts = sessions(cc, day, get)
    found = []
    for p in parts:
        doc = transcript(day, p["key"], p["part"], get)
        found += [(a, b, p["mp4"], PAGE % (p["key"], p["part"])) for a, b in turns(doc, name)]
    return {"sat": bool(parts), "turns": found}
