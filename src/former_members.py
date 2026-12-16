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
import difflib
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


SCANNED = {"ec"}                # whose record is a scan, names and all
GIVEN_FIRST = {"2009-07-31/2013-05-13", "2013-05-14/2017-05-13"}


@functools.lru_cache(maxsize=None)
def _like(a, b):
    return 1.0 if a == b else difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def surname_first(name, date, cc, path=PATH):
    """The party of a two-word name whose first word is the father's surname:
    'Cordero Fernando' is Fernando Cordero Cueva, not Fernando Aguirre Cordero,
    both of whom fit. For the terms the file lists given names first."""
    said = [key(w) for w in (name or "").split()]
    if len(said) != 2:
        return None
    parties = set()
    for term, by_party in (_file(path).get(cc) or {}).items():
        if term in GIVEN_FIRST and term.split("/")[0] <= (date or "") <= term.split("/")[1]:
            for party, names in by_party.items():
                for words in ([key(w) for w in n.split() if key(w)] for n in names):
                    if len(words) >= 3 and words[-2] == said[0] and said[1] in words[:-2]:
                        parties.add(party)
    return parties.pop() if len(parties) == 1 else None


def misread(name, date, members):
    """The party of the one member a scan's slip can be ('Maita Zapata Áivcni',
    'Gudiño Mena Zobe,ida'). Two words of the name fit the member's, one at least
    letter for letter; what is left over is no other member's name, which tells
    'Cárdenas Espinoza Juan Carlos' from Jorge Juan Cárdenas Espinosa; and nobody
    else of that day fits."""
    said = [w for part in (name or "").split() for w in key(re.sub(r"[^\w]", "", part))]
    now = [(known, party) for start, end, known, party in members if start <= (date or "") <= end]
    real = {w for known, _party in now for w in known}
    fits = set()
    for known, party in now:
        left, good, exact = set(known), 0, 0
        rest = []
        for w in said:
            best = max(left, key=lambda k: (_like(w, k), k), default=None)
            score = _like(w, best) if best else 0
            if min(len(w), len(best or "")) >= 4 and score >= 0.8:
                left.discard(best)
                good, exact = good + 1, exact + (score == 1)
            else:
                rest.append(w)
        # What is left must be wreckage: no name of anybody's, nor one whole word too many.
        if good >= 2 and exact >= 1 and len(rest) <= 1 and not any(w in real for w in rest) and (
                not rest or left and max(_like(rest[0], k) for k in left) >= 0.3):
            fits.add((known, party))
    return fits.pop()[1] if len(fits) == 1 else None


SPLIT = {"do"}                  # whose PDFs break a word in two


def _run_on(name):
    flat = unicodedata.normalize("NFD", (name or "").lower())
    return re.sub(r"[^a-z]", "", "".join(c for c in flat if not unicodedata.combining(c)))


def split(name, date, cc, path=PATH):
    """The party of the one member whose letters, spaces aside, open the printed
    name or are opened by it: 'Luis Manuel He nríquez Beato', 'Jesús Bi envenido
    Ogando Gil', 'Luis Antonio Varga s Ramírez participó en el debate y'."""
    said = _run_on(name)
    fits = {(known, party) for term, parties in (_file(path).get(cc) or {}).items()
            if term.split("/")[0] <= (date or "") <= term.split("/")[1]
            for party, names in parties.items() for known in map(_run_on, names)
            if min(len(said), len(known)) >= 14 and (said.startswith(known) or known.startswith(said))}
    return fits.pop()[1] if len(fits) == 1 else None


SURNAMES = {"uy": "2010-02-14"}  # whose record printed most speakers by surname alone, until then


def _words(name):
    return [w for w in (key(part) for part in (name or "").split()) if w]


def surname_only(name, date, cc, path=PATH, day=()):
    """The party of the one member of the legislature whose surnames the printed
    name is: 'Castro' is Nora Castro, 'Iturralde Viñas' Pablo Iturralde, 'Gallo
    Imperiale' Luis José Gallo and not Luis Gallo Cantera. The first surname must
    be the member's first: 'Pintos' is not Daniel García Pintos. Two members who
    fit leave it blank, whatever their parties, unless one alone has every word:
    `day` is [(full name, party)] of those who answered a vote by name that day."""
    said = _words(name)
    if not said or (date or "") > SURNAMES.get(cc, ""):
        return None
    terms = _file(path).get(cc) or {}
    given = {_words(n)[0] for parties in terms.values() for names in parties.values() for n in names}
    members = [(n, party) for term, parties in terms.items() if term.split("/")[0] <= (date or "") <= term.split("/")[1]
               for party, names in parties.items() for n in names]

    def fits(full):
        words = _words(full)
        first = next((i for i, w in enumerate(words) if i and w not in given and not all(len(x) == 1 for x in w)), len(words) - 1)
        had = words[first:]
        return len(had) if all(a == b for a, b in zip(said, had)) else 0
    for pool, least in ((day, len(said)), (members, 1)):
        hits = [(n, party) for n, party in pool if fits(n) >= least]
        if pool is day and len(said) < 2:               # one surname is asked of the whole legislature
            continue
        if len(hits) == 1:
            return hits[0][1]
        if hits:
            return None
    return None


def named_that_day(conn, cc, date):
    """[(full name, party)] of the members a vote by name lists that day."""
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name=?", (cc + "_named_votes",)).fetchone():
        return []
    return conn.execute("SELECT DISTINCT v.name, v.party FROM {0}_named_votes v JOIN {0}_named_divisions d USING (division_key) "
                        "WHERE d.date=? AND v.name IS NOT NULL AND v.party IS NOT NULL".format(cc), (date,)).fetchall()


def fill(conn, cc, path=PATH):
    """How many stored member speeches gained their speaker's party."""
    members, n = load(cc, path), 0
    if not members:
        return 0
    for speech_id, speaker, date, person in conn.execute(
            "SELECT speech_id, speaker, date, person_id FROM {0}_speeches WHERE party IS NULL AND role='member'".format(cc)).fetchall():
        if cc == "cl" and "?" in (person or ""):       # joined to a vote's 'Harboe B., Felipe'; the diary prints 'Harboe'
            speaker = re.sub(r"\b\w\.", " ", person.split("?", 1)[1])
        party = party_of(speaker, date, members) or (surname_first(speaker, date, cc, path) or misread(speaker, date, members) if cc in SCANNED else
                                                      split(speaker, date, cc, path) if cc in SPLIT else
                                                      surname_only(speaker, date, cc, path, named_that_day(conn, cc, date))
                                                      if cc in SURNAMES else None)
        if party:
            n += conn.execute("UPDATE {0}_speeches SET party=? WHERE speech_id=?".format(cc), (party, speech_id)).rowcount
    return n
