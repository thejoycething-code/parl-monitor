#!/usr/bin/env python3
"""Decided Bundestag petitions: the Petitionsausschuss's Sammelübersichten.

    python3 tools/de_petition_decisions.py                       # WP 21, new and changed
    python3 tools/de_petition_decisions.py --budget-seconds 600
    python3 tools/de_petition_decisions.py --dry-run             # read and count, keep nothing

Built 29 October 2026 (the parity tracker's Germany petitions page cell).
What is read and why is src/de_petition_decisions.py's docstring. Per run:

  1. the Sammelübersichten DIP lists for the Wahlperiode (drucksache,
     f.titel=Sammelübersicht: 338 on 29 October 2026, four pages);
  2. the TEXT (/drucksache-text/<id>) of each never read or whose DIP
     `aktualisiert` has moved, newest first, until the budget is spent: the
     rest are read on the next run, disclosed;
  3. the plenary's Beratung of every Sammelübersicht (vorgangsposition,
     f.vorgangstyp=Petition: seven pages), its date and Beschlusstenor;
  4. subjects the text printed only beside a petitioner's place, resolved
     from the subject codes learnt so far (never the place itself).

DIP's key as every German tool takes it (src/dip.py); it is never printed.
robots.txt asked through src/robots_guard; 2.5 seconds between requests.
Exit 3: stored, with gaps recorded.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, dip, drain, filter as filt  # noqa: E402
from src import de_petition_decisions as dpd  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

FEED = "de-petition-decisions"
WAHLPERIODE = 21
THROTTLE = 2.5
LIST_PAGES = 10          # 338 is four pages of 100; a runaway guard only
POSITION_PAGES = 15      # 691 positions is seven


def why(exc, n=100):
    """A failure's text for a log line or a gaps row, the key cut out of any
    URL it quotes (FetchError prints the URL, and DIP's carries the key)."""
    return re.sub(r"apikey=[^&\s)]+", "apikey=(key)", str(exc))[:n]


def listed(client, key, wp, log=print):
    """[DIP drucksache document] for the Wahlperiode's Sammelübersichten."""
    out, seen = [], set()
    for reply in dip.pages(client, "drucksache", key, feed=FEED, slug="list-{0}".format(wp),
                           limit_pages=LIST_PAGES, log=log, **{"f.titel": "Sammelübersicht",
                                                               "f.wahlperiode": wp}):
        for d in reply.get("documents") or []:
            title = d.get("titel") or ""
            if str(d.get("id")) in seen:
                continue
            seen.add(str(d.get("id")))
            if "Sammelübersicht" in title and any((u.get("bezeichnung") == "PetA") for u in d.get("urheber") or []):
                out.append(d)
    return out


def upsert_list(conn, d, today):
    fund = d.get("fundstelle") or {}
    vb = (d.get("vorgangsbezug") or [{}])[0]
    conn.execute(
        "INSERT INTO de_petition_lists (drucksache_id, dokumentnummer, wahlperiode, date, pdf_url, vorgang_id, "
        "first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(drucksache_id) DO UPDATE SET "
        "dokumentnummer=excluded.dokumentnummer, date=excluded.date, pdf_url=excluded.pdf_url, "
        "vorgang_id=excluded.vorgang_id, last_seen=excluded.last_seen",
        (str(d["id"]), d.get("dokumentnummer"), d.get("wahlperiode"), d.get("datum"), fund.get("pdf_url"),
         str(vb.get("id")) if vb.get("id") else None, today, today))


def store_text(conn, did, text, aktualisiert, today, tax, wl, known):
    """Parse one Sammelübersicht's text and replace its rows. Returns
    (entries, on our ground)."""
    h = dpd.head(text)
    rows = dpd.parse(text, known)
    cache, ours = {}, 0
    conn.execute("DELETE FROM de_petition_decisions WHERE drucksache_id = ?", (did,))
    for r in rows:
        k = (r["subject"], r["recommendation"])
        if k not in cache:
            cache[k] = dpd.classify(tax, wl, r["subject"], r["recommendation"])
        areas, terms = cache[k]
        ours += bool(areas)
        if r["subject"] and r["subject_code"]:
            known.setdefault(r["subject_code"], r["subject"])
        conn.execute(
            "INSERT OR REPLACE INTO de_petition_decisions (drucksache_id, lfd, pet_number, subject_code, subject, "
            "recommendation_no, recommendation, outcome, areas, matched_terms) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (did, r["lfd"], r["pet_number"], r["subject_code"], r["subject"], r["recommendation_no"],
             r["recommendation"], json.dumps(r["outcome"], ensure_ascii=False), json.dumps(areas),
             json.dumps(terms, ensure_ascii=False)))
    conn.execute("UPDATE de_petition_lists SET number = ?, decided = ?, protocol = ?, aktualisiert = ?, "
                 "entries = ?, read_at = ? WHERE drucksache_id = ?",
                 (h["number"], h["decided"], h["protocol"], aktualisiert, len(rows), today, did))
    return len(rows), ours


