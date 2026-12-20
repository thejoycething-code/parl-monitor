"""Written questions by member, for the country Politician Profiles
(9 November 2026: Chris, "Start doing the name matching").

The chamber collectors (src/chamber_store.py, <cc>_questions) keep each
question's asker AS PRINTED: "M. Nicolas Meizonnet", "Grmoja, Nikola",
"VACCARI STEFANO", "S.C. Kröger and 14 other(s)", "Basualdo Y Negre De
Alonso". This puts each printed name to one member key of the country's
roster (src/member_profiles.roster), or to nobody. NEVER A GUESS: a name
fits a member only when it fits no other.

    from src import member_questions as mq
    m = mq.Matcher([(key, name), ...])
    m.match("M. Nicolas Meizonnet")      # -> ("PA795088", "name") or None
    mq.by_member(conn, "fr", members)    # -> {key: [(date, line, url)]}, stats

THE RULES, in order, over a name's folded words (titles, honorifics and
initials dropped; order ignored, so "Grmoja, Nikola" is "Nikola Grmoja"):
  name      the same words as one member's name, or all of them inside one
            member's name ("Adriana Ventura" for "Adriana Ventura Silva"),
            two words at least;
  initials  one surname with initials ("S.C. Kröger"): the one member with
            that word in their name and another word starting with the first
            initial; else, the initials being baptismal names (Dutch "E.M.
            Westerveld" is Lisa Westerveld), the one member with that word;
  surname   a surname alone (Argentina's Senate prints surnames only:
            "Guastavino"), only for the countries in SURNAME_ONLY, only where
            one member's name holds it.
A surname without a first name (the last two rules' fallbacks) is taken on a
question of the last six years only: an older one may be a former member's
who shared it. Argentina's askers are matched in the chamber the question's
number names ("S-1814/26": the Senate).
"and N other(s)" names the first asker only: the others are not printed, so
the question goes to the first asker's profile alone.
"""

from __future__ import annotations

import datetime
import re

# The chamber collectors that store questions (src/chamber_store.COUNTRIES).
COUNTRIES = ("ar", "be", "br", "ca", "fr", "hr", "it", "mx", "nl", "pl", "pt")
# Countries whose source prints surnames alone.
SURNAME_ONLY = ("ar",)
SURNAME_YEARS = 6                                           # a Senate term
# Where a question's number says its chamber (Argentina: "S-1814/26" is the
# Senate's), the askers are matched among that chamber's members only: a
# word the chamber's folded name contains.
ASKED_IN = {"ar": (("S-", "sen"), ("D-", "diput")),
            # Mexico: senators' proposiciones from SIL (tools/mx_senate.py).
            "mx": (("S/", "senad"),)}
# ONE LEGISLATURE'S MEMBERS (Mexico, 20 December 2026): the roster keys a
# member once per legislature ("sen/65/ricardo-monreal-avila", "66/391"), so
# a name matched against every legislature is ambiguous for anyone re-elected.
# A question whose id names its legislature is matched among that
# legislature's keys: (member key prefix tuple) from the id, or None.


def _mx_scope(qid):
    m = re.match(r"(S/|P/)?(\d{2})/", qid)
    if not m:
        return None
    leg = m.group(2)
    return ("sen/{0}/".format(leg),) if m.group(1) == "S/" else (
        ("{0}/".format(leg), "sen/{0}/".format(leg)))


SCOPED = {"mx": _mx_scope}
# Several askers joined by a conjunction (Argentina: "Basualdo Y Negre De Alonso").
JOINED = {"ar": r"\s+[Yy]\s+",
          # Mexico's Gaceta: "Laura Hernández García y Patricia Mercado Castro",
          # "Jaime López Vela, Alma Rosa de la Vega Vargas y Gabino Morales Mendoza".
          "mx": r",\s*|\s+y\s+"}

# Titles and honorifics, folded, that are not part of a name. ("M." is
# left as an initial: Dutch "M. Vondeling"; a French "M. Nicolas Meizonnet"
# still matches on its two words.)
STOP = frozenset("""
mme mlle mr mrs ms miss dr hon rt sir dame
sen senator senador senadora senadores senadoras senatore senatrice dip diputado diputada diputados diputadas deputado deputada
deputato deputata on onorevole posel poslanka zastupnik zastupnica lid kamerlid
""".split())
# Particles a name keeps but never matches on alone.
PARTICLES = frozenset("de da do dos das del la le van von der den di du e y".split())

OTHERS = re.compile(r"\s+(?:and\s+\d+\s+other\(s\)|y\s+otros|e\s+outros|et\s+al\.?)\s*$", re.I)


def fold(text):
    from src.noise import fold as _fold
    return _fold(text or "")


def words(name):
    """(the name's words, its initials): folded, without titles."""
    name = re.sub(r"\([^)]*\)", " ", name or "")              # "(PL/SP)", a riding
    out, inits = [], []
    for w in re.findall(r"[\w'-]+\.?", fold(name)):
        bare = w.rstrip(".").strip("'-")
        if not bare or bare in STOP:
            continue
        if w.endswith(".") or len(bare) == 1:
            # "S.C." folds to "s." and "c.": initials; "M." (Monsieur) is in STOP.
            inits.append(bare[0])
            continue
        out.append(bare)
    return frozenset(out), inits


