"""Who has the floor in a heard Montana session (14 December 2026).

The chair calls a member by title and name alone and the member starts: "Representative Byrne. Madam Chair, question
for the sponsor?". A mover is called twice ("What is your pleasure, Representative Mercer?" for the motion, then
"Representative Mercer." for the speech). Nobody is called to answer a question: the sponsor just begins "Madam
Chair, Representative, I certainly can", so that greeting ends the questioner's turn, and the chair's own formulas
("The question now arises", "Is there discussion?") end the last speaker's.

Names are heard imperfectly ("Revis" for Reavis, "Teal" for Thiel), so a call goes to the member of the chamber
whose surname is nearest, and the request says how the name was heard when it differs. A faint likeness ("Teal")
counts only when the session also has the member called clearly: "Jillana", heard once, was Gillette and is nearest
to Tilleman.
"""

from __future__ import annotations

import difflib
import re

from src import es_video as ev

TITLES = ("representative", "senator", "rep", "sen", "delegate")     # Maryland's and Virginia's Houses: delegates
NOT_CALLED = {"by", "of", "to", "from", "thank", "thanks", "the", "signed", "good", "and", "with", "my", "as", "for",
              "that", "chair", "speaker", "president", "was", "wasn't", "wasnt", "is", "isn't", "isnt"}     # "sponsored by", "the motion of", "Madam Chair, Representative Sullivan votes no"
OPENERS = {"thank", "thanks", "madam", "mr", "mister", "what", "good", "members", "you"}
NOT_NAMES = {"is", "votes", "vote", "voted", "moves", "has", "was", "will", "would", "can", "could", "are", "if",
             "who", "that", "i", "we", "so", "please", "chair", "just", "does", "do", "did", "and", "from", "for"}
LETTERS = {"jay": "j", "kay": "k", "dee": "d", "bee": "b", "gee": "g", "em": "m", "el": "l", "ess": "s"}
ANSWERS_AFTER = 8.0         # seconds: a greeting sooner than this is the called member's own
PRESENTS_AFTER = 15.0       # "Mr. Chairman, Senator." and a full stop: a witness coming to the microphone to be asked
SILENCE = 20.0              # seconds without a word: a recess
ROLL = {"here", "present", "excused", "excuse", "absent", "aye", "nay", "yes", "no"}
PRESIDING = ("chair", "chairman", "speaker", "president")
SURE, FAIR, ENOUGH = 0.86, 0.69, 0.65


def _w(words, i):
    return re.sub(r"[^a-z']", "", ev.fold(words[i][1])) if 0 <= i < len(words) else ""


def _raw(words, i):
    return words[i][1].strip() if 0 <= i < len(words) else ""


NEVER_CALLED = {"by", "of", "to", "from", "signed", "with", "for"}


def call_at(words, i):
    """(index after the name, [name words]) when word i is the title of a chair's call, else None. After "Thank
    you, Senator" or "Mr. Chair, Senator" it is a call only if the member then starts with their own thanks."""
    prev, raw = _w(words, i - 1), _raw(words, i - 1)[-1:]
    doubtful = raw == "," and prev != "pleasure" or raw not in tuple(".?!,") and prev in NOT_CALLED
    got = None if doubtful and prev in NEVER_CALLED else _named(words, i)
    if got and doubtful and prev in PRESIDING and _raw(words, got[0] - 1)[-1:] == ",":
        return None                     # "Madam Chair, Representative Ortiz, thank you for your changes": spoken to
    return got if got and (not doubtful or _w(words, got[0]) in ("thank", "thanks")) else None


def _named(words, i):
    """(index after the name, [name words]) when word i is a title and a name that stands alone, else None."""
    if _w(words, i) not in TITLES or _raw(words, i)[-1:] in ",;:?!" or (
            _raw(words, i)[-1:] == "." and _w(words, i) not in ("rep", "sen")):
        return None
    name = []
    for k in range(i + 1, min(i + 5, len(words))):
        w = _w(words, k)
        if name and w in OPENERS:
            return k, name
        if not w or w in NOT_NAMES:
            return None
        name.append(w)
        raw = _raw(words, k)
        if raw[-1:] in ".?!" and len(w) > 1:            # "G." is an initial, "Mercer." the end
            return k + 1, name
        if raw[-1:] == ",":
            return (k + 1, name) if _w(words, k + 1) in OPENERS | {"you're", "would", "what"} else None
    return None


