"""Refresh every stored SI from Parliament's procedure record, once.

    python3 tools/refresh_si_steps.py            # the store in data/
    python3 tools/refresh_si_steps.py --dry-run  # say what would change, write nothing

18 October 2026: the weekly SI sweep now stores each instrument's steps
(src/ingest/sis.py apply_steps), but this week's Sunday pull had already
run, so the stored SIs still carried the detail record's lagging status (the
CWSA Establishment of Schools Regulations "awaiting the Lords" although
made on 16 July). This brings the stored items up to date without forcing
a whole re-pull. Run on the Mac Mini as jobs/si-steps-backfill.sh. Every
fetch goes through src/http.py and is archived under data/raw/.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db  # noqa: E402
from src.ingest import sis  # noqa: E402


def refresh(conn, client, today, dry_run=False, log=print):
    """Returns (refreshed, failed)."""
    rows = conn.execute("SELECT id, extra FROM items WHERE source_feed = 'si'").fetchall()
    done = failed = 0
    for row in rows:
        si_id = row["id"].split(":", 1)[1]
        extra = json.loads(row["extra"] or "{}")
        try:
            items = sis.fetch_business_items(client, si_id)
        except Exception as exc:                            # noqa: BLE001 -- the next weekly retries
            log("  {0}: not refreshed ({1})".format(row["id"], str(exc)[:160]))
            failed += 1
            continue
        new, deadline = sis.apply_steps(extra, extra.get("procedure"), items, today)
        log("  {0}: {1!r} -> {2!r} ({3} steps)".format(row["id"], extra.get("status"), new["status"],
                                                      len(new["steps"])))
        if not dry_run:
            conn.execute("UPDATE items SET extra = ?, deadline = ? WHERE id = ?",
                         (json.dumps(new, sort_keys=True), deadline, row["id"]))
        done += 1
    if not dry_run:
        conn.commit()
    return done, failed


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    from src.http import HttpClient
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    conn = db.connect(args.db)
    done, failed = refresh(conn, client, datetime.date.today().isoformat(), args.dry_run)
    print("si steps: {0} refreshed, {1} failed{2}".format(done, failed, " (dry run)" if args.dry_run else ""))
    return 1 if failed and not done else 0


if __name__ == "__main__":
    sys.exit(main())
