"""One Camera deputy, one person: links the member keys that are the same
person across legislatures (13 December 2026).

WHY. A Camera member key is per source and per mandate, not per person:
'C:<Openpolis membership ID>' is one legislature's membership (Alessandro
Zan is C:591 in the 19th and C:718 in the 18th), and 'CD:<Camera ID>' is a
deputy of 2008 to 2018 read from the stenografici. Once the 18th was loaded
(12 December 2026) 316 deputies had two keys, and their voting records were
split across two profiles and two 5CA rows. Re-keying the votes would not
last: a re-run of a loader writes the old keys back. So the keys stay as the
loaders write them, and `it_members.person_key` names the person's one key
(their canonical key), recomputed by link() after every load. Readers
(profiles, 5CA, attendance) read COALESCE(person_key, member_key).

EVIDENCE, strongest first (`person_via` records which joined a person):

  camera_id   the same Camera deputy ID on two keys (the Camera's ID is the
              person's, kept across legislatures).
  openpolis   the same Openpolis person ID (it_members.op_person, read from
              the membership's portrait path '.../persons/822250.jpeg').
  name        the same name words (accents, case and order ignored) on keys
              whose legislatures never overlap: one person holds one seat in
              a legislature. A name two keys of one legislature share (the
              16th had two Mario Pepes) links nothing.
  name_subset one name's words all inside the other's, at least two shared,
              the only such pair either way, legislatures never overlapping,
              and only a Camera spelling ('CD:', from Wikidata) against an
              Openpolis one ('Guglielmo Epifani' / 'Ettore Guglielmo
              Epifani'): two Openpolis names that differ are two people
              ('Paolo Russo' of the 18th, 'Paolo Emilio Russo' of the 19th).

No name joins keys whose Camera IDs or Openpolis persons differ.

A key with no votes is linked only by an ID. Senators are not linked: their
key is already the Senate's own person ID ('S:32600').

THE CANONICAL KEY is the key of the person's latest legislature, an
Openpolis key before a 'CD:' one, so a sitting deputy keeps their profile
address. Nothing is deleted or re-keyed: unlinking is clearing person_key.
"""

from __future__ import annotations

import re

_WORD = re.compile(r"[^\W\d_]+", re.UNICODE)


def name_words(name):
    import unicodedata
    text = unicodedata.normalize("NFKD", name or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"['’`]", "", text).upper()
    return frozenset(_WORD.findall(text))


_PERSON = re.compile(r"/persons/(\d+)\.")


def op_person(membership):
    """The Openpolis person ID behind a membership, from its portrait path, or
    None. ('https://opdm-service-data.s3.amazonaws.com/images/persons/822250.jpeg')"""
    hit = _PERSON.search((membership or {}).get("image") or "")
    return hit.group(1) if hit else None


def legislatures(conn):
    """{member_key: {legislature}} for the Camera's keys with votes."""
    has_n = conn.execute("SELECT 1 FROM sqlite_master WHERE name='it_votes_n' AND type='table'").fetchone()
    if has_n:
        sql = ("WITH dl AS (SELECT k.id AS id, d.legislature AS leg FROM it_divisions d "
               "JOIN it_vote_keys k ON k.k = d.division_key WHERE d.chamber='camera'), "
               "ml AS (SELECT DISTINCT dl.leg AS leg, v.member_key AS mk FROM it_votes_n v "
               "JOIN dl ON dl.id = v.division_key) "
               "SELECT k.k, ml.leg FROM ml JOIN it_vote_keys k ON k.id = ml.mk")
    else:
        sql = ("SELECT DISTINCT v.member_key, d.legislature FROM it_divisions d JOIN it_votes v "
               "ON v.division_key = d.division_key WHERE d.chamber='camera'")
    out = {}
    for key, leg in conn.execute(sql):
        out.setdefault(key, set()).add(int(leg))
    return out


class _Union:
    def __init__(self, keys):
        self.up = {k: k for k in keys}

    def find(self, k):
        while self.up[k] != k:
            self.up[k] = self.up[self.up[k]]
            k = self.up[k]
        return k

    def join(self, a, b):
        a, b = self.find(a), self.find(b)
        if a != b:
            self.up[max(a, b)] = min(a, b)
        return min(a, b)


def _rank(key, legs):
    """Sort key: the canonical key sorts first."""
    return (-max(legs.get(key) or {0}), 0 if key.startswith("C:") else 1,
            -int(re.sub(r"\D", "", key) or 0), key)


