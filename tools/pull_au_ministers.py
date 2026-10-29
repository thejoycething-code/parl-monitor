#!/usr/bin/env python3
"""Australia's Ministry and the Opposition's shadow ministry -> au_ministries,
au_gov_posts (29 October 2026: the Australia "Ministers and departments"
page, src/country_ministers_page.py).

    python3 tools/pull_au_ministers.py                 # the weekly step (jobs/au-weekly.sh)
    python3 tools/pull_au_ministers.py --db PATH       # another store (default data/parl-monitor.db)
    python3 tools/pull_au_ministers.py --no-shadow     # without the shadow ministry

Four requests a run to the Parliamentary Handbook API
(handbookapi.aph.gov.au/api/, a documented API in src/robots_guard's
DOCUMENTED_APIS; its robots.txt is a 404), through the project's HttpClient
and User-Agent, at least PACE_S seconds apart: the list of Ministries, the
current one's records, the list of shadow ministries, the current one's
records. Parsing and storing are src/au_ministers.py.

A REFUSAL IS A GAP, NEVER A WORKAROUND. A refused or unreadable answer is one
[gap] line and a gaps row (feed au-ministers); the stored rows stand and
nobody is marked gone. www.aph.gov.au (403 to us), pmc.gov.au (an Incapsula
challenge) and data.gov.au (Disallow: /) are not used.

Exit 3 = stored what it could, with gaps (the house pattern); 0 = all read.
No AI, no paid API, nothing posted.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import au_ministers as am, au_store, db, robots_guard  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

PACE_S = 2.5                 # at least 2.5 seconds apart on the Handbook's host
HOST = "handbookapi.aph.gov.au"


def make_client():
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    client.set_host_throttle(HOST, PACE_S)
    return robots_guard.guard(client, am.FEED)


def run(conn, client, stamp, shadow=True, log=print):
    """Returns the gap details recorded (an empty list when all was read)."""
    today = stamp[:10]
    gaps = []
    for kind, list_url, key, records_url in am.KINDS:
        if kind == "shadow" and not shadow:
            continue
        label = "the Ministry" if kind == "ministry" else "the shadow ministry"
        try:
            ministries = am.parse_ministries(client.get_json(list_url, am.FEED, kind + "-list"), key)
        except (FetchError, am.Unreadable, ValueError) as exc:
            gaps.append("{0} list ({1}) unreadable: {2}; the rows stored stand, nobody marked gone".format(
                label, list_url, str(exc)[:160]))
            continue
        am.store_ministries(conn, kind, ministries, stamp)
        cur = am.current(ministries)
        if not cur:
            gaps.append("{0} list names no current one (every entry has an end date); records not read".format(label))
            continue
        url = records_url.format(cur["mid"])
        try:
            rows = am.parse_records(client.get_json(url, am.FEED, "{0}-records-{1}".format(kind, cur["mid"])))
        except (FetchError, am.Unreadable, ValueError) as exc:
            gaps.append("{0}'s records ({1}) unreadable: {2}; the rows stored stand, nobody marked gone".format(
                cur["name"], url, str(exc)[:160]))
            continue
        n, gone = am.store_records(conn, kind, cur["mid"], rows, stamp)
        log("au-ministers: {0} ({1}, from {2}): {3} record(s), {4} open, {5}".format(
            cur["name"], cur["ordinal"] or cur["mid"], cur["started"], n, sum(1 for r in rows if not r["ended"]),
            "{0} no longer listed".format(gone) if gone is not None else
            "read shorter than half the last one: nobody marked gone"))
        if gone is None:
            gaps.append("{0} listed {1} record(s), under half those last listed; nobody marked gone".format(
                cur["name"], n))
    if gaps:
        db.record_gaps(conn, am.FEED, gaps, edition=today)
        for g in gaps:
            log("  [gap] {0}: {1}".format(am.FEED, g))
    conn.commit()
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--no-shadow", action="store_true", help="skip the shadow ministry")
    args = ap.parse_args(argv)
    conn = au_store.ensure_schema(db.init_db(db.connect(args.db)))
    stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    gaps = run(conn, make_client(), stamp, shadow=not args.no_shadow)
    n = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
    print("  store: {0} Ministr(ies) and {1} shadow ministr(ies) listed; {2} open Ministry post(s), "
          "{3} open shadow post(s)".format(
        n("SELECT COUNT(*) FROM au_ministries WHERE kind = 'ministry'"),
        n("SELECT COUNT(*) FROM au_ministries WHERE kind = 'shadow'"),
        n("SELECT COUNT(*) FROM au_gov_posts WHERE kind = 'ministry' AND gone_seen IS NULL AND ended IS NULL"),
        n("SELECT COUNT(*) FROM au_gov_posts WHERE kind = 'shadow' AND gone_seen IS NULL AND ended IS NULL")))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
