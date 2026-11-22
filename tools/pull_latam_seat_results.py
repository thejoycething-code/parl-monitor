#!/usr/bin/env python3
"""The Latin America edition's results by electoral area -> latam_seat_results
(29 October 2026: the Latam Constituencies page, src/latam_constituencies.py).

    python3 tools/pull_latam_seat_results.py               # every file not yet stored (the Latam monthly step)
    python3 tools/pull_latam_seat_results.py --refresh     # re-read every file
    python3 tools/pull_latam_seat_results.py --country pa  # one member (repeatable)
    python3 tools/pull_latam_seat_results.py --db PATH

Official open-data files only (src/latam_constituencies.EVENTS): Panama's
Tribunal Electoral cuadros 4 and 6 (datosabiertos.gob.pa; Crawl-delay 10),
Uruguay's Corte Electoral desglose de votos (catalogodatos.gub.uy, 16 MB;
Crawl-delay 10), Colombia's Registraduría mesa-a-mesa zips (16 MB and 6 MB)
and the Dominican ONE's table (54 KB). Through the project's HttpClient and
User-Agent, src/robots_guard asking robots.txt first, at least PACE_S seconds
apart. A file already stored is not fetched again: certified results do not
change. The large files are read with archive=False (their URL is the
provenance).

A REFUSAL IS A GAP, NEVER A WORKAROUND: one [gap] line and a gaps row (feed
latam-seat-results); what is stored stands.

Exit 3 = stored what it could, with gaps; 0 = all read. No AI, nothing posted.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys
from urllib.parse import urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, latam_constituencies as lc, robots_guard  # noqa: E402
from src.http import FetchError  # noqa: E402

PACE_S = 3.0
TIMEOUT_S = 240


def make_client():
    from src.http import HttpClient
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    for _cc, _ev, _t, url, _p, _a in lc.EVENTS:
        client.set_host_throttle(urlsplit(url).netloc, PACE_S)
    return robots_guard.guard(client, lc.FEED)


def run(conn, client, stamp, countries=None, refresh=False, log=print):
    lc.ensure_schema(conn)
    gaps = []
    for cc, event, _title, url, parser, archive in lc.EVENTS:
        if countries and cc not in countries:
            continue
        if not refresh and lc.stored(conn, cc, event):
            continue
        try:
            rows = lc.PARSERS[parser](client.get_bytes(url, lc.FEED, event, timeout=TIMEOUT_S, archive=archive))
            n = lc.store(conn, cc, event, rows, url, stamp)
        except (FetchError, lc.Unreadable, ValueError, OSError) as exc:
            gaps.append("{0}: {1} ({2}) unreadable: {3}; what is stored stands".format(cc, event, url, str(exc)[:160]))
            continue
        log("latam-seat-results: {0} {1}: {2} row(s) in {3} area(s)".format(cc, event, n, len({r["area_code"] for r in rows})))
    if gaps:
        db.record_gaps(conn, lc.FEED, gaps, edition=stamp[:10])
        for g in gaps:
            log("  [gap] {0}: {1}".format(lc.FEED, g))
    conn.commit()
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--country", action="append", choices=sorted({ev[0] for ev in lc.EVENTS}))
    ap.add_argument("--refresh", action="store_true")
    args = ap.parse_args(argv)
    conn = lc.ensure_schema(db.init_db(db.connect(args.db)))
    stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    gaps = run(conn, make_client(), stamp, set(args.country or ()), args.refresh)
    for cc, n, a in conn.execute("SELECT cc, COUNT(*), COUNT(DISTINCT area_code) FROM latam_seat_results GROUP BY cc"):
        print("  store: {0}: {1} row(s), {2} area(s)".format(cc, n, a))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
