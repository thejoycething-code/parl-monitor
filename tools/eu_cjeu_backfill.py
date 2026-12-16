#!/usr/bin/env python3
"""EU: the Court of Justice's judgments since 2010, from the Publications
Office's open data (CELLAR), into eu_judgments (16 December 2026).

    python3 tools/eu_cjeu_backfill.py                       # 2010 to 2026
    python3 tools/eu_cjeu_backfill.py --since 2019 --until 2019 --dry-run

WHY. eu_judgments held 50 rows, all from April 2026 on: tools/eu_courts.py
reads Strasbourg and Luxembourg 90 days back, and nothing ever read further.
EUR-Lex's search, which the weekly uses for Luxembourg, answers a cloud
client with an AWS WAF challenge (202, empty body), never got round.

THE SOURCE. The Publications Office's SPARQL endpoint
(publications.europa.eu/webapi/rdf/sparql), keyless open data: every
judgment of the Court of Justice (CELEX 6YYYYCJNNNN) with its date and
English title. A CJEU title carries the case's keyword chain ("Reference for
a preliminary ruling - Directive 2004/38 - ... - Same-sex marriage"), so the
title is what is classified (the main taxonomy, as tools/eu_courts.py). One
query a year.

WHAT IS STORED. Only judgments on our ground (area 11 alone does not count), as the weekly's rows:
item_id 'CJEU:<celex>' (so the two never double), case_name the parties
and case number, doc_type 'CJEU judgment', conclusion the keyword chain,
url the EUR-Lex page. ONE WRITER AT A TIME. Exit 3 when a year was
unreadable.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import courts, db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "eu-cjeu"
SPARQL = "https://publications.europa.eu/webapi/rdf/sparql"
EURLEX_DOC = "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:{0}"
QUERY = """PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>
SELECT DISTINCT ?celex ?date ?title WHERE {{
 ?w cdm:resource_legal_id_celex ?celex ; cdm:work_date_document ?date .
 FILTER(REGEX(STR(?celex), "^6[0-9]{{4}}CJ"))
 FILTER(?date >= "{0}-01-01"^^<http://www.w3.org/2001/XMLSchema#date> &&
        ?date <= "{0}-12-31"^^<http://www.w3.org/2001/XMLSchema#date>)
 ?e cdm:expression_belongs_to_work ?w ;
    cdm:expression_uses_language <http://publications.europa.eu/resource/authority/language/ENG> ;
    cdm:expression_title ?title .
}}"""


def parts(title):
    """(case_name, keywords) of a CELLAR title 'Judgment ... .#Parties.#Request ....#Keywords.#Case C-1/20.'"""
    bits = [b.strip(" .") for b in (title or "").split("#") if b.strip(" .")]
    case = next((b for b in reversed(bits) if re.match(r"(Joined )?Cases? [CT]-", b)), None)
    parties = bits[1] if len(bits) > 1 else ""
    keywords = max(bits[2:], key=lambda b: b.count("—") + b.count(" - "), default="") if len(bits) > 2 else ""
    name = " ".join(x for x in (parties, "(" + case + ")" if case else "") if x).strip()
    return (name or bits[0] if bits else ""), keywords


def year_rows(client, year):
    url = SPARQL + "?" + urllib.parse.urlencode({"query": QUERY.format(year),
                                                 "format": "application/sparql-results+json"})
    reply = json.loads(client.get_bytes(url, FEED, "cj-{0}".format(year), archive=False))
    out = {}
    for b in reply["results"]["bindings"]:
        out[b["celex"]["value"]] = (b["date"]["value"][:10], b["title"]["value"])
    return out


def run(conn, client, years, today, dry_run=False, log=print):
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    known = {r[0] for r in conn.execute("SELECT item_id FROM eu_judgments")}
    read = stored = 0
    gaps = []
    for year in years:
        try:
            got = year_rows(client, year)
        except (FetchError, ValueError, KeyError) as exc:
            gaps.append("CJEU judgments of {0} unreadable: {1}".format(year, str(exc)[:120]))
            continue
        ours = 0
        for celex, (date, title) in sorted(got.items()):
            read += 1
            name, keywords = parts(title)
            res = filt.filter_item(tax, wl, "{0} {1}".format(name, keywords))
            areas = res.issue_areas or []
            # Area 11 alone (asylum and migration) is hidden, as for every
            # court (src/courts.on_ground): 18 of 24 in 2018 were asylum cases.
            if not courts.on_ground(areas) or "CJEU:" + celex in known:
                continue
            ours += 1
            stored += 1
            log("  [{0}] {1} {2}".format(",".join(map(str, areas)), date, (name + ": " + keywords)[:110]))
            if dry_run:
                continue
            conn.execute(
                "INSERT OR IGNORE INTO eu_judgments (item_id, case_name, doc_type, app_no, "
                "conclusion, date, respondent, url, areas, matched_terms, tier, first_seen, "
                "last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                ("CJEU:" + celex, name[:300], "CJEU judgment", celex, keywords[:500], date, None,
                 EURLEX_DOC.format(celex), json.dumps(areas),
                 json.dumps(res.matched_terms or []), res.tier, today, today))
        log("eu-cjeu {0}: {1} judgment(s), {2} on our ground".format(year, len(got), ours))
    if not dry_run:
        for g in gaps:
            db.record_gap(conn, FEED, g, today)
        conn.commit()
    return read, stored, gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--since", type=int, default=2010)
    ap.add_argument("--until", type=int, default=datetime.date.today().year)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=2.0, max_retries=2)
    read, stored, gaps = run(conn, client, range(args.since, args.until + 1),
                             datetime.date.today().isoformat(), dry_run=args.dry_run)
    print("eu-cjeu: {0} judgment(s) read, {1} on our ground {2}, {3} gap(s).".format(
        read, stored, "found (dry run)" if args.dry_run else "stored", len(gaps)))
    for g in gaps:
        print("  [gap] " + g)
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
