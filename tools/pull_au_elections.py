#!/usr/bin/env python3
"""Australia's federal elections and by-elections -> au_elections,
au_election_results (29 October 2026: the Australia Elections page,
src/country_elections_page.py).

    python3 tools/pull_au_elections.py                     # the weekly step (jobs/au-weekly.sh)
    python3 tools/pull_au_elections.py --db PATH           # another store (default data/parl-monitor.db)
    python3 tools/pull_au_elections.py --budget-seconds N  # stop reading results after N seconds (default 300)

Every run: the AEC Tally Room's index (results.aec.gov.au, robots.txt asked
at run time through src/robots_guard) and two Parliamentary Handbook lists
(handbookapi.aph.gov.au, a documented API): the Parliaments, for each general
election's polling day, and the House service records that read 'at
by-election', for each by-election's. Then, once per event, its results:
a general election's event page, downloads menu and members-elected CSV;
a by-election's division page (from 2017) or its event page, menu and TCP
by polling place CSV (before). About 70 requests the first run, 2.5 s apart
per host, under the budget (what is left waits for next week); three a week
after that, more only when the index lists a new event. Parsing and storing
are src/au_elections.py.

A REFUSAL IS A GAP, NEVER A WORKAROUND. A refused or unreadable page is one
[gap] line and a gaps row (feed au-elections); what is stored stands and the
event is asked again next run. An event the AEC publishes no download for
(Werriwa 2005) is marked so once. www.aec.gov.au's own pages are not read.

Exit 3 = stored what it could, with gaps (the house pattern); 0 = all read.
No AI, no paid API, nothing posted.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import au_elections as ae, au_store, db, robots_guard  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

PACE_S = 2.5                 # at least 2.5 seconds apart on each host
HOSTS = ("results.aec.gov.au", "handbookapi.aph.gov.au")


def make_client():
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    for host in HOSTS:
        client.set_host_throttle(host, PACE_S)
    return robots_guard.guard(client, ae.FEED)


def _results(client, e):
    """(rows, source, url) for one event, or (None, 'none: why', url) when the
    AEC publishes nothing to read. Raises FetchError / Unreadable."""
    eid, url = e["event_id"], e["url"]
    if e["kind"] == "by" and "HouseDivisionPage-" in url:
        return ae.parse_tcp_page(client.get_text(url, ae.FEED, "by-" + eid)), "tcp-page", url
    page = client.get_text(url, ae.FEED, "event-" + eid)
    menu = ae.find_link(page, r"HouseDownloadsMenu-\d+-csv\.htm$")
    if not menu:
        return None, "none: the Tally Room publishes no House download for this event", url
    menu_url = urllib.parse.urljoin(url, menu)
    listing = client.get_text(menu_url, ae.FEED, "menu-" + eid)
    want = r"HouseMembersElectedDownload-\d+\.csv$" if e["kind"] == "ge" else \
        r"HouseTcpByCandidateByPollingPlaceDownload-\d+\.csv$"
    # The event's own file first: a menu can list a twin event's too (Higgins
    # 2009's lists Bradfield's, held the same day).
    link = ae.find_link(listing, want.replace(r"\d+", eid)) or ae.find_link(listing, want)
    if not link:
        return None, "none: the downloads menu lists no {0}".format(want.split("-")[0]), menu_url
    csv_url = urllib.parse.urljoin(menu_url, link)
    text = client.get_text(csv_url, ae.FEED, "csv-" + eid)
    if e["kind"] == "ge":
        return ae.parse_members_elected(text), "members-elected", csv_url
    return ae.parse_tcp_pp(text), "tcp-polling-places", csv_url


def run(conn, client, stamp, budget=300.0, log=print, clock=time.monotonic):
    """Returns the gap details recorded (an empty list when all was read)."""
    today = stamp[:10]
    gaps = []
    try:
        events = ae.parse_index(client.get_text(ae.INDEX_URL, ae.FEED, "index"))
    except (FetchError, ae.Unreadable) as exc:
        gaps.append("the Tally Room's index ({0}) unreadable: {1}; the events stored stand".format(ae.INDEX_URL, str(exc)[:160]))
        events = []
    parliaments, byrecords = [], {}
    if events:
        try:
            parliaments = ae.parse_parliaments(client.get_json(ae.HANDBOOK_PARLIAMENTS, ae.FEED, "handbook-parliaments"))
        except (FetchError, ae.Unreadable, ValueError) as exc:
            gaps.append("the Handbook's Parliaments unreadable: {0}; general elections keep the dates stored".format(str(exc)[:160]))
        try:
            byrecords = ae.parse_byelection_records(client.get_json(ae.HANDBOOK_BYELECTIONS, ae.FEED, "handbook-byelections"))
        except (FetchError, ae.Unreadable, ValueError) as exc:
            gaps.append("the Handbook's by-election records unreadable: {0}; by-elections keep the dates stored".format(str(exc)[:160]))
        ae.date_events(events, parliaments, byrecords)
        ae.store_events(conn, events, stamp)
        # An undated event is a gap the run it is first listed (Lyne 2008 has
        # no Handbook record), a log line after: it will not date itself.
        undated = [e["name"] for e in events if not e["poll_date"]]
        new = {r[0] for r in conn.execute("SELECT name FROM au_elections WHERE first_seen = ?", (stamp,))}
        if undated and parliaments and byrecords:
            fresh = [n for n in undated if n in new]
            if fresh:
                gaps.append("no Handbook polling day for: {0}; shown by year only".format(", ".join(fresh)))
            if len(fresh) < len(undated):
                log("au-elections: still no Handbook polling day for: {0}".format(
                    ", ".join(n for n in undated if n not in new)))
        log("au-elections: index: {0} general election(s), {1} by-election(s); {2} dated by the Handbook".format(
            sum(e["kind"] == "ge" for e in events), sum(e["kind"] == "by" for e in events),
            sum(1 for e in events if e["poll_date"])))
    start, read, left = clock(), 0, 0
    todo = conn.execute("SELECT event_id, kind, year, url FROM au_elections WHERE results_read IS NULL "
                        "AND (kind = 'by' OR year >= ?) ORDER BY year DESC, event_id DESC", (ae.FIRST_CSV_YEAR,)).fetchall()
    for eid, kind, year, url in todo:
        if clock() - start > budget:
            left += 1
            continue
        e = {"event_id": eid, "kind": kind, "year": year, "url": url}
        try:
            rows, source, src_url = _results(client, e)
        except (FetchError, ae.Unreadable) as exc:
            gaps.append("results of event {0} ({1}) unreadable: {2}; asked again next run".format(eid, url, str(exc)[:160]))
            continue
        if rows is None:
            ae.mark_unpublished(conn, eid, source[6:], stamp)
            log("au-elections: event {0}: {1}".format(eid, source))
            continue
        if kind == "by":
            # Two by-elections held the same day can share one event's
            # downloads (Bradfield and Higgins, 2009): keep the division's own.
            division = conn.execute("SELECT division FROM au_elections WHERE event_id = ?", (eid,)).fetchone()[0]
            rows = [r for r in rows if ae.fold(r["division"]) == ae.fold(division)]
            if not rows:
                # Higgins 2009 and Lyne 2008: the event's menu lists only its
                # twin's files (Bradfield's, Mayo's). The AEC's own pages;
                # marked once, the winner stays the Handbook's.
                why = "its downloads ({0}) name no candidate in {1}".format(src_url.rsplit("/", 1)[-1], division)
                ae.mark_unpublished(conn, eid, why, stamp)
                gaps.append("results of event {0}: {1}; marked read, the winner is the Handbook's".format(eid, why))
                continue
        ae.store_results(conn, eid, rows, source, src_url, stamp)
        read += 1
    if read or left:
        log("au-elections: results read for {0} event(s){1}".format(
            read, "; {0} left for next run (budget)".format(left) if left else ""))
    if gaps:
        db.record_gaps(conn, ae.FEED, gaps, edition=today)
        for g in gaps:
            log("  [gap] {0}: {1}".format(ae.FEED, g))
    conn.commit()
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--budget-seconds", type=float, default=300.0)
    args = ap.parse_args(argv)
    conn = au_store.ensure_schema(db.init_db(db.connect(args.db)))
    stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    gaps = run(conn, make_client(), stamp, budget=args.budget_seconds)
    n = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
    print("  store: {0} event(s), {1} with results read; {2} result row(s)".format(
        n("SELECT COUNT(*) FROM au_elections"), n("SELECT COUNT(*) FROM au_elections WHERE results_read IS NOT NULL"),
        n("SELECT COUNT(*) FROM au_election_results")))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