def _ends(words, i):
    """The chair's own words, or someone's greeting to a questioner -> "chair" | "answer" | "presents" | None."""
    w = [_w(words, i + k) for k in range(4)]
    if i and words[i][0] - words[i - 1][0] > SILENCE:
        return "chair"
    if w[0] in ("open", "close") and w[1:3] == ["the", "hearing"] or w[:2] in (["seeing", "none"], ["seeing", "no"]) \
            or w[0] == "questions" and w[1:4] == ["from", "the", "committee"]:
        return "chair"                  # committees
    if w[0] == "question" and w[1] in ("now", "has") or w[0] == "has" and w[1] == "closed":
        return "chair"
    if w[0] == "there" and "discussion" in w[1:3] and _w(words, i - 1) == "is":
        return "chair"
    if w[0] == "order" and w[1:3] == ["of", "business"] or w[0] == "without" and w[1] == "objection":
        return "chair"
    if _w(words, i - 1) in PRESIDING or _w(words, i - 1) == "and" and _w(words, i - 2) in PRESIDING:
        at = i + (w[0] == "good")       # "Mr. Chair, good senator, thank you for that question"
        if _w(words, at) in TITLES:
            end = _raw(words, at)[-1:]
            # "Mr. Chair, Senator Vinton, I'm not an expert": an answer if it is Vinton's turn (see turns())
            return "presents" if end == "." else "answer" if end == "," else "named"
    return None


def marks(words):
    """[(index, index the turn starts at, name words or None, kind)] of every handover, in order."""
    out, i = [], 0
    while i < len(words):
        got = call_at(words, i)
        if got and _w(words, got[0]) in ROLL and (_raw(words, got[0])[-1:] == "." or _w(words, got[0] + 1) in TITLES):
            out.append((i, got[0], None, "chair"))          # the roll: "Senator Vinton. Here."
            i = got[0]
            continue
        if got:
            out.append((i, got[0], got[1], "call"))
            i = got[0]
            continue
        if _w(words, i) in ("recognizes", "recognize") and (
                _w(words, i - 1) in ("chair", "will") or _w(words, i - 1) == "and" and _w(words, i + 1) in TITLES):
            # "Chair recognizes Majority leader Fitzpatrick. Thank you"
            end = next((k for k in range(i + 1, min(i + 8, len(words))) if _raw(words, k)[-1:] in ".?!"), None)
            if end:
                # "... and recognizes Senator Parker to explain the substitute." (the Texas Senate, 23 April 2025)
                stop = next((k for k in range(i + 1, end + 1) if _w(words, k) in ("to", "for", "on")), end + 1)
                out.append((i, end + 1, [_w(words, k) for k in range(i + 1, stop) if _w(words, k) not in TITLES], "call"))
                i = end + 1
                continue
        kind = _ends(words, i)
        if kind:
            out.append((i, i, [_w(words, i + 1)] if kind == "named" else None, kind))
        i += 1
    return out


def _letters(name):
    return re.sub(r"[^a-z]", "", ev.fold(name))


def surname(full):
    """The surname in a roster's full name: "Jane Seekins-Crow" -> "seekinscrow", "Ed Byrne Jr." -> "byrne"."""
    parts = [p for p in re.split(r"[\s,]+", full.strip()) if _letters(p) not in ("jr", "sr", "ii", "iii", "iv", "")]
    return _letters(parts[-1]) if parts else ""


def surnames(full):
    """The surname, and the last two names run together: "Jonathan Windy Boy" -> {"boy", "windyboy"}."""
    parts = [_letters(p) for p in re.split(r"[\s,]+", full.strip())]
    parts = [p for p in parts if p not in ("jr", "sr", "ii", "iii", "iv", "")]
    return {parts[-1]} | ({parts[-2] + parts[-1]} if len(parts) > 2 else set()) if parts else set()


def _near(heard, full):
    return max([_score(heard, s) for s in surnames(full)] or [0])


