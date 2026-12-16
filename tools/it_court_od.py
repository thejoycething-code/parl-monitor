#!/usr/bin/env python3
"""Italy: the Corte costituzionale's rulings since 2001 from its own open data,
into it_rulings (15 December 2026).

    python3 tools/it_court_od.py                          # 2010 to March 2026
    python3 tools/it_court_od.py --since 2015-01-01 --until 2015-12-31 --dry-run

WHY. it_rulings is fed by the Gazzetta Ufficiale's 1a Serie Speciale
(src/court_sources/it.py), issue by issue, and starts in March 2026: a read
from 2010 does not finish. The Court publishes every pronuncia since 1956 as
open data (dati.cortecostituzionale.it, "Scarica i dati", updated daily):
P_json2001_oggi.zip holds one zip a year, each one JSON file
{"elenco_pronunce": [...]} in Latin-1, with the ECLI, number, year, decision
and deposit dates, the type (S sentenza, O ordinanza), the epigrafe (which
provisions of which law were referred) and the dispositivo. One download,
about 57 MB, read in memory.

WHAT IS STORED. One row per pronuncia under the Gazzetta reader's key
('it:<n>/<year>'), so a ruling both sources hold is one row; title
"Sentenza n. 1/2015 (12/01/2015): <epigrafe, opening>", summary the epigrafe,
decision the dispositivo, url the Court's own page. Classification is
src/courts.upsert's, over title, summary and decision (never the reasoning).

ONE WRITER AT A TIME on data/parl-monitor.db. Exit 3 when gaps were recorded.
"""

from __future__ import annotations

import argparse
import datetime
import html
import io
import json
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import courts, db  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

CC = "it"
FEED = "it-courts"
COURT = "Corte costituzionale"
SOURCE = "dati.cortecostituzionale.it (open data)"
DUMP = "https://dati.cortecostituzionale.it/opendata/distribuzione/pronunce/P_json2001_oggi.zip"
PAGE = "https://www.cortecostituzionale.it/scheda-pronuncia/{0}/{1}"
KINDS = {"S": "Sentenza", "O": "Ordinanza"}
GAZZETTA_FROM = "2026-03-22"


def iso(d):
    m = re.match(r"(\d{2})/(\d{2})/(\d{4})", d or "")
    return "{0}-{1}-{2}".format(m.group(3), m.group(2), m.group(1)) if m else None


def tidy(text):
    return re.sub(r"\s+", " ", html.unescape(text or "")).strip()


def records(blob, years):
    """Every pronuncia of the given years from the outer zip."""
    outer = zipfile.ZipFile(io.BytesIO(blob))
    for name in outer.namelist():
        m = re.search(r"_(\d{4})_json\.zip$", name)
        if not m or int(m.group(1)) not in years:
            continue
        inner = zipfile.ZipFile(io.BytesIO(outer.read(name)))
        for member in inner.namelist():
            if member.endswith(".json"):
                data = json.loads(inner.read(member).decode("cp1252"))
                for p in data.get("elenco_pronunce") or []:
                    yield p


def row_of(p):
    num, year = str(p.get("numero_pronuncia") or "").strip(), str(p.get("anno_pronuncia") or "").strip()
    date = iso(p.get("data_decisione")) or iso(p.get("data_deposito"))
    if not num.isdigit() or not year.isdigit() or not date:
        return None
    kind = KINDS.get((p.get("tipologia_pronuncia") or "").strip(), "Pronuncia")
    epi = tidy(p.get("epigrafe"))
    epi = re.sub(r"^ha pronunciato la seguente\s*(SENTENZA|ORDINANZA)?\s*", "", epi, flags=re.I)
    head = (epi[:180].rsplit(" ", 1)[0] + " ...") if len(epi) > 180 else epi
    return {
        "ruling_key": "it:{0}/{1}".format(int(num), year),
        "court": COURT,
        "kind": "ruling",
        "case_no": "{0} n. {1}/{2}".format(kind, int(num), year),
        "date": date,
        "title": "{0} n. {1}/{2} ({3}){4}".format(kind, int(num), year, p.get("data_decisione") or date,
                                                  ": " + head if head else ""),
        "summary": epi or None,
        "decision": tidy(p.get("dispositivo")) or None,
        "formation": None,
        "url": PAGE.format(year, int(num)),
        "source": SOURCE,
    }


def run(conn, client, since, until, today, dry_run=False, log=print):
    gaps = []
    try:
        blob = client.get_bytes(DUMP, FEED, "open-pronunce-2001", archive=False, timeout=300)
    except FetchError as exc:
        return 0, 0, ["the Court's open-data pronunce were unreadable: {0}".format(str(exc)[:140])]
    tax = courts.load_taxonomy(CC)
    years = set(range(int(since[:4]), int(until[:4]) + 1))
    read = ours = 0
    try:
        for p in records(blob, years):
            row = row_of(p)
            if not row or not since <= row["date"] <= until:
                continue
            read += 1
            if dry_run:
                areas = courts.classify(tax, row["title"], row["summary"], row["decision"])[0]
            else:
                _new, areas = courts.upsert(conn, CC, row, tax, today)
            if courts.on_ground(json.dumps(areas)):
                ours += 1
                log("  [{0}] {1} {2}".format(",".join(map(str, areas)), row["date"], row["title"][:90]))
    except (zipfile.BadZipFile, ValueError, KeyError) as exc:
        gaps.append("the open-data archive could not be read: {0}".format(str(exc)[:140]))
    if not dry_run:
        for g in gaps:
            db.record_gap(conn, FEED, g, today)
        conn.commit()
    log("it-court-od: {0} pronunce {1} to {2}, {3} on our ground, {4} gap(s){5}.".format(
        read, since, until, ours, len(gaps), " (dry run)" if dry_run else ""))
    return read, ours, gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    today = datetime.date.today().isoformat()
    ap.add_argument("--since", default="2010-01-01")
    # The Gazzetta reader holds the Court from 23 March 2026: those rows keep its
    # source and links.
    ap.add_argument("--until", default=GAZZETTA_FROM)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db if not args.dry_run else ":memory:"))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=1.0, max_retries=1)
    _read, _ours, gaps = run(conn, client, args.since, args.until, today, dry_run=args.dry_run)
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
