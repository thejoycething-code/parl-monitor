"""Biographies for the country Politician Profiles: Wikidata facts and the
opening of each member's Wikipedia article (9 November 2026: Chris, "Add a
Wikidata pull for other countries").

    python3 tools/fetch_bios.py --countries            # every country -> data/bios-countries.json
    python3 tools/fetch_bios.py --countries --only pl,fr --limit 20

The UK's pull (tools/fetch_bios.py, data/bios.json) matches by each UK
parliament's own Wikidata ID. Here each member is matched to a Wikidata item
the way the member photos already are (src/wikidata_members.py: never a
guess, one item to one member both ways):

  * a chamber in src/member_photos.COMMONS_CHAMBERS: that chamber's own
    position items, terms and ID property, as read for its photos;
  * Canada's House: src/ca_wikidata.py (the 45th Parliament's MPs, by riding
    and name);
  * any other country (GENERIC), and the members a route left unmatched in
    the countries above (COUNTRY: a chamber with no route, such as
    Argentina's Senate): the holders of the country's legislative positions
    (a position that is a member of parliament or legislator, for that
    country), matched by name alone among the store's members, where
    exactly one item and one member fit.

Then one request per 150 matched items for the facts: born (date, place),
educated at, occupations, and the member's English Wikipedia article, else
the article in the country's own language; then each article's lead section
(the Wikipedia REST summary), fetched once and kept while the article is the
same. Wikidata is CC0; Wikipedia's text is CC BY-SA 4.0 and the Biography
tab credits it with a link (src/politicians._bio_tab).

Kept per member in data/bios-countries.json as "<cc>:<member key>",
committed by the Mini job (jobs/country-bios.sh). Reads the store, never
writes it. Runs on the Mac Mini: the cloud sessions cannot reach Wikidata.
"""

from __future__ import annotations

import json
import os
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "bios-countries.json")
FEED = "wikidata-bios"
SPARQL = "https://query.wikidata.org/sparql"
CHUNK = 150
UK_CHAMBERS = ("sd", "sp", "ni")            # the UK's own pull covers them

# Countries with no COMMONS_CHAMBERS row: the country's Wikidata item and the
# label languages, best first.
GENERIC = {
    "at": ("Q40", "de,en"), "be": ("Q31", "nl,fr,en"), "br": ("Q155", "pt,en"),
    "ch": ("Q39", "de,fr,it,en"), "es": ("Q29", "es,en"), "hr": ("Q224", "hr,en"),
    "nl": ("Q55", "nl,en"), "pt": ("Q45", "pt,en"), "pe": ("Q419", "es,en"),
    "ie": ("Q27", "en,ga"), "ca": ("Q16", "en,fr"),
}
# The countries with photo routes: their Wikidata item, so the members those
# routes leave unmatched (a chamber with no route, Argentina's or Uruguay's
# Senate) still go through the generic match. Languages from the route.
COUNTRY = {
    "au": "Q408", "ar": "Q414", "bo": "Q750", "cl": "Q298", "co": "Q739", "do": "Q786", "ec": "Q736",
    "fr": "Q142", "gt": "Q774", "hn": "Q783", "hu": "Q28", "mx": "Q96", "sk": "Q214", "sv": "Q792",
    "uy": "Q77", "us": "Q30", "de": "Q183", "it": "Q38", "pl": "Q36",
}
# Member of parliament (Q486839) and legislator (Q4175034): a country's
# chamber seats are subclasses of one of them.
SEAT_CLASSES = ("Q486839", "Q4175034")


def positions_query(country):
    return ("SELECT DISTINCT ?pos WHERE {\n"
            "  VALUES ?cls { " + " ".join("wd:" + q for q in SEAT_CLASSES) + " }\n"
            "  ?pos wdt:P279/wdt:P279? ?cls .\n"
            "  { ?pos wdt:P1001 wd:" + country + " } UNION { ?pos wdt:P17 wd:" + country + " }\n"
            "}")


