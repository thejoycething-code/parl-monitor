#!/usr/bin/env python3
"""Hungary: an earlier term's papers (bills, resolutions, written questions,
interpellations, ...) from the public site's JSON backend (felicitas), a
month at a time. 15 December 2026.

WHY. The W-API's iromanyok lists the sitting term's papers only (it takes no
term), so hu_papers holds term 43 alone and the questions of 2006-2026 were
never stored (the history plan's hu questions was 'na'). Felicitas's papers
query takes the term (pMultiCiklus), and answers an earlier term as it does
the sitting one: asked from the Mini on 15 December 2026, January 2012 (term
39) listed 194 papers, 177 of them written questions (K), each with its
title, its date, its status and its submitters by name AND by member id
(kepviseloId, the W-API's p_azon).

WHERE. hu_past_papers, keyed (term, paper_key): a paper's number restarts
every term ('K/5737' is term 39's), so these rows never share hu_papers'
term-less keys, and nothing here touches hu_papers. Every listed paper is
kept, with its areas ([] = read and off our ground), as hu_papers keeps
them. A month listed once is marked in hu_past_paper_months and not asked
again unless --redo.

One list request a page (PAGE_SIZE rows) at the module's THROTTLE_S; no
paper's own record is read. A CAPTCHA or a page that is not JSON is a gap
and ends the run (src/hu_felicitas raises; never worked around).

  python3 tools/hu_past_papers.py --term 39 [--since 2010-05-14] [--until ...]
      [--budget-seconds N] [--redo]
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

from src import db, hu_felicitas, hu_store  # noqa: E402

FEED = "hu-past-papers"

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS hu_past_papers (
        term         INTEGER NOT NULL,
        paper_key    TEXT NOT NULL,      -- 'K/5737', the term's own number
        izon         TEXT,
        kind         TEXT,               -- the letter: T, H, I, K, J, ...
        main_type    TEXT,               -- 'kérdés', 'interpelláció', 'törvényjavaslat', ...
        title        TEXT,
        status       TEXT,               -- verbatim ('tárgyalása lezárva')
        submitted_on TEXT,               -- Budapest date
        submitters   TEXT,               -- JSON list of names, verbatim ('Dr. X Y (MSZP)')
        submitter_ids TEXT,              -- JSON list of member ids (p_azon), same order
        felicitas_id TEXT,
        areas        TEXT,               -- JSON list; [] = read and off our ground
        matched_terms TEXT,
        tier         INTEGER,
        rule         TEXT,
        watched      INTEGER,
        first_seen   TEXT,
        last_seen    TEXT,
        PRIMARY KEY (term, paper_key)
    )""",
    "CREATE INDEX IF NOT EXISTS hu_past_papers_date ON hu_past_papers (submitted_on)",
    """CREATE TABLE IF NOT EXISTS hu_past_paper_months (
        term   INTEGER NOT NULL,
        month  TEXT NOT NULL,            -- '2012-01'
        papers INTEGER,
        read_on TEXT,
        PRIMARY KEY (term, month)
    )""",
)


def ensure_schema(conn):
    for stmt in SCHEMA:
        conn.execute(stmt)
    conn.commit()


def months(first, last):
    """[(month, since, until)] covering first..last, newest first."""
    d0, d1 = datetime.date.fromisoformat(first), datetime.date.fromisoformat(last)
    out, y, m = [], d0.year, d0.month
    while (y, m) <= (d1.year, d1.month):
        start = max(d0, datetime.date(y, m, 1))
        nxt = datetime.date(y + (m == 12), m % 12 + 1, 1)
        end = min(d1, nxt - datetime.timedelta(days=1))
        out.append(("{0:04d}-{1:02d}".format(y, m), start.isoformat(), end.isoformat()))
        y, m = nxt.year, nxt.month
    return out[::-1]


def submitter_ids(d):
    return [str(b.get("kepviseloId")) if b.get("kepviseloId") else None
            for b in d.get("benyujto") or [] if isinstance(b, dict) and b.get("benyujto")]


