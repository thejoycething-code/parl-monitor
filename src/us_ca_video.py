"""The California Senate's and Assembly's floor sessions, for the clip lane.

Chris, 6 December 2026 (07:11): "Try and solve for all these now: * US Senate floor and about 13 state chambers".
Each house posts every floor session whole at a fixed address, with the CART captioner's WebVTT beside it:
vod.senate.ca.gov/videos/YYYY/YYYYMMDD_Floor.mp4 (and .vtt), and vod.assembly.ca.gov the same (checked 6
December 2026: neither host has a robots.txt of its own; the Assembly's redirects to www.assembly.ca.gov's,
which names no agent; a day with no session answers 302). The captions are upper case and carry the chair's
recognition ("SENATOR LAIRD, YOU ARE RECOGNIZED.", "PELLERIN, YOU ARE RECOGNIZED.", "SB 1423. SENATOR LAIRD.
THANK YOU, MR. PRESIDENT."), so a member's turn runs from the recognition to the next one. Only the captions
are read whole (archived to data/raw/us-ca); the video is cut by byte ranges from the stretch found.
"""

import difflib
import os
import re
import unicodedata

HOSTS = {"us-ca-sen": "https://vod.senate.ca.gov/videos/%d/%s_Floor.%s",
         "us-ca-asm": "https://vod.assembly.ca.gov/videos/%d/%s_Floor.%s"}
RAW = os.path.join("data", "raw", "us-ca")
LONGEST = 900.0
LEAD = 1.0
LAG = 4.0           # the captioner runs about 4 s behind the sound (measured 6 December 2026 on both houses'
                    # 28 August sessions: "Thank you" heard at 4036.3 s and 3245.7 s, captioned at 4040 s and 3249.5 s)
# the chair taking the floor back, or the business moving on
BACK = re.compile(r"^(SECRETARY|CLERK|ROLL|SEEING|FURTHER|ANY|DEBATE|DISCUSSION|AYE|SENATOR|ASSEMBLY|ASSEMBLYMEMBER)$")


def _get(url):
    from src import es_video
    return es_video._get(url)


def url(cc, day, ext):
    return HOSTS[cc] % (day.year, day.strftime("%Y%m%d"), ext)


def _secs(stamp):
    h, m, s = stamp.split(":") if stamp.count(":") == 2 else ("0",) + tuple(stamp.split(":"))
    return int(h) * 3600 + int(m) * 60 + float(s)


def words(vtt):
    """WebVTT text -> [(seconds, WORD)], each cue's words spread evenly over the cue."""
    out = []
    for m in re.finditer(r"([\d:.]+)\s+-->\s+([\d:.]+)[^\n]*\n(.*?)(?:\n\s*\n|\Z)", vtt, re.S):
        a, b = _secs(m.group(1)), _secs(m.group(2))
        ws = m.group(3).split()
        for k, w in enumerate(ws):
            out.append((round(a + (b - a) * k / max(1, len(ws)), 2), w))
    return out


def _bare(word):
    t = unicodedata.normalize("NFKD", word or "")
    return re.sub(r"[^A-Z'-]", "", "".join(c for c in t if not unicodedata.combining(c)).upper())


def recognitions(ws):
    """[(index of the first word of the speech, (surname words heard), index of the chair's first word)]: every
    member given the floor ("ASSEMBLY MEMBER PELLERIN, YOU ARE RECOGNIZED.", "SENATOR LAIRD THANK YOU, MR.
    PRESIDENT.")."""
    out = []
    bare = [_bare(w) for _t, w in ws]
    titles = ("SENATOR", "ASSEMBLYMEMBER", "ASSEMBLY", "MEMBER", "MR", "MS", "MRS", "DOCTOR", "DR", "")
    for i, w in enumerate(bare):
        if w == "RECOGNIZED" and bare[i - 2:i] == ["YOU", "ARE"]:
            k, name = i - 3, []
            while k >= 0 and len(name) < 3 and bare[k] not in titles and not ws[k][1].endswith((".", "?")):
                name.insert(0, bare[k])
                k -= 1
            while k >= 0 and bare[k] in titles and bare[k] and not ws[k][1].endswith((".", "?")):
                k -= 1
            if name:
                out.append((i + 1, tuple(name), k + 1))
        elif w == "SENATOR" and i + 3 < len(bare) and bare[i + 2] == "THANK" and bare[i + 3] == "YOU":
            out.append((i + 2, (bare[i + 1],), i))
    return out


def same(heard, want):
    """The surname the captioner wrote is the one asked for, allowing a letter's slip ("DIMAIO" for DeMaio)."""
    a, b = "".join(heard[-1:]).replace("-", ""), "".join(want[-1:]).replace("-", "")
    if a == b or " ".join(heard) in " ".join(want):
        return True
    return len(b) >= 5 and difflib.SequenceMatcher(None, a, b).ratio() >= 0.8


def turns(ws, name):
    """The member's turns -> [(start_s, end_s)], from the word after their recognition to the next member's
    recognition or the chair taking the floor back (at least 30 words in), at most LONGEST seconds."""
    want = [_bare(w) for w in (name or "").split() if _bare(w)]
    if not want:
        return []
    rec = recognitions(ws)
    out = []
    for n, (i, heard, _chair) in enumerate(rec):
        if not same(heard, want):
            continue
        stop = rec[n + 1][2] if n + 1 < len(rec) else len(ws)
        for j in range(i + 30, min(stop, len(ws))):
            if BACK.match(_bare(ws[j][1])) and ws[j - 1][1].endswith((".", "?")):
                stop = j
                break
        a = ws[i][0] - LAG - LEAD
        b = ws[min(stop, len(ws)) - 1][0] - LAG + 1.5
        out.append((max(0.0, a), min(b, a + LONGEST)))
    return out


def captions(cc, day, get=_get):
    """The session's captions (archived), or None when the house didn't sit that day."""
    path = os.path.join(RAW, day.isoformat(), "%s.vtt" % cc)
    if not os.path.exists(path):
        try:
            body = get(url(cc, day, "vtt"))
        except OSError:
            return None
        text = body.decode("utf-8-sig", "replace")
        if "WEBVTT" not in text[:20]:
            return None
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def find(cc, day, name, get=_get):
    """-> {"mp4", "turns": [(start, end)], "sat": bool}."""
    vtt = captions(cc, day, get)
    if vtt is None:
        return {"mp4": url(cc, day, "mp4"), "turns": [], "sat": False}
    return {"mp4": url(cc, day, "mp4"), "turns": turns(words(vtt), name), "sat": True}
