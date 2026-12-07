"""Fetch the Politician Profiles' Biography tab: Wikidata facts and the opening
of each member's English Wikipedia article (Christopher, 23 October 2026:
"Wikipedia and other sources can help greatly").

    python3 tools/fetch_bios.py            # all five chambers -> data/bios.json
    python3 tools/fetch_bios.py --limit 20 # a quick sample
    python3 tools/fetch_bios.py --countries [--only pl,fr]  # every other country
                                           # -> data/bios-countries.json (src/country_bios.py)

How members are matched to Wikidata, by chamber (never by a guess):
  MPs, peers   P10428, the UK Parliament member id = members.id
  MLAs         P5870, the NI Assembly id = ni_members.person_id
  MSs          P2171, the TheyWorkForYou person id, which sd_members.person_id
               carries ("uk.org.publicwhip/person/26732")
  MSPs         Wikidata has no Scottish Parliament id, so a member is matched
               by name among people who have held "Member of the Scottish
               Parliament" (Q1711695); a name two such people share is skipped.

What is kept, per member (data/bios.json, committed; the build reads it and
fetches nothing): the Wikidata item, born (date and place), educated at,
occupations before Parliament, and the article's lead section as Wikipedia's
REST summary gives it, with its URL. Wikidata is CC0; the Wikipedia text is
CC BY-SA 4.0 and the page credits it, with a link, wherever it is shown.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import sys
import time
import unicodedata
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "bios.json")
UA = "parl-monitor/1.0 (CitizenGO staff monitor; https://github.com/thejoycething-code/parl-monitor)"
SPARQL = "https://query.wikidata.org/sparql"
SUMMARY = "https://en.wikipedia.org/api/rest_v1/page/summary/{0}"
EXTRACT_MAX = 1200

FIELDS = """
  OPTIONAL { ?p wdt:P569 ?born . }
  OPTIONAL { ?p wdt:P19 ?bp . ?bp rdfs:label ?bpl . FILTER(LANG(?bpl) = "en") }
  OPTIONAL { ?p wdt:P69 ?ed . ?ed rdfs:label ?edl . FILTER(LANG(?edl) = "en") }
  OPTIONAL { ?p wdt:P106 ?oc . ?oc rdfs:label ?ocl . FILTER(LANG(?ocl) = "en") }
  OPTIONAL { ?article schema:about ?p ; schema:isPartOf <https://en.wikipedia.org/> . }
"""
SELECT = ("SELECT ?p ?id ?name (SAMPLE(?born) AS ?b) (SAMPLE(?bpl) AS ?place) (GROUP_CONCAT(DISTINCT ?edl; separator=\"|\") AS ?eds) "
          "(GROUP_CONCAT(DISTINCT ?ocl; separator=\"|\") AS ?ocs) (SAMPLE(?article) AS ?wiki) WHERE { @WHERE@ "
          "?p rdfs:label ?name . FILTER(LANG(?name) = \"en\") " + FIELDS + "} GROUP BY ?p ?id ?name")
def q(where):
    return SELECT.replace("@WHERE@", where)


BY_PROP = {"uk": "P10428", "ni": "P5870", "sd": "P2171"}


def fold(name):
    name = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode().lower()
    name = re.sub(r"\b(mr|mrs|ms|miss|dr|sir|dame|lord|lady|baroness|baron|the|rt|hon|obe|mbe|cbe|kc|qc|msp|ms|mla|mp)\b", " ", name)
    return " ".join(re.sub(r"[^a-z ]", " ", name).split())


def sparql(query, attempts=3):
    url = SPARQL + "?" + urllib.parse.urlencode({"query": query, "format": "json"})
    for attempt in range(attempts):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/sparql-results+json"})
            with urllib.request.urlopen(req, timeout=120) as resp:
                return json.load(resp)["results"]["bindings"]
        except Exception as exc:                            # noqa: BLE001
            print("  wikidata retry {0}: {1}".format(attempt + 1, exc))
            time.sleep(10 * (attempt + 1))
    return []


def rows_to_facts(rows, key_of):
    out = {}
    for b in rows:
        key = key_of(b)
        if not key:
            continue
        v = lambda k: (b.get(k) or {}).get("value")              # noqa: E731
        out[key] = {"qid": v("p").rsplit("/", 1)[-1], "name": v("name"), "born": (v("b") or "")[:10] or None,
                    "place": v("place"), "edu": [x for x in (v("eds") or "").split("|") if x][:4],
                    "jobs": [x for x in (v("ocs") or "").split("|") if x and x.lower() not in ("politician",)][:5],
                    "wiki": v("wiki")}
    return out


def members(conn):
    """{chamber slug: [(key, name)]} as Politician Profiles lists them."""
    out = {"mps": [], "peers": [], "msps": [], "ms": [], "mlas": []}
    for mid, name, mp, peer in conn.execute("SELECT id, name, current_mp, current_peer FROM members WHERE current_mp=1 OR current_peer=1"):
        out["mps" if mp else "peers"].append((str(mid), name))
    for pid, name in conn.execute("SELECT person_id, name FROM sp_members WHERE is_current=1"):
        out["msps"].append((str(pid), " ".join(reversed(name.split(", ", 1))) if ", " in name else name))
    for pid, name in conn.execute("SELECT person_id, name FROM sd_members WHERE end_date IS NULL"):
        out["ms"].append((str(pid), name))
    for pid, name in conn.execute("SELECT person_id, COALESCE(display_name, name) FROM ni_members"):
        out["mlas"].append((str(pid), name))
    return out


def wiki_summary(url):
    title = urllib.parse.unquote(url.rsplit("/wiki/", 1)[-1])
    req = urllib.request.Request(SUMMARY.format(urllib.parse.quote(title, safe="")), headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            got = json.load(resp)
    except Exception:                                       # noqa: BLE001
        return None
    text = (got.get("extract") or "").strip()
    if len(text) > EXTRACT_MAX:
        text = text[:EXTRACT_MAX].rsplit(". ", 1)[0] + "."
    return {"text": text, "title": got.get("title"), "url": (got.get("content_urls") or {}).get("desktop", {}).get("page") or url}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="Wikipedia summaries to fetch (0: all)")
    ap.add_argument("--countries", action="store_true", help="the country editions, not the UK (src/country_bios.py)")
    ap.add_argument("--only", default="", help="with --countries: these country codes, comma separated")
    args = ap.parse_args(argv)
    if args.countries:
        return countries(args)
    conn = sqlite3.connect(os.path.join(ROOT, "data", "parl-monitor.db"))
    who = members(conn)
    try:
        with open(OUT, encoding="utf-8") as handle:
            old = json.load(handle)
    except (OSError, ValueError):
        old = {}
    facts = {}
    uk = rows_to_facts(sparql(q("?p wdt:P10428 ?id .")), lambda b: b["id"]["value"])
    for slug in ("mps", "peers"):
        facts.update({"{0}:{1}".format(slug, k): uk[k] for k, _n in who[slug] if k in uk})
    ni = rows_to_facts(sparql(q("?p wdt:P5870 ?id .")), lambda b: b["id"]["value"])
    facts.update({"mlas:{0}".format(k): ni[k] for k, _n in who["mlas"] if k in ni})
    sd = rows_to_facts(sparql(q("?p wdt:P2171 ?id .")), lambda b: "uk.org.publicwhip/person/" + b["id"]["value"])
    facts.update({"ms:{0}".format(k): sd[k] for k, _n in who["ms"] if k in sd})
    # (Seats are recorded per term, "Member of the 7th Scottish Parliament", a
    # subclass of the general position: hence /wdt:P279? below.)
    # By name for MSPs (no Holyrood id on Wikidata) and for Senedd members and
    # MLAs with no id there yet (most of the 2026 Senedd): first the holders of
    # the position (a light query), then the facts for the matched items only.
    for slug, position in (("msps", "Q1711695"), ("ms", "Q3406079"), ("mlas", "Q3272410")):
        holders = {}
        for b in sparql('SELECT DISTINCT ?p ?name WHERE { ?p p:P39/ps:P39/wdt:P279? wd:%s . ?p rdfs:label ?name . FILTER(LANG(?name) = "en") }' % position):
            holders.setdefault(fold(b["name"]["value"]), set()).add(b["p"]["value"].rsplit("/", 1)[-1])
        want = {}
        for k, name in who[slug]:
            if "{0}:{1}".format(slug, k) in facts:
                continue
            got = holders.get(fold(name)) or set()
            if len(got) == 1:
                want[next(iter(got))] = k                  # a name two holders share is skipped
        for chunk in [list(want)[i:i + 150] for i in range(0, len(want), 150)]:
            rows = sparql(q("VALUES ?p { %s } BIND(\"\" AS ?id)" % " ".join("wd:" + x for x in chunk)))
            for qid, f in rows_to_facts(rows, lambda b: b["p"]["value"].rsplit("/", 1)[-1]).items():
                if qid in want:
                    facts["{0}:{1}".format(slug, want[qid])] = f
            time.sleep(2)
    print("bios: wikidata matched " + ", ".join("{0} {1}/{2}".format(s, sum(1 for x in facts if x.startswith(s + ":")), len(who[s])) for s in who))
    fetched = 0
    for key, f in sorted(facts.items()):
        prev = old.get(key) or {}
        if prev.get("wiki") == f.get("wiki") and prev.get("summary"):
            f["summary"] = prev["summary"]                  # the lead section changes rarely: fetched once
            continue
        if f.get("wiki") and (not args.limit or fetched < args.limit):
            f["summary"] = wiki_summary(f["wiki"])
            fetched += 1
            time.sleep(0.2)                                 # polite: about five a second
    facts = {k: v for k, v in facts.items()}
    with open(OUT, "w", encoding="utf-8") as handle:
        json.dump(facts, handle, ensure_ascii=False, indent=0, sort_keys=True)
    print("bios: {0} member(s), {1} Wikipedia summary(ies) fetched this run -> {2}".format(len(facts), fetched, OUT))
    return 0


def countries(args):
    """Every country edition but the UK -> data/bios-countries.json."""
    sys.path.insert(0, ROOT)
    from src import country_bios, country_politicians
    from src.http import HttpClient
    conn = sqlite3.connect(os.path.join(ROOT, "data", "parl-monitor.db"))
    only = [c.strip() for c in args.only.split(",") if c.strip()]
    ccs = [c for c in country_politicians.countries() if not only or c in only]
    old = country_bios.load()
    client = HttpClient(os.path.join(ROOT, "data", "raw"))
    # Saved after every country, and no country started in the job's last
    # ten minutes, so a long run ends with what it read on disk for
    # mini_run.sh to commit (5 December 2026: timed out, nothing kept).
    budget = int(os.environ.get("JOB_TIMEOUT", "0") or 0)
    deadline = time.time() + budget - 600 if budget > 600 else None
    got = country_bios.fetch(client, conn, ccs, old=old, limit=args.limit, deadline=deadline,
                             on_country=lambda part: country_bios.save({**old, **part}))
    # What a run did not reach (a chamber or chunk that failed, a country
    # refused) keeps what it had: a member's entry is only ever replaced.
    done = {k.split(":", 1)[0] for k in got}
    country_bios.save({**old, **got})
    print("bios (countries): {0} member(s) across {1} country(ies) -> {2}".format(
        len(got), len(done), country_bios.OUT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
