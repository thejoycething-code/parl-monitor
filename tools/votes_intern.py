"""Convert the store's vote tables to numbers stored, text read
(src/vote_intern.py). One-off per table; safe to run again.

    python3 tools/votes_intern.py --dry-run     # which tables, rows, and the saving estimate
    python3 tools/votes_intern.py               # data/parl-monitor.db, in place, then VACUUM
    python3 tools/votes_intern.py --db PATH     # another store file
    python3 tools/votes_intern.py --no-vacuum   # convert only

Each table in src/vote_intern.SPECS that is still a plain table is
converted in ONE transaction (vote_intern.migrate): copy into <table>_n and
the dictionary, read every row back through the new view and compare a
sha256 over all rows in key order with the original's, then drop the old
table. A mismatch or any error rolls that table back exactly as it was.
A table already converted is skipped. Then one VACUUM frees the pages.

Measured on a copy of the 11 November 2026 store: it_votes (3.9 million
rows) 279 MB plus a 113 MB member index -> 91 MB, compressed 37 MB -> 28 MB.
Run on the Mac Mini by jobs/votes-intern.sh, under the store lock.
"""

from __future__ import annotations

import argparse
import os
import sqlite3
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from src import vote_intern  # noqa: E402

DB = os.path.join(ROOT, "data", "parl-monitor.db")


def run(db, dry_run=False, vacuum=True, log=print):
    if not os.path.exists(db):
        log("votes_intern: no store at {0}".format(db))
        return 1
    conn = sqlite3.connect(db, isolation_level=None)
    try:
        todo = []
        for name, spec in sorted(vote_intern.SPECS.items()):
            kind = vote_intern.kind(conn, name)
            if vote_intern.is_interned(conn, spec):
                log("  {0}: already interned".format(name))
            elif kind != "table":
                log("  {0}: not in this store".format(name))
            else:
                rows = conn.execute("SELECT COUNT(*) FROM {0}".format(vote_intern.q(name))).fetchone()[0]
                log("  {0}: {1:,} rows to convert".format(name, rows))
                todo.append(spec)
        if dry_run:
            log("votes_intern: dry run, {0} table(s) would be converted".format(len(todo)))
            return 0
        before = os.path.getsize(db)
        done = 0
        for spec in todo:
            t0 = time.time()
            _rows, ok = vote_intern.migrate(conn, spec, log=log)
            done += ok
            log("    in {0:.0f}s".format(time.time() - t0))
        if done and vacuum:
            t0 = time.time()
            conn.execute("VACUUM")
            log("  VACUUM in {0:.0f}s".format(time.time() - t0))
        log("votes_intern: {0} table(s) converted; store {1:.1f} MB -> {2:.1f} MB".format(
            done, before / 1e6, os.path.getsize(db) / 1e6))
        return 0
    finally:
        conn.close()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", default=DB)
    ap.add_argument("--dry-run", action="store_true", help="say what would happen; change nothing")
    ap.add_argument("--no-vacuum", action="store_true", help="convert only")
    args = ap.parse_args(argv)
    return run(args.db, dry_run=args.dry_run, vacuum=not args.no_vacuum)


if __name__ == "__main__":
    sys.exit(main())
