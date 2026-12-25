#!/usr/bin/env python3
"""Constitutional and supreme courts for the country editions: read one
country's court into `<cc>_rulings` (src/courts.py; one reader per country in
src/court_sources/<cc>.py).

    python3 tools/country_courts.py fr
    python3 tools/country_courts.py es nl --db /tmp/scratch.db
    python3 tools/country_courts.py fr --since 2026-06-01     # a deeper read
    python3 tools/country_courts.py fr --dry-run              # read, store nothing
    python3 tools/country_courts.py fr --reclassify           # offline
    python3 tools/country_courts.py --list                    # sources, and the gaps

Parity package 6 (21 October 2026): the UK edition has a courts section, and
so did Canada, the US, Germany, the EU, Portugal and the Latam monitor; the
other sixteen editions had none. This tool is the one writer of their
rulings tables, as tools/country_gov_docs.py is of gov_docs.

THE WINDOW. A table with no rows is seeded from courts.LATE_DAYS (120 days)
back, so the edition's late-ruling rule has something to compare against and
the seed itself never floods an edition (src/courts.news_rows ignores rows
first seen on the table's first day, except by their own date). After that
each run reads WINDOW_DAYS (28) back: a court that publishes a decision a
fortnight after giving it (the Conseil constitutionnel's open data, Spain's
BOE supplement) is still caught, and the upsert makes re-reading free.

ROBOTS. Every request goes through src/robots_guard.guard, every redirect hop
included; a documented open-data API in DOCUMENTED_APIS skips the read, as
everywhere else. A refusal is a FetchError, so it is a [gap] line and a gaps
row under '<cc>-courts', never a silent skip and never a way round.

BUDGET. --budget-seconds is what the weekly job leaves the step
(tools/collector_budget.sh); a reader that runs out stops and says so as a
gap, and the next week carries on from its window.

Exit 0 when every country was read cleanly, 3 when something was stored with
gaps, 1 when a country failed outright. The weekly jobs turn any failure into
a [gap] line: courts never cost the store or the edition.

ONE WRITER AT A TIME on data/parl-monitor.db.
"""

from __future__ import annotations

import argparse
import datetime
import inspect
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import court_sources, courts, db  # noqa: E402
from src.http import HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

WINDOW_DAYS = 28


def window_start(conn, cc, today, seed_days=courts.LATE_DAYS, window_days=WINDOW_DAYS):
    """The first date read: LATE_DAYS back for an empty table, else WINDOW_DAYS."""
    try:
        n = conn.execute("SELECT COUNT(*) FROM {0}".format(courts.table(cc))).fetchone()[0]
    except Exception:                                       # noqa: BLE001
        n = 0
    days = seed_days if not n else window_days
    return (datetime.date.fromisoformat(today) - datetime.timedelta(days=days)).isoformat()


class Deadline:
    """out() is True once the budget is spent (None: never)."""

    def __init__(self, seconds, clock=time.monotonic):
        self._clock = clock
        self._end = None if seconds is None else clock() + max(0, seconds)

    def out(self):
        return self._end is not None and self._clock() >= self._end