def resolve_subjects(conn, tax, wl):
    """Fill the subjects printed only beside a place, from the codes now
    known, and classify them. Returns the count filled."""
    known = dpd.known_subjects(conn)
    n = 0
    for did, lfd, code, rec in conn.execute(
            "SELECT drucksache_id, lfd, subject_code, recommendation FROM de_petition_decisions "
            "WHERE subject IS NULL").fetchall():
        if code in known:
            areas, terms = dpd.classify(tax, wl, known[code], rec)
            conn.execute("UPDATE de_petition_decisions SET subject = ?, areas = ?, matched_terms = ? "
                         "WHERE drucksache_id = ? AND lfd = ?",
                         (known[code], json.dumps(areas), json.dumps(terms, ensure_ascii=False), did, lfd))
            n += 1
    return n


def plenary(conn, client, key, wp, log=print, budget=None):
    """The plenary's Beratung of each Sammelübersicht. Returns rows updated."""
    n = 0
    for reply in dip.pages(client, "vorgangsposition", key, feed=FEED, slug="positions-{0}".format(wp),
                           limit_pages=POSITION_PAGES, log=log, budget=budget,
                           **{"f.vorgangstyp": "Petition", "f.wahlperiode": wp}):
        for p in reply.get("documents") or []:
            if p.get("dokumentart") != "Plenarprotokoll":
                continue
            fund = p.get("fundstelle") or {}
            for b in p.get("beschlussfassung") or []:
                if not b.get("dokumentnummer"):
                    continue
                cur = conn.execute(
                    "UPDATE de_petition_lists SET plenary_date = ?, plenary_tenor = ?, plenary_result = ?, "
                    "plenary_protocol = ?, plenary_url = ? WHERE dokumentnummer = ?",
                    (p.get("datum"), b.get("beschlusstenor"), b.get("abstimm_ergebnis_bemerkung"),
                     "BT-Plenarprotokoll {0}".format(fund.get("dokumentnummer")) if fund.get("dokumentnummer") else None,
                     fund.get("pdf_url"), b["dokumentnummer"]))
                n += cur.rowcount or 0
    return n


