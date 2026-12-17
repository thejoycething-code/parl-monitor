#!/usr/bin/env python3
"""Build a debate or evidence pack for every flagged sitting that has none yet (src/packwatch.py).

    python3 tools/pack_watches.py                  # the last three weeks of config/debate_watch.yaml
    python3 tools/pack_watches.py --today 2026-12-17
    python3 tools/pack_watches.py --dry-run        # what is due, no calls

Run by jobs/day-sweep.sh on the Mini, morning and evening. Writes data/packs/ only (the job commits it);
reads the store's members table when it is there, to name a witness who sits in Parliament.
"""

import argparse
import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import debatewatch, packwatch  # noqa: E402
from src.http import HttpClient  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--today", help="London date to count back from (default: today)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    today = datetime.date.fromisoformat(args.today) if args.today else datetime.date.today()
    watches = debatewatch.load()
    due = packwatch.due(watches, today)
    if args.dry_run:
        for w in due:
            print("%s  %-7s %-8s %s%s" % (w["date"], w.get("house") or "Commons", packwatch.kind(w), w["term"],
                                         "  (has a pack)" if packwatch.has_pack(packwatch.dp.PACKS, w) else ""))
        return 0
    conn = None
    store = os.path.join(ROOT, "data", "parl-monitor.db")
    if os.path.exists(store):
        import sqlite3
        conn = sqlite3.connect("file:%s?mode=ro" % store, uri=True)
    client = HttpClient(os.path.join(ROOT, "data", "raw"))
    done = packwatch.run(watches, client, today=today, conn=conn)
    for w, what in done:
        print("packs: %s %s | %s" % (w["date"], w["term"], what))
    print("packs: %d flagged sitting(s) looked at" % len(done))
    return 0


if __name__ == "__main__":
    sys.exit(main())
