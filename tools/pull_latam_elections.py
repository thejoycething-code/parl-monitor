#!/usr/bin/env python3
"""The Latin America edition's election results -> latam_election_results
(29 October 2026: the Latam Elections page, src/latam_elections.py).

    python3 tools/pull_latam_elections.py               # every event not yet stored (the Latam monthly step)
    python3 tools/pull_latam_elections.py --refresh     # re-read every event
    python3 tools/pull_latam_elections.py --country co  # one member (repeatable)
    python3 tools/pull_latam_elections.py --db PATH     # another store (default data/parl-monitor.db)

Official open-data files only (src/latam_elections.EVENTS): Colombia's
Registraduría (two zips, 16 MB and 6 MB), Uruguay's Corte Electoral on
catalogodatos.gub.uy (16 MB and 0.3 MB; Crawl-delay 10), Panama's Tribunal
Electoral on datosabiertos.gob.pa (two small tables; Crawl-delay 10) and the
Dominican ONE's file (54 KB). Through the project's HttpClient and
User-Agent, src/robots_guard asking each host's robots.txt first (and
raising the pace to any Crawl-delay), at least PACE_S seconds apart. An event
already stored is not fetched again: results do not change once certified.
The large files are read with archive=False (their URL is the provenance).

A REFUSAL IS A GAP, NEVER A WORKAROUND. A refused or unreadable file is one
[gap] line and a gaps row (feed latam-elections); what is stored stands.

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

from src import db, latam_elections as le, robots_guard  # noqa: E402
from src.http import FetchError  # noqa: E402

PACE_S = 3.0
TIMEOUT_S = 240              # the Registraduría's 16 MB zip at about 1.3 MB/s


def make_client():
    from src.http import HttpClient
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    for *_x, url, _p, _a in le.EVENTS:
        client.set_host_throttle(urlsplit(url).netloc, PACE_S)
    return robots_guard.guard(client, le.FEED)


def run(conn, client, stamp, countries=None, refresh=False, log=print):
    le.ensure_schema(conn)
    gaps = []
    for cc, event, poll, title, url, parser, archive in le.EVENTS:
        if countries and cc not in countries:
            continue
        if not refresh and le.stored(conn, cc, event):
            continue
        try:
            raw = client.get_bytes(url, le.FEED, event, timeout=TIMEOUT_S, archive=archive)
            if parser == "do_one":
                n = le.store_do(conn, le.parse_do_one(raw), url, stamp)
            else:
                n = le.store(conn, cc, event, poll, title, le.PARSERS[parser](raw), url, stamp)
        except (FetchError, le.Unreadable, ValueError, OSError) as exc:
            gaps.append("{0}: {1} ({2}) unreadable: {3}; what is stored stands".format(cc, event, url, str(exc)[:160]))
            continue
        log("latam-elections: {0} {1}: {2} row(s)".format(cc, event, n))
    if gaps:
        db.record_gaps(conn, le.FEED, gaps, edition=stamp[:10])
        for g in gaps:
            log("  [gap] {0}: {1}".format(le.FEED, g))
    conn.commit()
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--country", action="append", choices=sorted({e[0] for e in le.EVENTS}))
    ap.add_argument("--refresh", action="store_true", help="re-read events already stored")
    args = ap.parse_args(argv)
    conn = le.ensure_schema(db.init_db(db.connect(args.db)))
    stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    gaps = run(conn, make_client(), stamp, set(args.country or ()), args.refresh)
    for cc, n, ev in conn.execute("SELECT cc, COUNT(*), COUNT(DISTINCT event) FROM latam_election_results GROUP BY cc"):
        print("  store: {0}: {1} result row(s) in {2} event(s)".format(cc, n, ev))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
