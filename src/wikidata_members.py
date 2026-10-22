"""Sitting members of any chamber on Wikidata, matched to the store's members
(22 October 2026: Chris, Commons for every chamber).

    from src import wikidata_members as wm
    cfg = wm.Chamber(positions=("Q3044918",), terms=("Q126471296",), id_prop="P4123", ...)
    rows = wm.items(client, cfg)                  # one SPARQL request per chamber
    got = wm.match(members, rows, cfg)            # {member key: row}, never guessed

The generic form of src/ca_wikidata.py (Canada's House, which keeps its own
module and tests). src/member_photos.py's COMMONS_CHAMBERS table holds one
Chamber per chamber; this module knows nothing about any one country.

THE QUERY (query.wikidata.org/sparql, a documented API in
src/robots_guard.DOCUMENTED_APIS; the project's User-Agent, as Wikimedia's
User-Agent policy asks): every P39 (position held) statement of the
chamber's position item(s) that is

  * CURRENT: qualified P2937 (parliamentary term) with one of the chamber's
    current term items, or started (P580) on or after the current term's
    first day (`since`), or
  * RECENT: started or ended (P582) on or after the previous term's first
    day (`recent`): the outgoing chamber, whose re-elected members are
    sitting members now, or
  * any statement without an end (P582) of an item that carries the
    chamber's own member ID property (`id_prop`), when the chamber has one,

with the item's label, the statement's P768 (electoral district) label,
P18 (image) and the ID property's value.

MATCHING to the store's sitting members [(key, name, own id, area)], in
order, each step only over what the earlier steps left, and a match only
when it is one item to one member both ways (a wrong face is worse than
initials):

  1. ID: the parliament's own member ID, held by the store and by the item
     (Assemblée nationale P4123, Bundestag via abgeordnetenwatch P5355,
     bioguide P1157, MEP P1186, APH P10020 ...), and the names share a word;
  2. AREA AND NAME (current or recent statements): the member's area (the
     store's constituency, department, province or state, folded) all in
     the statement's district label, and one name's words all in the
     other's, at least two words;
  3. NAME ALONE (current statements only): one name's words all in the
     other's, at least two words, and no other current item or sitting
     member fits. Never an area alone; never a name that fits two.
"""

from __future__ import annotations

import dataclasses
import re
import unicodedata
from typing import Optional
from urllib.parse import quote, unquote

FEED = "wikidata-members"
SPARQL = "https://query.wikidata.org/sparql"
FILE_PATH = re.compile(r"/Special:FilePath/(.+)$")
_DROP = {"dr", "prof", "von", "der", "van", "de", "la", "las", "los", "del", "di", "da", "do",
         "dos", "das", "y", "e", "i", "h", "c", "mr", "mrs", "ms", "ing", "mudr", "judr",
         "phdr", "mgr", "bc", "rndr", "paeddr", "doc", "ifj", "id", "sen", "hon"}
_TRANSLIT = {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "æ": "ae", "ø": "oe", "å": "aa"}


@dataclasses.dataclass(frozen=True)
class Chamber:
    positions: tuple                      # P39 position item(s): ('Q3044918',)
    terms: tuple = ()                     # P2937 current term item(s)
    since: str = ""                       # the current term's first day, 'YYYY-MM-DD'
    recent: str = ""                      # the previous term's first day
    id_prop: Optional[str] = None         # the parliament's own member ID property
    id_strip: str = ""                    # a prefix the store adds to that ID ('PA', 'S:')
    id_regex: str = ""                    # the ID inside Wikidata's value (group 1), if not all of it
    id_any: str = ""                      # also every item whose ID matches this regex, position or not
    langs: str = "en"                     # label languages, best first
    area_match: bool = True               # step 2 (the store's area against P768)


# --- folding -----------------------------------------------------------------------------

def fold(text):
    text = unicodedata.normalize("NFKD", str(text or ""))
    text = "".join(c for c in text if not unicodedata.combining(c)).casefold()
    text = re.sub(r"[‐-―\-'’.,()/]", " ", text)
    return " ".join(text.split())


