#!/usr/bin/env python3
"""Canada's Ministry, parliamentary secretaries, the PMO's titles and the
Official Opposition's shadow cabinet -> ca_gov_posts, ca_gov_pm_roles,
ca_shadow_posts (28 October 2026: the Canada "Ministers and departments"
page, src/country_ministers_page.py).

    python3 tools/pull_ca_ministers.py                 # the weekly step (jobs/ca-weekly.sh)
    python3 tools/pull_ca_ministers.py --db PATH       # another store (default data/parl-monitor.db)
    python3 tools/pull_ca_ministers.py --no-pm         # without the PMO's pages
    python3 tools/pull_ca_ministers.py --no-shadow     # without the shadow cabinet

Six requests a run, each through src/robots_guard (robots.txt read at run
time) with the project's User-Agent, at least PACE_S seconds apart on each
host: the House's Ministry and parliamentary secretaries lists
(www.ourcommons.ca, XML), the Prime Minister's Office's three pages
(www.pm.gc.ca) and the Conservative Party's shadow cabinet page
(www.conservative.ca; Chris approved the source on 28 October 2026).
Parsing, matching and storing are src/ca_ministers.py. A shadow cabinet
entry that fits no sitting member (riding and name, unique or nothing) is a
gap and is not stored.

A REFUSAL IS A GAP, NEVER A WORKAROUND. The House's hosts have answered 403
to the Mac Mini on and off since 21 October 2026 (the job's breaker file
closes a host after three refusals in a row, src/http.py). A refused or
unreadable list is one [gap] line and a gaps row (feed ca-ministers); its
stored rows stand and nobody is marked gone. The PMO's pages are read
either way: they carry the fuller titles, and a holder the House has not
listed yet shows on the page as "listed by the Prime Minister's Office".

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

from src import ca_ministers as cm, ca_store, db, robots_guard  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

PACE_S = 2.0                 # at least two seconds apart on each host


def make_client():
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    for host in ("www.ourcommons.ca", "www.pm.gc.ca", "www.conservative.ca"):
        client.set_host_throttle(host, PACE_S)
    return robots_guard.guard(client, cm.FEED)


def run(conn, client, stamp, pm=True, shadow=True, log=print):
    """Returns the gap details recorded (an empty list when all was read)."""
    today = stamp[:10]
    gaps = []
    for kind, url, parse, label in (("ministry", cm.MINISTRY_URL, cm.parse_ministry, "the Ministry"),
                                    ("parliamentary_secretary", cm.PS_URL, cm.parse_secretaries,
                                     "the parliamentary secretaries")):
        try:
            rows = parse(client.get_text(url, cm.FEED, kind))
        except (FetchError, cm.Unreadable) as exc:
            gaps.append("{0} ({1}) unreadable: {2}; the rows stored stand, nobody marked gone".format(
                label, url, str(exc)[:160]))
            continue
        n, gone = cm.store_posts(conn, kind, rows, stamp)
        log("ca-ministers: {0}: {1} listed, {2}".format(
            label, n, "{0} no longer listed".format(gone) if gone is not None else
            "list shorter than half the last one: nobody marked gone"))
        if gone is None:
            gaps.append("{0} listed {1}, under half the holders last listed; nobody marked gone".format(label, n))
    if pm:
        for page, url in cm.PM_PAGES:
            try:
                rows = cm.parse_pm_page(client.get_text(url, cm.FEED, "pm-" + page))
            except (FetchError, cm.Unreadable) as exc:
                gaps.append("the PMO's {0} page ({1}) unreadable: {2}; last read's titles stand".format(
                    page, url, str(exc)[:160]))
                continue
            n, matched, gone = cm.store_pm_page(conn, page, rows, stamp)
            log("ca-ministers: pm.gc.ca {0}: {1} listed, {2} matched to a House PersonId, {3}".format(
                page, n, matched, "{0} no longer listed".format(gone) if gone is not None else "nobody marked gone"))
    if shadow:
        try:
            cards = cm.parse_shadow(client.get_text(cm.SHADOW_URL, cm.FEED, "shadow-cabinet"))
        except (FetchError, cm.Unreadable) as exc:
            gaps.append("the shadow cabinet ({0}) unreadable: {1}; the rows stored stand, nobody marked gone".format(
                cm.SHADOW_URL, str(exc)[:160]))
        else:
            n, unmatched, gone = cm.store_shadow(conn, cards, stamp)
            log("ca-ministers: shadow cabinet: {0} card(s), {1} role(s) stored, {2} unmatched, {3}".format(
                len(cards), n, len(unmatched), "{0} no longer listed".format(gone) if gone is not None else
                "too few matched: nobody marked gone"))
            for c in unmatched:
                gaps.append("shadow cabinet entry {0} ({1}; {2}) fits no single sitting member by riding and "
                            "name; not stored".format(c["name"], c["riding"] or "no riding", "; ".join(c["roles"])))
            if gone is None:
                gaps.append("the shadow cabinet matched {0} role(s), under half those last stored; nobody marked "
                            "gone".format(n))
    if gaps:
        db.record_gaps(conn, cm.FEED, gaps, edition=today)
        for g in gaps:
            log("  [gap] {0}: {1}".format(cm.FEED, g))
    conn.commit()
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--no-pm", action="store_true", help="skip the PMO's pages")
    ap.add_argument("--no-shadow", action="store_true", help="skip the shadow cabinet")
    args = ap.parse_args(argv)
    conn = ca_store.ensure_schema(db.init_db(db.connect(args.db)))
    stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    gaps = run(conn, make_client(), stamp, pm=not args.no_pm, shadow=not args.no_shadow)
    n = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
    print("  store: {0} Ministry post(s), {1} parliamentary secretar(ies) current; {2} PMO role(s); "
          "{3} shadow cabinet role(s)".format(
        n("SELECT COUNT(*) FROM ca_gov_posts WHERE kind = 'ministry' AND gone_seen IS NULL"),
        n("SELECT COUNT(*) FROM ca_gov_posts WHERE kind = 'parliamentary_secretary' AND gone_seen IS NULL"),
        n("SELECT COUNT(*) FROM ca_gov_pm_roles WHERE gone_seen IS NULL"),
        n("SELECT COUNT(*) FROM ca_shadow_posts WHERE gone_seen IS NULL")))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
