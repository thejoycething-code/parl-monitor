#!/usr/bin/env python3
"""Members of the Oireachtas named in lobbying returns (src/lobbying.py).

    python3 tools/pull_ie_lobbying.py                 # the weekly step (jobs/ie-weekly.sh)
    python3 tools/pull_ie_lobbying.py --periods 30    # history, by hand on the Mini
    python3 tools/pull_ie_lobbying.py --dry-run | --status

Reads the Register of Lobbying's return periods, then each period's returns
as one CSV (api.lobbying.ie, keyless; its robots.txt is absent), the newest
--periods (2: the open period and the one before, whose late returns still
arrive). A period that fails is a [gap] and the stored rows stand.
Exit 0 read, 1 gaps.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, lobbying, robots_guard  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "ie-lobbying"


def periods(raw, today):
    """[(id, label)] of periods begun by `today`, newest first."""
    t = today.isoformat()
    out = []
    for p in json.loads(raw):
        start = (p.get("StartDate") or "")[:10]
        pid = p.get("PeriodId") or p.get("Id")
        if pid and start and start <= t:
            out.append((int(pid), p.get("DisplayName") or str(pid)))
    return sorted(out, reverse=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--periods", type=int, default=2)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args(argv)
    conn = db.connect(args.db)
    lobbying.ensure(conn)
    if args.status:
        for n, m, last in conn.execute("SELECT COUNT(*), COUNT(DISTINCT member_key), MAX(last_seen) FROM lobbying "
                                       "WHERE cc = 'ie'"):
            print("ie: {0} return(s) naming {1} member(s), last read {2}".format(n, m, last))
        return 0
    today = datetime.date.today()
    client = robots_guard.guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), FEED)
    members = lobbying.ie_members(conn)
    gaps = []
    try:
        todo = periods(client.get_bytes(lobbying.PERIODS, FEED, "periods", archive=False), today)[:args.periods]
    except (FetchError, ValueError) as exc:
        print("  [gap] ie-lobbying: return periods not read ({0})".format(str(exc)[:120]))
        todo = []
        gaps.append("periods: {0}".format(exc))
    stored = 0
    for pid, label in todo:
        try:
            rows = lobbying.read_csv(client.get_bytes(lobbying.export_url(pid), FEED, "returns-{0}".format(pid)))
        except (FetchError, ValueError) as exc:
            gaps.append("period {0}: {1}".format(pid, exc))
            print("  [gap] ie-lobbying: period {0} not read ({1})".format(label, str(exc)[:120]))
            continue
        if len(rows) >= lobbying.PAGE_SIZE:
            gaps.append("period {0}: {1} rows, the export's page may be cut".format(pid, len(rows)))
            print("  [gap] ie-lobbying: period {0} filled the page ({1} rows); some returns may be missing".format(
                label, len(rows)))
        hits = lobbying.ie_matches(rows, members)
        print("ie-lobbying: {0}: {1} return(s), {2} naming {3} sitting member(s)".format(
            label, len(rows), len({r["Id"] for _k, r, _t in hits}), len({k for k, _r, _t in hits})))
        if not args.dry_run:
            stored += lobbying.store(conn, "ie", hits, today)
    if not args.dry_run:
        for g in gaps:
            db.record_gap(conn, FEED, g, today.isoformat())
        conn.commit()
    print("ie-lobbying: {0} member-return row(s) stored".format(stored))
    return 1 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
