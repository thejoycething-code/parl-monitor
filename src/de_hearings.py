"""Who asks in the Bundestag's committee hearings (15 December 2026), from the captions of its own YouTube channel.

A hearing's chair gives each group its minutes and names the member: "Dann ist als nächste die AfD-Fraktion dran und der
Abgeordnete Lars Haise. Bitte sehr.", "Herr Glaser, bitte sehr.", "Herr Abgeordneter Donth hat das Wort." The member
answers "Vielen Dank, Herr Vorsitzender". The witnesses then answer out of the same minutes without being called, so a
turn is held to LONGEST and the reply says to check the end. Closed meetings have no video; only public ones are there.
Several committees sit on one day, so the committee the message names is looked for in each one's title and opening.
"""

from __future__ import annotations

import re

from src import assembly_turns as at

TITLES = {"herr", "herrn", "frau", "abgeordnete", "abgeordneter", "abgeordneten", "kollege", "kollegen", "kollegin"}
SKIP = {"dr", "prof", "professor", "doktor"}
THANKS = {"dank", "danke", "dankeschon", "herzlichen"}
LONGEST = 180
WORDS = r"\banh[öo]rung|\b(?:unter|haupt)?ausschuss|\bausschusses\b|\bcommittee\b|\bhearing\b"


def _w(words, k):
    return re.sub(r"[^a-z-]", "", at.lt.ev.fold(words[k][1])) if 0 <= k < len(words) else ""


def calls(words):
    """[(index of the title, index the member starts at, the name's words)] of each time the chair names who is next."""
    out = []
    i = 0
    while i < len(words):
        if _w(words, i) not in TITLES or any(_w(words, i - b) in THANKS for b in (1, 2)) \
                or _w(words, i - 1) in ("an", "geht", "von", "bei", "fur", "richtung"):     # whom a question is put to
            i += 1
            continue
        n, name = i, []
        while _w(words, n) in TITLES | SKIP:
            n += 1
        while n < len(words) and len(name) < 4 and words[n][1][:1].isupper() and _w(words, n) not in THANKS | TITLES | {
                "bitte", "vorsitzender", "vorsitzende", "ja", "und", "das"}:
            name.append(_w(words, n))
            n += 1
            if words[n - 1][1][-1:] in ".,?!:":
                break
        if not name:
            i += 1
            continue
        start = None                     # "bitte (sehr)", "hat das Wort", "dran", or the member's own thanks
        for k in range(n, min(n + 6, len(words))):
            w = _w(words, k)
            if w in ("bitte", "wort", "dran"):
                start = k + 1 + (_w(words, k + 1) in ("sehr", "schon"))
                break
            if w in THANKS or w in ("ja", "vielen"):     # their own first words; "Herr Donth hat ja gefragt" is another's
                start = k if words[k - 1][1][-1:] in ".?!" else None
                break
            if w in TITLES:
                break
        if start is not None:
            out.append((i, start, name))
            i = start
        else:
            i = n
    return out


GROUPS = (("afd", r"^afd"), ("union", r"^(?:cdu|csu|union)"), ("spd", r"^(?:spd|sozialdemokrat)"),
          ("grune", r"^(?:grunen?|bundnis)"), ("linke", r"^linken?$"), ("bsw", r"^bsw"), ("fdp", r"^fdp"))


def group(text):
    """The group a word or a party's name stands for, or ""."""
    for w in re.findall(r"[a-z]+", at.lt.ev.fold(text or "")):
        for key, pat in GROUPS:
            if re.search(pat, w):
                return key
    return ""


def _group_called(words, i, start):
    """The group the chair gives the minutes to: the nearest named in the words before the member's name."""
    for k in list(range(i, start)) + list(range(i - 1, max(-1, i - 15), -1)):
        got = group(words[k][1])
        if got:
            return got
    return ""


def _raw(text):
    return re.sub(r"[^\w-]", "", text).lower()


def turns(words, name, party="", others=()):
    """The member's turns -> [(from, to, the name as heard)]; `to` is at most LONGEST after `from`. A call to another
    group is not the member's, nor one whose surname is another member's to the letter: "Kollege Gläser" of the AfD
    is not Die Linke's Glaser (the culture committee, 2026)."""
    words = [w for w in words if re.search(r"\w", w[1]) and not w[1].startswith("[")]
    own, mine = at.lt.tokens(name), group(party)
    last = _raw(name.split()[-1]) if name.split() else ""
    strangers = {_raw(o.split()[-1]) for o in others if o.split()} - {last}
    got = calls(words)
    out = []
    for n, (i, start, heard) in enumerate(got):
        # a surname alone has to be the member's own, not a part of it
        if not own or not at.called(heard, own) or start >= len(words):
            continue
        if strangers & {_raw(words[k][1]) for k in range(i, start)}:
            continue
        called = _group_called(words, i, start)
        if mine and called and called != mine:
            continue
        lo = words[start][0]
        hi = min([lo + LONGEST, words[-1][0] + 1.0] + [words[k][0] for k, _s, _h in got[n + 1:n + 2]])
        if hi - lo >= 8:
            out.append((lo, hi, " ".join(heard)))
    return out


PLAIN = {"fur", "und", "der", "die", "das", "des", "dem", "den", "zum", "zur", "im", "in", "am", "bundestag", "offentliche",
         "offentlichen", "anhorung", "sitzung", "on", "committee", "hearing", "the", "of", "clip", "unter", "haupt"}


def about(text, name=""):
    """The stems that tell the committee or the hearing asked for: "Verkehrsausschuss" -> {"verkehr"}, "Ausschuss für
    Kultur und Medien" -> {"kultur", "medien"}, "Anhörung zur BAföG-Novelle" -> {"bafog", "novelle"}."""
    t, own = at.lt.ev.fold(text or ""), set(at.lt.tokens(name))
    out = {re.sub(r"s$", "", m) for m in re.findall(r"\b([a-z]{4,}?)-?ausschuss", t)} - {"unter", "haupt"}
    for m in re.findall(r"\b(?:ausschuss(?:es)? fur|anhorung (?:zu[mr]?|uber))\s+([a-z0-9 ,-]+)", t):
        m = re.split(r"\b(?:am|on|vom|im|ausschuss|bundestag|\d{1,2})\b", m)[0]
        out |= {w for w in re.findall(r"[a-z]{4,}", m) if w not in PLAIN and w not in own}
    return out


def fits(stems, title, words):
    """Whether a video is the committee asked for, by its title and the chair's opening."""
    said = at.lt.ev.fold(title + " " + " ".join(w[1] for w in words[:150]))
    return bool(stems) and all(s in said for s in stems)
