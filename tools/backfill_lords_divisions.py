#!/usr/bin/env python3
"""House of Lords divisions into the ledger, 2010 to today, by the weekly's rule.

    python3 tools/backfill_lords_divisions.py                        # 2010-01-01 to today
    python3 tools/backfill_lords_divisions.py 2026-01-01 2026-04-30
    python3 tools/backfill_lords_divisions.py --dry-run              # report, ledger nothing
    python3 tools/backfill_lords_divisions.py --from-plan data/lords-divisions-backfill-dry-run.json
        # ledger what the dry run decided: only the breakdown calls, so a
        # store re-pulled before publishing is filled again in minutes

Chris, 29 November 2026: the Monitor should hold Lords votes back to 2010 as it
does Commons votes. tools/backfill_divisions.py finds divisions by searching
the division sweep terms in their TITLES. That serves the Commons, whose
titles name the clause, but a Lords division is titled with the bare Bill, so
the term search never found a vote on the Children's Wellbeing and Schools Bill
or the Crime and Policing Bill: no sweep term is in those names.

So this lists EVERY Lords division in the range (lordsvotes-api, keyless,
paged by year) and applies the weekly sweep's own rule (run_weekly._divisions):

  TITLE   -- a tier-1 taxonomy term or a watched Bill in the title ledgers the
             voters under the title's areas, as tools/backfill_divisions.py
             does. Except a broad omnibus Bill (filter.broad_only): its name
             says nothing of the amendment, so it goes the clause route.
  CLAUSE  -- otherwise, the amendment named in the motion notes ("moved
             amendment 73") is read from the Bills API (src/clausetext.py), and
             the voters are ledgered only on the areas whose tier-1 term is in
             that amendment's stated purpose (clausetext.gated). Older sessions
             the Bills API does not carry are reported as gaps, never guessed.

Already-ledgered divisions are skipped (record_votes upserts, so a re-run is
safe either way). Motion notes become each event's excerpt, as on every
Lords vote since 11 August 2026, and no stance is written here: the next
scoring pass scores the new refs as it scores any other.

Writes data/lords-divisions-backfill.json: what was ledgered, by which route,
and every gap.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import clausetext, db, filter as filt, intel  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.ingest import divisions  # noqa: E402

DEFAULT_START = "2010-01-01"
REPORT = os.path.join(ROOT, "data", "lords-divisions-backfill.json")


def list_divisions(client, start, end):
    """Every Lords division in [start, end], one paged call per calendar year."""
    out, s = {}, datetime.date.fromisoformat(start)
    e = datetime.date.fromisoformat(end)
    while s <= e:
        stop = min(datetime.date(s.year, 12, 31), e)
        for dv in divisions.fetch_lords_divisions(client, s.isoformat(), stop.isoformat()):
            if dv.id and dv.date:
                out[dv.id] = dv
        s = datetime.date(s.year + 1, 1, 1)
    return sorted(out.values(), key=lambda d: (d.date, d.id))


def decide(dv, tax, wl, reader):
    """(areas, route, why) for one division; areas None when it stays out."""
    r = filt.filter_item(tax, wl, dv.title or "")
    if r.matched() and (r.tier == 1 or r.watchlist_hits) and not filt.broad_only(r, wl):
        return r.issue_areas, "title", ", ".join((r.matched_terms + r.watchlist_hits)[:3])
    lk = reader.lookup(dv.title, dv.date, "Lords", dv.notes, dv.id)
    if lk.status == "none":
        return None, None, None
    got, labels = clausetext.match(lk, tax, wl)
    if not labels:
        return None, "gap" if lk.gap else None, lk.gap
    gate = clausetext.gated(lk, labels, tax, wl, got)
    if gate is None:
        return None, "clause-held", clausetext.describe(lk, labels)
    return gate.issue_areas, "clause", clausetext.describe(lk, labels)


def ledger_one(conn, client, row, report):
    """Fetch one division's voters and ledger them under row['areas']."""
    try:
        division, voters = divisions.fetch_lords_breakdown(client, row["id"])
    except FetchError as exc:
        row["why"] = "breakdown unavailable: {0}".format(exc.cause)
        report["gaps"].append(row)
        print("  [gap] division {0}: {1}".format(row["id"], exc.cause))
        return None
    division.house = "Lords"
    n = intel.record_votes(conn, division, voters, "l", row["areas"])
    row["voters"] = n
    report["ledgered"].append(row)
    print("  {0} {1} {2} {3} ({4} voters): {5}".format(
        row["date"], row["id"], row["route"], row["areas"], n, row["title"][:70]), flush=True)
    return n


