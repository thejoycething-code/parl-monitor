"""The 45th Parliament's MPs on Wikidata, matched to the store's House members
(22 October 2026: Chris, 'Build all 4').

    from src import ca_wikidata as cw
    rows = cw.house_members(client)               # one SPARQL request
    got = cw.match(conn, rows)                    # {person_id: row}, never guessed

WHY. Two of the alternatives to the House of Commons' refused hosts need to
know which Wikidata item is which sitting MP: the members' Wikimedia Commons
photos (src/member_photos.py, the route "House of Commons") and the Library
of Parliament's ParlInfo person ID (tools/ca_parlinfo.py), which Wikidata
records as P6616. Wikidata has NO property for the House of Commons'
PersonId (checked 22 October 2026: no property's formatter URL names
ourcommons.ca), so the items are found by what they hold:

  an item with a P39 (position held) statement of Q15964890 ("member of the
  House of Commons of Canada") qualified P2937 (parliamentary term) =
  Q134270611 ("45th Canadian Parliament"), with no P582 (end time) on that
  statement: 345 items on 22 October 2026, 207 with a P18 (image).

THE QUERY is one request to query.wikidata.org/sparql (a documented API in
src/robots_guard.DOCUMENTED_APIS), with the project's User-Agent (Wikimedia's
User-Agent policy: a name and a contact). It returns, per statement: the
item, its English label, P768 (electoral district) as a label, P580/P582,
P18 and P6616.

MATCHING (never guessed; a wrong face or a wrong record is worse than none):
  1. the district's label equal, folded (accents, case, dashes), to exactly
     one sitting member's constituency, AND the label's name words all in
     that member's name (or the member's all in the label's), or the same
     surname (the last word: 'Steve MacKinnon' is the House's 'Steven
     MacKinnon' in Gatineau, 'Bobby Morrissey' its 'Robert Morrissey' in
     Egmont; a riding has one sitting member);
  2. else the label's folded name equal to exactly one sitting member's.
A Wikidata item that fits two members, or a member two items fit, matches
nothing. A riding alone never matches (a by-election winner sits in a
departed member's riding).
"""

from __future__ import annotations

import re
import unicodedata
from urllib.parse import quote, unquote

FEED = "ca-wikidata"
SPARQL = "https://query.wikidata.org/sparql"
HOUSE_POSITION = "Q15964890"     # member of the House of Commons of Canada
PARLIAMENT_45 = "Q134270611"     # 45th Canadian Parliament
QUERY = """SELECT ?item ?itemLabel ?districtLabel ?start ?end ?image ?lop WHERE {
  ?item p:P39 ?st .
  ?st ps:P39 wd:%s ; pq:P2937 wd:%s .
  OPTIONAL { ?st pq:P768 ?district }
  OPTIONAL { ?st pq:P580 ?start }
  OPTIONAL { ?st pq:P582 ?end }
  OPTIONAL { ?item wdt:P18 ?image }
  OPTIONAL { ?item wdt:P6616 ?lop }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
}""" % (HOUSE_POSITION, PARLIAMENT_45)
FILE_PATH = re.compile(r"/Special:FilePath/(.+)$")


def query_url(query=QUERY):
    return "{0}?format=json&query={1}".format(SPARQL, quote(query, safe=""))


def fold(text):
    text = unicodedata.normalize("NFKD", str(text or ""))
    text = "".join(c for c in text if not unicodedata.combining(c)).casefold()
    text = re.sub(r"[‐-―\-'’.,()]", " ", text)
    return " ".join(text.split())


def words(name):
    return {w for w in fold(name).split() if len(w) > 1}


def file_name(image_url):
    """'.../wiki/Special:FilePath/A%20B.jpg' (Wikidata's P18 value) -> 'A B.jpg'."""
    m = FILE_PATH.search(image_url or "")
    return unquote(m.group(1)) if m else None


def parse(reply):
    """[{qid, name, district, start, image, parlinfo_id}] from the SPARQL reply:
    one row per item, its statements without an end time only (an MP who left
    keeps a statement with P582). An item with two open statements (a
    by-election in another riding) keeps both districts."""
    out = {}
    for b in ((reply or {}).get("results") or {}).get("bindings") or []:
        val = {k: (v or {}).get("value") for k, v in b.items()}
        if val.get("end"):
            continue
        qid = (val.get("item") or "").rsplit("/", 1)[-1]
        if not qid.startswith("Q"):
            continue
        row = out.setdefault(qid, {"qid": qid, "name": val.get("itemLabel"), "districts": [],
                                   "start": None, "image": None, "parlinfo_id": None})
        if val.get("districtLabel") and val["districtLabel"] not in row["districts"]:
            row["districts"].append(val["districtLabel"])
        row["start"] = row["start"] or (val.get("start") or "")[:10] or None
        row["image"] = row["image"] or file_name(val.get("image"))
        lop = (val.get("lop") or "").strip()
        row["parlinfo_id"] = row["parlinfo_id"] or (lop if lop.isdigit() else None)
    return sorted(out.values(), key=lambda r: r["qid"])


def house_members(client, slug="wikidata-house-45"):
    """The 45th Parliament's sitting MPs on Wikidata (one request)."""
    return parse(client.get_json(query_url(), FEED, slug, archive=False))


def sitting_members(conn):
    """[(person_id, name, constituency)] for the House's sitting members."""
    return [(str(r[0]), r[1] or "", r[2] or "") for r in conn.execute(
        "SELECT person_id, name, constituency FROM ca_members WHERE COALESCE(sitting, 1) = 1 "
        "AND person_id NOT LIKE 'openparliament:%'")]


def match(conn_or_members, rows):
    """{person_id: row} for the Wikidata rows that fit exactly one sitting
    member (and that member no other row)."""
    members = sitting_members(conn_or_members) if hasattr(conn_or_members, "execute") \
        else list(conn_or_members)
    by_riding, by_name = {}, {}
    for pid, name, riding in members:
        if riding:
            by_riding.setdefault(fold(riding), []).append((pid, name))
        by_name.setdefault(fold(name), []).append(pid)
    fits = {}
    for row in rows:
        hit = None
        cands = []
        for d in row["districts"]:
            for pid, name in by_riding.get(fold(d), []):
                a, b = words(row["name"]), words(name)
                surname = fold(row["name"]).split()[-1:] == fold(name).split()[-1:]
                if a and b and (a <= b or b <= a or surname):
                    cands.append(pid)
        cands = list(dict.fromkeys(cands))
        if len(cands) == 1:
            hit = cands[0]
        elif not cands:
            named = by_name.get(fold(row["name"])) or []
            if len(named) == 1:
                hit = named[0]
        if hit:
            fits.setdefault(hit, []).append(row)
    return {pid: rs[0] for pid, rs in fits.items() if len(rs) == 1}
