"""Speeches in US chambers whose chair calls members by place, not name (11 December 2026, from sittings heard):

  * Missouri's House: "Further discussion. Lady from Jackson, for what purpose do you rise?"
  * West Virginia's Senate: "Senator from Lewis. Thank you, Mr. President."; "Junior senator from the 15th."
  * Wisconsin's two houses: "Senator from the 32nd. Well, thank you, Madam President."; "Representative from the 61st."
  * Idaho's House: "Good lady from 18. Thank you, Mr. Speaker."; "Gentleman 22. Mr. Speaker, ..."

Idaho's Senate is here too, though its chair gives names ("Senator Cook, you have the floor"): the roster settles the
ones misheard ("Senator Anthony" is Anthon), and a vote being called or explained ends a turn.

North Carolina's House gives both: "For what purpose does the lady from Wake, Representative Crawford, arise?" A name
misheard ("the gentleman from Chatham, represent the briefs for ice": Reives) is settled by the county.

config/us_places.json (tools/us_places.py) says who answers to each place on a day. A call that fits one member is
theirs. One that fits several ("lady from Jackson": ten or so) is never guessed at: the times of those turns are
given instead, for the one wanted to be sent back.

    turns(words, "us-wv-sen", "Patrick Martin", date) -> (theirs [(lo, hi)], perhaps theirs [(lo, hi)])
"""

import difflib
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLACES = os.path.join(ROOT, "config", "us_places.json")
HOUSES = {"us-mo-house", "us-wv-sen", "us-id-house", "us-id-sen", "us-wi-sen", "us-wi-asm", "us-wi-house",
          "us-nc-house"}
ROSTER = {"us-wi-house": "us-wi-asm"}       # the Assembly, asked for as "the House"
LONGEST, OPEN_END, OPENS = 1800, 600, 14

ORDINALS = {w: i + 1 for i, w in enumerate(
    "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth "
    "fifteenth sixteenth seventeenth".split())}
# as the sound is heard: "gentleman 22" comes out "jump 22", "John 14", "June 22", "job 15"
MAN = {"gentleman", "gentlemen", "jentleman", "gentle", "german", "jump", "john", "joan", "june", "job", "joe"}
WOMAN = {"lady", "ladies", "gentlewoman", "gentlelady", "late"}
ENDS = (("further", "discussion"), ("further", "debate"), ("all", "those", "in", "favor"))
ENDS_ID_SEN = ENDS + (("call", "the", "roll"), ("votes", "aye"), ("votes", "yes"), ("votes", "no"), ("votes", "nay"),
                      ("60", "seconds", "60"), ("sixty", "seconds", "sixty"))
NAMED = {"debate", "recognized", "floor"}   # what Idaho's President says after a senator's name
ADDRESS = ("mr speaker", "madam speaker", "mr president", "madam president", "thank you speaker")


ENDS_NC = ENDS + (("further", "debate"), ("discussion", "or", "debate"), ("question", "before", "the", "house"),
                  ("all", "in", "favor"))


def _t(words, k):
    return re.sub(r"[^a-z0-9]", "", words[k][1].lower()) if 0 <= k < len(words) else ""


def members(cc, day, path=PLACES):
    """Everyone sitting on the day."""
    with open(path, encoding="utf-8") as fh:
        rows = json.load(fh).get(ROSTER.get(cc, cc)) or []
    day = day.isoformat() if hasattr(day, "isoformat") else day
    return [r for r in rows if r["from"] <= day and (not r["until"] or r["until"] > day)]


def _number(word):
    m = re.match(r"(\d{1,2})(st|nd|rd|th)?$", word)
    return m.group(1) if m else str(ORDINALS[word]) if word in ORDINALS else None


def _opens(words, k, n=OPENS):
    """The member addresses the chair within a few words of k."""
    said = " ".join(_t(words, j) for j in range(k, min(k + n, len(words))))
    return any(a in said for a in ADDRESS) or "thank you mr" in said


def _place(words, k):
    """The places word k may begin, longest first: "St. Louis County, for" -> ["st louis", "st"]."""
    out = []
    for n in (3, 2, 1):
        got = re.sub(r" county\b.*", "", " ".join(_t(words, j) for j in range(k, k + n) if _t(words, j)))
        if got and got not in out:
            out.append(got)
    return out


