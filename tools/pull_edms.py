#!/usr/bin/env python3
"""Every Commons early day motion of the current session on our issues, with
who signed it and when -> edms, edm_signatories (26 October 2026, for the
staff site's early day motions page, src/edms_page.py).

    python3 tools/pull_edms.py                 # the whole session
    python3 tools/pull_edms.py --limit 100     # a quick sample: the newest 100 motions
    python3 tools/pull_edms.py --if-empty      # the deploy: only if edms has no rows yet
    python3 tools/pull_edms.py --db PATH       # another store (default data/parl-monitor.db)

Source: UK Parliament's Oral Questions and Motions API
(https://oralquestionsandmotions-api.parliament.uk, keyless, swagger at
/swagger/docs/v1; the host serves no robots.txt). Three call shapes:

  * EarlyDayMotions/list?parameters.uINWithAmendmentSuffix=1 -- the newest
    EDM 1 gives the session's first day (13 May 2026 for this session), since
    the numbers restart each session;
  * EarlyDayMotions/list from that day, 100 a page, published and withdrawn
    alike: title, motion text, primary sponsor, status, the negative SI a
    prayer is against;
  * EarlyDayMotion/{id} for each motion the taxonomy matches: every sponsor
    and signatory with party, seat, the time they signed (CreatedWhen) and
    whether they withdrew their name.

The weekly sweep (run_weekly.sweep_edms) asks a handful of search terms and
keeps only signature counts (edm_signatures); this reads the whole session's
list and runs every motion through src/filter.py (title, motion text and the
SI title of a prayer), so a motion on our ground is found whatever its words.
Every match is stored, migration-only ones too; the page leaves those out, as
everywhere.

Each run replaces what it reads: counts and names move as members sign or
withdraw. A motion that stops matching (a taxonomy change) is dropped only
when the whole list was read without a failure, so a flaky API never empties
the page. Free API, no key, no AI. Runs in the Sunday pull
(jobs/sunday-pull.sh), which publishes the store after.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "edm"
API = "https://oralquestionsandmotions-api.parliament.uk"
LIST = API + "/EarlyDayMotions/list"
DETAIL = API + "/EarlyDayMotion/{0}"
TAKE = 100
SESSION_FALLBACK = "2026-05-13"       # EDM 1 of the 2026-27 session, if the lookup fails
STATUS = {0: "Published", 1: "Withdrawn"}


def _day(value):
    return (value or "")[:10] or None


def session_start(client):
    """The day the newest EDM 1 was tabled: the current session's first day."""
    url = LIST + "?parameters.uINWithAmendmentSuffix=1&parameters.orderBy=DateTabledDesc&parameters.take=1"
    try:
        rows = client.get_json(url, FEED, "session-start").get("Response") or []
    except FetchError as exc:
        print("  [gap] EDM session start: {0}; using {1}".format(exc, SESSION_FALLBACK))
        return SESSION_FALLBACK
    return _day(rows[0].get("DateTabled")) if rows else SESSION_FALLBACK


def list_motions(client, since, limit=0):
    """(every list row tabled since `since`, newest first; True when the whole
    list was read)."""
    out, skip, total = [], 0, None
    while total is None or skip < total:
        url = "{0}?parameters.tabledStartDate={1}&parameters.statuses=Published&parameters.statuses=Withdrawn" \
              "&parameters.orderBy=DateTabledDesc&parameters.skip={2}&parameters.take={3}".format(LIST, since, skip, TAKE)
        try:
            payload = client.get_json(url, FEED, "session-{0}-s{1}".format(since, skip))
        except FetchError as exc:
            print("  [gap] EDM list from {0}, skip {1}: {2}".format(since, skip, exc))
            return out, False
        rows = payload.get("Response") or []
        total = (payload.get("PagingInfo") or {}).get("Total") or 0
        out.extend(rows)
        if not rows or (limit and len(out) >= limit):
            return out[:limit] if limit else out, not limit and len(out) >= total
        skip += TAKE
    return out, True


def match(tax, wl, row):
    return filt.filter_item(tax, wl, row.get("Title") or "", row.get("MotionText") or "",
                            row.get("StatutoryInstrumentTitle") or "")


