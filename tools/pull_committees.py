#!/usr/bin/env python3
"""Westminster committee scrutiny on our issues -> committee_business,
committee_sessions, committee_witnesses, committee_publications (26 October
2026: the staff site's Committees page).

    python3 tools/pull_committees.py               # the Sunday pull
    python3 tools/pull_committees.py --if-empty    # the deploy: only if none is stored yet
    python3 tools/pull_committees.py --limit 20    # a quick sample of kept business

SOURCE. committees-api.parliament.uk (keyless; swagger at /index.html; the
API host has no robots.txt, a 404; the public site committees.parliament.uk
refuses non-browser clients, so its links are Parliament's canonical URLs,
unverified by fetch, as in src/ingest/committee_pubs.py):

  * GET /api/CommitteeBusiness?DateFrom=2024-07-04 lists every committee
    business of this Parliament (inquiries, non-inquiry sessions, legislative
    scrutiny, pre-appointment hearings ...): 1,507 on 26 October 2026, 50 a
    page. The list carries the title, type, open and close dates and the
    written evidence periods, but neither the committee nor the terms of
    reference.
  * GET /api/CommitteeBusiness/{id} gives the terms of reference (scope, as
    HTML). Read once per business (detail_read), then only for kept business.
  * Kept business (the taxonomy over title and scope, tier 1 or a watchlist
    name: the gate of tools/uk_committees_history.py; plus every inquiry the
    weekly's committee feed already put in items) is read in full:
    /api/Committees?CommitteeBusinessId= (the committee and its House),
    /api/Events/Activities?CommitteeBusinessId=&IncludeActivityAttendees=true
    (each session with its witnesses, their organisations and roles, and the
    MNIS id where the witness is an MP or peer), /api/OralEvidence (the
    transcript of a session, once published) and /api/Publications (reports,
    Government responses, special reports, correspondence).

PACE. The API is slow on business (measured 26 October 2026): a page of 50
takes 15 to 30 seconds and a detail not asked recently 10 to 17 (then it is
cached), while sessions and publications answer in a tenth of a second. So:
  * the first run lists every page (about 15 minutes); once the store holds
    about as many as the API lists, a run reads the newest pages until one
    holds nothing new, and refreshes kept business by id, BATCH a request;
  * terms of reference are read newest first within --detail-minutes
    (DETAIL_MINUTES) a run; until its scope is read a business is matched on
    its title alone, and the backlog of some 1,500 clears over a few Sundays;
  * kept business is read in full when it is open or closed within
    RECENT_DAYS, or has never been read.
--if-empty (the deploy, until the Sunday pull has filled the store) reads
only the newest QUICK_PAGES pages and matches on the title only.

Fails loud: a list page that cannot be read ends the run with nothing
dropped; a business whose sessions or publications cannot be read keeps its
stored rows and is a [gap] line. Exit 0, 3 (stored with gaps), 1 (nothing
read). Free API, no key, no AI.
"""

from __future__ import annotations

import argparse
import datetime
import html
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

API = "https://committees-api.parliament.uk/api"
FEED = "committees"
SINCE = "2024-07-04"            # the general election: the current Parliament
PAGE = 50
RECENT_DAYS = 400
BATCH = 20
DETAIL_MINUTES = 30            # a run's budget for reading terms of reference (about 12 seconds each)
QUICK_PAGES = 4               # --if-empty: the newest 200 business only
WORK = "https://committees.parliament.uk/work/{0}/"
PUBLICATION = "https://committees.parliament.uk/publications/{0}/"
TRANSCRIPT = "https://committees.parliament.uk/oralevidence/{0}/html/"
WRITTEN = "https://committees.parliament.uk/writtenevidence/{0}/html/"


def _day(value):
    return (value or "")[:10] or None


def plain(text):
    """The scope's HTML as plain text, paragraphs kept as blank lines."""
    t = re.sub(r"(?i)<\s*(br|/p|/ul|/ol|/h\d)\s*/?>", "\n", text or "")
    t = re.sub(r"(?i)<li[^>]*>", "\n- ", t)
    t = html.unescape(re.sub(r"<[^>]+>", "", t)).replace("\xa0", " ")
    lines = [re.sub(r"[ \t]+", " ", x).strip() for x in t.replace("\r", "").split("\n")]
    out, blank = [], False
    for x in lines:
        if x:
            out.append(x)
            blank = False
        elif not blank and out:
            out.append("")
            blank = True
    return "\n".join(out).strip()


