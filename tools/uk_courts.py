#!/usr/bin/env python3
"""Court rulings in Scotland and Northern Ireland -> uk_court_rulings
(src/ingest/uk_courts.py; 14 December 2026, Chris: "what about rulings ...
across UK").

    python3 tools/uk_courts.py                       # the weekly: rulings since the newest held, less 3 weeks
    python3 tools/uk_courts.py --since 2010-01-01    # the back-fill (jobs/uk-courts-backfill.sh)
    python3 tools/uk_courts.py --only ni --since 2015-01-01 --until 2015-12-31

Every ruling listed is stored once, its PDF read and passage-matched
(areas '[]' when off our ground), so a re-run fetches only what is new.
A PDF that cannot be read is matched on its title alone and recorded as a
gap. Exit 3 when anything was left unread (a gap, not a failure); --gaps-ok
exits 0 instead, for the Sunday pull, whose step counts any other exit as failed.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

NI_PACE_SECONDS = 6
from src.ingest import uk_courts as uc  # noqa: E402

FEED = "uk-courts"
LOOK_BACK_DAYS = 21
FIRST = "2010-01-01"


def held(conn):
    return {r[0] for r in conn.execute("SELECT key FROM uk_court_rulings")}


def newest(conn, jurisdiction):
    row = conn.execute("SELECT max(decided) FROM uk_court_rulings WHERE jurisdiction=?",
                       (jurisdiction,)).fetchone()
    return row[0] if row else None


def default_since(conn, jurisdiction):
    top = newest(conn, jurisdiction)
    if not top:
        return (datetime.date.today() - datetime.timedelta(days=90)).isoformat()
    return (datetime.date.fromisoformat(top) - datetime.timedelta(days=LOOK_BACK_DAYS)).isoformat()


def pdf_words(client, url):
    from src import prov_fetch
    raw = client.get_bytes(url, FEED, "ruling", archive=False, timeout=120)
    return " ".join(prov_fetch.pdf_text(raw).split())


def store(conn, r, tax, wl, text, read, now):
    hit = uc.classify(filt, tax, wl, r.title, text)
    if hit:
        res, terms, excerpt = hit
        areas, tier = res.issue_areas, res.tier
    else:
        areas, terms, excerpt, tier = [], [], None, None
    conn.execute(
        "INSERT INTO uk_court_rulings (key, jurisdiction, court, title, ncn, judges, decided, url, pdf_url, "
        "areas, matched_terms, tier, excerpt, read, first_seen, last_seen) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(key) DO UPDATE SET "
        "court=excluded.court, title=excluded.title, ncn=excluded.ncn, judges=excluded.judges, "
        "decided=excluded.decided, url=excluded.url, pdf_url=excluded.pdf_url, areas=excluded.areas, "
        "matched_terms=excluded.matched_terms, tier=excluded.tier, excerpt=excluded.excerpt, "
        "read=excluded.read, last_seen=excluded.last_seen",
        (r.key, r.jurisdiction, r.court, r.title, r.ncn, json.dumps(r.judges), r.decided, r.url, r.pdf_url,
         json.dumps(areas), json.dumps(terms[:8]), tier, (excerpt or "")[:400] or None, read, now, now))
    return bool(hit)


def read_one(conn, client, r, tax, wl, now, gaps):
    text, read = "", "read"
    if r.pdf_url:
        try:
            text = pdf_words(client, r.pdf_url)
        except Exception as exc:  # FetchError or prov_fetch.Unreadable
            gaps.append("{0} {1}: PDF not read ({2})".format(r.jurisdiction, r.ncn or r.key,
                                                             getattr(exc, "cause", exc)))
            read = "title"
    else:
        read = "title"
    return store(conn, r, tax, wl, text, read, now)


def pull_scotland(conn, client, tax, wl, since, until, now, gaps, deadline, have):
    stats = {"listed": 0, "read": 0, "ours": 0}
    page, pages = 1, None
    while pages is None or page <= pages:
        if time.time() > deadline:
            gaps.append("scotland: time budget spent at page {0} of {1}".format(page, pages))
            break
        try:
            reply = client.post_json(uc.SC_API, uc.sc_body(page), FEED, "sc-page-{0}".format(page),
                                     archive=(page == 1), timeout=90)
        except FetchError as exc:
            gaps.append("scotland: search page {0}: {1}".format(page, exc.cause))
            break
        rulings, pages = uc.parse_sc(reply)
        if not rulings:
            break
        older = 0
        for r in rulings:
            if r.decided and r.decided > until:
                continue
            if r.decided and r.decided < since:
                older += 1
                continue
            stats["listed"] += 1
            if r.key in have:
                continue
            stats["read"] += 1
            stats["ours"] += read_one(conn, client, r, tax, wl, now, gaps)
            have.add(r.key)
            if stats["read"] % 25 == 0:
                conn.commit()
                print("  ...scotland {0} read, {1} on our ground (at {2})".format(
                    stats["read"], stats["ours"], r.decided))
            if time.time() > deadline:
                break
        conn.commit()
        # Newest first by publication; an opinion can be published late, so
        # stop only once a whole page is older than the window.
        if older == len(rulings):
            break
        page += 1
    return stats


def pull_ni(conn, client, tax, wl, since, until, now, gaps, deadline, have):
    stats = {"listed": 0, "read": 0, "ours": 0}
    for year in range(int(until[:4]), int(since[:4]) - 1, -1):
        page, last = 0, None
        while last is None or page <= last:
            if time.time() > deadline:
                gaps.append("northern-ireland: time budget spent at {0} page {1}".format(year, page))
                return stats
            url = uc.NI_YEAR.format(year=year) + ("?page={0}".format(page) if page else "")
            try:
                listing = client.get_text(url, FEED, "ni-{0}-{1}".format(year, page))
            except FetchError as exc:
                gaps.append("northern-ireland {0} page {1}: {2}".format(year, page, exc.cause))
                break
            if last is None:
                last = uc.ni_last_page(listing)
            rulings = uc.parse_ni_list(listing)
            if not rulings:
                break
            for r in rulings:
                if r.decided and not (since <= r.decided <= until):
                    continue
                stats["listed"] += 1
                if r.key in have:
                    continue
                try:
                    pdf, ncn, decided = uc.parse_ni_decision(
                        client.get_text(r.url, FEED, "ni-" + r.key[3:], archive=False))
                    r.pdf_url, r.ncn, r.decided = pdf, ncn or r.ncn, decided or r.decided
                except FetchError as exc:
                    gaps.append("northern-ireland {0}: page not read ({1})".format(r.key, exc.cause))
                    continue
                stats["read"] += 1
                stats["ours"] += read_one(conn, client, r, tax, wl, now, gaps)
                have.add(r.key)
                if stats["read"] % 25 == 0:
                    conn.commit()
                    print("  ...northern-ireland {0} read, {1} on our ground (at {2})".format(
                        stats["read"], stats["ours"], r.decided))
            conn.commit()
            page += 1
    return stats


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=("sc", "ni"))
    ap.add_argument("--since")
    ap.add_argument("--until", default=datetime.date.today().isoformat())
    ap.add_argument("--budget-seconds", type=int, default=3000)
    ap.add_argument("--gaps-ok", action="store_true",
                    help="exit 0 with gaps (recorded in the gaps table): the Sunday pull's step")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    now = datetime.datetime.now().isoformat(timespec="seconds")
    conn = db.init_db(db.connect(args.db))
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    # 14 December 2026: judiciaryni.uk answered 429 three times in a row on the
    # second back-fill pass, after 850 decisions at the default pace. One request
    # every 6 s keeps under it.
    client.set_host_throttle("www.judiciaryni.uk", NI_PACE_SECONDS)
    deadline = time.time() + args.budget_seconds
    have, gaps = held(conn), []
    for code, name, fn in (("sc", "scotland", pull_scotland), ("ni", "northern-ireland", pull_ni)):
        if args.only and args.only != code:
            continue
        since = max(args.since or default_since(conn, name), FIRST)
        s = fn(conn, client, tax, wl, since, args.until, now, gaps, deadline, have)
        print("{0} {1}..{2}: {3} listed, {4} read, {5} on our ground".format(
            name, since, args.until, s["listed"], s["read"], s["ours"]))
    if gaps:
        db.record_gaps(conn, FEED, gaps)
    conn.commit()
    conn.close()
    return 3 if gaps and not args.gaps_ok else 0


if __name__ == "__main__":
    sys.exit(main())
