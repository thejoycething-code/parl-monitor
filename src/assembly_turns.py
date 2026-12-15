"""Who is given the floor in the Council of Europe's and the OSCE's parliamentary assemblies (15 December 2026).

Their chairs speak English and name the member with a title: "I call now Mr. Adam Bodnar from Poland. The floor is
yours.", "Next is Ms. Albana Vokshi from Albania", "I give the floor to Mr. Joseph Jalenik", "Miss Karina has the floor
and she will be followed by ...". The captions garble names from forty-six countries, so a name is compared by sound
(src/latam_turns.py); there is no roster in the store, so the surname has to be close.
"""

from __future__ import annotations

import re

from src import latam_turns as lt

TITLES = {"mr", "mrs", "ms", "miss", "madam", "madame", "sir", "lord", "baroness", "lady", "dame", "dr", "senator"}
NOT_NAMES = {"president", "chair", "chairman", "chairperson", "speaker", "secretary", "secretary-general", "rapporteur",
             "minister", "ambassador", "commissioner", "the", "thank", "you", "from", "on", "in", "for", "and", "i", "we",
             "now", "first", "general", "bureau", "armenian", "turkish", "venice", "russia", "ukraine", "to", "our", "my", "who",
             "again", "dear", "doctor", "colleagues", "yours", "good", "so", "please", "as", "with", "is", "has", "will", "not"}
STRONG = 0.8
OPEN_END, LONGEST = 600, 900


def _w(words, k):
    return re.sub(r"[^a-z'-]", "", lt.ev.fold(words[k][1])) if 0 <= k < len(words) else ""


def _name(words, k, need_title=False):
    """The name from word k on ("uh Mr. Adam Bodnar from Poland") -> (its words, index after it)."""
    n, titled = k, False
    while n < min(k + 7, len(words)) and (_w(words, n) in TITLES or _w(words, n) in (
            "now", "first", "on", "to", "uh", "um", "is", "our", "colleague", "for", "then", "by", "the", "next", "speaker", "")):
        titled = titled or _w(words, n) in TITLES
        n += 1
    if need_title and not titled:
        return [], k
    name = []
    while n < len(words) and len(name) < 5:
        w = _w(words, n)
        if not w or w in NOT_NAMES or not words[n][1][:1].isupper():
            break
        name.append(w)
        n += 1
        if re.search(r"[.,?!:]$", words[n - 1][1]):
            break
    return name, n


def handovers(words):
    """[(index of its first word, index after it, the name's words)] of each time the chair gives the floor."""
    out = []
    for i in range(len(words)):
        w, name, stop = _w(words, i), [], i
        back = {_w(words, j) for j in range(max(0, i - 4), i)}
        if w == "call" and (back & {"i", "i'll", "will", "now", "you"} or i and re.search(r"[.?!>]$", words[i - 1][1])):
            name, stop = _name(words, i + 1, need_title=_w(words, i + 1) == "on")
        elif w == "floor" and _w(words, i + 1) in ("to", "first", "now", "is") and back & {
                "give", "giving", "pass", "now", "the", "hand", "ner"} and not back & {"take", "have", "asked", "for"}:
            if _w(words, i + 1) == "is" and _w(words, i + 2) != "for":
                name, stop = _called(words, i), i + 1
            else:
                name, stop = _name(words, i + 1)
        elif w == "floor" and back & {"has", "have"}:
            name, stop = _called(words, i), i + 1
        elif w == "next" and _w(words, i + 1) in ("is", "speaker", "on"):
            name, stop = _name(words, i + 1, need_title=True)
        if not name:
            continue
        if out and i - out[-1][1] <= 22 and words[i][0] - words[out[-1][0]][0] < 25 and lt.score(name, " ".join(out[-1][2])) >= 0.7:
            out[-1] = (out[-1][0], max(stop, out[-1][1]), max(out[-1][2], name, key=len))   # named, then told the floor is theirs
            continue
        out.append((i, stop, name))
    return out


