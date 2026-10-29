#!/usr/bin/env python3
"""Brazil's Ministers of State -> br_gov_posts (29 October 2026: the Brazil
"Ministers and departments" page, src/country_ministers_page.py).

    python3 tools/pull_br_ministers.py                 # the weekly step (jobs/br-weekly.sh)
    python3 tools/pull_br_ministers.py --db PATH       # another store (default data/parl-monitor.db)

One request a run: the Planalto's list of ministers on gov.br (robots.txt
allows it, asked at run time through src/robots_guard), with the project's
HttpClient and User-Agent, at least PACE_S seconds after any other request to
the host. Parsing, matching and storing are src/br_ministers.py.

A REFUSAL IS A GAP, NEVER A WORKAROUND. A refused, challenged or unreadable
answer is one [gap] line and a gaps row (feed br-ministers); the stored rows
stand and nobody is marked gone. The Diário Oficial da União (robots.txt
Disallow: /) and Wikidata (not approved) are not used.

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

from src import br_ministers as bm, br_store, db, robots_guard  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

PACE_S = 2.5


def make_client():
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    client.set_host_throttle(bm.HOST, PACE_S)
    return robots_guard.guard(client, bm.FEED)


def run(conn, client, stamp, log=print):
    """Returns the gap details recorded (an empty list when all was read)."""
    gaps = []
    try:
        parsed = bm.parse(client.get_text(bm.URL, bm.FEED, "planalto-ministros"))
    except (FetchError, bm.Unreadable, ValueError) as exc:
        gaps.append("the Planalto's list ({0}) unreadable: {1}; the rows stored stand, nobody marked gone".format(
            bm.URL, str(exc)[:160]))
    else:
        n, matched, gone = bm.store(conn, parsed, stamp)
        log("br-ministers: {0} post(s) listed (page updated {1}), {2} joined to a member of Congress, {3}".format(
            n, parsed["updated"] or "undated", matched,
            "{0} no longer listed".format(gone) if gone is not None else
            "read shorter than half the last one: nobody marked gone"))
        if gone is None:
            gaps.append("the Planalto listed {0} post(s), under half those last listed; nobody marked gone".format(n))
    if gaps:
        db.record_gaps(conn, bm.FEED, gaps, edition=stamp[:10])
        for g in gaps:
            log("  [gap] {0}: {1}".format(bm.FEED, g))
    conn.commit()
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = br_store.ensure_schema(db.init_db(db.connect(args.db)))
    stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    gaps = run(conn, make_client(), stamp)
    n = conn.execute("SELECT COUNT(*), COUNT(member_key) FROM br_gov_posts WHERE gone_seen IS NULL").fetchone()
    print("  store: {0} open minister's post(s), {1} joined to a member of Congress".format(n[0], n[1]))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
