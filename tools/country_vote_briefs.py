#!/usr/bin/env python3
"""Same-day vote briefs for the new country editions and the Latam monitor.

    python3 tools/country_vote_briefs.py --country pl                # from the store, print only
    python3 tools/country_vote_briefs.py --country pl --send         # brief, DM Chris, record
    python3 tools/country_vote_briefs.py --daily --send              # the daily direct pass
    python3 tools/country_vote_briefs.py --daily --no-seed --out /tmp/b --raw-dir /tmp/raw
                                                                      # a dry run, nothing sent
    python3 tools/country_vote_briefs.py --country it --db /tmp/it.db --since 2026-09-09 \\
        --out /tmp/briefs --no-seed                                   # a sample, nothing recorded

Handover item 1 (docs/country-parity-handover.md). The rules, the ledger
and the rendering are src/country_vote_brief.py's; the daily readers are
src/vote_brief_sources.py's.

FROM THE STORE (--country, repeatable): a step in each country's weekly
(or fortnightly) job, right after its collector, over the last --days
(default 14, so Guatemala's and Mexico's fortnightly pulls are covered).

DAILY (--daily): ONE pass for every country whose source publishes votes
the same day cheaply and openly (the Netherlands, Poland, Switzerland,
Brazil, Italy, from 16 October 2026 Germany's Bundestag and Canada's
House, from 21 October 2026 France, Hungary, Croatia, Belgium,
Argentina's Senate and Austria, and from 22 October 2026 the European
Parliament's roll calls), over the
last --days (default 3: late positions and a
missed slot). Each reader fills one throwaway store in a temporary
directory, never data/; it is deleted afterwards. A reader that fails is a
[gap] line and costs the other countries nothing. jobs/vote-briefs-daily.sh
runs it on the Mac Mini, and publishes the raw payloads it archived.

THE DAILY SWEEP (11 October 2026; src/country_day_sweep.py, readers in
src/day_sweep_sources.py): the same --daily run then reads what is NEW on
our ground (bills, motions, questions, agenda points) for the Netherlands,
Poland, Switzerland, Brazil, Italy, Austria, France (its agenda and new
dossiers, once a day), Spain (from 23 December 2026), Belgium, Portugal,
Croatia, Slovakia, Argentina, Germany (DIP's Vorgänge and the Bundestag's
agenda, from 16 October 2026) and eight Latam countries (through the Latam
alerts' path and ledger), and from 21 October 2026 Canada, the US,
Ireland, Australia and Hungary, into the same scratch store, and the run
sends ONE DM: the vote briefs, then the new items; nothing when nothing.
--no-sweep leaves it out; --sweep-only skips the votes.

AFTER THE WEEKLY REVIEW (--after-review, with --country eu; 22 October
2026, src/country_vote_brief.run_judged): from the store, read-only, over
the last --days (default 28), the voted items the EU judge scored 3 that
nothing has briefed, at most --cap (6) a run, each marked "Briefed after the
weekly review; vote held <date>". A step in jobs/europe-session-judge.sh,
after the judge's scores land.

    python3 tools/country_vote_briefs.py --country eu --after-review --send
    python3 tools/country_vote_briefs.py --country eu --after-review --since 2026-06-01 \\
        --no-seed --out /tmp/b --cap 99                               # what it would brief

Without --send nothing is sent and the ledgers are not touched (briefs are
still written, to --out). The DM goes to Chris alone (U05LJP0BT61).
"""

from __future__ import annotations

import argparse
import datetime
import os
import shutil
import sqlite3
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import country_day_sweep as sweep  # noqa: E402
from src import country_vote_brief as cvb  # noqa: E402
from src import db  # noqa: E402
from src import vote_brief_sources as sources  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

STORE_DAYS = 14
DAILY_DAYS = 3