def periods(value):
    out = []
    for key, is_open in (("openSubmissionPeriods", True), ("closedSubmissionPeriods", False)):
        for p in value.get(key) or []:
            out.append({"start": _day(p.get("startDate")), "end": (p.get("endDate") or "")[:16] or None,
                        "type": p.get("submissionType"), "open": is_open})
    return sorted(out, key=lambda p: p["end"] or "9999")


def match(tax, wl, title, scope):
    r = filt.filter_item(tax, wl, title or "", scope or "", "")
    ok = r.matched() and (r.tier == 1 or bool(r.watchlist_hits))
    return ok, r


def list_business(client, log=print, max_pages=0, known=None, since=None, until=None):
    """(every business since SINCE, pages not read). The API answers a page
    of 100 from some offsets with a 500 after 30 seconds (26 October 2026),
    so pages are PAGE (50), and a page that fails is asked again as two
    halves; a half that still fails is a gap and the run carries on (no
    business is ever dropped for being missing from a run). The first page
    failing raises FetchError: nothing was read.

    `known` (the ids stored): once the store holds about as many as the API
    lists, the newest pages are read until one holds nothing new, as later
    pages are business already stored (kept business is refreshed by id)."""
    out, missed, skip, total, pages = [], 0, 0, None, 0
    while (total is None or skip < total) and not (max_pages and pages >= max_pages):
        pages += 1
        url = "{0}/CommitteeBusiness?DateFrom={1}&SortOrder=DateOpenedNewest&Take={2}&Skip={3}"
        if until:
            url += "&DateTo=" + until
        frm = since or SINCE
        try:
            payload = client.get_json(url.format(API, frm, PAGE, skip), FEED,
                                      "business-{0}-{1}{2}".format(skip, PAGE, "-" + frm if since else ""))
        except FetchError:
            if total is None:
                raise
            half = PAGE // 2
            for part in (skip, skip + half):
                try:
                    got = client.get_json(url.format(API, frm, half, part), FEED,
                                          "business-{0}-{1}{2}".format(part, half, "-" + frm if since else ""))
                    out.extend(got.get("items") or [])
                except FetchError as exc:
                    log("  [gap] committees: business list {0} to {1} not read: {2}".format(part, part + half, str(exc)[:160]))
                    missed += 1
            skip += PAGE
            continue
        items = payload.get("items") or []
        total = payload.get("totalResults") or 0
        out.extend(items)
        if not items:
            break
        skip += len(items)
        if known is not None and len(known) >= total - PAGE and all(i.get("id") in known for i in items):
            break
    return out, missed


def by_ids(client, ids, log=print):
    """List rows for these business ids, BATCH a request; (rows, gaps)."""
    out, gaps, ids = [], 0, sorted(ids)
    for n in range(0, len(ids), BATCH):
        part = ids[n:n + BATCH]
        url = "{0}/CommitteeBusiness?{1}&Take={2}".format(API, "&".join("CommitteeBusinessIds={0}".format(i) for i in part), BATCH)
        try:
            out.extend(client.get_json(url, FEED, "business-ids-{0}".format(part[0])).get("items") or [])
        except FetchError as exc:
            log("  [gap] committees: kept business {0} to {1} not refreshed: {2}".format(part[0], part[-1], str(exc)[:160]))
            gaps += 1
    return out, gaps


def paged(client, path, slug, take=100, cap=20):
    out, skip = [], 0
    for _ in range(cap):
        sep = "&" if "?" in path else "?"
        payload = client.get_json("{0}/{1}{2}Take={3}&Skip={4}".format(API, path, sep, take, skip), FEED,
                                  "{0}-{1}".format(slug, skip))
        items = payload.get("items") or []
        out.extend(items)
        skip += len(items)
        if not items or skip >= (payload.get("totalResults") or 0):
            break
    return out


