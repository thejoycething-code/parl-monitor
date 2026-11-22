#!/usr/bin/env python3
"""Councils, councillors and local election results -> the store (Christopher,
25 October 2026: "Collect council data and local elections now and insert that
data into the constituencies section").

    python3 tools/pull_councils.py                 # everything
    python3 tools/pull_councils.py --no-wiki       # skip the local election results
    python3 tools/pull_councils.py --limit 5       # results for five councils only
    python3 tools/pull_councils.py --if-empty      # the deploy: only if the store has none yet

Sources, all open:

  * Open Council Data UK (opencouncildata.co.uk; its CSV downloads are public
    domain, the site CC BY-SA, credited on the pages): every UK councillor
    with ward and party (the latest year's file), and each council's party
    composition for every year since 2016, with its ONS code.
  * ONS Open Geography lookups (OGL): ward to Westminster seat, district and
    county or unitary authority; and in England's two-tier areas, ward to
    county electoral division. Councillors are matched to wards (district and
    unitary councils) or divisions (county councils) by name within their
    council, so a seat page can list the councillors whose wards fall in it.
  * Each council's latest election article on English Wikipedia (CC BY-SA,
    the article URL stored on every row): found by listing every article that
    starts with a year from the last six and ends "Council election", then
    ward results from its "Election box" templates, read through the
    MediaWiki API. Councils whose article has no
    election boxes (many use plain tables) are reported, not guessed.

Democracy Club's candidates site, which holds local results, asks crawlers
not to read it (robots.txt: Disallow *), so it is not used.

Tables (src/db.py): council, council_history, councillors, council_wards,
local_results. Each run replaces what it read, so a re-run corrects.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import sys
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
import pull_seat_results as psr  # noqa: E402   (the Wikipedia template reader)

FEED = "councils"
OCD = "https://www.opencouncildata.co.uk/"
COUNCILLORS = OCD + "csv2.php?y={0}"
HISTORY = OCD + "history2016-26.csv"
ONS = ("https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/{0}/FeatureServer/0/query"
       "?where=1%3D1&outFields=*&f=json&returnGeometry=false&resultOffset={1}&resultRecordCount=2000")
WARDS = "WD25_PCON24_LAD25_CTYUA25_UK_LU"
DIVISIONS = "WD25_LAD25_CTY25_CED25_EN_LU"
SEARCH = ("https://en.wikipedia.org/w/api.php?action=query&format=json&formatversion=2&list=search"
          "&srlimit=10&srnamespace=0&srsearch={0}")
PARTY_COLS = (("con", "Conservative"), ("lab", "Labour"), ("ld", "Liberal Democrats"), ("green", "Green"),
              ("ukip", "UKIP"), ("ref", "Reform UK"), ("pc", "Plaid Cymru"), ("snp", "SNP"), ("other", "Other"))


def norm(name):
    s = (name or "").lower().replace("&", "and").replace("'", "")
    s = re.sub(r"\b(ward|division|electoral division|the)\b", " ", s)
    s = " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())
    return re.sub(r" ed$", "", s)          # ONS county divisions end " ED": "Abbey ED"


def ons_rows(client, service):
    out, offset = [], 0
    while True:
        data = client.get_json(ONS.format(service, offset), FEED, "ons-%s-%d" % (service, offset), archive=False)
        feats = data.get("features") or []
        out += [f["attributes"] for f in feats]
        if not data.get("exceededTransferLimit") and len(feats) < 2000:
            return out
        offset += len(feats)


def _num(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def history_rows(text):
    """Open Council Data's composition history -> rows with the ONS code carried
    back from the council's latest row (its council id is stable)."""
    rows = list(csv.DictReader(io.StringIO(text.lstrip("﻿"))))
    code_by_id = {}
    for r in rows:
        code = (r.get("") or r.get(None) or "")
        if isinstance(code, list):
            code = code[0] if code else ""
        code = code.strip() or (list(r.values())[-1] or "").strip()
        if re.match(r"^[ENSW]\d{8}$", code):
            code_by_id[r["council id"]] = code
    out = []
    for r in rows:
        out.append({"code": code_by_id.get(r["council id"]), "name": r["authority"], "year": _num(r["year"]),
                    "total": _num(r["total"]), "seats": {k: _num(r.get(k)) or 0 for k, _ in PARTY_COLS},
                    "control": (r.get("majority") or "").strip()})
    return out


ALLPAGES = ("https://en.wikipedia.org/w/api.php?action=query&format=json&formatversion=2&list=allpages"
            "&apnamespace=0&apfilterredir=nonredirects&aplimit=500&apprefix={0}{1}")
SUFFIX = {"council", "borough", "district", "city", "county", "metropolitan", "london", "royal", "unitary", "authority"}