def store_rows(conn, term, listed, tax, wl, today):
    """Upsert each listed paper; returns (stored, on_our_ground)."""
    stored = ours = 0
    for d in listed:
        p = hu_felicitas.parse_paper_row(d)
        if not p:
            continue
        # the watchlist is keyed on the sitting term's numbers: never asked for an earlier term's
        areas, terms, tier, rule, watched = hu_store.classify_paper(tax, {}, p["paper_key"], p["title"])
        conn.execute(
            "INSERT INTO hu_past_papers (term, paper_key, izon, kind, main_type, title, status, "
            "submitted_on, submitters, submitter_ids, felicitas_id, areas, matched_terms, tier, rule, "
            "watched, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(term, paper_key) DO UPDATE SET main_type=excluded.main_type, "
            "title=excluded.title, status=excluded.status, submitted_on=excluded.submitted_on, "
            "submitters=excluded.submitters, submitter_ids=excluded.submitter_ids, "
            "felicitas_id=excluded.felicitas_id, areas=excluded.areas, "
            "matched_terms=excluded.matched_terms, tier=excluded.tier, rule=excluded.rule, "
            "watched=excluded.watched, last_seen=excluded.last_seen",
            (term, p["paper_key"], p["izon"], p["kind"], p["main_type"], p["title"], p["status"],
             p["submitted_on"], hu_store.dumps(p["submitters"]),
             json.dumps(submitter_ids(d)), p["felicitas_id"], hu_store.dumps(areas),
             hu_store.dumps(terms), tier, rule, int(bool(watched)), today, today))
        stored += 1
        ours += bool(areas)
    return stored, ours


def run(conn, site, term, since, until, today, budget_s, tax, wl, redo=False, log=print):
    from src.http import FetchError
    ensure_schema(conn)
    started = time.monotonic()
    done = {m for (m,) in conn.execute(
        "SELECT month FROM hu_past_paper_months WHERE term = ?", (term,))}
    s = {"months": 0, "papers": 0, "ours": 0, "gaps": 0, "left": 0}
    for month, a, b in months(since, until):
        if month in done and not redo:
            continue
        if time.monotonic() - started > budget_s:
            s["left"] += 1
            continue
        try:
            listed = site.papers(a, b, term=term)
        except (FetchError, ValueError, OSError) as exc:
            s["gaps"] += 1
            db.record_gap(conn, FEED, "term {0} papers {1} to {2} failed: {3}".format(
                term, a, b, str(exc)[:160]), today)
            conn.commit()
            break           # a refusal or a challenge: nothing more asked this run
        n, ours = store_rows(conn, term, listed, tax, wl, today)
        conn.execute("INSERT INTO hu_past_paper_months (term, month, papers, read_on) VALUES "
                     "(?,?,?,?) ON CONFLICT(term, month) DO UPDATE SET papers=excluded.papers, "
                     "read_on=excluded.read_on", (term, month, n, today))
        conn.commit()
        s["months"] += 1
        s["papers"] += n
        s["ours"] += ours
        log("  [{0}] term {1}: {2} paper(s), {3} on our ground".format(month, term, n, ours))
    return s


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--term", type=int, required=True, choices=sorted(hu_felicitas.TERMS))
    ap.add_argument("--since")
    ap.add_argument("--until")
    ap.add_argument("--budget-seconds", type=float, default=3000)
    ap.add_argument("--redo", action="store_true")
    args = ap.parse_args(argv)
    first, last = hu_felicitas.TERMS[args.term]
    since, until = max(args.since or first, first), min(args.until or last, last)
    today = datetime.date.today().isoformat()
    conn = db.connect(args.db)
    from src.http import HttpClient
    from src.robots_guard import guard
    client = guard(HttpClient(raw_dir=args.raw_dir, throttle=hu_felicitas.THROTTLE_S), FEED)
    site = hu_felicitas.FelicitasInvitations(client)
    s = run(conn, site, args.term, since, until, today, args.budget_seconds,
            hu_store.load_taxonomy(), hu_store.watchlist())
    print("hu-past-papers: term {0}: {1} month(s) read, {2} paper(s), {3} on our ground; "
          "{4} month(s) left for the next run; {5} gap(s)".format(
              args.term, s["months"], s["papers"], s["ours"], s["left"], s["gaps"]))
    conn.close()
    return 3 if (s["gaps"] or s["left"]) else 0


if __name__ == "__main__":
    sys.exit(main())
