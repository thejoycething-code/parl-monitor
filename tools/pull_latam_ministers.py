#!/usr/bin/env python3
"""The Latin America edition's ministers -> latam_gov_posts (29 October 2026:
the Latam "Ministers and departments" page, src/country_ministers_page.py).

    python3 tools/pull_latam_ministers.py                 # Peru and Uruguay (the weekly steps)
    python3 tools/pull_latam_ministers.py --country pe    # one country (jobs/pe-weekly.sh, jobs/uy-weekly.sh)
    python3 tools/pull_latam_ministers.py --db PATH       # another store (default data/parl-monitor.db)

Peru: gob.pe's ministers list and each minister's page (20 requests);
Uruguay: each ministry's Estructura del Organismo on gub.uy (14 requests).
Through the project's HttpClient and User-Agent, src/robots_guard asking
each host's robots.txt first, at least PACE_S seconds apart. Parsing and
storing are src/latam_ministers.py; only name, post, start date, appointing
instrument and link are kept (never an e-mail or telephone). gob.pe's pages
print each minister's e-mail and telephone, so they are read with
archive=False: no copy of them is kept in data/raw.

A REFUSAL IS A GAP, NEVER A WORKAROUND. A refused or unreadable page is one
[gap] line and a gaps row (feed latam-ministers); the stored rows stand and,
unless every page was read, nobody is marked gone.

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

from src import db, latam_ministers as lm, robots_guard  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402


def make_client():
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    for host in ("www.gob.pe", "www.gub.uy"):
        client.set_host_throttle(host, lm.PACE_S)
    return robots_guard.guard(client, lm.FEED)


def read_pe(client, gaps):
    """(rows, complete)."""
    try:
        listed = lm.parse_pe_list(client.get_text(lm.PE_LIST, lm.FEED, "pe-ministros", archive=False))
    except (FetchError, lm.Unreadable) as exc:
        gaps.append("pe: the ministers list ({0}) unreadable: {1}; the rows stored stand".format(lm.PE_LIST, str(exc)[:160]))
        return [], False
    rows, complete = [], True
    for n, r in enumerate(listed):
        url = lm.PE_BASE + r["path"]
        row = {"post_key": r["post_key"], "role": "minister", "title": r["title"], "name": r["name"], "url": url,
               "position": n}
        try:
            row.update(lm.parse_pe_official(client.get_text(url, lm.FEED, "pe-funcionario-" + r["post_key"], archive=False)))
        except (FetchError, lm.Unreadable) as exc:
            gaps.append("pe: {0}'s page ({1}) unreadable: {2}; listed without a start date".format(
                r["name"], url, str(exc)[:120]))
            if getattr(exc, "host_skipped", False):
                complete = False
        rows.append(row)
    return rows, complete


def read_uy(client, gaps):
    rows, complete = [], True
    for n, slug in enumerate(lm.UY_MINISTRIES):
        url = lm.UY_PAGE.format(slug)
        try:
            got = lm.parse_uy_structure(client.get_text(url, lm.FEED, "uy-" + slug), slug)
        except (FetchError, lm.Unreadable) as exc:
            gaps.append("uy: {0} ({1}) unreadable: {2}; its rows stored stand".format(slug, url, str(exc)[:120]))
            complete = False
            if getattr(exc, "host_skipped", False):
                break
            continue
        for k, r in enumerate(got):
            r.update({"url": url, "position": n * 10 + k})
            rows.append(r)
    return rows, complete


READERS = {"pe": read_pe, "uy": read_uy}


def run(conn, client, stamp, countries=lm.COLLECTED, log=print):
    """Returns the gap details recorded (an empty list when all was read)."""
    gaps = []
    for cc in countries:
        rows, complete = READERS[cc](client, gaps)
        if not rows:
            continue
        n, gone = lm.store(conn, cc, rows, stamp, complete=complete)
        log("latam-ministers: {0}: {1} post(s), {2} with a start date, {3}".format(
            cc, n, sum(1 for r in rows if r.get("started")),
            "{0} no longer listed".format(gone) if gone is not None else "an incomplete read: nobody marked gone"))
    if gaps:
        db.record_gaps(conn, lm.FEED, gaps, edition=stamp[:10])
        for g in gaps:
            log("  [gap] {0}: {1}".format(lm.FEED, g))
    conn.commit()
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--country", action="append", choices=lm.COLLECTED, help="one member (repeatable); default both")
    args = ap.parse_args(argv)
    conn = lm.ensure_schema(db.init_db(db.connect(args.db)))
    stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    gaps = run(conn, make_client(), stamp, tuple(args.country or lm.COLLECTED))
    for cc, n in conn.execute("SELECT cc, COUNT(*) FROM latam_gov_posts WHERE gone_seen IS NULL GROUP BY cc"):
        print("  store: {0}: {1} current post(s)".format(cc, n))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