def name_words(name):
    """Folded name words (German umlauts both ways), titles and initials dropped."""
    raw = str(name or "").lower()
    out = set()
    for t in (raw, "".join(_TRANSLIT.get(c, c) for c in raw)):
        out |= {w for w in re.findall(r"[a-z0-9]+", fold(t)) if len(w) > 1 and w not in _DROP}
    return out


def _plain_words(name):
    return {w for w in re.findall(r"[a-z0-9]+", fold(name)) if len(w) > 1 and w not in _DROP}


def names_fit(a, b):
    """One name's words all in the other's, at least two words in common
    (plain folding, then with German umlauts spelt out as well)."""
    for wa, wb in ((_plain_words(a), _plain_words(b)), (name_words(a), name_words(b))):
        if wa and wb and (wa <= wb or wb <= wa) and len(wa & wb) >= 2:
            return True
    return False


def area_fits(area, districts):
    """The store's area (folded words, numbers kept) all in one district label."""
    aw = set(fold(area).split()) - {"de", "del", "la", "el", "y"}
    aw = {w for w in aw if w not in ("dtto", "circ", "distrito", "circunscripcion", "region",
                                     "departamento", "provincia")}
    if not aw:
        return False
    for d in districts:
        dw = set(fold(d).split())
        if aw <= dw:
            return True
    return False


def norm_id(value, strip=""):
    v = str(value or "").strip()
    if strip and v.startswith(strip):
        v = v[len(strip):]
    v = v.strip().casefold()
    return v.lstrip("0") or v


def file_name(image_url):
    """'.../wiki/Special:FilePath/A%20B.jpg' (a P18 value) -> 'A B.jpg'."""
    m = FILE_PATH.search(image_url or "")
    return unquote(m.group(1)) if m else None


# --- the query ---------------------------------------------------------------------------

def query(cfg):
    pos = " ".join("wd:" + q for q in cfg.positions)
    terms = ", ".join("wd:" + q for q in cfg.terms)
    conds = []
    if terms:
        conds.append("(BOUND(?term) && ?term IN ({0}))".format(terms))
    days = [d for d in (cfg.since, cfg.recent) if d]
    for day in days[-1:] if cfg.recent else days:
        lit = '"{0}T00:00:00Z"^^xsd:dateTime'.format(day)
        conds.append("(BOUND(?start) && ?start >= {0})".format(lit))
        conds.append("(BOUND(?end) && ?end >= {0})".format(lit))
    ext = ""
    if cfg.id_prop:
        ext = "    OPTIONAL {{ ?item wdt:{0} ?ext }}\n".format(cfg.id_prop)
        conds.append("(BOUND(?ext) && !BOUND(?end))")
    flt = "    FILTER({0})\n".format(" || ".join(conds)) if conds else ""
    held = ("  {\n"
            "    VALUES ?pos { " + pos + " }\n"
            "    ?item p:P39 ?st . ?st ps:P39 ?pos .\n"
            "    OPTIONAL { ?st pq:P2937 ?term }\n"
            "    OPTIONAL { ?st pq:P580 ?start }\n"
            "    OPTIONAL { ?st pq:P582 ?end }\n"
            "    OPTIONAL { ?st pq:P768 ?district }\n" + ext + flt + "  }\n")
    if cfg.id_prop and cfg.id_any:
        # Every item carrying the chamber's own ID in that form, whether or
        # not it records the position (the ID alone then matches).
        held += ("  UNION {{\n    ?item wdt:{0} ?ext .\n    FILTER(REGEX(?ext, \"{1}\"))\n"
                 "  }}\n").format(cfg.id_prop, cfg.id_any.replace("\\", "\\\\"))
    return ("SELECT ?item ?itemLabel ?term ?start ?end ?districtLabel ?image ?ext WHERE {\n"
            + held +
            "  OPTIONAL { ?item wdt:P18 ?image }\n"
            '  SERVICE wikibase:label { bd:serviceParam wikibase:language "' + cfg.langs + '". }\n'
            "}")


def query_url(cfg):
    return "{0}?format=json&query={1}".format(SPARQL, quote(query(cfg), safe=""))