def signatories(detail):
    """[(member id, name, party, seat, order, signed, withdrawn, withdrawn date)],
    a live signature winning over a withdrawn one by the same member."""
    by = {}
    for s in detail.get("Sponsors") or []:
        mid = s.get("MemberId")
        if not mid:
            continue
        m = s.get("Member") or {}
        row = (mid, m.get("Name"), m.get("Party"), m.get("Constituency"), s.get("SponsoringOrder"),
               (s.get("CreatedWhen") or "")[:19] or None, 1 if s.get("IsWithdrawn") else 0, _day(s.get("WithdrawnDate")))
        if mid not in by or (by[mid][6] and not row[6]):
            by[mid] = row
    return list(by.values())


def store(conn, row, detail, result, since, today):
    sponsor = row.get("PrimarySponsor") or {}
    signed = signatories(detail)
    eid = row["Id"]
    uin = row.get("UINWithAmendmentSuffix") or str(row.get("UIN") or "")
    conn.execute(
        "INSERT OR REPLACE INTO edms (id, uin, title, motion_text, status, status_date, date_tabled, member_id, sponsor, "
        "party, seat, signatures, prayer_si, amendment_to, areas, matched_terms, tier, url, session_start, seen) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (eid, uin, row.get("Title"), row.get("MotionText"), STATUS.get(row.get("Status"), str(row.get("Status"))),
         _day(row.get("StatusDate")), _day(row.get("DateTabled")), row.get("MemberId"), sponsor.get("Name"),
         sponsor.get("Party"), sponsor.get("Constituency"), sum(1 for s in signed if not s[6]),
         (row.get("StatutoryInstrumentTitle") or "SI {0}/{1}".format(row.get("StatutoryInstrumentYear"),
                                                                       row.get("StatutoryInstrumentNumber")))
         if row.get("PrayingAgainstNegativeStatutoryInstrumentId") else None,
         row.get("AmendmentToMotionId"), json.dumps(result.issue_areas),
         json.dumps(result.matched_terms + result.watchlist_hits), result.tier,
         "https://edm.parliament.uk/early-day-motion/{0}".format(eid), since, today))
    conn.execute("DELETE FROM edm_signatories WHERE edm_id = ?", (eid,))
    conn.executemany("INSERT INTO edm_signatories (edm_id, member_id, name, party, seat, sponsoring_order, signed, "
                     "withdrawn, withdrawn_date) VALUES (?,?,?,?,?,?,?,?,?)", [(eid,) + s for s in signed])
    return len(signed)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="newest motions to read (0: the whole session)")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--if-empty", action="store_true", help="do nothing if edms already has rows (the deploy)")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))   # edms and edm_signatories are in src/db.py's schema
    if args.if_empty and conn.execute("SELECT 1 FROM edms LIMIT 1").fetchone():
        print("edms: already filled; nothing to do")
        return 0
    client = HttpClient(raw_dir=os.path.join(os.path.dirname(os.path.abspath(args.db)), "raw"))
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    today = datetime.date.today().isoformat()
    since = session_start(client)
    rows, whole = list_motions(client, since, args.limit)
    kept, names, failed = 0, 0, 0
    for row in rows:
        result = match(tax, wl, row)
        if not result.matched() or not row.get("Id"):
            continue
        try:
            detail = client.get_json(DETAIL.format(row["Id"]), FEED, "detail-{0}".format(row["Id"])).get("Response") or {}
        except FetchError as exc:
            print("  [gap] EDM {0} detail: {1}".format(row["Id"], exc))
            failed += 1
            continue
        names += store(conn, row, detail, result, since, today)
        kept += 1
    gone = 0
    if whole and not failed:
        gone = conn.execute("DELETE FROM edms WHERE seen < ?", (today,)).rowcount
        conn.execute("DELETE FROM edm_signatories WHERE edm_id NOT IN (SELECT id FROM edms)")
    conn.commit()
    print("edms: session from {0}; {1} motion(s) read{2}; {3} on our issues with {4} signatory row(s); "
          "{5} dropped; {6} detail read(s) failed".format(
              since, len(rows), "" if whole else " (list incomplete)", kept, names, gone, failed))
    return 1 if failed or (not whole and not args.limit) else 0


if __name__ == "__main__":
    sys.exit(main())