def daily(client, since, today, countries=sources.DAILY, log=print, scratch_dir=None):
    """Fill one scratch store from the direct readers. Returns (conn, path,
    the countries read)."""
    path = os.path.join(scratch_dir or tempfile.mkdtemp(prefix="vote-briefs-"), "scratch.db")
    conn = db.init_db(db.connect(path))
    read = []
    for cc in countries:
        reader = sources.READERS[cc]
        try:
            n = reader.collect(conn, client, since, today, log=log)
            if n:
                conn.row_factory = sqlite3.Row
                want = {it["key"] for it, _r in cvb.candidates(conn, cc, since, today)
                        if cvb.awaiting_positions(it)}
                conn.row_factory = None
                got = reader.positions(conn, client, today, log=log, keys=want) if want else 0
                log("{0}: positions read for {1} of {2} vote(s) to brief".format(cc, got, len(want)))
            read.append(cc)
        except (FetchError, ValueError, KeyError, IndexError, TypeError, sqlite3.Error) as exc:
            conn.rollback()
            log("  [gap] {0}: the daily reader failed: {1}".format(cc, str(exc)[:160]))
    conn.row_factory = sqlite3.Row
    return conn, path, read


def daily_with_sweep(conn, client, countries, since, today, args, ledger_dir=None,
                     sender=None, secrets=None, log=print):
    """The daily run: the vote briefs, then the sweep of new items into the same
    scratch store, then ONE DM for both (nothing when both are empty)."""
    entries = []
    cvb.run(conn, countries, since, today, today=today, out_dir=args.out, dm=args.send,
            directory=ledger_dir, label="Same-day vote briefs", sample=args.no_seed,
            entries_out=entries, log=log)
    skip = set()
    for cc in countries:                  # every qualifying vote: its bill is the brief's
        try:
            skip |= sweep.vote_keys(it for it, _r in cvb.candidates(conn, cc, since, today))
        except Exception:                 # noqa: BLE001 - the brief logged its own gap
            pass
    read, held = sweep.collect(conn, client, since, today, log=log, directory=ledger_dir)
    text, blocks, path = sweep.run(conn, read, since, today, today=today, out_dir=args.out,
                                   record=args.send, directory=ledger_dir, skip_keys=skip,
                                   log=log, sample=args.no_seed)
    for cc, c in held.items():            # France's agenda zip: archived on a day it alerts
        if any(b[0] == cc for b in blocks):
            sweep.sources.archive_hit(client, c.fetched, log=log)
    n_items = sum(len(p) for _cc, p in blocks)
    if not entries and not text:
        log("Nothing to send: no vote brief and nothing new on our ground.")
        return 0
    parts = [sweep.header(len(entries), n_items)]
    parts += entries[:cvb.MAX_DM_BRIEFS]
    if len(entries) > cvb.MAX_DM_BRIEFS:
        parts.append("_and {0} more vote brief(s) in data/briefs/._".format(
            len(entries) - cvb.MAX_DM_BRIEFS))
    if text:
        parts.append(text)
    dm = vote_brief_style("\n\n".join(parts))
    if path:
        log("sweep: wrote {0}".format(os.path.relpath(path, ROOT) if path.startswith(ROOT)
                                      else path))
    if not args.send:
        log("DM not sent (no --send). It would read:\n" + dm)
        return 0
    res = cvb.send(dm, secrets, sender)
    log("DM: {0} ({1} brief(s), {2} new item(s))".format(
        "sent" if res.get("message_ts") or res.get("ok") else
        res.get("skipped") or res.get("error") or "sent", len(entries), n_items))
    return 0