def sessions_of(events, business_id, transcripts):
    """(session rows, witness rows) from /Events/Activities: public activities
    only (a private discussion has no witnesses and no record)."""
    sess, wit = [], []
    for ev in events:
        if ev.get("cancelledDate"):
            continue
        for a in ev.get("activities") or []:
            if a.get("isPrivate"):
                continue
            aid = a.get("id")
            sess.append((aid, business_id, ev.get("id"), a.get("startDate") or ev.get("startDate"),
                         a.get("endDate") or ev.get("endDate"), ev.get("location"), a.get("activityType"),
                         (ev.get("eventType") or {}).get("name"), transcripts.get(str(aid))))
            for i, w in enumerate(sorted(a.get("attendees") or [], key=lambda w: w.get("displayOrder") or 0)):
                mi = w.get("memberInfo") or {}
                orgs = [{"name": o.get("name"), "role": o.get("role")} for o in w.get("organisations") or []]
                wit.append((aid, i + 1, w.get("name") or mi.get("fullTitle") or "", json.dumps(orgs, ensure_ascii=False),
                            mi.get("mnisId"), mi.get("house")))
    return sess, wit


def publications_of(items, business_id):
    return [(p.get("id"), business_id, (p.get("type") or {}).get("name"), (p.get("description") or "").strip(),
             p.get("publicationStartDate"), p.get("responseToPublicationId"),
             (p.get("respondingDepartment") or {}).get("name") if isinstance(p.get("respondingDepartment"), dict) else None,
             p.get("additionalContentUrl") or PUBLICATION.format(p.get("id"))) for p in items]


def written_of(items, business_id):
    """G3: (id, business, reference, published, witnesses, organisations, url) per written submission.
    Read defensively: a submission names its witnesses, each with organisations, or an
    organisation directly."""
    out = []
    for w in items:
        if not w.get("id"):
            continue
        names, orgs = [], []
        for x in w.get("witnesses") or []:
            if x.get("name"):
                names.append(x["name"].strip())
            for o in x.get("organisations") or []:
                if (o or {}).get("name"):
                    orgs.append(o["name"].strip())
        for o in w.get("organisations") or []:
            if (o or {}).get("name"):
                orgs.append(o["name"].strip())
        orgs = list(dict.fromkeys(orgs))
        out.append((w["id"], business_id, w.get("internalReference") or w.get("reference"),
                    (w.get("publicationDate") or w.get("publishedDate") or "")[:10] or None,
                    json.dumps(names, ensure_ascii=False), json.dumps(orgs, ensure_ascii=False), WRITTEN.format(w["id"])))
    return out


def read_business(client, bid, need_committee):
    """Everything for one kept business; raises FetchError."""
    committee = None
    if need_committee:
        got = client.get_json("{0}/Committees?CommitteeBusinessId={1}&Take=5".format(API, bid), FEED,
                              "committee-of-{0}".format(bid)).get("items") or []
        if got:
            committee = (got[0].get("id"), got[0].get("name"), got[0].get("house"))
    events = paged(client, "Events/Activities?CommitteeBusinessId={0}&IncludeActivityAttendees=true"
                           "&ExcludeCancelledEvents=true".format(bid), "activities-{0}".format(bid))
    oral = paged(client, "OralEvidence?CommitteeBusinessId={0}".format(bid), "oral-{0}".format(bid))
    transcripts = {str(o.get("activityId")): TRANSCRIPT.format(o.get("id")) for o in oral if o.get("activityId")}
    pubs = paged(client, "Publications?CommitteeBusinessId={0}".format(bid), "pubs-{0}".format(bid))
    if need_committee and not committee:
        # A bill's own committee (the Lords' Terminally Ill Adults (End of Life)
        # Bill Committee) is not found by CommitteeBusinessId; its sessions and
        # publications name it.
        named = [c for ev in events for c in ev.get("committees") or []] + [p.get("committee") or {} for p in pubs]
        named = [c for c in named if c.get("name")]
        if named:
            committee = (named[0].get("id"), named[0].get("name"), named[0].get("house"))
    sess, wit = sessions_of(events, bid, transcripts)
    return committee, sess, wit, publications_of(pubs, bid)