def calls(words, cc):
    """[(word the call starts at, word after it, {title, rank, place, seat, named})] of each time the floor is given."""
    out = []
    for i in range(len(words)):
        w = _t(words, i)
        title = "m" if w in MAN else "f" if w in WOMAN else ""
        if cc == "us-id-house":
            k = i + 2 if _t(words, i + 1) == "from" else i + 1
            if title and _number(_t(words, k)) and _opens(words, k + 1):
                out.append((i, k + 1, {"title": title, "seat": _number(_t(words, k))}))
            continue
        if cc == "us-id-sen":
            if w == "senator" and "thank" not in (_t(words, i - 1), _t(words, i - 2)) and _t(words, i - 1) != "this":
                n = 2 if _t(words, i + 1) in ("den", "van", "ward") else 1
                after = [_t(words, j) for j in range(i + 1 + n, i + 7 + n)]
                if NAMED & set(after) or _opens(words, i + 1 + n, 5):
                    out.append((i, i + 1 + n, {"named": "".join(_t(words, j) for j in range(i + 1, i + 1 + n))}))
            continue
        if cc == "us-nc-house":
            got = _nc_call(words, i, title)
            if got:
                out.append(got)
            continue
        if _t(words, i + 1) != "from":
            continue
        k = i + 3 if _t(words, i + 2) == "the" else i + 2
        if cc == "us-wv-sen" and w == "senator":
            rank = _t(words, i - 1) if _t(words, i - 1) in ("junior", "senior") else ""
            if _opens(words, k + 1, 6):
                out.append((i, k + 1, {"rank": rank, "seat": _number(_t(words, k)), "place": _place(words, k)[-1]}))
        elif cc.startswith("us-wi-") and w == ("senator" if cc == "us-wi-sen" else "representative"):
            opens = _opens(words, k + 1, 6) or (_t(words, k + 1), _t(words, k + 2)) == ("thank", "you")
            if _number(_t(words, k)) and opens:
                out.append((i, k + 1, {"seat": _number(_t(words, k))}))
        elif cc == "us-mo-house" and title:
            near = {_t(words, j) for j in range(i - 3, i)}
            asked = {_t(words, j) for j in range(k + 1, k + 9)}
            if "discussion" in near or {"rise"} & asked and {"purpose", "purposes", "approach", "year"} & asked:
                out.append((i, k + 1, {"title": title, "place": _place(words, k),
                                       "named": [_t(words, j) for j in range(k + 1, k + 5)]}))
    return out


def _nc_call(words, i, title):
    """North Carolina's: the place and the name, with "purpose" just before or "recognized" just after."""
    if not title or _t(words, i + 1) != "from":
        return None
    n = next((k for k in range(i + 3, i + 7) if _t(words, k).startswith("represent") or _t(words, k) == "perhaps"), None)
    asked = {_t(words, j) for j in range(i - 6, i)}
    if n is None or not ({"purpose", "purposes"} & asked or
                         any(_t(words, j).startswith("recogni") for j in range(n + 2, n + 7))):
        return None
    k = n + 2 if _t(words, n + 1) == "the" else n + 1
    start = next((j for j in range(k + 1, min(k + 40, len(words))) if _t(words, j) == "thank"
                  and _t(words, j + 1) == "you"), k + 1)      # past "to debate the motion. The lady is recognized"
    return i, start, {"title": title, "place": ["".join(_t(words, j) for j in range(i + 2, e)) for e in range(i + 3, n + 1)],
                      "named": [_t(words, j) for j in range(k, k + 3)]}


def _near(a, b):
    return difflib.SequenceMatcher(None, a, b).ratio()


def _who_nc(call, roster):
    heard = ["".join(call["named"][:n]) for n in (1, 2, 3)]
    got = {}
    for r in roster:
        if call["title"] and r["title"] and r["title"] != call["title"]:
            continue
        last = {_surname(r["name"]), _whole_surname(r["name"])} if re.search(r"-| (van|von|de|del|la) ", r["name"], re.I) \
            else {_surname(r["name"])}
        name = max(_near(h, s) for h in heard for s in last)
        place = max([_near(p.replace("county", ""), q.replace(" ", "")) for p in call["place"] for q in _places_of(r)] or [0])
        if name >= 0.8 or name >= 0.6 and place >= 0.8:
            first = _t([(0, w) for w in r["name"].split()], 0)
            got[r["name"]] = name + (0.3 if place >= 0.8 else 0) + (0.2 if first == call["named"][0] else 0)
    best = max(got.values(), default=0)
    return [r for r in roster if got.get(r["name"], -1) >= best - 0.08]