def facts_query(qids, local):
    lang = (local or "en").split(",")[0]
    return ("SELECT ?p (SAMPLE(?born) AS ?b) (SAMPLE(?bpl) AS ?place) "
            "(GROUP_CONCAT(DISTINCT ?edl; separator=\"|\") AS ?eds) "
            "(GROUP_CONCAT(DISTINCT ?ocl; separator=\"|\") AS ?ocs) "
            "(SAMPLE(?article) AS ?wiki) (SAMPLE(?larticle) AS ?lwiki) WHERE {\n"
            "  VALUES ?p { " + " ".join("wd:" + q for q in qids) + " }\n"
            "  OPTIONAL { ?p wdt:P569 ?born . }\n"
            "  OPTIONAL { ?p wdt:P19 ?bp . ?bp rdfs:label ?bpl . FILTER(LANG(?bpl) = \"en\") }\n"
            "  OPTIONAL { ?p wdt:P69 ?ed . ?ed rdfs:label ?edl . FILTER(LANG(?edl) = \"en\") }\n"
            "  OPTIONAL { ?p wdt:P106 ?oc . ?oc rdfs:label ?ocl . FILTER(LANG(?ocl) = \"en\") }\n"
            "  OPTIONAL { ?article schema:about ?p ; schema:isPartOf <https://en.wikipedia.org/> . }\n"
            "  OPTIONAL { ?larticle schema:about ?p ; schema:isPartOf <https://" + lang + ".wikipedia.org/> . }\n"
            "} GROUP BY ?p")


def url_of(query):
    return "{0}?format=json&query={1}".format(SPARQL, urllib.parse.quote(query, safe=""))


def _bindings(reply):
    return ((reply or {}).get("results") or {}).get("bindings") or []


def parse_facts(reply):
    """{QID: facts} in data/bios.json's shape, plus the local article."""
    out = {}
    for b in _bindings(reply):
        v = lambda k: (b.get(k) or {}).get("value")              # noqa: E731
        qid = (v("p") or "").rsplit("/", 1)[-1]
        if not qid.startswith("Q"):
            continue
        out[qid] = {"qid": qid, "born": (v("b") or "")[:10] or None, "place": v("place"),
                    "edu": [x for x in (v("eds") or "").split("|") if x][:4],
                    "jobs": [x for x in (v("ocs") or "").split("|") if x and x.lower() != "politician"][:5],
                    "wiki": v("wiki") or v("lwiki")}
    return out


def summary_url(article):
    """The REST summary for any language's Wikipedia article URL."""
    p = urllib.parse.urlparse(article)
    title = urllib.parse.unquote(p.path.rsplit("/wiki/", 1)[-1])
    return "https://{0}/api/rest_v1/page/summary/{1}".format(p.netloc, urllib.parse.quote(title, safe=""))


def parse_summary(got, article, cap=1200):
    text = ((got or {}).get("extract") or "").strip()
    if not text:
        return None
    if len(text) > cap:
        text = text[:cap].rsplit(". ", 1)[0] + "."
    return {"text": text, "title": got.get("title"),
            "url": ((got.get("content_urls") or {}).get("desktop") or {}).get("page") or article}


# --- matching -------------------------------------------------------------------------

def _rows(conn, sql):
    return sql(conn) if callable(sql) else conn.execute(sql).fetchall()


def configured(only=None):
    """[(cc, chamber, member SQL, wikidata_members.Chamber)] from the photo routes."""
    from src import member_photos as mph
    return [r for r in mph.COMMONS_CHAMBERS if r[0] not in UK_CHAMBERS and (not only or r[0] in only)]


def roster_members(conn, cc):
    """[(key, name, None, area)] for the store's members of a country (sitting,
    or not marked gone), for the generic match: the member list where the
    country has one (src/member_profiles.SPECS), else the vote page's own
    members (Ireland, src/older_vote_pages.py), keyed as its profiles are."""
    import sqlite3
    from src import member_profiles as mp
    conn.row_factory = sqlite3.Row
    if cc in mp.SPECS:
        ros = mp.roster(conn, mp.SPECS[cc])
        return [(m.key, m.name, None, m.region) for m in ros.by_key.values() if not m.stub and m.current is not False]
    import datetime
    from src import country_politicians as cpol
    data = cpol.vote_data(conn, cc, datetime.date.today().isoformat())
    conn.row_factory = sqlite3.Row
    keys = data.get("_keys") or []
    return [(str(keys[i]), m[0], None, m[3]) for i, m in enumerate(data.get("members") or [])
            if i < len(keys) and not m[5] and m[4] is not False]