def plan(members, legs):
    """members: [(key, name, camera_id, op_person)] of the Camera.
    -> {key: (person_key, via)} for every key in a person of two or more."""
    keys = [m[0] for m in members]
    uf = _Union(keys)
    via = {}                      # root -> set of evidence

    def join(group, how):
        root = group[0]
        for k in group[1:]:
            root = uf.join(root, k)
        via.setdefault(uf.find(root), set()).add(how)

    def merge_via():
        out = {}
        for k in keys:
            r = uf.find(k)
            out.setdefault(r, set())
        for r, hows in list(via.items()):
            out.setdefault(uf.find(r), set()).update(hows)
        via.clear()
        via.update(out)

    for col, how in ((2, "camera_id"), (3, "openpolis")):
        by = {}
        for m in members:
            if m[col]:
                by.setdefault(str(m[col]), []).append(m[0])
        for group in by.values():
            if len(group) > 1:
                join(group, how)
    merge_via()

    def comp_legs():
        out = {}
        for k in keys:
            out.setdefault(uf.find(k), set()).update(legs.get(k) or ())
        return out

    words = {m[0]: name_words(m[1]) for m in members}
    voted = {k for k in keys if legs.get(k)}
    ids = {m[0]: (m[2], m[3]) for m in members}

    def conflict(roots):
        """Two components whose keys carry different Camera IDs, or different
        Openpolis persons, are two people whatever their names say."""
        for i in (0, 1):
            seen = set()
            for r in roots:
                mine = {ids[k][i] for k in keys if uf.find(k) == r and ids[k][i]}
                if len(mine) == 1:
                    if seen and not mine <= seen:
                        return True
                    seen |= mine
        return False

    def op_names(root):
        return {words[k] for k in keys if uf.find(k) == root and k.startswith("C:") and words[k]}

    # Exact name: every component carrying the name, if their legislatures
    # never overlap.
    cl = comp_legs()
    by_name = {}
    for k in voted:
        if words[k]:
            by_name.setdefault(words[k], set()).add(uf.find(k))
    for roots in by_name.values():
        roots = sorted(roots)
        if len(roots) < 2:
            continue
        seen, clash = set(), False
        for r in roots:
            if seen & cl[r]:
                clash = True
                break
            seen |= cl[r]
        if not clash and not conflict(roots):
            join(roots, "name")
            merge_via()
            cl = comp_legs()

    # Name subset: still-separate components, one pair only either way.
    cl = comp_legs()
    rep = {}
    for k in voted:
        if words[k]:
            rep.setdefault(uf.find(k), set()).add(words[k])
    roots = sorted(rep)
    pairs = {}
    for a in roots:
        for wa in rep[a]:
            if len(wa) < 2:
                continue
            for b in roots:
                if b == a or cl[a] & cl[b]:
                    continue
                if any(wa < wb for wb in rep[b]):
                    pairs.setdefault(a, set()).add(b)
    taken = {}
    for a, bs in pairs.items():
        for b in bs:
            taken.setdefault(b, set()).add(a)
    for a, bs in sorted(pairs.items()):
        if len(bs) != 1:
            continue
        b = next(iter(bs))
        if len(taken.get(b, ())) != 1 or uf.find(a) == uf.find(b):
            continue
        ra, rb = uf.find(a), uf.find(b)
        if cl[ra] & cl[rb] or conflict([ra, rb]):
            continue
        # Only a Camera spelling against an Openpolis one: two Openpolis
        # registry names that differ are two people ('Paolo Russo' of the
        # 18th, 'Paolo Emilio Russo' of the 19th).
        na, nb = op_names(ra), op_names(rb)
        if na and nb and na != nb:
            continue
        join([a, b], "name_subset")
        merge_via()
        cl = comp_legs()

    groups = {}
    for k in keys:
        groups.setdefault(uf.find(k), []).append(k)
    out = {}
    for root, group in groups.items():
        if len(group) < 2:
            continue
        canon = sorted(group, key=lambda k: _rank(k, legs))[0]
        how = ",".join(sorted(via.get(root) or ()))
        for k in group:
            out[k] = (canon, how)
    return out


def link(conn, log=print):
    """Recompute it_members.person_key / person_via for the Camera. Returns
    (persons linked, keys in them, changed rows)."""
    members = conn.execute("SELECT member_key, name, camera_id, op_person FROM it_members "
                           "WHERE chamber='camera'").fetchall()
    legs = legislatures(conn)
    want = plan(members, legs)
    have = {k: (p, v) for k, p, v in conn.execute(
        "SELECT member_key, person_key, person_via FROM it_members WHERE chamber='camera'")}
    changed = 0
    for key, _n, _c, _o in members:
        new = want.get(key, (None, None))
        if have.get(key, (None, None)) != new:
            conn.execute("UPDATE it_members SET person_key=?, person_via=? WHERE member_key=?",
                         (new[0], new[1], key))
            changed += 1
    conn.commit()
    persons = len({p for p, _v in want.values()})
    log("it-people: {0} Camera person(s) joined from {1} key(s); {2} row(s) changed".format(
        persons, len(want), changed))
    return persons, len(want), changed