def _day(v):
    return (v or "")[:10]


def parse(reply, cfg):
    """[{qid, name, districts, image, ids, current, recent}] from the SPARQL
    reply, one row per item."""
    out = {}
    for b in ((reply or {}).get("results") or {}).get("bindings") or []:
        val = {k: (v or {}).get("value") for k, v in b.items()}
        qid = (val.get("item") or "").rsplit("/", 1)[-1]
        if not qid.startswith("Q"):
            continue
        row = out.setdefault(qid, {"qid": qid, "name": val.get("itemLabel"), "districts": [],
                                   "image": None, "ids": set(), "current": False,
                                   "recent": False})
        term = (val.get("term") or "").rsplit("/", 1)[-1]
        start, end = _day(val.get("start")), _day(val.get("end"))
        cur = bool(term and term in cfg.terms) or bool(cfg.since and start and start >= cfg.since)
        rec = cur or bool(cfg.recent and ((start and start >= cfg.recent)
                                          or (end and end >= cfg.recent)))
        row["current"] = row["current"] or cur
        row["recent"] = row["recent"] or rec
        d = val.get("districtLabel")
        if d and (cur or rec) and d not in row["districts"] and not re.fullmatch(r"Q\d+", d):
            row["districts"].append(d)
        row["image"] = row["image"] or file_name(val.get("image"))
        ext = val.get("ext")
        if ext and cfg.id_regex:
            m = re.search(cfg.id_regex, ext, re.I)
            ext = m.group(1) if m else None
        if ext:
            row["ids"].add(norm_id(ext))
    return sorted(out.values(), key=lambda r: r["qid"])


def items(client, cfg, slug="wikidata-members"):
    """The chamber's items on Wikidata (one request)."""
    return parse(client.get_json(query_url(cfg), FEED, slug, archive=False), cfg)


# --- matching ----------------------------------------------------------------------------

def _unique(pairs):
    """{key: row} from [(key, row)] where each key has one row and each row one key."""
    by_key, by_row = {}, {}
    for key, row in pairs:
        by_key.setdefault(key, set()).add(row["qid"])
        by_row.setdefault(row["qid"], set()).add(key)
    rows = {row["qid"]: row for _k, row in pairs}
    return {k: rows[next(iter(q))] for k, q in by_key.items()
            if len(q) == 1 and len(by_row[next(iter(q))]) == 1}


def match(members, rows, cfg):
    """members: [(key, name, own id, area)]. {key: (row, how)} for the rows
    that fit exactly one member, and that member no other row."""
    got = {}
    used = set()
    if cfg.id_prop:
        by_id = {}
        for key, name, ext, _a in members:
            if ext:
                by_id.setdefault(norm_id(ext, cfg.id_strip), []).append((key, name))
        pairs = []
        for row in rows:
            for i in row["ids"]:
                for key, name in by_id.get(i, []):
                    if name_words(name) & name_words(row["name"]):
                        pairs.append((key, row))
        for k, r in _unique(pairs).items():
            got[k] = (r, "id")
            used.add(r["qid"])
    left = [m for m in members if m[0] not in got]
    if cfg.area_match:
        pairs = []
        for row in rows:
            if row["qid"] in used or not (row["current"] or row["recent"]) or not row["districts"]:
                continue
            for key, name, _e, area in left:
                if area and area_fits(area, row["districts"]) and names_fit(name, row["name"]):
                    pairs.append((key, row))
        for k, r in _unique(pairs).items():
            got[k] = (r, "area and name")
            used.add(r["qid"])
        left = [m for m in left if m[0] not in got]
    # Name alone: over every current item (matched or not) and every member,
    # so a name that also fits an item or member already matched fits two.
    pairs = []
    cur = [r for r in rows if r["current"]]
    for row in cur:
        for key, name, _e, _a in members:
            if names_fit(name, row["name"]):
                pairs.append((key, row))
    for k, r in _unique(pairs).items():
        if k not in got and r["qid"] not in used:
            got[k] = (r, "name")
            used.add(r["qid"])
    return got