def askers(raw, cc=None):
    """The printed askers of one question, first first."""
    raw = OTHERS.sub("", (raw or "").strip())
    parts = re.split(r";|\n", raw)
    if cc in JOINED:
        parts = [p for part in parts for p in re.split(JOINED[cc], part)]
        parts = [re.sub(r"^(?:y\s+)?(?:la|el|las|los)\s+(?=senador|diputad)", "", p.strip(), flags=re.I)
                 for p in parts]
    return [p.strip(" ,") for p in parts if p.strip(" ,")]


class Matcher:
    """Printed names to member keys, one to one."""

    def __init__(self, members, surname_only=False):
        self.members = []
        for key, name in members:
            toks, _ = words(name)
            if toks:
                self.members.append((str(key), toks))
        self.surname_only = surname_only
        self._cache = {}

    def _one(self, hits):
        keys = {k for k, _t in hits}
        return keys.pop() if len(keys) == 1 else None

    def match(self, name, surname=True):
        """(member key, how) or None. surname=False refuses the surname-alone rule."""
        if (name, surname) not in self._cache:
            got = self._match(name)
            self._cache[(name, surname)] = None if got and got[1] == "surname" and not surname else got
        return self._cache[(name, surname)]

    def _match(self, name):
        toks, inits = words(name)
        if not toks:
            return None
        key = self._one([(k, t) for k, t in self.members if t == toks])
        if key:
            return key, "name"
        sig = toks - PARTICLES
        if len(sig) >= 2:
            key = self._one([(k, t) for k, t in self.members if toks <= t])
            return (key, "name") if key else None
        if not sig:
            return None
        hits = [(k, t) for k, t in self.members if toks <= t]
        if inits:
            first = inits[0]
            fit = [(k, t) for k, t in hits if any(w.startswith(first) for w in t - toks)]
            key = self._one(fit)
            if key:
                return key, "initials"
            # Dutch initials are the baptismal names, not the name used
            # ("E.M. Westerveld" is Lisa Westerveld): the surname alone,
            # where one member of the chamber holds it.
            key = self._one(hits)
            return (key, "surname") if key else None
        if self.surname_only:
            key = self._one(hits)
            return (key, "surname") if key else None
        return None


def _on_ground(areas):
    import json
    try:
        got = json.loads(areas) if isinstance(areas, str) else areas
    except ValueError:
        return False
    return bool([a for a in got or [] if a not in (11,)])      # migration: matched, never shown


def line_of(r):
    kind = (r["kind"] or "question").strip()
    to = " to {0}".format(r["addressee"].strip()) if r["addressee"] else ""
    return "{0}{1}: {2}".format(kind[:1].upper() + kind[1:], to, (r["title"] or "").strip())


def by_member(conn, cc, members):
    """members: [(key, name, chamber)]. ({member key: [(date, line, url)]} newest first, {"matched": n,
    "unmatched": n, "names": [unmatched printed names]}) for the country's
    questions on our ground. Read-only."""
    stats = {"matched": 0, "unmatched": 0, "names": []}
    if cc not in COUNTRIES:
        return {}, stats
    try:
        rows = conn.execute("SELECT question_id, kind, date, title, asker, addressee, url, areas "
                            "FROM {0}_questions".format(cc)).fetchall()
    except Exception:                                       # noqa: BLE001
        return {}, stats
    members = [tuple(x) + (None,) * (3 - len(x)) for x in members]
    whole = Matcher([(k, n) for k, n, _c in members], surname_only=cc in SURNAME_ONLY)
    per = {}
    for prefix, word in ASKED_IN.get(cc, ()):
        per[prefix] = Matcher([(k, n) for k, n, c in members if word in fold(c)], surname_only=cc in SURNAME_ONLY)
    # A surname alone is taken only on a question of the last SURNAME_YEARS:
    # an older one may be a former member's who shared it.
    since = "{0:04d}".format(datetime.date.today().year - SURNAME_YEARS)
    out, scoped = {}, {}
    for r in rows:
        r = dict(zip(("question_id", "kind", "date", "title", "asker", "addressee", "url", "areas"), r))
        if not _on_ground(r["areas"]):
            continue
        qid = str(r["question_id"] or "")
        m = next((per[p] for p in per if qid.startswith(p)), whole)
        scope = SCOPED.get(cc) and SCOPED[cc](qid)
        if scope:
            if scope not in scoped:
                scoped[scope] = Matcher([(k, n) for k, n, _c in members if str(k).startswith(scope)],
                                        surname_only=cc in SURNAME_ONLY)
            m = scoped[scope]
        recent = (r["date"] or "")[:10] >= since
        for name in askers(r["asker"], cc):
            got = m.match(name, surname=recent)
            if not got:
                stats["unmatched"] += 1
                if len(stats["names"]) < 20 and name not in stats["names"]:
                    stats["names"].append(name)
                continue
            stats["matched"] += 1
            out.setdefault(got[0], []).append(((r["date"] or "")[:10], line_of(r), r["url"]))
    for v in out.values():
        v.sort(key=lambda x: x[0], reverse=True)
    return out, stats
