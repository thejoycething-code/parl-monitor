"""Keep a clip found by name to the member's own turn, and keep a wrong name off the plate.

Two demos of the mock-up review (7 December 2026) named the wrong person:
  * Cantabria, Leticia Díaz Rodríguez: the sitting's marks gave her a 30-minute stretch (90:27 to 120:26),
    because the consejero's reply that followed her question has no mark of its own; the clip's window fell
    in his reply. The longest turn of the day is the likeliest to run into someone else's.
  * Brazil's Câmara, Soraia Santos: the handover matched was another deputy "... Santos", and the stretch
    clipped was the President's (Hugo Motta) own words, ending at "Deputado Soraya com a palavra."

So, once the fetched stretch is heard at cut time, a chair's handover inside it bounds the member's turn:
one that names the member, past the opening seconds, starts it there (what came before was someone else);
the next one to anyone else ends it. And a clip whose own words still hold a handover to the member past its
first seconds is someone else speaking first: its plate is refused, and the requester told.
"""

import re

from src import es_video as ev

LEAD = 20.0          # seconds at a stretch's start where the chair's own handover to the member is expected
LEAST = 8.0          # a turn shorter than this, once bounded, is no turn
WINDOW = 6           # words either side of a handover in which the person given the floor is named

# Words a chair uses for the person given the floor: a handover names one of these, or the member by name.
TITLES = {"senor", "senora", "senoria", "diputado", "diputada", "consejero", "consejera", "conseller",
          "consellera", "ministro", "ministra", "presidente", "presidenta", "portavoz", "deputado", "deputada",
          "senador", "senadora", "excelencia", "lider", "relator", "relatora", "vereador", "vereadora",
          "monsieur", "madame", "depute", "deputee", "ministre", "onorevole", "senatore", "senatrice",
          "herr", "frau", "abgeordnete", "abgeordneter", "minister", "senator", "representative", "member",
          "heer", "mevrouw", "minister"}
PARTICLES = {"da", "das", "de", "del", "der", "di", "do", "dos", "du", "la", "le", "van", "von", "y", "e"}


def _text(w):
    return w[0] if isinstance(w[0], str) else w[1]


def _start(w):
    return w[1] if isinstance(w[0], str) else w[0]


def _folded(words):
    return [ev.fold(_text(w)) for w in words]


def handover_at(f, i):
    """Word i opens a chair's handover: "tiene (usted) la palabra", "com a palavra", "concedo a palavra",
    "la parole est", "ha la parola", "das Wort hat", "het woord is", "recognizes", "I call"."""
    w = f[i]
    prev = f[i - 1] if i else ""
    prev2 = f[i - 2] if i > 1 else ""
    if w in ("palabra", "palavra", "parola", "parole", "woord", "wort") and prev in ("la", "a", "het", "das"):
        if prev2 in ("pido", "pide", "pedir", "uso", "pedi", "pedimos", "solicito", "demande", "vraag"):
            return False                                    # asking for the floor, or "o uso da palavra"
        return True
    if w in ("recognizes", "recognises", "recognized", "recognised"):
        return True
    return w == "call" and prev == "i"


def names_member(f, i, name, strict=True):
    """The member is named within a few words of the handover at i: their first and last names where both
    were asked (a common surname alone, "Santos", is anyone's), else the one name asked. Not `strict`: either
    name will do ("Deputado Soraya com a palavra"), for telling that the floor came to them only here."""
    want = [w for w in ev.fold(name).split() if len(w) > 2 and w not in PARTICLES]
    if not want:
        return False
    near = set(f[max(0, i - WINDOW):i + WINDOW + 1])
    need = {want[0], want[-1]}
    hit = [any(_like(n, h) for h in near) for n in need]
    return all(hit) if strict else any(hit)


def names_someone(f, i):
    near = f[max(0, i - WINDOW):i + WINDOW + 1]
    return any(h in TITLES for h in near)


def _like(a, b):
    """Near enough for a name misheard ("soraya" for "soraia")."""
    if a == b:
        return True
    if min(len(a), len(b)) < 4:
        return False
    import difflib
    return difflib.SequenceMatcher(None, a, b).ratio() >= 0.8


def bound(words, a, b, name):
    """The member's own turn inside the heard stretch [a, b] -> (a, b), narrowed where the chair hands the
    floor over inside it; None when nothing of the stretch is theirs. `words` are (text, start, end) or
    (start, text) tuples in time order."""
    if not name:
        return a, b
    f = _folded(words)
    idx = [k for k, w in enumerate(words) if a - 0.05 <= _start(w) <= b]
    start = a
    for k in idx:
        if _start(words[k]) > a + LEAD and handover_at(f, k) and names_member(f, k, name, strict=False):
            start = _start(words[min(k + WINDOW, len(words) - 1)])     # the floor given to them here
            break
    end = b
    for k in idx:
        t = _start(words[k])
        if t <= start + LEAD or not handover_at(f, k):
            continue
        if names_member(f, k, name, strict=False):
            continue
        if names_someone(f, k):
            end = t                                     # the floor handed to someone else
            break
    if end - start < LEAST:
        return None
    return start, end


def plate_ok(words, start, end, name):
    """False when the clip's own words hand the floor to the member past its first seconds: the words
    before that are someone else's, so the member's name must not go on the plate."""
    if not name:
        return True
    f = _folded(words)
    for k, w in enumerate(words):
        t = _start(w)
        if start + LEAD < t < end and handover_at(f, k) and names_member(f, k, name, strict=False):
            return False
    return True
