"""The Grosser Rat of Graubünden's own video (20 December 2026), for the clip lane by name and day.

ris.gr.ch's video pages read a public API (the RIS app's own, on execute-api.eu-central-1.amazonaws.com): each half-day is
a session ("WP_08.12.2026_Vormittag"), whose marks are the minute-takers' (Verbalix) own record of who spoke when: a
"speaker" mark names the member (forename and surname) with the moment they were given the floor, an "affair" mark the item.
The day's recording is one HLS stream per channel ("o-ton" is the room; the others are interpreters), stamped with its
start (#EXT-X-PROGRAM-DATE-TIME), so a turn is a mark's moment less the stream's start, to the next mark. Nothing is heard.
Recorded since August 2026; earlier sessions have minutes only (cdws-staka-gr.gr.ch).
"""

import datetime
import json
import urllib.parse

HOUSES = {"ch-gr": "Grosser Rat des Kantons Graubünden"}
LANG = "de"
API = "https://lckuz7fx48.execute-api.eu-central-1.amazonaws.com/prod"
CDN = "https://d37426bep524i0.cloudfront.net/"
HALVES = ("Vormittag", "Nachmittag", "Abend")
LONGEST = 900.0
MARKS = {}                  # stream url -> [(from, to, "Forename Name", "as printed")]


def _get(url, data=None):
    from src.ars_video import _get as get
    return get(url, data)


def _when(s):
    return datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))


def sessions(day, get=_get):
    """[(session id, "Vormittag")] of the day, morning first."""
    got = json.loads(get("%s/sessions?%s" % (API, urllib.parse.urlencode({"name__like": "WP_%s_%%" % day.strftime("%d.%m.%Y")}))))
    out = []
    for s in got or []:
        half = (s.get("name") or "").rsplit("_", 1)[-1]
        out.append((s["id"], half))
    return sorted(out, key=lambda x: (HALVES.index(x[1]) if x[1] in HALVES else 9, x[0]))


def streams(sid, get=_get):
    """The room's recordings of a session: [(url, start, seconds)]."""
    got = json.loads(get("%s/livestreams?%s" % (API, urllib.parse.urlencode({"sessionId": sid}))))
    return [(CDN + x["s3Key"], _when(x["startTime"]), float(x.get("duration") or 0))
            for x in got or [] if x.get("channel") == "o-ton" and x.get("startTime") and x.get("s3Key")]


def marks(sid, get=_get):
    """[(moment, kind, "Forename Name", "as printed", title)] in order, deleted ones left out."""
    out = []
    for m in json.loads(get("%s/session/%s/marks" % (API, sid))) or []:
        if m.get("deleted") or not m.get("timestamp"):
            continue
        sp = m.get("speaker") or {}
        who = " ".join(w for w in (sp.get("forename"), sp.get("name")) if w)
        title = (m.get("affair") or {}).get("titleDe") or (m.get("affair") or {}).get("title") or m.get("title") or ""
        out.append((_when(m["timestamp"]), m.get("type") or "", who, sp.get("toPrint") or "", title))
    return sorted(out, key=lambda x: x[0])


def sitting(cc, day, get=_get):
    """The day's recordings [(url, seconds, "Vormittag")], each with its turns in MARKS and its words (names and items) where
    file_clips looks for them, so nothing is queued for hearing. A day's afternoon session often has no recording of its own:
    the morning's runs on through it, so every session's marks are laid on whichever recording was running."""
    from src import us_committees as uc
    halves = sessions(day, get)
    got, rec, half_of = [], {}, {}
    for sid, half in halves:
        got += marks(sid, get)
        for url, start, secs in streams(sid, get):
            rec.setdefault(url, (start, secs))
            half_of.setdefault(url, half)
    got.sort(key=lambda m: m[0])
    out = []
    for url, (start, secs) in sorted(rec.items(), key=lambda r: r[1][0]):
        at = lambda t: (t - start).total_seconds()
        mine = [m for m in got if 0 <= at(m[0]) <= (secs or 86400)]
        if not mine:
            continue
        turns, words = MARKS.setdefault(url, []), uc.CAPTIONED.setdefault(url, [])
        del turns[:], words[:]
        for i, (t, kind, who, printed, title) in enumerate(mine):
            nxt = at(mine[i + 1][0]) if i + 1 < len(mine) else min(at(t) + LONGEST, secs or at(t) + LONGEST)
            if kind == "speaker" and who:
                turns.append((at(t), nxt, who, printed))
            said = (printed or who) if kind == "speaker" else title
            words += [(at(t), w) for w in (said or "").split()]
        out.append((url, secs, half_of[url]))
    return out


def key(cc, day, n):
    return "%s-%s-%d" % (cc, day.isoformat(), n)


def turns(words, name, url=""):
    """[(from, to, "")]: the member's turns by the minute-takers' marks. A surname alone matches any member of that name; a
    forename given must match too."""
    from src import latam_turns as lt
    want = lt.tokens(name)
    if not want:
        return []
    out = []
    for lo, hi, who, _printed in MARKS.get(url, ()):
        have = lt.tokens(who)
        if not have or lt.near(want[-1], have[-1]) < lt.NEAR:
            continue
        if len(want) > 1 and len(have) > 1 and lt.near(want[0], have[0]) < lt.NEAR:
            continue
        hi = min(hi, lo + LONGEST)
        if hi - lo > 5:
            out.append((lo, hi, who))
    names = {w for _lo, _hi, w in out}
    sure = len(names) == 1 and lt.tokens(next(iter(names)))[-1] == want[-1]
    return [(lo, hi, "" if sure else who) for lo, hi, who in out]     # a near name, or two members of it: say whose


def members(day, get=_get):
    """The names the marks give on a day, for a near miss."""
    names = set()
    for sid, _half in sessions(day, get):
        names |= {m[2] for m in marks(sid, get) if m[1] == "speaker" and m[2]}
    return sorted(names)