def _score(heard, sur):
    """How near the heard words are to a surname, trying their endings ("Jay Fitzpatrick", "Seekins Crow")."""
    best = 0.0
    for k in range(len(heard)):
        joined = _letters("".join(heard[k:]))
        if joined:
            best = max(best, difflib.SequenceMatcher(None, joined, sur).ratio())
    return best


def _split(heard, roster):
    """The member whose one surname was written as two words: "Representative Polk -Miller" and "Pope Miller" are Oklahoma's
    Ellen Pogemiller, not Nicole Miller (Common Education, 11 February 2026). None when the first word is a given name or
    an initial of a member with the last one ("Nicole Miller", "J. Fitzpatrick")."""
    lead, last = _letters("".join(heard[:-1])), _letters(heard[-1]) if heard else ""
    if len(LETTERS.get(lead, lead)) < 2 or not last:
        return None
    like = lambda a, b: difflib.SequenceMatcher(None, a, b).ratio()
    for r in roster:
        if like(last, surname(r)) >= SURE and any(like(lead, _letters(g)) >= 0.6 for g in r.split()[:-1]):
            return None
    near = sorted(((like(lead + last, surname(r)), r) for r in roster if len(surname(r)) > len(last) + 1), reverse=True)
    return near[0][1] if near and near[0][0] >= 0.78 and not any(s == lead + last for s in map(surname, roster)) else None


def turns(words, name, roster):
    """([(from, to, heard)], full name, [others of that surname]) of the member's turns. `roster` is the
    session's full names; a name that fits several of them by surname alone raises ValueError."""
    asked = [p for p in re.split(r"\s+", name.strip()) if p]
    sur = surname(name)
    same = [r for r in roster if surname(r) == sur]
    if not same:                        # "Seekins Crow" for Seekins-Crow
        same = [r for r in roster if len(asked) > 1 and surname(r) == _letters("".join(asked[-2:]))]
    first = _letters(asked[0]) if len(asked) > 1 else ""
    full = [r for r in same if _letters(r.split()[0]) == first] or \
           [r for r in same if first and _letters(r.split()[0])[:1] == first[:1]]
    if len(same) > 1 and not full:
        raise ValueError("Which one: %s?" % " or ".join(sorted(same)))
    who = (full or same or [name])[0]
    sur, others = surname(who), [r for r in same if r != who]
    rivals = [r for r in roster if surname(r) != sur]
    found, clear, ms = [], False, marks(words)
    for n, (i, start, heard, kind) in enumerate(ms):
        if kind != "call" or "from" in heard:       # "the senator from Brooke" is a county, not Senator Brooks
            continue
        mine = _near(heard, who)
        best = max([_near(heard, r) for r in rivals] or [0])
        split = _split(heard, roster)
        if split:
            mine, best = (max(mine, FAIR), 0) if split == who else (0, best)
        if mine < ENOUGH or best > mine or (best == mine and mine >= FAIR):
            continue
        letter = next((LETTERS.get(h, h) for h in heard[:-1] if len(LETTERS.get(h, h)) == 1), "")
        if letter and letter != _letters(who)[:1]:
            continue                    # "Representative J. Fitzpatrick" is not Steve
        clear = clear or mine >= FAIR
        t0 = words[min(start, len(words) - 1)][0]
        t1 = words[-1][0] + 1.0
        for j, _s, named, k in ms[n + 1:]:
            at = words[j][0]
            if k == "named" and _near(named, who) < ENOUGH:
                continue                # "Mr. Chair, Senator Beard outlined the waiver"
            if k in ("answer", "presents", "named"):        # "Madam Chair, Representative": it starts two words before
                at = words[max(0, j - 2)][0]
                if at - t0 < (PRESENTS_AFTER if k == "presents" else ANSWERS_AFTER):
                    continue
            if words[j][0] - words[j - 1][0] > SILENCE:
                at = words[j - 1][0] + 1.0
            t1 = at
            break
        if t1 - t0 > 5:
            found.append((t0, t1, " ".join(heard).title() if mine < SURE else "", mine))
    return [f[:3] for f in found if clear or f[3] >= FAIR], who, others