def _called(words, i):
    """The name just before "the floor is yours" / "you have the floor" / "has the floor"."""
    k = i - 1
    while k > max(0, i - 4) and _w(words, k) in ("the", "has", "have", "you"):
        k -= 1
    name = []
    while k >= 0 and len(name) < 4:
        w = _w(words, k)
        if w in TITLES:
            return name
        if not w or w in NOT_NAMES or not words[k][1][:1].isupper() or (name and re.search(r"[.?!:]$", words[k][1]) and len(w) > 2):
            break
        name.insert(0, w)
        k -= 1
    return name if len(name) > 1 else _before_group(words, i)


def _before_group(words, i):
    """The name in "Martina Kempf on behalf of ECPA. The floor is yours." or "... Petkova from Bulgaria. The floor ..."."""
    for k in range(i - 1, max(0, i - 14), -1):
        if _w(words, k) == "from" or (_w(words, k), _w(words, k + 1)) == ("on", "behalf"):
            name, j = [], k - 1
            while j >= 0 and len(name) < 4 and words[j][1][:1].isupper() and _w(words, j) not in NOT_NAMES | TITLES \
                    and not (name and re.search(r"[.?!]$", words[j][1])):
                name.insert(0, _w(words, j))
                j -= 1
            if "followed" in (_w(words, j), _w(words, j - 1), _w(words, j - 2)):
                return []                                    # "he will be followed by Miss Eka Seagilli from Georgia"
            return name if len(name) > 1 or name and _w(words, j) in TITLES else []
    return []


def called(heard, own):
    """Is this heard name the member's? The surname has to be close ("Fogil" for Fogiel), or the given name right and
    the surname near it ("Pascal Lizard" for Allizard). "Oomen-Ruijten" may be heard as one word or two."""
    family = own[1:] or own
    sure = max([lt.near(h, o) for h in heard for o in family] + [lt.near("".join(heard[-n:]), "".join(family)) for n in (1, 2, 3)])
    if len(heard) == 1 or len(own) == 1:
        return sure >= STRONG
    given = max(lt.near(h, own[0]) for h in heard)
    return sure >= STRONG and given >= 0.55 or sure >= 0.62 and given >= 0.9


def turns(words, name):
    """The asked member's turns -> [(from, to, the name as heard)], each ended by the next handover or the thanks that
    open it."""
    words = [w for w in words if re.search(r"\w", w[1]) and not w[1].startswith("[")]
    marks = handovers(words)
    own = lt.tokens(name)
    out = []
    for n, (_i, stop, heard) in enumerate(marks):
        if not own or not called(heard, own):
            continue
        lo = words[min(stop, len(words) - 1)][0]
        if n + 1 < len(marks) and called(marks[n + 1][2], own) and words[marks[n + 1][0]][0] - lo < 25:
            continue                                         # announced, then told again that the floor is theirs
        hi = words[marks[n + 1][0]][0] if n + 1 < len(marks) else lo + OPEN_END
        hi = _thanked(words, stop, hi, heard + own)
        if hi - lo >= 8:
            out.append((lo, min(hi, lo + LONGEST), " ".join(heard)))
    return out


def _thanked(words, start, hi, names=()):
    """The chair's own "Thank you (very much), Mr. Bodnar" or "the debate is closed", half a minute or more into it."""
    since = words[min(start, len(words) - 1)][0] + 30
    for k in range(start, len(words) - 4):
        t = words[k][0]
        if t >= hi:
            break
        if t < since:
            continue
        if _w(words, k) == "thank" and _w(words, k + 1) == "you":
            j = k + 2
            while _w(words, j) in ("very", "much", "so", "indeed"):
                j += 1
            # "Thank you very much, Ms. Vogel", "Thank you very much Farah", or the thanks just before the next name
            if _w(words, j) in TITLES and _w(words, j + 1) not in NOT_NAMES or t > hi - 12 \
                    or len(_w(words, j)) > 3 and any(lt.near(_w(words, j), n) >= STRONG for n in names):
                return t
        if _w(words, k) == "concludes" or (_w(words, k), _w(words, k + 1), _w(words, k + 2)) == ("debate", "is", "closed"):
            return t
    return hi
