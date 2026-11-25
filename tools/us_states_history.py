#!/usr/bin/env python3
"""The fifty state legislatures' PAST sessions, from Open States' bulk files.

    python3 tools/us_states_history.py --from-year 2023 --to-year 2023
    python3 tools/us_states_history.py --from-year 2019 --to-year 2019 --states tx,fl
    python3 tools/us_states_history.py --from-year 2010 --to-year 2024 --dry-run

25 November 2026 (Chris, 19 November: the state history after the Congress
runs; the coordinator, 25 November: build it now, its hosts are not
Congress's). The weekly (tools/us_states.py) reads only each state's
CURRENT sessions; this reads every other session that began in the years
asked, one bulk file (CSV zip) a session, whole, through the weekly's own
reader (us_states.bulk_read): bills on our ground (taxonomy and watchlist,
as the weekly), their actions, sponsors, votes and every position. Nothing
else is stored.

  * WHICH SESSIONS: the API's jurisdiction list (two keyed requests, in the
    weekly's ledger) gives every session and its file; with no key, or the
    list refused, the sessions the weekly already recorded in uss_sessions.
    A session the weekly counts as current is left to the weekly.
  * RESUMES by uss_sessions.read_at: a session read whole is never read
    again here; one whose file failed is tried next run.
  * PACE: one file at a time through src/http.py (robots.txt, the pace
    floor, retry with backoff); a host that refuses three files in a row is
    closed for the run.
  * A LOGIN PAGE where a zip should be (Open States moved its bulk
    downloads behind a login on its site, 19 November 2026; the files
    themselves still answered): the run STOPS at the first one and says so.
    It never works around a login.
  * COVERAGE: Open States has a bulk file for most sessions from 2017 and
    for few before (the store's uss_sessions, 25 November 2026: 31 of the
    386 sessions begun 2010-2016 have one). A session with no file is
    counted and left; there is nothing to read.
  * POSITIONS keep the voter's name; the weekly's exact first-and-last-name
    link to Open States' CURRENT legislators names those still sitting.

Exit 0: every due session read. Exit 3: gaps, or the budget stopped it
(the rest next run). Its heartbeat is the job's (jobs/us-states-history.sh,
tools/coverage.py ON_DEMAND "US states history"), never the weekly's.
ONE WRITER AT A TIME on the store.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import us_states as S  # noqa: E402
from src import db, drain, us_states_store as uss  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = S.FEED
BUDGET_S = 3600.0
REFUSALS_TO_CLOSE = 3
LOGIN_STOP = "closed for this run: Open States answered a login page, not a bulk file"


def sessions_from_api(conn, key, args, log=print):
    """{state: [session rows]} from the jurisdiction list, or None."""
    ledger = S.Ledger(conn, cap=args.daily_cap)
    api = S.OpenStates(HttpClient(raw_dir=args.raw_dir, max_retries=0), key, budget=2,
                       archive=not args.dry_run, ledger=ledger)
    try:
        jurs = S.jurisdictions(api)
    except (FetchError, S.ApiSpent) as exc:
        log("  us-states-history: the jurisdiction list was refused ({0}); the sessions the "
            "weekly recorded stand in".format(getattr(getattr(exc, "cause", None), "code", exc)))
        return None
    out = {}
    for j in jurs:
        st = uss.state_of(j.get("id"))
        if st in uss.STATES:
            out[st] = S.session_rows(j)
    return out


def sessions_from_store(conn):
    out = {}
    for (st, sess, name, cls, start, end, url, upd) in conn.execute(
            "SELECT state, session, name, classification, start_date, end_date, zip_url, "
            "zip_updated FROM uss_sessions"):
        out.setdefault(st, []).append({"state": st, "session": sess, "name": name,
                                       "classification": cls or "", "start_date": start,
                                       "end_date": end, "zip_url": url, "zip_updated": upd})
    return out


def due(conn, by_state, states, first, last, today):
    """(to read, newest first; begun in the years but with no file; already read)."""
    todo, no_file, held = [], 0, 0
    for st in states:
        sessions = by_state.get(st, [])
        current = {s["session"] for s in S.current_sessions(sessions, today)}
        for s in sessions:
            year = (s.get("start_date") or "")[:4]
            if not year.isdigit() or not first <= int(year) <= last or s["session"] in current:
                continue
            if not s.get("zip_url"):
                no_file += 1
                continue
            if S.read_state(conn, st, s["session"])[2]:
                held += 1
                continue
            todo.append(s)
    todo.sort(key=lambda s: (s.get("start_date") or "", s["state"], s["session"]), reverse=True)
    return todo, no_file, held


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from-year", type=int, required=True)
    ap.add_argument("--to-year", type=int, required=True)
    ap.add_argument("--states", default="", help="postal codes, comma-separated (default: all)")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--budget-seconds", type=float, default=BUDGET_S)
    ap.add_argument("--daily-cap", type=int, default=S.DAILY_CAP)
    ap.add_argument("--dry-run", action="store_true", help="list the sessions due, read none")
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    states = [s.strip().lower() for s in args.states.split(",") if s.strip()] or sorted(uss.STATES)
    bad = [s for s in states if s not in uss.STATES]
    if bad:
        ap.error("not a state: {0}".format(", ".join(bad)))
    conn = db.init_db(db.connect(args.db))
    key = S.openstates_key()
    by_state = sessions_from_api(conn, key, args) if key else None
    if by_state is None:
        if not key:
            print("  us-states-history: no openstates_api_key; the sessions the weekly "
                  "recorded stand in")
        by_state = sessions_from_store(conn)
    elif not args.dry_run:
        for st in by_state:
            for s in by_state[st]:
                S.store_session_meta(conn, s, today)
        conn.commit()
    span = "{0}".format(args.from_year) if args.from_year == args.to_year else \
        "{0}-{1}".format(args.from_year, args.to_year)
    todo, no_file, held = due(conn, by_state, states, args.from_year, args.to_year, today)
    print("us-states-history: sessions begun {0}: {1} to read, {2} already read, {3} with no "
          "bulk file".format(span, len(todo), held, no_file))
    if args.dry_run:
        for s in todo:
            print("  would read {0} {1} ({2})".format(s["state"].upper(), s["session"],
                                                     s.get("start_date")))
        return 0
    client = HttpClient(raw_dir=args.raw_dir)
    tax = S.load_taxonomy()
    wl = S.empty_watchlist()
    budget = drain.Budget(args.budget_seconds)
    tally = S.Tally()
    lines = []

    def log(line):
        lines.append(line)
        print(line)

    gaps_before = conn.execute("SELECT COUNT(*) FROM gaps WHERE feed=?", (FEED,)).fetchone()[0]
    read = refused_in_row = 0
    stop = None
    for s in todo:
        if budget.exhausted():
            stop = budget.disclose("session(s)", read) + "; the rest next run"
            break
        if drain.yield_now():
            stop = "yielding the lock: {0} session(s) read; the rest next run".format(read)
            break
        lines.clear()
        ok = S.bulk_read(conn, client, tax, wl, s, today, tally, log=log)
        if ok:
            read += 1
            refused_in_row = 0
            continue
        if any(S.BULK_LOGIN in line for line in lines):
            stop = "[gap] {0} ({1} {2})".format(LOGIN_STOP, s["state"].upper(), s["session"])
            break
        refused_in_row += 1
        if refused_in_row >= REFUSALS_TO_CLOSE:
            stop = "[gap] bulk host closed for this run: {0} files refused in a row".format(
                refused_in_row)
            break
    linked = S.link_named_voters(conn)
    conn.commit()
    if stop:
        print("  " + stop)
    gaps = conn.execute("SELECT COUNT(*) FROM gaps WHERE feed=?", (FEED,)).fetchone()[0] - gaps_before
    left = len(todo) - read
    print("us-states-history: {0}: {1} session(s) read, {2} bill(s) read, {3} kept, {4} on our "
          "ground; {5} vote(s) with {6} position(s); {7} linked by name; {8} gap(s); {9} "
          "session(s) left{10}".format(span, read, tally.read, tally.stored, tally.ours,
                                       tally.votes, tally.positions, linked, gaps, left,
                                       "; the rest next run" if left else ""))
    conn.close()
    return 0 if not gaps and not left else 3


if __name__ == "__main__":
    sys.exit(main())
