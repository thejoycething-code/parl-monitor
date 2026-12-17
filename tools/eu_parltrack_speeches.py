#!/usr/bin/env python3
"""EU: which MEP spoke in which plenary debate on our ground, January 2010 to
June 2021, from Parltrack's MEP activities dump (17 December 2026).

    python3 tools/eu_parltrack_speeches.py
    python3 tools/eu_parltrack_speeches.py --since 2016-01-01 --until 2017-01-01 --dry-run

WHY. eu_speeches starts in July 2021: the EP's open data holds no speech
before then, and its verbatim reports of earlier sittings are neither in
the open data (plenary-session-documents CRE-<term>-<date> has no files) nor
readable on doceo (a bot challenge to programs, never got round).

THE SOURCE. Parltrack's ep_mep_activities.json.zst (Open Database Licence;
credit "Parltrack"): per MEP (mep_id = the Parliament's person id) a 'CRE'
list, one entry a contribution to a plenary debate: reference
('P8_CRE-REV(2018)06-12(2-367-0000)', the sitting date inside it; the entry's
own 'date' is often Parltrack's read date, 22 November 2016), debate title,
link to the verbatim report. There are no words: this is WHO SPOKE WHERE, not
what they said.

WHAT IS STORED. eu_debate_turns, a table of its own (never eu_speeches, whose
rows carry the speaker's words and feed the stance pass): one row a
contribution on our ground (the debate title through the main taxonomy,
src.courts.on_ground), keyed on Parltrack's reference and the person.
Re-running is safe (upserts). ONE WRITER AT A TIME.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import courts, db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

import eu_parltrack_votes as ptv  # noqa: E402

FEED = "eu-parltrack-speeches"
SINCE, UNTIL = "2010-01-01", "2021-07-01"     # eu_speeches from July 2021
REF_DATE = re.compile(r"^P\d+_CRE(?:-REV)?\((\d{4})\)(\d\d)-(\d\d)")
TAIL = re.compile(r"\s+(?:\((?:debate|débat)\)|[A-Z]{2})\s*$")


def sitting_date(ref):
    m = REF_DATE.match(ref or "")
    return "{0}-{1}-{2}".format(*m.groups()) if m else None


def debate_title(title):
    t = (title or "").strip()
    for _ in range(2):
        t = TAIL.sub("", t)
    return t


def turns(activities, since=SINCE, until=UNTIL):
    """(reference, person, date, debate, url) for every contribution in range."""
    for mep in activities:
        person = str(mep.get("mep_id") or "")
        if not person:
            continue
        for c in mep.get("CRE") or []:
            date = sitting_date(c.get("reference"))
            if not date or not (since <= date < until):
                continue
            yield c["reference"], person, date, debate_title(c.get("title")), c.get("url")


def run(conn, activities, today, since=SINCE, until=UNTIL, dry_run=False, tax=None, wl=None,
        log=print):
    tax = tax if tax is not None else filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = wl if wl is not None else filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    cache, seen, stored, per_year = {}, 0, 0, {}
    for ref, person, date, debate, url in turns(activities, since, until):
        seen += 1
        if debate not in cache:
            res = filt.filter_item(tax, wl, debate)
            cache[debate] = res
        res = cache[debate]
        areas = res.issue_areas or []
        if not courts.on_ground(areas):
            continue
        stored += 1
        per_year[date[:4]] = per_year.get(date[:4], 0) + 1
        conn.execute(
            "INSERT INTO eu_debate_turns (reference, person_id, date, debate, url, areas, "
            "matched_terms, tier, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(reference, person_id) DO UPDATE SET date=excluded.date, "
            "debate=excluded.debate, url=excluded.url, areas=excluded.areas, "
            "matched_terms=excluded.matched_terms, tier=excluded.tier, last_seen=excluded.last_seen",
            (ref, person, date, debate[:500], url, json.dumps(areas),
             json.dumps(res.matched_terms or []), res.tier, today, today))
    for y in sorted(per_year):
        log("eu-parltrack-speeches {0}: {1} contribution(s) on our ground".format(y, per_year[y]))
    if dry_run:
        conn.rollback()
    else:
        conn.commit()
    return seen, stored


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--since", default=SINCE)
    ap.add_argument("--until", default=UNTIL)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=2.0, max_retries=2)
    try:
        activities = ptv.fetch(client, "ep_mep_activities.json.zst", True)
    except (FetchError, ValueError) as exc:
        detail = "Parltrack activities dump unreadable: {0}".format(str(exc)[:160])
        if not args.dry_run:
            db.record_gap(conn, FEED, detail)
        print("  [gap] " + detail)
        return 3
    seen, stored = run(conn, activities, datetime.date.today().isoformat(), args.since,
                       args.until, dry_run=args.dry_run)
    print("eu-parltrack-speeches: {0} contribution(s) {1} to {2}, {3} on our ground {4}.".format(
        seen, args.since, args.until, stored, "found (dry run)" if args.dry_run else "stored"))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
