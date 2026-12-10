#!/usr/bin/env python3
"""Spain's regional deputies and their parties into esr_members (src/esr_members.py), so a clip whose
source gives a name only (the YouTube chambers, a Madrid or Basque link, Canarias) still shows the party.

    python3 tools/esr_members.py                  # read every source, store
    python3 tools/esr_members.py --dry-run        # read and print counts, store nothing
    python3 tools/esr_members.py --only es-mu,es-ct

4 December 2026 (the standing rule: fill every gap the data allows). Each region's own list where it
answers and robots.txt allows it, else the Spanish Wikipedia's legislature article, else the
official bulletin's list of the elected (Murcia; Castilla-La Mancha monthly, under Chris's robots.txt
override of 4 December 2026, that one notice only), else Wikidata; then the corrections in
config/esr-member-changes.yaml.
About fifteen requests, one at a time. A source that reads fewer rows than its floor is refused (a
changed page must not empty a parliament): its stored rows stand and the run records a [gap].
A step of jobs/es-weekly.sh. Writes esr_members, esr_reads and the shared gaps table only.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys
from urllib.parse import quote, urlencode

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import yaml  # noqa: E402

from src import db, es_regions_store, esr_members as esm  # noqa: E402
from src.pq_answers_es import pdf_text  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

FEED = esm.FEED
WIKI_API = "https://es.wikipedia.org/w/api.php"
SPARQL = "https://query.wikidata.org/sparql"

# region -> (url, parser, floor): the parliament's own list
OWN = {
    "es-cn": ("https://www.parcan.es/composicion/diputados/busqueda_por_grupo_parlamentario/11/",
              esm.parse_canarias, 60),                      # 70 seats, XI legislature
    "es-ct": ("https://www.parlament.cat/web/composicio/ple-parlament/circumscripcio-electoral/index.html",
              esm.parse_catalunya, 120),                    # 135 seats
}
# region -> (article, floor): the Spanish Wikipedia's legislature article, "Pleno" table
WIKI = {
    "es-md": ("XIII Legislatura de la Asamblea de Madrid", 120),   # 135 seats
}
# region -> the Junta Electoral's list of the elected, as the region's bulletin printed it: url, key prefix, the
# parser, floor; `every_days` reads it at most that often; `robots` False fetches it though robots.txt disallows it
BULLETIN = {
    "es-mu": {"url": "https://www.borm.es/services/anuncio/ano/2023/numero/3692/pdf", "prefix": "borm:2023-3692",
              "parse": esm.parse_proclamation, "floor": 40},                                  # 45 seats
    # Chris, 4 December 2026: "Fetch the 2023 DOCM results notice monthly, ignoring robots.txt". This one
    # notice, once a month; nothing else on docm.jccm.es, whose robots.txt disallows every document.
    "es-cm": {"url": "https://docm.jccm.es/docm/descargarArchivo.do?ruta=2023/06/16/pdf/2023_5411.pdf&tipo=rutaDocm",
              "prefix": "docm:2023-5411", "parse": esm.parse_docm_elected, "floor": 30,          # 33 seats
              "every_days": 28, "robots": False},
}
CHANGES = os.path.join(ROOT, "config", "esr-member-changes.yaml")
# region -> (deputy position item, first day of the current legislature): Wikidata, the fallback.
# Election days of the legislatures elected since 2023 (10 December 2026): Extremadura 21 December 2025,
# Aragon 8 February 2026, Castilla y Leon 15 March 2026, Andalucia 17 May 2026; the old dates kept the
# previous legislature's deputies as current.
WIKIDATA = {
    "es-ib": ("Q28137076", "2023-05-28"), "es-pv": ("Q28778415", "2024-04-21"),
    "es-ga": ("Q43198218", "2024-02-18"), "es-nc": ("Q60226157", "2023-05-28"),
    "es-ex": ("Q22999968", "2025-12-21"), "es-vc": ("Q21609684", "2023-05-28"),
    "es-cl": ("Q22998960", "2026-03-15"), "es-ri": ("Q45901806", "2023-05-28"),
    "es-an": ("Q20177806", "2026-05-17"), "es-as": ("Q63760146", "2023-05-28"),
    "es-ar": ("Q42407451", "2026-02-08"),
}


def read(client, region, plain=None):
    """(rows, source, url, floor) for one region. `plain` is the unguarded client for a bulletin read under
    a robots.txt override (BULLETIN[...]["robots"] False)."""
    if region in OWN:
        url, parse, floor = OWN[region]
        return parse(client.get_text(url, FEED, region + "-own")), "own", url, floor
    if region in WIKI:
        article, floor = WIKI[region]
        url = WIKI_API + "?" + urlencode([("action", "parse"), ("page", article), ("prop", "wikitext|revid"),
                                          ("format", "json"), ("formatversion", "2"), ("maxlag", "5")])
        p = (client.get_json(url, FEED, region + "-eswiki") or {}).get("parse") or {}
        page = "https://es.wikipedia.org/wiki/" + quote(article.replace(" ", "_"))
        return esm.parse_wiki_pleno(p.get("wikitext") or ""), "eswiki", page, floor
    if region in BULLETIN:
        b = BULLETIN[region]
        via = client if b.get("robots", True) else plain
        if via is None:
            raise ValueError("a robots.txt override needs the plain client")
        text = pdf_text(via.get_bytes(b["url"], FEED, region + "-bulletin"))
        return b["parse"](text, b["prefix"]), "bulletin", b["url"], b["floor"]
    position, since = WIKIDATA[region]
    url = SPARQL + "?format=json&query=" + quote(esm.wikidata_query(position, since), safe="")
    rows = esm.parse_wikidata(client.get_json(url, FEED, region + "-wikidata"))
    return rows, "wikidata", "https://www.wikidata.org/wiki/" + position, 0


def not_due(conn, region, today):
    """True when a bulletin read at most every N days was read within N days (and so is not fetched)."""
    every = (BULLETIN.get(region) or {}).get("every_days")
    if not every or conn is None:
        return False
    # the bulletin's own rows, not esr_reads: a region read before from another source (Wikidata) is due
    got = conn.execute("SELECT MAX(last_seen) FROM esr_members WHERE region=? AND source='bulletin' AND current=1",
                       (region,)).fetchone()
    if not got or not got[0]:
        return False
    return (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(got[0][:10])).days < every


def make_plain_client(raw_dir=None):
    """No robots guard: only for a BULLETIN entry marked robots False (a decision of Chris's, named there)."""
    return HttpClient(raw_dir=raw_dir or os.path.join(ROOT, "data", "raw"))


def make_client(raw_dir=None):
    client = guard(HttpClient(raw_dir=raw_dir or os.path.join(ROOT, "data", "raw")), FEED)
    for host in ("es.wikipedia.org", "query.wikidata.org"):
        client.set_host_throttle(host, 2.0)
    return client


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", help="archive raw payloads here instead of data/raw")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", help="comma-separated regions (es-mu,es-ct)")
    args = ap.parse_args(argv)
    regions = [r for r in list(OWN) + list(WIKI) + list(BULLETIN) + list(WIKIDATA)
               if not args.only or r in args.only.split(",")]
    client = make_client(args.raw_dir)
    plain = make_plain_client(args.raw_dir) if any(BULLETIN[r].get("robots", True) is False
                                                   for r in regions if r in BULLETIN) else None
    today = datetime.date.today().isoformat()
    conn = None if args.dry_run else es_regions_store.ensure_schema(db.connect(args.db))
    gaps = 0
    with open(CHANGES, encoding="utf-8") as fh:
        changes = yaml.safe_load(fh) or {}
    for region in regions:
        if not_due(conn, region, today):
            print("esr-members %s: read within %d days; not due" % (region, BULLETIN[region]["every_days"]))
            continue
        try:
            rows, source, url, floor = read(client, region, plain)
        except (FetchError, ValueError) as exc:
            gaps += 1
            print("  [gap] esr-members %s: not read (%s)" % (region, str(exc)[:100]))
            if conn is not None:
                conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                             (today, FEED, "%s: %s" % (region, str(exc)[:200])))
            continue
        for ch in (esm.apply_changes(rows, changes.get(region)) if rows else []):   # nothing read: no warning
            gaps += 1
            print("  [gap] esr-members %s: the change for %s fits no one deputy; check %s"
                  % (region, ch.get("name"), os.path.relpath(CHANGES, ROOT)))
        with_party = sum(1 for r in rows if r["party"])
        if len(rows) < floor:
            gaps += 1
            print("  [gap] esr-members %s: %d row(s) from %s, fewer than %d: stored rows stand"
                  % (region, len(rows), source, floor))
            continue
        print("esr-members %s: %d deputies from %s, %d with a party" % (region, len(rows), source, with_party))
        if conn is not None:
            esm.store(conn, region, rows, source, url, today)
            conn.execute("INSERT INTO esr_reads (source, last_seen, items, status) VALUES (?,?,?,?) "
                         "ON CONFLICT(source) DO UPDATE SET last_seen=excluded.last_seen, items=excluded.items, "
                         "status=excluded.status", ("members-" + region, today, len(rows), "ok"))
            conn.commit()
    if conn is not None:
        conn.commit()
        conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
