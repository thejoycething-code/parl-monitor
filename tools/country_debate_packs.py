#!/usr/bin/env python3
"""The weekly's debate-pack step: a pack for each big debate on our ground in
the edition's look-ahead window, a fortnight unless config/country-packs.yaml
gives it longer (src/country_packs_auto.py).

    python3 tools/country_debate_packs.py --cc fr [--cc pl ...] [--all]
        [--today YYYY-MM-DD] [--days N] [--max 3] [--db PATH] [--out DIR]
        [--ledger-dir DIR] [--config-dir DIR] [--dry-run]

Run by each country's weekly after its agenda and edition (jobs/<cc>-weekly.sh
and the workflows that keep their own steps). Offline: reads the store
read-only, fetches nothing, calls no AI, sends nothing (no Slack, no DM, no
social clips). Writes data/packs/<cc>-<date>-<slug>/ (pack.md and
checklist.md in the country's language, summary.md in English) and the
ledger data/country-packs/<cc>.json. Exit 0 always unless the store is
missing, so a weekly never fails on it; a row with no subject is a [gap]
line.

Countries: {countries}.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country5ca as c5  # noqa: E402
from src import country_packs_auto as auto  # noqa: E402

__doc__ = __doc__.format(countries=", ".join(auto.COUNTRIES))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cc", action="append", default=[], help="country code (repeatable)")
    ap.add_argument("--all", action="store_true", help="every country with a countdown")
    ap.add_argument("--today", default=datetime.date.today().isoformat())
    ap.add_argument("--days", type=int, default=None,
                    help="look-ahead in days for this run (default: the edition's, "
                         "config/country-packs.yaml)")
    ap.add_argument("--max", type=int, default=auto.MAX_PER_RUN, help="packs per country per run")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--out", help="packs directory (default data/packs/)")
    ap.add_argument("--ledger-dir", help="ledger directory (default data/country-packs/)")
    ap.add_argument("--config-dir", help="config directory (default config/)")
    ap.add_argument("--dry-run", action="store_true", help="list what would be made; write nothing")
    args = ap.parse_args(argv)

    ccs = list(auto.COUNTRIES) if args.all else [c.strip().lower() for c in args.cc]
    if not ccs:
        ap.error("--cc or --all is required")
    bad = [c for c in ccs if c not in auto.COUNTRIES]
    if bad:
        ap.error("no countdown for {0}; countries: {1}".format(", ".join(bad), ", ".join(auto.COUNTRIES)))
    if not os.path.exists(args.db):
        print("country-debate-packs: no store at {0}".format(args.db))
        return 1
    conn = c5.connect_ro(args.db)
    try:
        for cc in ccs:
            try:
                got = auto.run(conn, cc, args.today, config_dir=args.config_dir, root=args.out,
                               ledger_dir=args.ledger_dir, max_new=args.max, days=args.days,
                               dry_run=args.dry_run)
            except Exception as exc:                  # noqa: BLE001 - one country never stops the rest
                print("  [gap] {0} debate packs failed: {1}: {2}".format(cc, type(exc).__name__, exc))
                continue
            print("country-debate-packs {0}: {1} trigger(s) in {2} days; {3} made, {4} refreshed, "
                  "{5} earlier kept, {6} without a subject".format(
                      cc, got["triggers"], got["days"], len(got["made"]), len(got["refreshed"]),
                      len(got["kept"]), len(got["missed"])))
            for f in got["made"] + got["refreshed"]:
                print("  pack: {0}".format(os.path.relpath(f, ROOT) if f.startswith(ROOT) else f))
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