def read_written(client, bid):
    """G3: the business's written evidence, or None when it cannot be read (the stored rows stand)."""
    try:
        return written_of(paged(client, "WrittenEvidence?CommitteeBusinessId={0}".format(bid), "written-{0}".format(bid)), bid)
    except FetchError as exc:
        print("  [gap] committees: business {0} written evidence: {1}".format(bid, str(exc)[:160]))
        return None


def store_business(conn, row):
    conn.execute(
        "INSERT INTO committee_business (id, title, type, open_date, close_date, scope, evidence_periods, areas, "
        "matched_terms, tier, kept, detail_read, url, first_seen, last_seen) VALUES "
        "(:id,:title,:type,:open_date,:close_date,:scope,:evidence_periods,:areas,:matched_terms,:tier,:kept,"
        ":detail_read,:url,:today,:today) ON CONFLICT(id) DO UPDATE SET title=excluded.title, type=excluded.type, "
        "open_date=excluded.open_date, close_date=excluded.close_date, "
        "scope=COALESCE(excluded.scope, committee_business.scope), evidence_periods=excluded.evidence_periods, "
        "areas=excluded.areas, matched_terms=excluded.matched_terms, tier=excluded.tier, kept=excluded.kept, "
        "detail_read=COALESCE(excluded.detail_read, committee_business.detail_read), last_seen=excluded.last_seen",
        row)


