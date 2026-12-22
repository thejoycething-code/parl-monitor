#!/usr/bin/env python3
"""The takedown check for Find Case Law judgments (22 December 2026).

Chris applied for The National Archives' computational-analysis licence on
22 December 2026. The application promises that a judgment The National
Archives takes down (anonymisation, a reporting restriction, a correction)
leaves the staff site and the editions too. Each run asks for every held
judgment's page (items, item_type 'judgment'). When a page answers 404 or 410,
the judgment is taken off our ground: its issue_areas become '[]' and its
triage_score 0, with the old areas, the date and the status kept in
extra.withdrawn, so the courts page, the editions and the connector stop
showing it. The row itself stays (the store never deletes a record), and a
judgment that comes back is put back with its old areas.

    python3 tools/fcl_takedown.py            # the Sunday pull's step
    python3 tools/fcl_takedown.py --dry-run

Exit 3 when a page could not be checked (a gap, not a failure); --gaps-ok
exits 0 instead.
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
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "fcl-takedown"
GONE = (404, 410)


def _json(raw, default):
    try:
        v = json.loads(raw) if raw else default
    except (TypeError, ValueError):
        return default
    return v if v is not None else default


def status_of(client, url):
    """200 when the page answers, its HTTP status when it is refused, None
    when it could not be asked (network, timeout)."""
    try:
        client.get_text(url, FEED, "judgment", archive=False, timeout=60)
        return 200
    except FetchError as exc:
        return getattr(exc.cause, "code", None)


def check(conn, status, today, dry_run=False):
    """status(url) -> 200 / an HTTP status / None. Returns (gone, back, unchecked)."""
    gone = back = 0
    unchecked = []
    rows = conn.execute("SELECT id, url, issue_areas, triage_score, extra FROM items "
                        "WHERE item_type = 'judgment' AND url LIKE 'https://caselaw.nationalarchives.gov.uk/%'").fetchall()
    for iid, url, areas_raw, score, extra_raw in rows:
        extra = _json(extra_raw, {})
        was = extra.get("withdrawn")
        code = status(url)
        if code is None:
            unchecked.append(url)
            continue
        if code in GONE and not was:
            extra["withdrawn"] = {"on": today, "status": code, "areas": _json(areas_raw, []), "score": score}
            gone += 1
            if not dry_run:
                conn.execute("UPDATE items SET issue_areas='[]', triage_score=0, extra=? WHERE id=?",
                             (json.dumps(extra), iid))
        elif code == 200 and was:
            extra.pop("withdrawn")
            extra["restored"] = today
            back += 1
            if not dry_run:
                conn.execute("UPDATE items SET issue_areas=?, triage_score=?, extra=? WHERE id=?",
                             (json.dumps(was.get("areas") or []), was.get("score"), json.dumps(extra), iid))
        elif code not in GONE and code != 200:
            unchecked.append("{0} ({1})".format(url, code))
    return gone, back, unchecked


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--gaps-ok", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    today = datetime.date.today().isoformat()
    gone, back, unchecked = check(conn, lambda u: status_of(client, u), today, args.dry_run)
    print("Find Case Law takedown check: {0} taken down, {1} back, {2} not checked".format(gone, back, len(unchecked)))
    if unchecked and not args.dry_run:
        db.record_gaps(conn, FEED, ["not checked: " + u for u in unchecked])
    conn.commit()
    conn.close()
    return 3 if unchecked and not args.gaps_ok else 0


if __name__ == "__main__":
    sys.exit(main())
