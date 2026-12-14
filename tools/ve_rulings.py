#!/usr/bin/env python3
"""Venezuela's Sala Constitucional from the Wayback Machine (14 December 2026,
gap filling; src/ve_tsj.py has the source and what is read of a page).

    python3 tools/ve_rulings.py                        # the monthly read: captures of the last 60 days
    python3 tools/ve_rulings.py --all --max 4000 --budget-seconds 9000
                                                       # everything archived (jobs/ve-rulings-backfill.sh)
    python3 tools/ve_rulings.py --reclassify           # offline, after a taxonomy change

Only web.archive.org is asked; the Tribunal's own hosts never are. One
ve_rulings row a ruling, keyed 've:scon:2018/0001' (year and number: the
Chamber numbers its rulings from 1 each year). The title is the ruling's
number and case, since the Court gives none. Rulings that match nothing are
stored too, so no page is read twice. A month whose index does not answer, or
a page the archive cannot serve, is a recorded gap and waits for the next run.
Newest first. ONE WRITER AT A TIME on data/parl-monitor.db. Exit 3: stored
what it could and recorded gaps.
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

from src import courts, db, ve_tsj  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

CC, FEED = "ve", "ve-rulings"
COURT = "Tribunal Supremo de Justicia, Sala Constitucional"
SOURCE = "web.archive.org, historico.tsj.gob.ve"
CDX = "https://web.archive.org/cdx/search/cdx?"
RAW = "https://web.archive.org/web/{0}id_/{1}"
THROTTLE_S = 1.5
MONTHLY_DAYS = 60       # captures this new: a month's, and the one before
MONTHLY_MAX = 80
COMMIT_EVERY = 25
IN_A_ROW = 8            # the archive failing this many pages running is down, not missing a page


def listing(conn, client, today, since=None):
    """({key: (facts, timestamp, url)}, gaps) of every ruling the archive's index names, captured since a day."""
    out, gaps = {}, 0
    for month in ve_tsj.MONTHS:
        q = [("url", ve_tsj.FOLDER.format(month)), ("matchType", "prefix"), ("filter", "statuscode:200"),
             ("collapse", "urlkey"), ("fl", "timestamp,original")]
        if since:
            q.append(("from", since.replace("-", "")))
        try:
            text = client.get_text(CDX + urllib.parse.urlencode(q), FEED, "cdx-scon-" + month)
            if text.lstrip().startswith("<"):
                raise ValueError("the index answered a page, not a list")
        except (FetchError, ValueError) as exc:
            gaps += 1
            db.record_gap(conn, FEED, "Wayback index of {0}: {1}".format(month, str(exc)[:140]), today)
            continue
        for line in text.splitlines():
            bits = line.split()
            facts = ve_tsj.facts(bits[1]) if len(bits) == 2 else None
            if facts:
                out.setdefault(ve_tsj.key_of(facts), (facts, bits[0], bits[1]))
    return out, gaps


def row_of(facts, got, url):
    number = "Sentencia {0} de {1}, expediente {2}".format(facts["number"], facts["year"], facts["case_no"])
    return {"ruling_key": ve_tsj.key_of(facts), "court": COURT, "kind": "ruling", "case_no": facts["case_no"],
            "date": facts["date"], "title": number, "summary": got["opening"] or None, "decision": got["decision"] or None,
            "formation": "Ponente: " + got["judge"] if got["judge"] else None, "url": url, "source": SOURCE}


def pull(conn, client, today, tax, since=None, limit=MONTHLY_MAX, budget_s=None, log=print, clock=time.monotonic):
    """{'listed', 'read', 'ours', 'left', 'gaps'}."""
    t0 = clock()
    found, gaps = listing(conn, client, today, since)
    have = {r[0] for r in conn.execute("SELECT ruling_key FROM ve_rulings")}
    todo = sorted((v for k, v in found.items() if k not in have), key=lambda v: v[0]["date"], reverse=True)
    got = dict(listed=len(found), read=0, ours=0, left=0, gaps=gaps)
    tried = failed = 0
    for facts, stamp, url in todo[:limit]:
        if budget_s and clock() - t0 > budget_s:
            log("  time budget ({0:.0f} s) reached; the rest on a later run".format(budget_s))
            break
        tried += 1
        address = RAW.format(stamp, url)
        try:
            ruling = ve_tsj.read(client.get_bytes(address, FEED, ve_tsj.key_of(facts).replace(":", "-").replace("/", "-")))
            why = "no ruling on the page"
            failed = 0
        except FetchError as exc:
            ruling, why, failed = None, str(exc)[:140], failed + 1
            if getattr(exc, "host_skipped", False):
                failed = IN_A_ROW
        if not ruling:
            got["gaps"] += 1
            db.record_gap(conn, FEED, "{0}: {1}".format(ve_tsj.key_of(facts), why), today)
            if failed >= IN_A_ROW:
                log("  the archive is not answering; the rest on a later run")
                break
            continue
        row = row_of(facts, ruling, address.replace("id_/", "/"))
        _new, areas = courts.upsert(conn, CC, row, tax, today)
        got["read"] += 1
        if courts.on_ground(areas):
            got["ours"] += 1
            log("  [court] {0} {1} {2}".format(row["ruling_key"], row["date"], areas))
        if got["read"] % COMMIT_EVERY == 0:
            conn.commit()
    conn.commit()
    got["left"] = len(todo) - tried
    return got


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--all", action="store_true", help="every capture, not the last {0} days'".format(MONTHLY_DAYS))
    ap.add_argument("--max", type=int, default=MONTHLY_MAX, help="pages asked at most this run")
    ap.add_argument("--budget-seconds", type=float, default=None)
    ap.add_argument("--reclassify", action="store_true")
    args = ap.parse_args(argv)
    today = datetime.date.today()
    conn = db.init_db(db.connect(args.db))
    tax = courts.load_taxonomy(CC)
    if args.reclassify:
        print("ve-rulings: {0} reclassified".format(courts.reclassify(conn, CC, tax)))
        conn.close()
        return 0
    client = guard(HttpClient(raw_dir=args.raw_dir, throttle=THROTTLE_S), FEED)
    since = None if args.all else (today - datetime.timedelta(days=MONTHLY_DAYS)).isoformat()
    got = pull(conn, client, today.isoformat(), tax, since, args.max, args.budget_seconds)
    conn.close()
    print("ve-rulings: {listed} in the archive's index; {read} read, {ours} on our ground, {gaps} gap(s); "
          "{left} still to read.".format(**got))
    return 3 if got["gaps"] else 0


if __name__ == "__main__":
    sys.exit(main())
