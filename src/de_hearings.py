"""Who asks in the Bundestag's committee hearings (15 December 2026), from the captions of its own YouTube channel.

A hearing's chair gives each group its minutes and names the member: "Dann ist als nächste die AfD-Fraktion dran und der
Abgeordnete Lars Haise. Bitte sehr.", "Herr Glaser, bitte sehr.", "Herr Abgeordneter Donth hat das Wort." The member
answers "Vielen Dank, Herr Vorsitzender". The witnesses then answer out of the same minutes without being called, so a
turn is held to LONGEST and the reply says to check the end. Closed meetings have no video; only public ones are there.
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


def turns(words, name):
    """The member's turns -> [(from, to, the name as heard)]; `to` is at most LONGEST after `from`."""
    words = [w for w in words if re.search(r"\w", w[1]) and not w[1].startswith("[")]
    own = at.lt.tokens(name)
    got = calls(words)
    out = []
    for n, (_i, start, heard) in enumerate(got):
        # a surname alone has to be the member's own, not a part of it
        if not own or not at.called(heard, own) or start >= len(words):
            continue
        lo = words[start][0]
        hi = min([lo + LONGEST, words[-1][0] + 1.0] + [words[k][0] for k, _s, _h in got[n + 1:n + 2]])
        if hi - lo >= 8:
            out.append((lo, hi, " ".join(heard)))
    return out
