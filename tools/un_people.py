#!/usr/bin/env python3
"""UN member states, their envoys and delegates, and the envoys' careers at
home and at the UN (18 December 2026; src/un_people.py says what and why).

    python3 tools/un_people.py                  # Blue Book now + Wikidata
    python3 tools/un_people.py --wayback        # also past Blue Book copies, 2020 on
    python3 tools/un_people.py --no-wikidata    # the Blue Book only (the cloud: no Wikidata)

Writes un_missions, un_diplomats (with a Wikidata item where one matches),
un_people, and un_delegates (the General Assembly's printed lists of
delegations, 2010-17, read once). Re-running is safe (upserts; a diplomat is never deleted, so
one who has left keeps their last_seen). ONE WRITER AT A TIME.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, un_people as up  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "un-people"
SINCE = "2010-01-01"
CDX = ("https://web.archive.org/cdx/search/cdx?url=bluebook.e-delegate.un.org/data.json"
       "&output=json&fl=timestamp,statuscode&filter=statuscode:200&collapse=timestamp:6")
ARCHIVED = "https://web.archive.org/web/{0}id_/https://bluebook.e-delegate.un.org/data.json"
BATCH = 80


def sparql(client, query, slug):
    url = "{0}?format=json&query={1}".format(up.SPARQL, urllib.parse.quote(query, safe=""))
    return (client.get_json(url, FEED, slug) or {}).get("results", {}).get("bindings", [])


def run(conn, client, today, wayback=False, wikidata=True, log=print):
    gaps = []
    # 1. Past copies first, so the current one has the last word.
    if wayback:
        try:
            rows = client.get_json(CDX, FEED, "bluebook-cdx") or []
        except (FetchError, ValueError) as exc:
            rows = []
            gaps.append("Blue Book archive list: {0}".format(str(getattr(exc, "cause", exc))[:80]))
        for ts, _code in rows[1:]:
            try:
                data = client.get_json(ARCHIVED.format(ts), FEED, "bluebook-" + ts)
            except (FetchError, ValueError) as exc:
                gaps.append("Blue Book copy {0}: {1}".format(ts, str(getattr(exc, "cause", exc))[:80]))
                continue
            if isinstance(data, dict):
                seen = "{0}-{1}-{2}".format(ts[:4], ts[4:6], ts[6:8])
                m, d = up.store_bluebook(conn, data, seen)
                log("  Blue Book copy {0}: {1} missions, {2} diplomats".format(seen, m, d))
        conn.commit()
    data = client.get_json(up.BLUEBOOK, FEED, "bluebook")
    m, d = up.store_bluebook(conn, data, today)
    conn.commit()
    log("  Blue Book now: {0} missions, {1} diplomats".format(m, d))
    gaps += delegations(conn, client, log)
    if not wikidata:
        return gaps
    # 2. Wikidata: every UN envoy since 2010, then their careers.
    env = up.envoys(sparql(client, up.ENVOYS_QUERY % (up.PR_CLASS, SINCE + "T00:00:00Z"), "envoys"))
    log("  Wikidata: {0} UN envoys since 2010".format(len(env)))
    qids = sorted(env)
    car = {}
    for i in range(0, len(qids), BATCH):
        chunk = qids[i:i + BATCH]
        try:
            car.update(up.careers(sparql(client, up.CAREER_QUERY % " ".join("wd:" + q for q in chunk),
                                         "careers-{0}".format(i // BATCH))))
        except (FetchError, ValueError) as exc:
            gaps.append("Wikidata careers {0}-{1}: {2}".format(i, i + len(chunk),
                                                                str(getattr(exc, "cause", exc))[:80]))
    n = up.store_people(conn, env, car, today)
    # 3. Blue Book heads of mission <-> Wikidata, one to one.
    names = {r[0]: (r[1], r[2]) for r in conn.execute("SELECT mission, name, long_name FROM un_missions")}
    cols = ("diplomat_id", "mission", "first_name", "last_name", "name")
    rows = [dict(zip(cols, r)) for r in conn.execute(
        "SELECT " + ", ".join(cols) + " FROM un_diplomats")]
    got = up.match_envoys(rows, env, names)
    for did, q in got.items():
        conn.execute("UPDATE un_diplomats SET qid=? WHERE diplomat_id=?", (q, did))
    conn.commit()
    log("  {0} careers stored; {1} Blue Book diplomats matched to Wikidata envoys".format(n, len(got)))
    # 4. Heads of mission still unmatched (Wikidata seldom records the post
    # itself): a name search, kept when exactly one human of that name has
    # the state's citizenship or one of its offices.
    heads = [dict(zip(cols + ("function",), r)) for r in conn.execute(
        "SELECT " + ", ".join(cols) + ", function FROM un_diplomats WHERE qid IS NULL AND last_seen=?",
        (today,))]
    heads = [h for h in heads if up.is_head(h["function"])]
    found = {}
    for h in heads:
        try:
            hits = client.get_json(up.SEARCH.format(urllib.parse.quote(h["name"])), FEED,
                                   "search-" + h["diplomat_id"]) or {}
        except (FetchError, ValueError) as exc:
            gaps.append("Wikidata search {0}: {1}".format(h["name"], str(getattr(exc, "cause", exc))[:60]))
            continue
        qs = [x["id"] for x in hits.get("search") or [] if re.fullmatch(r"Q\d+", x.get("id", ""))]
        if not qs:
            continue
        try:
            rows_ = sparql(client, up.CANDIDATES_QUERY % " ".join("wd:" + q for q in qs),
                           "cand-" + h["diplomat_id"])
        except (FetchError, ValueError):
            continue
        q = up.pick_candidate(h, rows_, names)
        if q and q not in found.values():
            found[h["diplomat_id"]] = q
    new = sorted(set(found.values()) - set(car))
    for i in range(0, len(new), BATCH):
        chunk = new[i:i + BATCH]
        try:
            car2 = up.careers(sparql(client, up.CAREER_QUERY % " ".join("wd:" + q for q in chunk),
                                     "careers-heads-{0}".format(i // BATCH)))
            up.store_people(conn, env, car2, today)
        except (FetchError, ValueError) as exc:
            gaps.append("Wikidata careers (heads) {0}: {1}".format(i, str(getattr(exc, "cause", exc))[:80]))
    for did, q in found.items():
        conn.execute("UPDATE un_diplomats SET qid=? WHERE diplomat_id=?", (q, did))
    conn.commit()
    log("  {0} more heads of mission found by name search ({1} searched)".format(len(found), len(heads)))
    return gaps


def delegations(conn, client, log=print, redo=False):
    """1b. The General Assembly's printed lists of delegations, sessions 65
    to 71 (src/un_delegations.py). Each list is read once; redo re-reads."""
    from src import un_delegations as ud
    from src.ingest import un_docs
    gaps = []
    db.rebuild_un_delegates(conn)     # staged whole, so the save takes this code's key
    held = {r[0] for r in conn.execute("SELECT DISTINCT session FROM un_delegates WHERE body='ga'")}
    missions = conn.execute("SELECT mission, name, long_name FROM un_missions"
                            " WHERE category IN ('1', '2')").fetchall()
    for session, symbol in sorted(ud.LISTS.items()):
        if session in held and not redo:
            continue
        try:
            text = un_docs.document_text(client, symbol)
            if not text.strip():                   # not on docs.un.org: the Digital Library's file
                text = "\f".join(ud.library_pages(client, symbol) or [])
        except Exception as exc:  # noqa: BLE001 -- one list must not stop the rest
            gaps.append("Delegations {0}: {1}".format(symbol, str(getattr(exc, "cause", exc))[:80]))
            continue
        rows = ud.parse(text)
        if not rows:
            gaps.append("Delegations {0}: nothing read".format(symbol))
            continue
        n, unmatched = ud.store(conn, session, symbol, rows, missions)
        conn.commit()
        log("  GA {0} delegations ({1}): {2} delegates, {3} state(s) not matched to a mission".format(
            session, symbol, n, unmatched))
    gaps += commissions(conn, client, missions, log, redo)
    # Lists read before the Blue Book was: match their states now.
    names = {}
    for (heading,) in conn.execute("SELECT DISTINCT heading FROM un_delegates WHERE mission IS NULL").fetchall():
        names[heading] = ud.mission_for(heading, missions)
    for heading, code in names.items():
        if code:
            conn.execute("UPDATE un_delegates SET mission=? WHERE heading=? AND mission IS NULL", (code, heading))
    conn.commit()
    return gaps


def commissions(conn, client, missions, log=print, redo=False, today=None):
    """1c. The Commission on the Status of Women's and the Commission on
    Population and Development's yearly lists of delegations, 2010 on. A year
    held is read again only while it is this year or last (lists are revised)."""
    from src import un_delegations as ud
    gaps = []
    year = int((today or datetime.date.today().isoformat())[:4])
    is_state = ud.state_matcher(missions)
    for body in ud.COMMISSIONS:
        held = {r[0] for r in conn.execute("SELECT DISTINCT session FROM un_delegates WHERE body=?", (body,))}
        for y in range(ud.FIRST_YEAR, year + 1):
            if y in held and y < year - 1 and not redo:
                continue
            got = None
            for symbol in ud.commission_symbols(body, y):
                try:
                    pages = ud.document_pages(client, symbol)
                except Exception as exc:  # noqa: BLE001
                    gaps.append("Delegations {0}: {1}".format(symbol, str(getattr(exc, "cause", exc))[:80]))
                    pages = None
                if pages is None:
                    continue
                rows = ud.parse_table(pages, is_state)
                got = (symbol, rows)
                break
            if not got or not got[1]:
                for symbol in ud.commission_symbols(body, y):    # the Digital Library's copy
                    try:
                        pages = ud.library_pages(client, symbol)
                    except Exception as exc:  # noqa: BLE001
                        gaps.append("Delegations {0} (Digital Library): {1}".format(
                            symbol, str(getattr(exc, "cause", exc))[:80]))
                        pages = None
                    rows = ud.parse_table(pages, is_state) if pages else []
                    if rows:
                        got = (symbol, rows)
                        break
            if not got:
                if y < year:          # this year's list comes after the session
                    gaps.append("Delegations {0} {1}: no list on docs.un.org".format(body.upper(), y))
                continue
            symbol, rows = got
            if not rows:
                gaps.append("Delegations {0}: nothing read (a scan?)".format(symbol))
                continue
            n, unmatched = ud.store_body(conn, body, y, symbol, rows, missions)
            conn.commit()
            log("  {0} {1} delegations ({2}): {3} delegates, {4} state(s) not matched".format(
                body.upper(), y, symbol, n, unmatched))
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--wayback", action="store_true")
    ap.add_argument("--no-wikidata", action="store_true")
    ap.add_argument("--delegations-only", action="store_true",
                    help="only the General Assembly lists of delegations, 2010-17")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=2.0, max_retries=2)
    today = datetime.date.today().isoformat()
    if args.delegations_only:
        gaps = delegations(conn, client)
    else:
        gaps = run(conn, client, today, wayback=args.wayback, wikidata=not args.no_wikidata)
    for g in gaps:
        db.record_gap(conn, FEED, g, today)
    conn.commit()
    for g in gaps[:20]:
        print("  [gap] " + g)
    held = conn.execute("SELECT (SELECT COUNT(*) FROM un_missions), (SELECT COUNT(*) FROM un_diplomats), "
                        "(SELECT COUNT(*) FROM un_people), (SELECT COUNT(*) FROM un_delegates)").fetchone()
    print("un-people: {0} missions, {1} diplomats, {2} envoy careers, {3} GA delegates 2010-17 held;"
          " {4} gap(s).".format(*held, len(gaps)))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