def run(conn, client, today, wp=WAHLPERIODE, budget=None, log=print, tax=None, wl=None, key=None):
    s = {"listed": 0, "read": 0, "entries": 0, "ours": 0, "waiting": 0, "plenary": 0, "resolved": 0,
         "joined": 0, "gaps": 0}
    key = key or dip.api_key(client, log=log)
    if not key:
        db.record_gap(conn, FEED, "no DIP key: the Sammelübersichten were not read", today)
        s["gaps"] += 1
        return s
    try:
        docs = listed(client, key, wp, log=log)
    except FetchError as exc:
        db.record_gap(conn, FEED, "the Sammelübersicht list unreadable: {0}".format(why(exc, 110)), today)
        s["gaps"] += 1
        return s
    s["listed"] = len(docs)
    for d in docs:
        upsert_list(conn, d, today)
    conn.commit()
    held = {r[0]: (r[1], r[2]) for r in conn.execute(
        "SELECT drucksache_id, aktualisiert, read_at FROM de_petition_lists")}
    todo = [d for d in sorted(docs, key=lambda d: (d.get("datum") or "", str(d["id"])), reverse=True)
            if not held.get(str(d["id"]), (None, None))[1] or held[str(d["id"])][0] != d.get("aktualisiert")]
    known = dpd.known_subjects(conn)
    texts = {}
    for n, d in enumerate(todo):
        if budget is not None and budget.exhausted():
            log(budget.disclose("Sammelübersichten", n))
            s["waiting"] = len(todo) - n
            break
        did = str(d["id"])
        try:
            got = client.get_json(dip.url("drucksache-text/{0}".format(did), key), FEED, "text-{0}".format(did),
                                  archive=False)
        except FetchError as exc:
            db.record_gap(conn, FEED, "Drucksache {0} text unreadable: {1}".format(
                d.get("dokumentnummer"), why(exc)), today)
            s["gaps"] += 1
            continue
        text = (got or {}).get("text") or ""
        if "Pet " not in text:
            db.record_gap(conn, FEED, "Drucksache {0}: no petition read from its text".format(
                d.get("dokumentnummer")), today)
            s["gaps"] += 1
            continue
        texts[did] = (text, d.get("aktualisiert"))
        entries, ours = store_text(conn, did, text, d.get("aktualisiert"), today, tax, wl, known)
        conn.commit()
        s["read"] += 1
        s["entries"] += entries
        s["ours"] += ours
        log("  [sammel] {0} ({1}): {2} petition(s), {3} on our ground".format(
            d.get("dokumentnummer"), d.get("datum"), entries, ours))
    s["resolved"] = resolve_subjects(conn, tax, wl)
    # A text read before a later one headed its subject code: parsed again,
    # in memory, with every subject now known (a backfill reads newest first).
    known = dpd.known_subjects(conn)
    for did, (text, akt) in texts.items():
        if conn.execute("SELECT 1 FROM de_petition_decisions WHERE drucksache_id = ? AND subject IS NULL LIMIT 1",
                        (did,)).fetchone():
            before = conn.execute("SELECT COUNT(*) FROM de_petition_decisions WHERE drucksache_id = ? AND subject "
                                  "IS NULL", (did,)).fetchone()[0]
            store_text(conn, did, text, akt, today, tax, wl, dict(known))
            s["resolved"] += before - conn.execute("SELECT COUNT(*) FROM de_petition_decisions WHERE drucksache_id "
                                                   "= ? AND subject IS NULL", (did,)).fetchone()[0]
    try:
        s["plenary"] = plenary(conn, client, key, wp, log=log)
    except FetchError as exc:
        db.record_gap(conn, FEED, "plenary positions unreadable: {0}".format(why(exc, 110)), today)
        s["gaps"] += 1
    s["joined"] = dpd.join_epetitions(conn)
    conn.commit()
    return s


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--wahlperiode", type=int, default=WAHLPERIODE)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--budget-seconds", type=float, default=drain.DEFAULT_S)
    ap.add_argument("--dry-run", action="store_true", help="read and count into an in-memory store")
    args = ap.parse_args()
    client = guard(HttpClient(raw_dir=args.raw_dir, throttle=THROTTLE), FEED)
    today = datetime.date.today().isoformat()
    conn = dpd.ensure_schema(db.init_db(db.connect(":memory:" if args.dry_run else args.db)))
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy-de.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist-de.yaml"))
    s = run(conn, client, today, wp=args.wahlperiode, budget=drain.Budget(args.budget_seconds), tax=tax, wl=wl)
    q = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
    print("de-petition-decisions: {0} Sammelübersicht(en) listed, {1} read now ({2} petition(s), {3} on our "
          "ground), {4} waiting for the next run; {5} subject(s) resolved by code; {6} plenary decision(s) "
          "linked; {7} joined to e-petitions; {8} gap(s){9}.".format(
              s["listed"], s["read"], s["entries"], s["ours"], s["waiting"], s["resolved"], s["plenary"],
              s["joined"], s["gaps"], " (dry run: nothing kept)" if args.dry_run else ""))
    print("  store: {0} Sammelübersicht(en) read, {1} petition(s), {2} on our ground, {3} without a subject".format(
        q("SELECT COUNT(*) FROM de_petition_lists WHERE read_at IS NOT NULL"),
        q("SELECT COUNT(*) FROM de_petition_decisions"),
        q("SELECT COUNT(*) FROM de_petition_decisions WHERE areas IS NOT NULL AND areas != '[]'"),
        q("SELECT COUNT(*) FROM de_petition_decisions WHERE subject IS NULL")))
    conn.close()
    return 3 if s["gaps"] else 0


if __name__ == "__main__":
    sys.exit(main())