def ledger_plan(conn, client, path, have):
    """Ledger what a dry run decided; its held and gap rows carry over as they were."""
    with open(path, encoding="utf-8") as fh:
        plan = json.load(fh)
    report = dict(plan, ledgered=[], plan=os.path.relpath(path, ROOT))
    events = 0
    for row in plan["ledgered"]:
        if row["id"] in have:
            continue
        events += ledger_one(conn, client, dict(row), report) or 0
    with open(REPORT, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=1, ensure_ascii=False)
    print("done: {0} divisions ledgered from the plan, {1} vote events".format(
        len(report["ledgered"]), events))
    conn.close()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("start", nargs="?", default=DEFAULT_START)
    ap.add_argument("end", nargs="?", default=datetime.date.today().isoformat())
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--from-plan", metavar="JSON",
                    help="ledger the divisions a dry run decided (its -dry-run.json), "
                         "without listing or reading clause text again")
    ap.add_argument("--throttle", type=float, default=1.0,
                    help="seconds between calls to one host (a public API: be polite)")
    args = ap.parse_args(argv)

    store = os.path.join(ROOT, "data", "parl-monitor.db")
    # A dry run writes nothing, not even the clause-text cache.
    conn = db.connect(store) if args.dry_run else db.init_db(db.connect(store))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=args.throttle)
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    reader = clausetext.ClauseReader(client, None if args.dry_run else conn)

    have = {int(r[0].split(":")[1][1:]) for r in conn.execute(
        "SELECT DISTINCT ref FROM mp_events WHERE kind='vote' AND ref LIKE 'div:l%'")}
    if args.from_plan:
        return ledger_plan(conn, client, args.from_plan, have)
    found = list_divisions(client, args.start, args.end)
    print("Lords divisions {0} -> {1}: {2} listed, {3} already in the ledger".format(
        args.start, args.end, len(found), sum(1 for d in found if d.id in have)))

    report = {"start": args.start, "end": args.end, "listed": len(found),
              "ledgered": [], "held": [], "gaps": []}
    events = 0
    for dv in found:
        if dv.id in have:
            continue
        areas, route, why = decide(dv, tax, wl, reader)
        row = {"id": dv.id, "date": dv.date.isoformat(),
               "title": " ".join((dv.title or "").split()), "route": route, "why": why}
        if route == "gap":
            report["gaps"].append(row)
            continue
        if route == "clause-held":
            report["held"].append(row)
            continue
        if areas is None:
            continue
        row["areas"] = areas
        if args.dry_run:
            report["ledgered"].append(row)
            print("  would ledger {0} {1} {2} {3}: {4}".format(dv.date, dv.id, route, areas, row["title"][:70]),
                  flush=True)
            continue
        n = ledger_one(conn, client, row, report)
        events += n or 0

    with open(REPORT.replace(".json", "-dry-run.json") if args.dry_run else REPORT,
              "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=1, ensure_ascii=False)
    print("done: {0} divisions {1}, {2} vote events; {3} held at the clause gate; "
          "{4} gaps (see {5})".format(len(report["ledgered"]),
                                      "to ledger" if args.dry_run else "ledgered", events,
                                      len(report["held"]), len(report["gaps"]),
                                      os.path.relpath(REPORT, ROOT)))
    conn.close()


if __name__ == "__main__":
    main()
