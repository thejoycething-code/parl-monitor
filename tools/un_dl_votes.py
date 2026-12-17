#!/usr/bin/env python3
"""UN: how every member state voted in the General Assembly and the Security
Council, 2010 to now, from the UN Digital Library's voting data (17 December
2026).

    python3 tools/un_dl_votes.py                         # 2010 to this year
    python3 tools/un_dl_votes.py --since 2022 --until 2022 --dry-run

WHY. un_votes held one Human Rights Council session (A/HRC/58/2, 747 rows)
and nothing from New York: the matrix's UN votes light was green on the
Geneva reader alone, with no General Assembly or Security Council record at
all, and nothing before 2025.

THE SOURCE. The Digital Library's "Voting Data" collection
(digitallibrary.un.org/search?cc=Voting+Data&of=xm), keyless MARCXML, one
record per resolution or decision: 245 title, 791 symbol, 952 meeting
record, 981 body, 991 agenda item (document, number, title, subject), 992
date, 996 tally (yes, no, abstain, non-voting, members), and one 967 per
member state (c ISO code, e name, d Y/N/A, blank = did not vote). Texts
adopted without a vote are records too (591 'ADOPTED WITHOUT VOTE', no
967 d): stored as resolutions with no state rows. Asked a year at a time
(992__a:YYYY*), 100 records a page, 2 s apart: some 400 records a year.

WHAT IS STORED. Every record in un_resolutions (areas from the main
taxonomy on title, agenda title and subject; on our ground = src.courts
.on_ground), and every state's position on every recorded vote in
un_state_votes (for / against / abstain / not voting). Re-running is safe
(upserts by the Library's record id). ONE WRITER AT A TIME. Exit 3 when a
year could not be read whole.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import urllib.parse
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import courts, db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "un-dl-votes"
SEARCH = "https://digitallibrary.un.org/search"
RECORD = "https://digitallibrary.un.org/record/{0}"
PAGE = 100
MAX_PAGES = 20               # 2,000 records a year; a year holds some 400
NS = {"m": "{http://www.loc.gov/MARC21/slim}"[1:-1]}  # a namespace, never fetched
POSITION = {"Y": "for", "N": "against", "A": "abstain"}

def _subs(field):
    return {s.get("code"): (s.text or "").strip() for s in field.findall("m:subfield", NS)}


def parse(xml_bytes):
    """MARCXML page -> list of dicts, one per record."""
    root = ET.fromstring(xml_bytes)
    out = []
    for rec in root.findall("m:record", NS):
        rid = next((c.text for c in rec.findall("m:controlfield", NS) if c.get("tag") == "001"), None)
        if not rid:
            continue
        f = {}
        states = []
        for df in rec.findall("m:datafield", NS):
            tag = df.get("tag")
            s = _subs(df)
            if tag == "967":
                if s.get("c"):
                    states.append((s["c"], s.get("e") or "", s.get("d") or ""))
            else:
                f.setdefault(tag, s)
        title = " ".join(x for x in (f.get("245", {}).get("a"), f.get("245", {}).get("b"))
                         if x).strip(" :/")
        tally = f.get("996", {})

        def num(k):
            v = tally.get(k)
            return int(v) if v and v.isdigit() else None
        recorded = any(d for _, _, d in states)
        out.append({
            "record_id": rid.strip(),
            "symbol": f.get("791", {}).get("a"),
            "body": f.get("981", {}).get("a"),
            "meeting": f.get("952", {}).get("a"),
            "date": f.get("992", {}).get("a") or f.get("269", {}).get("a"),
            "title": title,
            "agenda_item": " ".join(x for x in (f.get("991", {}).get("a"),
                                                f.get("991", {}).get("b")) if x) or None,
            "agenda_title": f.get("991", {}).get("c"),
            "subject": f.get("991", {}).get("d"),
            "vote_note": f.get("591", {}).get("a"),
            "yes": num("b"), "no": num("c"), "abstain": num("d"),
            "non_voting": num("e"), "members": num("f"),
            "states": [(c, n, POSITION.get(d, "not voting")) for c, n, d in states] if recorded else [],
        })
    return out


def year_records(client, year, log=print):
    """Every record dated in the year, page by page. Raises FetchError."""
    got = []
    for page in range(MAX_PAGES):
        q = urllib.parse.urlencode({"cc": "Voting Data", "ln": "en", "of": "xm", "rg": PAGE,
                                    "jrec": page * PAGE + 1, "p": "992__a:{0}*".format(year)})
        body = client.get_bytes(SEARCH + "?" + q, FEED, "{0}-p{1}".format(year, page + 1))
        recs = parse(body)
        got.extend(recs)
        if len(recs) < PAGE:
            return got
    log("  un-dl {0}: stopped at {1} pages ({2} records); more may be held".format(
        year, MAX_PAGES, len(got)))
    return got


def store(conn, recs, tax, wl, today):
    ours = 0
    for r in recs:
        res = filt.filter_item(tax, wl, " ".join(x for x in (r["title"], r["agenda_title"],
                                                             r["subject"]) if x))
        areas = res.issue_areas or []
        if courts.on_ground(areas):
            ours += 1
        conn.execute(
            "INSERT INTO un_resolutions (record_id, symbol, body, meeting, date, title, "
            "agenda_item, agenda_title, subject, vote_note, yes, no, abstain, non_voting, "
            "members, areas, matched_terms, tier, url, first_seen, last_seen) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(record_id) DO UPDATE SET "
            "symbol=excluded.symbol, body=excluded.body, meeting=excluded.meeting, "
            "date=excluded.date, title=excluded.title, agenda_item=excluded.agenda_item, "
            "agenda_title=excluded.agenda_title, subject=excluded.subject, "
            "vote_note=excluded.vote_note, yes=excluded.yes, no=excluded.no, "
            "abstain=excluded.abstain, non_voting=excluded.non_voting, members=excluded.members, "
            "areas=excluded.areas, matched_terms=excluded.matched_terms, tier=excluded.tier, "
            "last_seen=excluded.last_seen",
            (r["record_id"], r["symbol"], r["body"], r["meeting"], r["date"], r["title"],
             r["agenda_item"], r["agenda_title"], r["subject"], r["vote_note"], r["yes"], r["no"],
             r["abstain"], r["non_voting"], r["members"], json.dumps(areas),
             json.dumps(res.matched_terms or []), res.tier, RECORD.format(r["record_id"]),
             today, today))
        for code, name, pos in r["states"]:
            conn.execute(
                "INSERT INTO un_state_votes (record_id, state_code, state, position) "
                "VALUES (?,?,?,?) ON CONFLICT(record_id, state_code) DO UPDATE SET "
                "state=excluded.state, position=excluded.position",
                (r["record_id"], code, name, pos))
    return ours


def run(conn, client, years, today, dry_run=False, log=print):
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    totals = {"records": 0, "recorded": 0, "positions": 0, "ours": 0}
    gaps = []
    for year in years:
        try:
            recs = year_records(client, year, log=log)
        except (FetchError, ET.ParseError) as exc:
            gaps.append("UN voting data of {0} unreadable: {1}".format(year, str(exc)[:120]))
            continue
        recorded = [r for r in recs if r["states"]]
        ours = store(conn, recs, tax, wl, today)
        if dry_run:
            conn.rollback()
        else:
            conn.commit()
        totals["records"] += len(recs)
        totals["recorded"] += len(recorded)
        totals["positions"] += sum(len(r["states"]) for r in recorded)
        totals["ours"] += ours
        log("un-dl {0}: {1} record(s), {2} recorded vote(s), {3} on our ground".format(
            year, len(recs), len(recorded), ours))
    if not dry_run:
        for g in gaps:
            db.record_gap(conn, FEED, g, today)
        conn.commit()
    return totals, gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--since", type=int, default=2010)
    ap.add_argument("--until", type=int, default=datetime.date.today().year)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=2.0, max_retries=2)
    totals, gaps = run(conn, client, range(args.until, args.since - 1, -1),
                       datetime.date.today().isoformat(), dry_run=args.dry_run)
    print("un-dl-votes: {records} record(s), {recorded} recorded vote(s), {positions} state "
          "position(s), {ours} on our ground ".format(**totals)
          + ("found (dry run)" if args.dry_run else "stored") + ", {0} gap(s).".format(len(gaps)))
    for g in gaps:
        print("  [gap] " + g)
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
