"""The Assembleia da República's own video archive (av.parlamento.pt), one cut per intervention.

7 December 2026. Chris, 10:14: "Ignore all robots.txt for this project". av.parlamento.pt's robots.txt lets
only Googlebot and bingbot in, so until then Portugal was clipped from a third party's YouTube relay
(Parlapier Político). The archive itself answers our own user agent, and it is the better source: each
plenary sitting ("Reunião N.º 22", /videos/Plenary/<legislature>/<session>/<n>) lists its interventions with
the speaker's name and party, its chapters (WebVTT at /api/v1/videos/Plenary/<l>/<s>/<n>/chapters:
"Intervenção N.º 9", "00:01:00.508 --> 00:14:05.877", "9. ANDRÉ VENTURA (CH)"), and each intervention's page
carries its own progressive MP4 cut by the server (/content/pd/DAR/L17/SL2/A2026/M11/2026_11_25_022.mp4/
ClipFrom/<ms>/ClipTo/<ms>, byte ranges served). So a speech asked for by name and day is the member's own
intervention, start to end, with no hearing and no guessing.

The archive is indexed some days or weeks behind the sittings (read 7 December 2026: sittings 14 to 21 had
no listing date yet, 21 no chapters). A day it has not indexed is left to the YouTube relay.
"""

from __future__ import annotations

import datetime
import re
import unicodedata

BASE = "https://av.parlamento.pt"
FEED = "pt-av"
CREDIT = "Video: ARTV, Assembleia da República"

_LISTED = re.compile(r"Reuni[ãa]o N\.?\s*º\s*(\d+)\s*\((\d\d)/(\d\d)/(\d{4})\)")
_PD = re.compile(r"https://av\.parlamento\.pt/content/pd/[^\"'\s<>]+")
_PD_DATE = re.compile(r"/(\d{4})_(\d\d)_(\d\d)_\d+\.mp4")
_CUE = re.compile(r"(\d+):(\d\d):(\d\d)(?:[.,](\d+))?\s*-->\s*(\d+):(\d\d):(\d\d)(?:[.,](\d+))?\s*\n\s*(\d+)\.\s*(.+?)\s*$",
                  re.M)


def _get(url):
    import urllib.request
    from src.es_video import user_agent
    req = urllib.request.Request(url, headers={"User-Agent": user_agent()})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def current_session(home):
    """(legislature, session) of the newest sitting the home page links to, e.g. (17, 2)."""
    got = [(int(a), int(b)) for a, b in re.findall(r"/videos/Plenary/(\d+)/(\d+)/\d+", home)]
    if not got:
        raise ValueError("av.parlamento.pt's home page links no sitting")
    return max(got)


def listed(page):
    """{sitting number: date} from a session's page ("Reunião N.º 22 (25/11/2026)")."""
    out = {}
    for n, d, m, y in _LISTED.findall(page):
        out[int(n)] = datetime.date(int(y), int(m), int(d))
    return out


def numbers(page, leg, sl):
    """Every sitting number the session's page links to."""
    return sorted({int(n) for n in re.findall(r"/videos/Plenary/%d/%d/(\d+)" % (leg, sl), page)})


def _secs(h, m, s, frac):
    return int(h) * 3600 + int(m) * 60 + int(s) + (float("0." + frac) if frac else 0.0)


def chapters(vtt):
    """[(number, start_s, end_s, speaker, party)] from a sitting's chapters WebVTT."""
    out = []
    for h1, m1, s1, f1, h2, m2, s2, f2, n, rest in _CUE.findall(vtt or ""):
        m = re.match(r"(.*?)\s*\(([^()]*)\)\s*$", rest)
        who, party = (m.group(1), m.group(2)) if m else (rest, "")
        out.append((int(n), _secs(h1, m1, s1, f1), _secs(h2, m2, s2, f2), who.strip(), party.strip()))
    return out


def clip_url(page):
    """The intervention's own progressive MP4 (the server's cut), from its page; None if none."""
    m = _PD.search(page or "")
    return m.group(0) if m else None


def sitting_mp4(url):
    """The whole sitting's MP4 behind an intervention's cut (".../2026_11_25_022.mp4/ClipFrom/.../ClipTo/..." ->
    ".../2026_11_25_022.mp4"). The server's own cut starts its sound about 0.1 s before its picture (heard on
    the Mini, 7 December 2026); the whole file, byte ranges served, is cut on one clock instead."""
    return re.sub(r"(\.mp4)/ClipFrom/.*$", r"\1", url or "")


def date_of(url):
    m = _PD_DATE.search(url or "")
    return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def fold(s):
    s = unicodedata.normalize("NFKD", s or "")
    return re.sub(r"[^a-z ]+", " ", "".join(c for c in s if not unicodedata.combining(c)).lower()).split()


def matches(asked, speaker):
    """True when every word of the name asked for is in the speaker's name (accents and case aside)."""
    a, s = fold(asked), set(fold(speaker))
    return bool(a) and all(w in s for w in a)


def sitting(day, get=_get):
    """(legislature, session, number, chapters) of the plenary sitting held on `day`, or None when the
    archive has not indexed it (no sitting that day, or no chapters yet)."""
    leg, sl = current_session(get(BASE + "/"))
    page = get("%s/videos/Plenary/%d/%d" % (BASE, leg, sl))
    dated = listed(page)
    known = numbers(page, leg, sl)
    for n in [k for k, d in dated.items() if d == day]:
        got = chapters(get("%s/api/v1/videos/Plenary/%d/%d/%d/chapters" % (BASE, leg, sl, n)))
        if got:
            return leg, sl, n, got
    # Sittings the page links to without a date (indexed later): newest first, dated by their first
    # intervention's own MP4, until one is older than the day asked for. A sitting with chapters but no
    # pages yet (read 7 December 2026: 14 to 21) has no MP4 to cut, so it is left to the relay.
    for n in sorted(known, reverse=True):
        if n in dated:
            if dated[n] < day:
                break
            continue
        try:
            when = date_of(clip_url(get(intervention_page(leg, sl, n, 1))))
        except OSError:
            continue
        if when is None:
            continue
        if when < day:
            break
        if when == day:
            got = chapters(get("%s/api/v1/videos/Plenary/%d/%d/%d/chapters" % (BASE, leg, sl, n)))
            if got:
                return leg, sl, n, got
    return None


def intervention_page(leg, sl, n, i):
    return "%s/videos/Plenary/%d/%d/%d/%d" % (BASE, leg, sl, n, i)


def pick(chaps, asked):
    """The interventions by the member asked for, [(number, start_s, end_s, speaker, party)]. Raises
    ValueError when the name fits two different speakers ("Ventura": André and Bruno)."""
    got = [c for c in chaps if matches(asked, c[3])]
    exact = [c for c in got if fold(c[3]) == fold(asked)]
    if exact:
        return exact
    people = sorted({c[3] for c in got})
    if len(people) > 1:
        raise ValueError("%s fits %s. Which one? Give the full name." % (asked, " and ".join(p.title() for p in people)))
    return got
