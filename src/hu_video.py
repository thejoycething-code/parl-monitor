"""The Hungarian National Assembly's plenary video, for the clip lane.

Fair dealing (Chris, 5 December 2026, 11:42: "Clip all under fair dealing: ... Hungary"): config/clip-sources.yaml
`hu`. parlament.hu's own video pages are not read (the CAPTCHA docs/hungary-scope.md records; Chris, 17:36, "Try
and solve ways around ... Hungary (behind a CAPTCHA)"): the Assembly streams every sitting day whole on its own
YouTube channel (@OrszaggyulesELO, the channel parlament.hu/elo-kozvetitesek links to), titled "2026. december
2. - Az Országgyűlés ülésének élő közvetítése", and the Assembly's open data service (felicitas, the anonymous
JSON queries src/hu_felicitas.py reads) gives each day's speeches in order with their lengths in seconds
(felszolalasiIdo), the chair's turns between them included.

The lengths add up to the sitting's clock: a speech starts the sum of those before it after the day's opening.
The chair ends each handover with "Parancsoljon" ("öné a szó"), which YouTube's Hungarian captions carry, so
each speech is matched to its handover by aligning the two sequences, gap against gap (2 December 2026:
51 of 54 speeches matched, the offset drifting 85 s over seven hours; a break or a second video, "Folytatás",
is a longer gap). A speech whose handover the captions missed takes its neighbour's offset. The speech is cut
from just after its handover for its own length. Only the stretch is fetched (src/es_youtube.fetch_stretch).
"""

import datetime
import json
import os
import re
import tempfile
import time
import unicodedata
import urllib.request

CHANNEL = "https://www.youtube.com/@OrszaggyulesELO/streams"
HOUSE = "Országgyűlés"
RAW = os.path.join("data", "raw", "hu-video")
PAUSE = 2.0                     # between felicitas queries (src/hu_felicitas.THROTTLE_S)
LONGEST = 1200
LISTED = 120                    # newest streams looked through: committees stream on the same tab
HONAPOK = ("január", "február", "március", "április", "május", "június", "július", "augusztus", "szeptember",
           "október", "november", "december")
CHAIR = "ülésvezetés"
HANDOVER = re.compile(r"^parancsoljon\W*$")
YOURS = re.compile(r"^(one|oni|onnek)$")          # "öné a szó", as the captions also hear it


def fold(text):
    t = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in t if not unicodedata.combining(c)).lower().replace("-", " ")


def _archive(day, name, body):
    folder = os.path.join(RAW, day.isoformat())
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, name), "wb") as fh:
        fh.write(body)


