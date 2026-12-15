"""The party of a speaker the store's roster does not cover (15 December 2026).

A country's <cc>_members table is the chamber sitting now, so a speech from an
earlier one stood with no party; a few rosters carry no party at all.
config/former_members.yaml lists those chambers' members by term and the party
whose seat each won. A stored member speech with no party gets it when every
member that fits its printed name, in the term its date falls in, was elected
for the same party; a name nobody bears, or two parties bear, stays blank.

chamber_store.main calls fill() at the end of every collector's run: a speech
read again is stored with the collector's own party, so it is filled afresh.
Nobody is added to a roster here, and a party the source printed is never
changed.
"""
import functools
import os
import re
import unicodedata

PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "former_members.yaml")
PARTICLES = {"de", "del", "la", "las", "los", "y", "e", "da", "di", "do", "dos"}


def key(name):
    """The name's words, with the letters Spanish spells either way made one
    ('Solís' / 'Solíz', 'Mamani' / 'Mamanni')."""
    flat = "".join(c for c in unicodedata.normalize("NFD", (name or "").lower()) if not unicodedata.combining(c))
    return frozenset(re.sub(r"(.)\1", r"\1", w.replace("z", "s").replace("v", "b").replace("y", "i").replace("h", ""))
                     for w in re.findall(r"[a-z]+", flat) if w not in PARTICLES) - {""}


@functools.lru_cache(maxsize=None)
def _file(path):
    import yaml
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def countries(path=PATH):
    return sorted(_file(path))


def load(cc, path=PATH):
    """[(first day, last day, words, party)]"""
    return [tuple(term.split("/")) + (key(name), party) for term, parties in (_file(path).get(cc) or {}).items()
            for party, names in parties.items() for name in names]


def party_of(name, date, members):
    words = key(name)
    parties = {party for start, end, known, party in members
               if start <= (date or "") <= end and min(len(words), len(known)) >= 2
               and (words <= known or known <= words)}
    return parties.pop() if len(parties) == 1 else None


def fill(conn, cc, path=PATH):
    """How many stored member speeches gained their speaker's party."""
    members, n = load(cc, path), 0
    if not members:
        return 0
    for speech_id, speaker, date, person in conn.execute(
            "SELECT speech_id, speaker, date, person_id FROM {0}_speeches WHERE party IS NULL AND role='member'".format(cc)).fetchall():
        if cc == "cl" and "?" in (person or ""):       # joined to a vote's 'Harboe B., Felipe'; the diary prints 'Harboe'
            speaker = re.sub(r"\b\w\.", " ", person.split("?", 1)[1])
        party = party_of(speaker, date, members)
        if party:
            n += conn.execute("UPDATE {0}_speeches SET party=? WHERE speech_id=?".format(cc), (party, speech_id)).rowcount
    return n