def vote_brief_style(text):
    from src import vote_brief
    return vote_brief.house_style(text)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--country", action="append",
                    help="a country code (repeatable): {0}".format(", ".join(cvb.COUNTRIES)))
    ap.add_argument("--daily", action="store_true",
                    help="read today's votes directly ({0})".format(", ".join(sources.DAILY)))
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--date", default=datetime.date.today().isoformat(), help="today (YYYY-MM-DD)")
    ap.add_argument("--since", help="window start, exclusive (default: --days before --date)")
    ap.add_argument("--days", type=int)
    ap.add_argument("--send", action="store_true", help="DM Chris and record in the ledger")
    ap.add_argument("--no-seed", action="store_true",
                    help="brief even on a country's first pass (samples; implies no ledger)")
    ap.add_argument("--out", default=cvb.BRIEFS)
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--no-sweep", action="store_true",
                    help="--daily: brief the votes only, no sweep of new items")
    ap.add_argument("--sweep-only", action="store_true",
                    help="--daily: the sweep of new items only, no vote readers")
    ap.add_argument("--after-review", action="store_true",
                    help="the votes the country's own judge scored 3 (eu), after its weekly "
                         "review; from the store")
    ap.add_argument("--cap", type=int, default=cvb.JUDGED_MAX,
                    help="--after-review: briefs a run (default %(default)s)")
    args = ap.parse_args(argv)
    if bool(args.country) == bool(args.daily):
        ap.error("give --country (from the store) or --daily (direct), not both")
    if (args.no_sweep or args.sweep_only) and not args.daily:
        ap.error("--no-sweep and --sweep-only go with --daily")
    if args.no_sweep and args.sweep_only:
        ap.error("--no-sweep or --sweep-only, not both")
    bad = [c for c in args.country or [] if c not in cvb.COUNTRIES]
    if bad:
        ap.error("no vote brief for: {0}".format(", ".join(bad)))
    if args.after_review and (args.daily or any(c not in cvb.JUDGED for c in args.country)):
        ap.error("--after-review goes with --country {0}".format(" / ".join(cvb.JUDGED)))
    today = args.date
    days = args.days or (DAILY_DAYS if args.daily else
                         cvb.JUDGED_DAYS if args.after_review else STORE_DAYS)
    since = args.since or cvb.window_start(today, days)
    ledger_dir = None
    if args.no_seed:
        if args.send:
            ap.error("--no-seed is for samples; it never sends")
        ledger_dir = tempfile.mkdtemp(prefix="vote-briefs-ledger-")
        for cc in args.country or sources.DAILY:
            cvb.save(dict(cvb.load(cc, ledger_dir), seeded="sample"), today, ledger_dir)
        for cc in sweep.sources.SWEEP:
            sweep.save(dict(sweep.load(cc, ledger_dir), seeded="sample"), today, ledger_dir)
    scratch = None
    if args.daily:
        client = guard(HttpClient(raw_dir=args.raw_dir), 'country-vote-briefs')
        conn, scratch, countries = daily(client, since, today,
                                         countries=() if args.sweep_only else sources.DAILY)
        label = "Same-day vote briefs"
    else:
        if not os.path.exists(args.db):
            print("no store at {0}".format(args.db))
            return 1
        conn = sqlite3.connect("file:{0}?mode=ro".format(args.db), uri=True)
        conn.row_factory = sqlite3.Row
        countries = args.country
        label = "Vote briefs after the {0} collection".format(
            ", ".join(cvb.country_name(c) for c in countries))
    try:
        if args.after_review:
            for cc in countries:
                cvb.run_judged(conn, cc, since, today, today=today, out_dir=args.out,
                               dm=args.send, directory=ledger_dir, sample=args.no_seed,
                               cap=args.cap)
            return 0
        if args.daily and not args.no_sweep:
            return daily_with_sweep(conn, client, countries, since, today, args, ledger_dir)
        cvb.run(conn, countries, since, today, today=today, out_dir=args.out, dm=args.send,
                directory=ledger_dir, label=label, sample=args.no_seed)
        if args.send and not args.daily:
            for cc in countries:       # the daily reader's map of bills (Poland)
                path = sources.save_parents(cc, conn)
                if path:
                    print("{0}: wrote {1}".format(cc, os.path.relpath(path, ROOT)))
    finally:
        conn.close()
        if scratch:
            shutil.rmtree(os.path.dirname(scratch), ignore_errors=True)
        if ledger_dir:
            shutil.rmtree(ledger_dir, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