def store_full(conn, bid, committee, sess, wit, pubs, today, written=None):
    if committee:
        conn.execute("UPDATE committee_business SET committee_id=?, committee=?, house=? WHERE id=?", committee + (bid,))
    old = [r[0] for r in conn.execute("SELECT activity_id FROM committee_sessions WHERE business_id=?", (bid,))]
    conn.executemany("DELETE FROM committee_witnesses WHERE activity_id=?", [(a,) for a in old])
    conn.execute("DELETE FROM committee_sessions WHERE business_id=?", (bid,))
    conn.execute("DELETE FROM committee_publications WHERE business_id=?", (bid,))
    conn.executemany("INSERT OR REPLACE INTO committee_sessions VALUES (?,?,?,?,?,?,?,?,?)", sess)
    conn.executemany("INSERT OR REPLACE INTO committee_witnesses VALUES (?,?,?,?,?,?)", wit)
    conn.executemany("INSERT OR REPLACE INTO committee_publications VALUES (?,?,?,?,?,?,?,?)", pubs)
    if written is not None:            # None: not read this time, keep what is stored
        conn.execute("DELETE FROM committee_written_evidence WHERE business_id=?", (bid,))
        conn.executemany("INSERT OR REPLACE INTO committee_written_evidence VALUES (?,?,?,?,?,?,?)", written)
    conn.execute("UPDATE committee_business SET fetched=? WHERE id=?", (today, bid))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--if-empty", action="store_true",
                    help="do nothing if committee_business has rows; else match titles only (the deploy)")
    ap.add_argument("--limit", type=int, default=0, help="kept business to read in full (0: all)")
    ap.add_argument("--detail-minutes", type=float, default=DETAIL_MINUTES,
                    help="time for reading terms of reference this run; the rest waits for the next")
    # History (13 December 2026): business of earlier Parliaments, a year at
    # a time (src/history_plans.py, uk committees cmte-<year>). The store held
    # sessions and witnesses only from October 2024. Matched on titles only
    # (terms of reference cost ~12 s each, and the API lists 2,000 or so
    # business 2010-2024); kept business is then read in full as any other.
    ap.add_argument("--since", help="history: business listed from this date (DateFrom)")
    ap.add_argument("--until", help="history: ... to this date (DateTo)")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))     # the committee_ tables are in src/db.py's schema
    if args.if_empty and conn.execute("SELECT 1 FROM committee_business LIMIT 1").fetchone():
        print("committees: already filled; nothing to do")
        return 0
    titles_only = args.if_empty or bool(args.since)
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=1.0)
    today = datetime.date.today()
    known = {r[0]: (r[1], r[2]) for r in conn.execute("SELECT id, scope, detail_read FROM committee_business")}
    try:
        if args.since:
            listed, missed = list_business(client, since=args.since, until=args.until)
        else:
            listed, missed = list_business(client, max_pages=QUICK_PAGES if titles_only else 0,
                                           known=set(known))
    except FetchError as exc:
        print("  [gap] committees: business list not read: {0}".format(str(exc)[:200]))
        return 1
    seen = {v.get("id") for v in listed}
    stale = [i for (i,) in conn.execute("SELECT id FROM committee_business WHERE kept = 1") if i not in seen]
    if stale and not args.since:
        more, missed2 = by_ids(client, stale)
        listed, missed = listed + more, missed + missed2
    deadline = time.monotonic() + args.detail_minutes * 60
    flagged = {int(m.group(1)) for (i,) in conn.execute("SELECT id FROM items WHERE item_type = 'inquiry'")
               for m in [re.match(r"committee:(\d+)$", i or "")] if m}
    gaps, details, deferred = missed, 0, 0
    for value in listed:
        bid = value.get("id")
        if not bid:
            continue
        scope, read = known.get(bid, (None, None))
        title = (value.get("title") or "").strip()
        ok, r = match(tax, wl, title, scope)
        if not read and not titles_only and time.monotonic() > deadline:
            deferred += 1
        elif not read and not titles_only:
            try:
                d = client.get_json("{0}/CommitteeBusiness/{1}".format(API, bid), FEED, "detail-{0}".format(bid))
                scope, read = plain(d.get("scope")), today.isoformat()
                details += 1
                ok, r = match(tax, wl, title, scope)
            except FetchError as exc:
                print("  [gap] committees: business {0} detail: {1}".format(bid, str(exc)[:160]))
                gaps += 1
        kept = ok or bid in flagged
        store_business(conn, {
            "id": bid, "title": title, "type": (value.get("type") or {}).get("name"),
            "open_date": _day(value.get("openDate")), "close_date": _day(value.get("closeDate")),
            "scope": scope, "evidence_periods": json.dumps(periods(value)),
            "areas": json.dumps(sorted(r.issue_areas or [])), "matched_terms": json.dumps(r.matched_terms + r.watchlist_hits),
            "tier": r.tier, "kept": 1 if kept else 0, "detail_read": read, "url": WORK.format(bid),
            "today": today.isoformat()})
        conn.commit()
    recent = (today - datetime.timedelta(days=RECENT_DAYS)).isoformat()
    todo = [tuple(r) for r in conn.execute(
        "SELECT id, committee FROM committee_business WHERE kept = 1 AND (fetched IS NULL OR close_date IS NULL "
        "OR close_date >= ?) ORDER BY COALESCE(close_date, '9999') DESC, id DESC", (recent,))]
    if args.since:      # history: only this window's kept business, read once
        mine = {v.get("id") for v in listed}
        todo = [t for t in todo if t[0] in mine]
    if args.limit:
        todo = todo[:args.limit]
    read_n = n_sess = n_wit = n_pub = 0
    for bid, committee in todo:
        try:
            got = read_business(client, bid, not committee)
        except FetchError as exc:
            print("  [gap] committees: business {0} sessions/publications: {1}".format(bid, str(exc)[:160]))
            gaps += 1
            continue
        written = read_written(client, bid)
        db.write_retry(conn, lambda: store_full(conn, bid, *got, today.isoformat(), written))
        read_n += 1
        n_sess, n_wit, n_pub = n_sess + len(got[1]), n_wit + len(got[2]), n_pub + len(got[3])
    totals = conn.execute("SELECT (SELECT COUNT(*) FROM committee_business WHERE kept = 1), "
                          "(SELECT COUNT(*) FROM committee_business WHERE kept = 1 AND close_date IS NULL), "
                          "(SELECT COUNT(*) FROM committee_sessions), (SELECT COUNT(*) FROM committee_witnesses), "
                          "(SELECT COUNT(*) FROM committee_publications)").fetchone()
    print("committees: {0} business listed, {1} detail(s) read{2}{13}; {3} on our issues ({4} open); read {5} in full "
          "this run: {6} session(s), {7} witness(es), {8} publication(s); store holds {9} session(s), {10} witness(es), "
          "{11} publication(s); {12} gap(s)".format(
              len(listed), details, " (titles only)" if titles_only else "", totals[0], totals[1], read_n,
              n_sess, n_wit, n_pub, totals[2], totals[3], totals[4], gaps,
              ", {0} left for the next run".format(deferred) if deferred else ""))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