def council_key(name):
    """'Blackburn with Darwen Borough Council' and 'Blackburn with Darwen' -> one key."""
    words = norm(name).split()
    while len(words) > 1 and words[-1] in SUFFIX and words[-2] != "of":     # "City of London" keeps London
        words.pop()
    while len(words) > 1 and words[0] in ("royal", "borough", "of", "city", "county") and " ".join(words[:2]) != "city of":
        words.pop(0)
    if words[:2] == ["city", "of"] and words[2:] != ["london"]:      # "City of York Council" is York's council
        words = words[2:]
    return " ".join(words)


def election_titles(client, years):
    """{council key: (year, title)} for the newest '<year> ... Council election' article per council."""
    best = {}
    for year in years:
        cont = ""
        while True:
            data = client.get_json(ALLPAGES.format(quote("%d " % year), cont), FEED, "wiki-allpages", archive=False)
            for pg in (data.get("query") or {}).get("allpages") or []:
                m = re.match(r"^(\d{4}) (.+? council) elections?$", pg["title"], re.I)
                if m and "by-election" not in pg["title"].lower():
                    key = council_key(m.group(2))
                    if key not in best or best[key][0] < year:
                        best[key] = (year, pg["title"])
            nxt = (data.get("continue") or {}).get("apcontinue")
            if not nxt:
                break
            cont = "&apcontinue=" + quote(nxt)
    return best


