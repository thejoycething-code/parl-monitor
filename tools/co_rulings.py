#!/usr/bin/env python3
"""Colombia's Corte Constitucional: every ruling, by the Court's own subject
headings (13 December 2026, gap filling; src/co_relatoria.py has the source).

    python3 tools/co_rulings.py                         # the weekly read: the last 200 days, up to 60 pages
    python3 tools/co_rulings.py --since 2010-01-01 --max 20000 --budget-seconds 9000
                                                        # the history (jobs/co-rulings-backfill.sh)
    python3 tools/co_rulings.py --db /tmp/co.db         # anywhere but the store

tools/co_courts.py reads only the Court's orders to Congress (203 in all). This
reads the open list of every ruling (datos.gov.co `v2k4-2t8s`, one request),
then the top of each ruling's page for the Relatoría's headings, and classifies
the HEADINGS, never the judgment. One co_rulings row a ruling, kind 'ruling',
keyed 'sentencia:C-055/22': the exhortation in the same judgment is its own row,
'C-055/22', and neither overwrites the other. The title is the first heading on
our ground, else the first. Rulings that match nothing are stored too, so no
page is read twice and --reclassify (tools/co_courts.py) reaches them.

A page without headings is left for a later run while the ruling is under
NEW_DAYS old (the Relatoría adds them), and stored by its number after that.
A ruling with no page at all (the site's empty shell) is never stored: it waits
while new and is a recorded gap after that.
Newest first. ONE WRITER AT A TIME on data/parl-monitor.db. Exit 3: stored
what it could and recorded gaps.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import co_relatoria, courts, db  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

CC = "co"
FEED = "co-rulings"
COURT = "Corte Constitucional"
SOURCE = "datos.gov.co v2k4-2t8s + Relatoría headings"
LIST = ("https://www.datos.gov.co/resource/v2k4-2t8s.json?$select=sentencia,sentencia_tipo,"
        "fecha_sentencia,proceso,sala&$where=fecha_sentencia%3E=%27{0}%27&$limit=50000"
        "&$order=fecha_sentencia%20DESC")
WEEKLY_DAYS = 200       # the list runs weeks behind the Court
WEEKLY_MAX = 60
NEW_DAYS = 120
COMMIT_EVERY = 25


def key_of(number):
    return "sentencia:" + number


def pending(conn, records):
    """The listed rulings with no row yet, in the list's order, each once."""
    have = {r[0] for r in conn.execute("SELECT ruling_key FROM co_rulings WHERE ruling_key LIKE 'sentencia:%'")}
    out = []
    for r in records or []:
        number = (r.get("sentencia") or "").strip().upper()
        if number and key_of(number) not in have:
            have.add(key_of(number))
            out.append(dict(r, sentencia=number))
    return out


def row_of(record, heads, tax):
    """One ruling as src/courts.py's shape."""
    number = record["sentencia"]
    ours = [h for h in heads if courts.on_ground(courts.classify(tax, h)[0])]
    kind = co_relatoria.TYPES.get(number.split("-")[0], "ruling")
    return {
        "ruling_key": key_of(number), "court": COURT, "kind": "ruling", "case_no": number,
        "date": (record.get("fecha_sentencia") or "")[:10] or None,
        "title": courts.clip((ours or heads or ["Sentencia " + number])[0], 300),
        "summary": courts.clip("\n".join(heads)) or None,
        "decision": None,
        "formation": "{0} ({1})".format(courts.flat(record.get("sala")) or COURT, kind),
        "url": co_relatoria.url_of(number), "source": SOURCE,
    }


def pull(conn, client, today, tax, since, limit=WEEKLY_MAX, budget_s=None, log=print, clock=time.monotonic):
    """{'listed', 'read', 'ours', 'bare' (no headings), 'untexted' (no page), 'left', 'gaps'}."""
    got = dict(listed=0, read=0, ours=0, bare=0, untexted=0, left=0, gaps=0)
    t0 = clock()
    try:
        records = client.get_json(LIST.format(since), FEED, "list-" + since)
    except (FetchError, ValueError) as exc:
        db.record_gap(conn, FEED, "list of rulings unreadable: {0}".format(str(exc)[:120]), today)
        return dict(got, gaps=1)
    if not records:
        db.record_gap(conn, FEED, "the list of rulings since {0} is empty; its columns may have "
                                  "changed".format(since), today)
        return dict(got, gaps=1)
    todo = pending(conn, records)
    got["listed"] = len(records)
    new_from = (datetime.date.fromisoformat(today) - datetime.timedelta(days=NEW_DAYS)).isoformat()
    tried = 0
    for record in todo[:limit]:
        if budget_s and clock() - t0 > budget_s:
            log("  time budget ({0:.0f} s) reached; the rest on a later run".format(budget_s))
            break
        tried += 1
        number = record["sentencia"]
        url = co_relatoria.url_of(number)
        if not url:
            got["gaps"] += 1
            db.record_gap(conn, FEED, "{0}: no page address known for this number".format(number), today)
            continue
        try:
            raw = client.get_bytes(url, FEED, number, first_bytes=co_relatoria.FIRST_BYTES)
        except FetchError as exc:
            got["gaps"] += 1
            db.record_gap(conn, FEED, "{0} unreadable: {1}".format(number, str(exc)[:160]), today)
            if getattr(exc, "host_skipped", False):
                break           # the host refused us: the client asks no more this run
            continue
        fresh = (record.get("fecha_sentencia") or "")[:10] >= new_from
        if co_relatoria.missing(raw):
            got["untexted"] += 1
            if not fresh:
                got["gaps"] += 1
                db.record_gap(conn, FEED, "{0}: the Relatoría has no page at {1}".format(number, url), today)
            continue            # never stored: a later run asks again
        heads, _whole = co_relatoria.headings(co_relatoria.decode(raw))
        if not heads:
            got["bare"] += 1
            if fresh:
                continue        # the Relatoría has not headed it yet: a later run
        row = row_of(record, heads, tax)
        _new, areas = courts.upsert(conn, CC, row, tax, today)
        got["read"] += 1
        if courts.on_ground(areas):
            got["ours"] += 1
            log("  [court] {0} {1} {2}: {3}".format(number, row["date"], areas, row["title"][:90]))
        if got["read"] % COMMIT_EVERY == 0:
            conn.commit()
    conn.commit()
    got["left"] = len(todo) - tried
    return got


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--since", help="rulings of this date (YYYY-MM-DD) or later; default {0} days back".format(
        WEEKLY_DAYS))
    ap.add_argument("--max", type=int, default=WEEKLY_MAX, help="pages asked at most this run")
    ap.add_argument("--budget-seconds", type=float, default=None)
    args = ap.parse_args(argv)
    today = datetime.date.today()
    since = args.since or (today - datetime.timedelta(days=WEEKLY_DAYS)).isoformat()
    conn = db.init_db(db.connect(args.db))
    client = guard(HttpClient(raw_dir=args.raw_dir, throttle=1.0), FEED)
    got = pull(conn, client, today.isoformat(), courts.load_taxonomy(CC), since, args.max, args.budget_seconds)
    conn.close()
    print("co-rulings: {listed} listed since {0}; {read} read, {ours} on our ground, {bare} without headings, "
          "{untexted} with no page yet, {gaps} gap(s); {left} still to read.".format(since, **got))
    return 3 if got["gaps"] else 0


if __name__ == "__main__":
    sys.exit(main())
