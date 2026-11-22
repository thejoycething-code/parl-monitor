#!/usr/bin/env python3
"""The United States' President and Vice President, Cabinet and congressional
party leadership -> us_gov_posts (29 October 2026: the US "Ministers and
departments" page, src/us_ministers.py, drawn by src/country_ministers_page.py).

    python3 tools/pull_us_ministers.py                 # the weekly step (jobs/us-weekly.sh)
    python3 tools/pull_us_ministers.py --db PATH       # another store (default data/parl-monitor.db)
    python3 tools/pull_us_ministers.py --no-confirmations

Three requests a run, each through src/robots_guard (robots.txt read at run
time; congress-legislators is a documented source) with the project's
User-Agent, at least PACE_S seconds apart on each host: the White House's
Cabinet page (www.whitehouse.gov; robots.txt disallows only ?s= searches),
and congress-legislators' executive.json and legislators-current.json
(unitedstates.github.io, public domain).

SENATE CONFIRMATION DATES, the hook (Chris, 29 October 2026): with a
Congress.gov key (congress_api_key in config/secrets.yaml or CONGRESS_API_KEY,
read as tools/us_rollcalls.congress_key reads it; an X-Api-Key header, never
in a URL, a log or a gap row) the civilian nominations of this Congress and
the one before are read (250 a page) and each Cabinet holder's confirmation
date written where exactly one confirmed nomination names them
(src/us_ministers.match_confirmations). No key: one line says so and the
dates wait; it is not a gap, since nothing was refused.

A REFUSAL IS A GAP, NEVER A WORKAROUND. A refused or unreadable source is one
[gap] line and a gaps row (feed us-ministers); its stored rows stand and
nobody is marked gone. Exit 3 = stored what it could, with gaps (the house
pattern); 0 = all read. No AI, no paid API, nothing posted.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, robots_guard, us_store  # noqa: E402
from src import us_ministers as um  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

PACE_S = 2.5                 # at least two and a half seconds apart on each host


def make_client():
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    for host in ("www.whitehouse.gov", "unitedstates.github.io", "api.congress.gov"):
        client.set_host_throttle(host, PACE_S)
    return robots_guard.guard(client, um.FEED)


def congress_key():
    from src import publish
    return us_store.clean_key(publish.load_secrets().get("congress_api_key"))


def run(conn, client, stamp, key=None, confirmations=True, log=print):
    """Returns the gap details recorded (an empty list when all was read)."""
    today = datetime.date.fromisoformat(stamp[:10])
    gaps = []

    def read(url, slug, parse, label, kind):
        try:
            text = client.get_text(url, um.FEED, slug)
            rows = parse(text) if kind == "cabinet" else parse(json.loads(text), today)
        except (FetchError, um.Unreadable, ValueError) as exc:
            gaps.append("{0} ({1}) unreadable: {2}; the rows stored stand, nobody marked gone".format(
                label, url, str(exc)[:160]))
            return
        n, gone = um.store_posts(conn, kind, rows, stamp)
        log("us-ministers: {0}: {1} listed, {2}".format(
            label, n, "{0} no longer listed".format(gone) if gone is not None else
            "list shorter than half the last one: nobody marked gone"))
        if gone is None:
            gaps.append("{0} listed {1}, under half the holders last listed; nobody marked gone".format(label, n))

    read(um.EXECUTIVE_URL, "executive", um.parse_executive, "the President and Vice President", "executive")
    read(um.CABINET_URL, "cabinet", um.parse_cabinet, "the White House's Cabinet page", "cabinet")
    read(um.LEGISLATORS_URL, "legislators-current", um.parse_leadership, "the party leadership", "leadership")
    if confirmations:
        if not key:
            log("us-ministers: no congress_api_key (config/secrets.yaml or CONGRESS_API_KEY): Senate confirmation "
                "dates wait for it")
        else:
            congress = us_store.congress_on(today)
            try:
                um.fill_confirmations(conn, client, key, (congress, congress - 1), log=log)
            except (FetchError, ValueError) as exc:
                # The exception text names the URL only; the key travels in a header.
                gaps.append("Congress.gov nominations unreadable: {0}; confirmation dates stored stand".format(
                    str(exc)[:160]))
    if gaps:
        db.record_gaps(conn, um.FEED, gaps, edition=stamp[:10])
        for g in gaps:
            log("  [gap] {0}: {1}".format(um.FEED, g))
    conn.commit()
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--no-confirmations", action="store_true", help="skip the Congress.gov nomination hook")
    args = ap.parse_args(argv)
    conn = us_store.ensure_schema(db.init_db(db.connect(args.db)))
    stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    gaps = run(conn, make_client(), stamp, key=None if args.no_confirmations else congress_key(),
               confirmations=not args.no_confirmations)
    print("  store: " + "; ".join("{0} {1}".format(n, k) for k, n in conn.execute(
        "SELECT kind, COUNT(*) FROM us_gov_posts WHERE gone_seen IS NULL GROUP BY kind ORDER BY kind").fetchall())
        + "; {0} Cabinet confirmation date(s)".format(conn.execute(
            "SELECT COUNT(*) FROM us_gov_posts WHERE kind = 'cabinet' AND gone_seen IS NULL AND confirmed IS NOT NULL"
        ).fetchone()[0]))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