def _post(query, params, body):
    from src import hu_felicitas as hf
    from src.es_video import user_agent
    req = urllib.request.Request(hf.BASE + query + "?" + params, data=json.dumps(body).encode(), method="POST",
                                 headers={"User-Agent": user_agent(), "Content-Type": "application/json",
                                          "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as fh:
        return fh.read()


def day_speeches(day, post=_post):
    """The day's speeches in order: [{seq, id, name, secs, kinds, day_id}] (felicitas)."""
    from src import hu_felicitas as hf
    raw = post(hf.SPEECHES_QUERY, "page=0&size=400", {"pMultiCiklus": [hf.TERM],
                                                       "pMultiIdoszakEleje": day.isoformat(),
                                                       "pMultiIdoszakVege": day.isoformat()})
    _archive(day, "speeches.json", raw)
    out = []
    for r in hf.rows(json.loads(raw)):
        try:
            secs = int(r.get("felszolalasiIdo") or 0)
        except (TypeError, ValueError):
            secs = 0
        out.append({"seq": r.get("felszolalasSorszama"), "order": r.get("felszolalasSorszamaSorrend"),
                    "id": r.get("felszolalasId"), "name": hf._t(r.get("kepviseloNev")), "secs": secs,
                    "kinds": [hf._t(k.get("esemenyfajtaNeve")) for k in r.get("szerepek") or [] if isinstance(k, dict)],
                    "day_id": r.get("ulesnapId")})
    if all(isinstance(s["order"], (int, float)) for s in out):
        out.sort(key=lambda s: (str(s["day_id"]), s["order"]))
    return out


def speaker(speech_id, day, post=_post, sleep=time.sleep):
    """(name, party) of one speech as felicitas labels it ("Rétvári Bence (KDNP)")."""
    from src import hu_felicitas as hf
    sleep(PAUSE)
    raw = post(hf.SPEECH_QUERY, "page=0&size=20", {"pId": speech_id})
    _archive(day, "speech-%s.json" % speech_id, raw)
    got = hf.parse_speech(json.loads(raw)) or {}
    return got.get("name"), got.get("party")


def chairs(speeches):
    return {s["name"] for s in speeches if any(CHAIR in k for k in s["kinds"])}


def is_member(s, name):
    want = {w for w in fold(name).split() if w not in ("dr.", "dr")}
    got = {w for w in fold(s["name"]).split() if w not in ("dr.", "dr")}
    return bool(want) and (want <= got or len(want & got) >= 2)


def clocked(speeches):
    """The members' speeches (not the chair's) with when each starts on the sitting's clock: [(start, s)]."""
    chair, out, at, day = chairs(speeches), [], 0, None
    for s in speeches:
        if s["day_id"] != day:
            day, at = s["day_id"], 0
        if s["name"] not in chair:
            out.append((at, s))
        at += s["secs"]
    return out


def handovers(words):
    """When the chair gives the floor: "Parancsoljon" (or "öné a szó" without it), in seconds."""
    out = []
    for i, (t, w) in enumerate(words):
        f = fold(w)
        hit = HANDOVER.match(f) or (re.match(r"^szo\W*$", f) and i >= 2 and fold(words[i - 1][1]) == "a"
                                    and YOURS.match(fold(words[i - 2][1])))
        if hit and not (out and t - out[-1] < 8):
            out.append(t)
    return out


SKIP = 20.0                     # cost of a speech whose handover the captions missed, or a stray "Parancsoljon"
BREAK = 60.0                    # cost of a gap longer than the speeches (a break, the stream's own pause)
REACH = 4                       # speeches or handovers passed over at most between two matches


def _gap(d):
    if abs(d) <= BREAK:
        return abs(d)
    return BREAK if d > 0 else None


def align(clock, hands):
    """Each member speech's handover in the video: the monotone matching of the clock's starts to the handovers
    whose gaps agree best (a speech or a handover may go unmatched, at a cost; a longer gap is a break)
    -> {k: seconds}."""
    best = {}                                   # (k, j) -> (cost, back)
    for k in range(len(clock)):
        for j in range(len(hands)):
            here = (k * SKIP + j * SKIP * 0.25, None)          # starting here: earlier ones go unmatched
            for dk in range(1, REACH + 1):
                for dj in range(1, REACH + 1):
                    prev = best.get((k - dk, j - dj))
                    if prev is None:
                        continue
                    g = _gap((hands[j] - hands[j - dj]) - (clock[k][0] - clock[k - dk][0]))
                    if g is None:
                        continue
                    c = prev[0] + g + SKIP * (dk - 1) + SKIP * (dj - 1)
                    if c < here[0]:
                        here = (c, (k - dk, j - dj))
            best[(k, j)] = here
    if not best:
        return {}
    end = min(best, key=lambda kj: best[kj][0] + SKIP * (len(clock) - 1 - kj[0]) + SKIP * 0.25 * (len(hands) - 1 - kj[1]))
    out, at = {}, end
    while at is not None:
        out[at[0]] = hands[at[1]]
        at = best[at][1]
    return out


def date_title(day):
    return "%d. %s %d." % (day.year, HONAPOK[day.month - 1], day.day)


def plenary_videos(day, list_fn=None):
    """[(id, title)] of the day's plenary streams, earliest first."""
    want = date_title(day)
    got = [(i, t) for i, t in (list_fn or listing)() if want in t and re.search(r"Országgyűlés ülés", t)]
    return list(reversed(got))


def listing():
    from src import es_youtube as yt
    text = yt._run(["--flat-playlist", "-I", "1:%d" % LISTED, "--print", "%(id)s\t%(title)s", CHANNEL], lang="hu")
    return [tuple(line.split("\t", 1)) for line in text.splitlines() if "\t" in line]


def captions(video, tag=None):
    """The sitting's captions; when YouTube refuses them (429), the words heard on the Mini, or raises
    heard.Queued while it is being heard."""
    from src import es_youtube as yt
    with tempfile.TemporaryDirectory() as folder:
        try:
            return yt.captions(video, "hu", folder)
        except yt.CaptionsRefused:
            from src import heard as hd
            return hd.words("yt-" + video) or hd.ask("yt-" + video, {"youtube": video, "lang": "hu"},
                                                      "the Országgyűlés's sitting (%s)" % video, tag=tag)


def find(day, name, post=_post, list_fn=None, captions_fn=captions):
    """The member's speeches that day, longest first: [{video, title, from, to, secs, speech_id, seq, kinds}]."""
    speeches = day_speeches(day, post)
    clock = clocked(speeches)
    mine = [k for k, (_at, s) in enumerate(clock) if is_member(s, name)]
    if not mine:
        return []
    out = []
    for video, title in plenary_videos(day, list_fn):
        placed = align(clock, handovers(captions_fn(video)))
        for k in mine:
            at, heard = placed.get(k), True
            if at is None:              # its handover not heard: the offset of the speech before or after it
                near = [j for j in (k - 1, k + 1, k - 2, k + 2) if j in placed]
                if not near:
                    continue
                at, heard = clock[k][0] + placed[near[0]] - clock[near[0]][0], False
            s = clock[k][1]
            lo = at + 1.0
            out.append({"video": video, "title": title, "from": lo, "to": lo + min(s["secs"], LONGEST),
                        "secs": s["secs"], "speech_id": s["id"], "seq": s["seq"], "kinds": s["kinds"],
                        "name": s["name"], "heard": heard})
        mine = [k for k in mine if not any(o["seq"] == clock[k][1]["seq"] for o in out)]
        if not mine:
            break
    return sorted(out, key=lambda o: -o["secs"])


# The Assembly's committees, on the same channel (21 December 2026): "2026. december 17. - A Törvényalkotási Bizottság
# ülése", "... Vizsgálóbizottság ülése". No open data gives their speeches' lengths, so the deputy is found by the
# chair's handover in the captions: "Megadom a szót Héjj Dávid képviselő úr részére" (the name after), "Héjj képviselő
# úr, parancsoljon" (before); the turn runs to the next handover.
ROOM = re.compile(r"\b(committees?|bizotts[aá]g\w*|vizsg[aá]l[oó]bizotts[aá]g\w*)\b", re.I)
AS_ASKED = {"legislative": "torvenyalkotasi", "budget": "koltsegvetesi", "finance": "penzugyi", "inquiry": "vizsgalobizottsag",
            "justice": "igazsagugyi", "foreign": "kulugyi", "defence": "honvedelmi", "defense": "honvedelmi",
            "welfare": "nepjoleti", "culture": "kulturalis", "economy": "gazdasagi", "economic": "gazdasagi",
            "european": "europai", "security": "nemzetbiztonsagi", "agriculture": "mezogazdasagi",
            "immunity": "mentelmi", "education": "oktatasi", "health": "egeszsegugyi"}
COMMON = {"bizottsag", "bizottsagi", "committee", "committees", "hungarian", "hungary", "parliament", "assembly",
          "orszaggyules", "national", "ulese", "elo", "kozvetitese"}
MEMBER = ("kepviselo", "kepviselotars", "kepviselotarsam", "kepviselotarsunk")


def asked(text):
    return bool(ROOM.search(text or ""))


MONTHS = {fold(m) for m in HONAPOK} | {"january", "february", "march", "april", "may", "june", "july", "august",
                                      "september", "october", "november", "december", "clip", "from"}


def _words(text):
    """The words that can name a committee: not the date both a request and every title carry (21 December 2026:
    "december" matched every stream that day)."""
    ws = set(re.findall(r"[a-z]{4,}", fold(text)))
    return (ws | {AS_ASKED[w] for w in ws if w in AS_ASKED}) - COMMON - MONTHS


def committee_videos(day, text="", list_fn=None):
    """[(id, title)] of the day's committee streams, earliest first: those of the committee the request names where
    it names one of them -> (streams, every committee's title that day)."""
    want = date_title(day)
    rows = [(i, t) for i, t in (list_fn or listing)() if want in t and re.search(r"izotts[aá]g", t, re.I)
            and not re.search(r"Országgyűlés ülés", t)]
    rows = list(reversed(rows))
    asked_for = _words(text)
    named = [(i, t) for i, t in rows if asked_for & _words(t)]
    return named or rows, [t for _i, t in rows]


def _plain(words, k):
    return re.sub(r"[^a-z]", "", fold(words[k][1])) if 0 <= k < len(words) else ""


def mark_szot(words, i):
    """A committee chair's handover -> (words back, words ahead) to find the name in, or None."""
    from src import es_youtube as yt
    f = _plain(words, i)
    if f == "szot" and _plain(words, i - 1) == "a" and {"megadom", "adom", "atadom"} & {_plain(words, k) for k in range(i - 3, i)}:
        nxt = words[i + 1][1] if i + 1 < len(words) else ""
        if nxt[:1].isupper() and nxt != ">>" and _plain(words, i + 1) not in ("tessek", "parancsoljon"):
            return (0, yt._to_change(words, i, 8))
        # "Gulyás képviselő úrnak adom meg a szót" (before); a bare "Megadom a szót." names nobody, but ends the turn
        return (8, 0) if any(_plain(words, k).startswith(MEMBER) for k in range(i - 6, i)) else (0, 0)
    if f == "parancsoljon" and any(_plain(words, k).startswith(MEMBER) for k in range(i - 4, i)):
        return (6, 0)
    return None


def committee_find(day, name, text="", list_fn=None, captions_fn=captions):
    """The member's turns in the day's committee streams, longest first: [{video, title, from, to}] -> (turns, the
    day's committees)."""
    from src import es_youtube as yt
    videos, titles = committee_videos(day, text, list_fn)
    names = [name] + ([" ".join(reversed(name.split()))] if len(name.split()) > 1 else [])
    out = []
    for video, title in videos:
        words = captions_fn(video) or []
        for asked_as in names:
            got = yt.turns_en(words, asked_as, marker=mark_szot)
            if got:
                out += [{"video": video, "title": title, "from": a, "to": b} for a, b in got]
                break
    return sorted(out, key=lambda o: o["from"] - o["to"]), titles
