#!/usr/bin/env python3
"""New Brunswick Hansard 2009-2016 from the Legislative Library's PDFs.

    python3 tools/nb_library_hansard.py --dir ~/runner/nb-library-hansard
    python3 tools/nb_library_hansard.py --dir DIR --dry-run       # list, store nothing
    python3 tools/nb_library_hansard.py --dir DIR --refresh       # re-read days read cleanly

legnb.ca publishes Hansard from session 58-3 (November 2016) on; the Library
emailed everything before that as PDFs on 16 November 2026 (the reader,
src/ingest/prov_nb_library.py, says what they look like). This reads every
PDF in --dir into the same tables the weekly's NB reader writes
(prov_speeches, prov_speech_sittings, gaps feed prov-nb-speeches), keyed
the same way (nb-<legislature>-<session>-<date>), so a day is never stored
twice and a day read cleanly is skipped on the next run: drop new PDFs in
the folder as more emails arrive and run it again.

French turns are stored as 'fr' and matched against the French layer
(config/taxonomy-qc.yaml, Quebec's: the only French one); English turns
against the English taxonomy, as the weekly does.

On the Mac Mini through jobs/prov-backfill.sh (ONE_OFF=nb-library); the PDFs
live on the SSD under ~/runner/nb-library-hansard, not in data/raw (30-day
retention) and not in the repo. Exit 3 when gaps were recorded.
"""

from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, drain, prov_classify as pc, prov_speeches as sp  # noqa: E402
from src.ingest import prov_nb_hansard as nbh, prov_nb_library as lib  # noqa: E402
from src.prov_fetch import Context  # noqa: E402

PROV = "nb"


def run(conn, folder, limit=None, budget_seconds=drain.DEFAULT_S, dry_run=False, refresh=False,
        since=None, until=None, log=print):
    ctx = Context(conn, None, PROV, feed=sp.feed(PROV), since=since, until=until, limit=limit,
                  budget=drain.Budget(budget_seconds), dry_run=dry_run, refresh=refresh, log=log,
                  robots=False)
    days = lib.list_days(folder)
    bad = [d for d in days if not d.get("key")]
    good = sorted((d for d in days if d.get("key")), key=lambda d: d["date"])
    for d in bad:
        ctx.gap("nb library {0}: {1}".format(os.path.basename(d["path"]), d["problem"]))
    sessions = sorted({"{0}-{1}".format(d["legislature"], d["session"]) for d in good})
    log("nb library: {0} PDF(s) in {1}: {2} day(s), sessions {3}{4}".format(
        len(days), folder, len(good), " ".join(sessions) or "none",
        ", {0} unreadable".format(len(bad)) if bad else ""))
    tax, fr_tax, wl = pc.load_taxonomy(), pc.load_french_taxonomy("qc"), pc.load_watchlist(PROV)
    stats = sp.collect_days(ctx, good, lib.read_day, lambda day: nbh.resolver(ctx), tax, wl,
                            language="en", fr_tax=fr_tax)
    if not dry_run:
        db.record_gaps(conn, ctx.feed, ctx.gaps)
        conn.commit()
        n_fr = conn.execute("SELECT COUNT(*) FROM prov_speeches WHERE prov='nb' AND language='fr' "
                            "AND date < '2016-11-01'").fetchone()[0]
        n = conn.execute("SELECT COUNT(*) FROM prov_speeches WHERE prov='nb' AND date < '2016-11-01'").fetchone()[0]
        log("nb library: this run {0}".format(", ".join("{0}={1}".format(k, v) for k, v in sorted(stats.items()))))
        log("  store: {0} NB speech(es) on our ground before November 2016, {1} of them in French".format(n, n_fr))
    return stats, ctx.gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", required=True, help="the folder of Library PDFs")
    ap.add_argument("--since", help="first day to read, YYYY-MM-DD")
    ap.add_argument("--until", help="last day to read, YYYY-MM-DD")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--budget-seconds", type=float, default=drain.DEFAULT_S)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    folder = os.path.expanduser(args.dir)
    if not os.path.isdir(folder):
        ap.error("no such folder: {0}".format(folder))
    conn = db.init_db(db.connect(":memory:" if args.dry_run else args.db))
    _stats, gaps = run(conn, folder, limit=args.limit, budget_seconds=args.budget_seconds,
                       dry_run=args.dry_run, refresh=args.refresh, since=args.since, until=args.until)
    conn.close()
    if gaps:
        print("  {0} gap(s): exit 3".format(len(gaps)))
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