def collect(conn, cc, client, today, since=None, deadline=None, log=print, dry_run=False,
            until=None):
    """Read one country's court and store what it found. Returns
    (read, new, ours, gaps): rows the reader returned, rows new to the
    table, rows on our ground, gap lines recorded."""
    mod = court_sources.module(cc)
    feed = court_sources.feed(cc)
    since = since or window_start(conn, cc, today)
    deadline = deadline or Deadline(None)
    tax = courts.load_taxonomy(cc)
    cap = os.environ.get("COURTS_PAGE_CAP")
    if cap and cap.isdigit():
        # A backfill from 2010 (15 December 2026): the readers that walk back a
        # listing page by page stop at a weekly cap (Poland 6 pages, Argentina 15,
        # Brazil 20 editions); the walk still ends at `since`.
        for attr in ("MAX_PAGES", "MAX_EDITIONS", "MAX_ISSUES", "MAX_DETAIL", "MAX_IL_PAGES"):
            if hasattr(mod, attr):
                setattr(mod, attr, int(cap))
    for host, seconds in getattr(mod, "THROTTLE", {}).items():
        client.set_host_throttle(host, seconds)
    kwargs = {}
    if "known" in inspect.signature(mod.read).parameters:
        # Rows already read in full (a summary that is not a listing's
        # truncation, which readers end with " ..."), as {key: stored date},
        # so a reader that needs a page per decision skips them and one
        # whose source gives no date keeps the date it first stored.
        try:
            kwargs["known"] = {r[0]: r[1] for r in conn.execute(
                "SELECT ruling_key, date FROM {0} WHERE summary IS NOT NULL AND summary NOT LIKE '% ...'"
                .format(courts.table(cc))).fetchall()}
        except Exception:                                   # noqa: BLE001
            kwargs["known"] = {}
    if "sources" in inspect.signature(mod.read).parameters:
        # {key: source} of the rows stored (23 December 2026, Ireland): a stopgap
        # reader leaves alone a row the court's own site has already given.
        try:
            kwargs["sources"] = {r[0]: r[1] for r in conn.execute(
                "SELECT ruling_key, source FROM {0}".format(courts.table(cc))).fetchall()}
        except Exception:                                   # noqa: BLE001
            kwargs["sources"] = {}
    if "cases" in inspect.signature(mod.read).parameters:
        # {(first case number, date)} of the rows stored (25 December 2026,
        # Germany): two sources of one court's decisions store each only once.
        try:
            kwargs["cases"] = {(re.sub(r"\s+", " ", (r[0] or "").split(",")[0]).strip() or None, r[1])
                               for r in conn.execute("SELECT case_no, date FROM {0}".format(
                                   courts.table(cc))).fetchall()}
        except Exception:                                   # noqa: BLE001
            kwargs["cases"] = set()
    # until (15 December 2026): the reader's window ends there instead of today, so a
    # reader that stops after a fixed number of pages (Austria's ten) can be walked
    # back a half-year at a time; rows are still stamped as seen today.
    rows, gaps = mod.read(client, since, min(until, today) if until else today, log=log,
                          out_of_time=deadline.out, **kwargs)
    new = ours = 0
    for row in rows:
        row.setdefault("court", mod.COURT)
        row.setdefault("kind", "ruling")
        row.setdefault("source", mod.SOURCE)
        if dry_run:
            areas = courts.classify(tax, row.get("title"), row.get("summary"), row.get("decision"))[0]
            is_new = True
        else:
            is_new, areas = courts.upsert(conn, cc, row, tax, today)
        new += bool(is_new)
        if courts.on_ground(areas):
            ours += 1
            if is_new:
                log("  [court] {0} {1} {2}: {3}".format(cc, row.get("date"), row["ruling_key"],
                                                       (row.get("title") or "")[:90]))
    for g in gaps:
        if dry_run:
            log("  [gap] {0}: {1}".format(feed, g))
        else:
            db.record_gap(conn, feed, g, today)          # prints the [gap] line itself
    conn.commit()
    return len(rows), new, ours, len(gaps)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cc", nargs="*", help="one or more of: " + " ".join(court_sources.countries()))
    ap.add_argument("--list", action="store_true",
                    help="print each country's source, and the courts not collected and why")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--date", help="read as if on this ISO date")
    ap.add_argument("--since", help="read decisions from this ISO date (default: the window)")
    ap.add_argument("--until", help="end the reader's window on this ISO date (default: today)")
    ap.add_argument("--budget-seconds", type=int, default=None,
                    help="stop reading after this many seconds (tools/collector_budget.sh)")
    ap.add_argument("--dry-run", action="store_true", help="read and report, store nothing")
    ap.add_argument("--reclassify", action="store_true", help="re-derive areas, offline")
    args = ap.parse_args(argv)
    if args.list or not args.cc:
        for cc in court_sources.countries():
            mod = court_sources.module(cc)
            print("{0}  {1}: {2}".format(cc, mod.COURT, mod.SOURCE))
        for cc, why in sorted(court_sources.NOT_COLLECTED.items()):
            print("{0}  NOT COLLECTED. {1}".format(cc, why))
        return 0
    unknown = [cc for cc in args.cc if cc not in court_sources.COUNTRIES]
    if unknown:
        ap.error("no court reader for {0} (see --list)".format(", ".join(unknown)))

    today = args.date or datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db if not args.dry_run else ":memory:"))
    if args.dry_run and os.path.exists(args.db):
        # The window of the real store, read only.
        import sqlite3
        ro = sqlite3.connect("file:{0}?mode=ro".format(args.db), uri=True)
        starts = {cc: window_start(ro, cc, today) for cc in args.cc}
        ro.close()
    else:
        starts = {}
    if args.reclassify:
        for cc in args.cc:
            n = courts.reclassify(conn, cc, courts.load_taxonomy(cc))
            print("{0}: {1} ruling(s) reclassified".format(court_sources.feed(cc), n))
        conn.close()
        return 0
    deadline = Deadline(args.budget_seconds)
    rc = 0
    for cc in args.cc:
        feed = court_sources.feed(cc)
        client = guard(HttpClient(raw_dir=args.raw_dir, throttle=1.0, max_retries=1), feed)
        if deadline.out():
            print("  [gap] {0}: no budget left; not read this run".format(feed))
            db.record_gap(conn, feed, "no budget left; not read this run", today)
            rc = rc or 3
            continue
        since = args.since or starts.get(cc)
        try:
            read, new, ours, gaps = collect(conn, cc, client, today, since=since,
                                            deadline=deadline, dry_run=args.dry_run, until=args.until)
        except Exception as exc:                            # noqa: BLE001
            if args.dry_run:
                print("  [gap] {0}: failed: {1}".format(feed, str(exc)[:200]))
            else:
                db.record_gap(conn, feed, "failed: {0}".format(str(exc)[:200]), today)
            rc = 1
            continue
        print("{0}: {1} decision(s) read, {2} new, {3} on our ground, {4} gap(s){5}".format(
            feed, read, new, ours, gaps, " (dry run, nothing stored)" if args.dry_run else ""))
        if gaps and rc == 0:
            rc = 3
    conn.close()
    return rc


if __name__ == "__main__":
    sys.exit(main())