def match_country(client, conn, cc, log=print):
    """{member key: QID} for one country, from every route that fits it."""
    from src import wikidata_members as wm
    got = {}
    for _cc, chamber, _leg, sql, cfg in configured((cc,)):
        try:
            members = [tuple(r[:4]) for r in _rows(conn, sql)]
            rows = wm.items(client, cfg, slug="bios-{0}-{1}".format(cc, len(got)))
            fits = wm.match(members, rows, cfg)
        except Exception as exc:                            # noqa: BLE001
            log("  [gap] bios {0} {1}: {2}".format(cc, chamber, exc))
            continue
        for k, (row, _how) in fits.items():
            got.setdefault(str(k), row["qid"])
        log("  bios {0} {1}: {2} of {3} member(s) matched".format(cc, chamber, len(fits), len(members)))
    if cc == "ca":
        try:
            from src import ca_wikidata as cw
            for pid, row in cw.match(conn, cw.house_members(client, slug="bios-ca-house")).items():
                got.setdefault(str(pid), row.get("qid") or row.get("item", "").rsplit("/", 1)[-1])
        except Exception as exc:                            # noqa: BLE001
            log("  [gap] bios ca House: {0}".format(exc))
    if cc in GENERIC or cc in COUNTRY:
        country, langs = GENERIC.get(cc) or (COUNTRY[cc], langs_of(cc))
        try:
            pos = sorted({(b.get("pos") or {}).get("value", "").rsplit("/", 1)[-1]
                          for b in _bindings(client.get_json(url_of(positions_query(country)), FEED,
                                                             "bios-{0}-positions".format(cc), archive=False))})
            pos = [p for p in pos if p.startswith("Q")]
            members = [m for m in roster_members(conn, cc) if m[0] not in got]
            if pos and members:
                cfg = wm.Chamber(tuple(pos), since="1990-01-01", langs=langs, area_match=False)
                fits = wm.match(members, wm.items(client, cfg, slug="bios-{0}-generic".format(cc)), cfg)
                for k, (row, _how) in fits.items():
                    got.setdefault(str(k), row["qid"])
                log("  bios {0} (by name, {1} position(s)): {2} of {3} member(s) matched".format(
                    cc, len(pos), len(fits), len(members)))
        except Exception as exc:                            # noqa: BLE001
            log("  [gap] bios {0} generic: {1}".format(cc, exc))
    return {k: q for k, q in got.items() if q and str(q).startswith("Q")}


def langs_of(cc):
    if cc in GENERIC:
        return GENERIC[cc][1]
    for row in configured((cc,)):
        return row[4].langs
    return "en"


def fetch(client, conn, countries, old=None, limit=0, log=print, on_country=None, deadline=None):
    """{"<cc>:<key>": facts} for the countries given.

    on_country(out) runs after each country, so a run cut short keeps what it
    read (5 December 2026: a 2-hour run read four countries and saved none).
    deadline (time.time() value): no new country is started after it."""
    old = old or {}
    out = {}
    summaries = 0
    for cc in countries:
        if deadline is not None and time.time() >= deadline:
            log("  [gap] bios: out of time before {0}; the next run carries on".format(cc))
            break
        want = match_country(client, conn, cc, log)
        by_qid = {}
        for k, q in want.items():
            by_qid.setdefault(q, []).append(k)
        qids = sorted(by_qid)
        for i in range(0, len(qids), CHUNK):
            chunk = qids[i:i + CHUNK]
            try:
                facts = parse_facts(client.get_json(url_of(facts_query(chunk, langs_of(cc))), FEED,
                                                    "bios-{0}-facts-{1}".format(cc, i // CHUNK), archive=False))
            except Exception as exc:                        # noqa: BLE001
                log("  [gap] bios {0} facts: {1}".format(cc, exc))
                continue
            for qid, f in facts.items():
                for k in by_qid.get(qid, []):
                    out["{0}:{1}".format(cc, k)] = dict(f)
        for key in [k for k in out if k.startswith(cc + ":")]:
            f, prev = out[key], old.get(key) or {}
            if prev.get("wiki") == f.get("wiki") and prev.get("summary"):
                f["summary"] = prev["summary"]
                continue
            if f.get("wiki") and (not limit or summaries < limit):
                try:
                    f["summary"] = parse_summary(client.get_json(summary_url(f["wiki"]), FEED,
                                                                 "bios-summary", archive=False), f["wiki"])
                except Exception:                           # noqa: BLE001
                    f["summary"] = None
                summaries += 1
                time.sleep(0.2)
        log("  bios {0}: {1} member(s) with Wikidata facts".format(cc, sum(1 for k in out if k.startswith(cc + ":"))))
        if on_country:
            on_country(out)
    return out


def load(path=OUT):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return {}


def save(facts, path=OUT):
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(facts, handle, ensure_ascii=False, indent=0, sort_keys=True)