def ward_results(text):
    """A council election article -> [(ward, [candidate rows])] from its election boxes."""
    out, current = [], None
    for name, p in psr.templates(text):
        low = name.lower()
        if low.startswith("election box begin"):
            title = psr.plain(p.get("title", ""))
            title = re.sub(r"\s*\(\d+ seats?\)\s*$", "", title, flags=re.I)
            title = re.sub(r"^.*?:\s*", "", title) if ":" in title and "election" in title.split(":")[0].lower() else title
            current = [title.strip(), []]
            out.append(current)
        elif current is not None and low.startswith("election box") and "candidate" in low:
            cand = psr.plain(p.get("candidate", ""))
            if cand:
                current[1].append({"candidate": cand, "party": psr.party_name(p.get("party", "")),
                                   "votes": psr._int(psr.plain(p.get("votes", ""))),
                                   "share": psr._float(psr.plain(p.get("percentage", ""))),
                                   "elected": 1 if "winning" in low else 0})
        elif low.startswith("election box end"):
            current = None
    return [(w, rows) for w, rows in out if rows]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-wiki", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--year", type=int, default=2026, help="the councillors file to read")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--if-empty", action="store_true", help="do nothing if the store already has councils (the deploy)")
    args = ap.parse_args(argv)
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=1.0)
    conn = db.init_db(db.connect(args.db))
    if args.if_empty and conn.execute("SELECT 1 FROM local_results LIMIT 1").fetchone():
        print("councils: already filled; nothing to do")
        return 0

    # councils and their history
    hist = history_rows(client.get_text(HISTORY, FEED, "ocd-history", archive=False))
    latest = {}
    for r in hist:
        if r["code"] and (r["code"] not in latest or r["year"] > latest[r["code"]]["year"]):
            latest[r["code"]] = r
    conn.execute("DELETE FROM council_history")
    conn.executemany("INSERT OR REPLACE INTO council_history (code, name, year, total, seats, control) VALUES (?, ?, ?, ?, ?, ?)",
                     [(r["code"], r["name"], r["year"], r["total"], json.dumps(r["seats"]), r["control"]) for r in hist if r["code"]])
    by_name = {norm(r["name"]): code for code, r in latest.items()}

    # wards and divisions
    wards = ons_rows(client, WARDS)
    divisions = ons_rows(client, DIVISIONS)
    conn.execute("DELETE FROM council_wards")
    conn.executemany("INSERT OR REPLACE INTO council_wards (ward_code, ward, lad_code, pcon_code, ctyua_code, ced_code, ced) VALUES (?, ?, ?, ?, ?, ?, ?)",
                     [(w["WD25CD"], w["WD25NM"], w["LAD25CD"], w.get("PCON24CD"), w.get("CTYUA25CD"),
                       None, None) for w in wards])
    for d in divisions:
        conn.execute("UPDATE council_wards SET ced_code = ?, ced = ? WHERE ward_code = ?", (d["CED25CD"], d["CED25NM"], d["WD25CD"]))
    ward_key = {(w["LAD25CD"], norm(w["WD25NM"])): w["WD25CD"] for w in wards}
    div_key = {}
    for d in divisions:
        div_key[(d["CTY25CD"], norm(d["CED25NM"]))] = d["CED25CD"]

    # councillors
    text = client.get_text(COUNCILLORS.format(args.year), FEED, "ocd-councillors", archive=False)
    conn.execute("DELETE FROM councillors")
    rows, matched, unknown = [], 0, set()
    for r in csv.DictReader(io.StringIO(text.lstrip("﻿"))):
        code = by_name.get(norm(r["Council"]))
        if not code:
            unknown.add(r["Council"])
            continue
        ward = r["Ward Name"]
        wcode = ward_key.get((code, norm(ward))) or div_key.get((code, norm(ward)))
        matched += 1 if wcode else 0
        rows.append((code, ward, wcode, r["Councillor Name"], r["Party Name"], r.get("Next Election") or None))
    conn.executemany("INSERT INTO councillors (council_code, ward, ward_code, name, party, next_election) VALUES (?, ?, ?, ?, ?, ?)", rows)
    nxt = {}
    for code, _w, _wc, _n, _p, when in rows:
        if when:
            nxt[code] = min(nxt.get(code, when), when)
    for code, r in latest.items():
        conn.execute("INSERT INTO council (code, name, year, total, seats, control, next_election) VALUES (?, ?, ?, ?, ?, ?, ?) "
                     "ON CONFLICT(code) DO UPDATE SET name = excluded.name, year = excluded.year, total = excluded.total, "
                     "seats = excluded.seats, control = excluded.control, next_election = excluded.next_election",   # keeps last_election
                     (code, r["name"], r["year"], r["total"], json.dumps(r["seats"]), r["control"], nxt.get(code)))
    conn.commit()
    print("councils: %d councils, %d history rows, %d wards, %d councillors (%d matched to a ward or division)%s" % (
        len(latest), len(hist), len(wards), len(rows), matched,
        "; councils not in the history file: " + ", ".join(sorted(unknown)) if unknown else ""))

    # latest local election results from Wikipedia
    if args.no_wiki:
        return 0
    codes = sorted(latest)
    if args.limit:
        codes = codes[:args.limit]
    found, missing, n_rows = {}, [], 0
    titles_by_key = election_titles(client, range(args.year, args.year - 6, -1))   # every council has voted within five years
    for code in codes:
        hit = titles_by_key.get(council_key(latest[code]["name"]))
        if hit:
            found[code] = hit
        else:
            missing.append(latest[code]["name"])
    titles = sorted({t for _y, t in found.values()})
    texts = {}
    for i in range(0, len(titles), 20):
        chunk = titles[i:i + 20]
        data = client.get_json(psr.API.format("|".join(quote(t) for t in chunk)), FEED, "wiki-local", archive=False)
        for pg in (data.get("query") or {}).get("pages") or []:
            revs = pg.get("revisions") or []
            if revs:
                texts[pg["title"]] = revs[0]["slots"]["main"]["content"]
        for t in chunk:                       # a batch can drop a long article's content: ask again on its own
            if t not in texts:
                one = client.get_json(psr.API.format(quote(t)), FEED, "wiki-local-one", archive=False)
                pgs = (one.get("query") or {}).get("pages") or []
                if pgs and pgs[0].get("revisions"):
                    texts[t] = pgs[0]["revisions"][0]["slots"]["main"]["content"]
    for code in codes:                         # no current article: nothing stale stays behind
        if code not in found:
            conn.execute("DELETE FROM local_results WHERE council_code = ?", (code,))
            conn.execute("UPDATE council SET last_election = NULL, wiki_url = NULL WHERE code = ?", (code,))
    no_boxes = []
    for code, (year, title) in found.items():
        results = ward_results(texts.get(title, ""))
        conn.execute("DELETE FROM local_results WHERE council_code = ?", (code,))
        if not results:
            no_boxes.append(latest[code]["name"])
            conn.execute("UPDATE council SET last_election = ?, wiki_url = ? WHERE code = ?",
                         (str(year), psr.WIKI.format(quote(title.replace(" ", "_"))), code))
            continue
        url = psr.WIKI.format(quote(title.replace(" ", "_")))
        for ward, cands in results:
            cands.sort(key=lambda c: -(c["votes"] or 0))
            for pos, c in enumerate(cands, 1):
                conn.execute("INSERT OR REPLACE INTO local_results (council_code, election, ward, position, candidate, party, votes, share, elected, url) "
                             "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                             (code, str(year), ward, pos, c["candidate"], c["party"], c["votes"], c["share"], c["elected"], url))
                n_rows += 1
        conn.execute("UPDATE council SET last_election = ?, wiki_url = ? WHERE code = ?", (str(year), url, code))
    conn.commit()
    print("local results: %d councils with ward results, %d rows; no article found for %d; article without election boxes for %d" % (
        len(found) - len(no_boxes), n_rows, len(missing), len(no_boxes)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