def _like(a, b):
    return a == b or difflib.SequenceMatcher(None, a, b).ratio() >= 0.85


def _places_of(row):
    return [re.sub(r"[^a-z ]", "", p.lower()) for p in row.get("places") or []]


def who(cc, call, roster):
    """The members a call fits."""
    if cc == "us-nc-house":
        return _who_nc(call, roster)
    if cc == "us-id-house" or cc.startswith("us-wi-"):
        got = [r for r in roster if re.sub(r"\D", "", r["seat"]) == call["seat"]]
    elif cc == "us-id-sen":
        near = {r["name"]: difflib.SequenceMatcher(None, _whole_surname(r["name"]), call["named"]).ratio() for r in roster}
        best = max(near.values(), default=0)
        got = [r for r in roster if best >= 0.8 and near[r["name"]] >= best - 0.05]
    elif cc == "us-wv-sen":
        got = [r for r in roster if r["seat"] == call["seat"]] if call["seat"] else \
              [r for r in roster if any(_like(call["place"], p) for p in _places_of(r))]
        if call["rank"] and len({r["since"] for r in got}) == len(got) == 2:
            got = [(min if call["rank"] == "senior" else max)(got, key=lambda r: r["since"])]
    else:
        known = {p for r in roster for p in _places_of(r)}
        place = next((p for p in call["place"] if p in known),
                     next((k for p in call["place"] for k in sorted(known) if len(p) > 4 and _like(p, k)), None))
        got = [r for r in roster if place in _places_of(r)] if place else []
        # "Lady from Jefferson, Williams District"
        near = [r for r in got if "district" in call["named"] and _surname(r["name"]) in call["named"]]
        got = near or got
    title = call.get("title")
    return [r for r in got if not title or not r["title"] or r["title"] == title]


def _surname(name):
    from src import es_video as ev
    return re.sub(r"[^a-z]", "", ev.fold(re.sub(r",? (jr|sr|ii|iii)\.?$", "", name, flags=re.I)).split()[-1])


def _whole_surname(name):
    """"Lori Den Hartog" -> "denhartog"; "Janie Ward-Engelking" -> "wardengelking"."""
    parts = name.replace("-", " ").split()
    return _surname(name) if len(parts) < 3 else re.sub(r"[^a-z]", "", "".join(parts[1:]).lower())


def find(roster, name):
    """The one member the name (or the surname alone) fits, or None."""
    from src import esr_members as esm
    want = esm.match_party([(r["name"], r["name"]) for r in roster], name)
    if not want and len(name.split()) == 1:
        rows = [r for r in roster if _surname(r["name"]) == _surname(name)]
        return rows[0] if len(rows) == 1 else None
    return next((r for r in roster if r["name"] == want), None)


def turns(words, cc, member, day, roster=None):
    """(the member's turns, turns that may be theirs or another's)."""
    roster = members(cc, day) if roster is None else roster
    got = calls(words, cc)
    ends = [k for k in range(len(words)) for e in (
        ENDS_ID_SEN if cc == "us-id-sen" else ENDS_NC if cc == "us-nc-house" else ENDS) if all(_t(words, k + j) == w for j, w in enumerate(e))]
    sure, perhaps = [], []
    for n, (_i, after, call) in enumerate(got):
        fits = who(cc, call, roster)
        if not any(r["name"] == member["name"] for r in fits):
            continue
        start = words[min(after, len(words) - 1)][0]
        stops = [words[k][0] for k in ends if k > after + 3] + ([words[got[n + 1][0]][0]] if n + 1 < len(got) else [])
        hi = min([start + (LONGEST if stops else OPEN_END)] + stops + [words[-1][0]])
        if hi - start > 5:
            (sure if len(fits) == 1 else perhaps).append((start, hi))
    return sure, perhaps
