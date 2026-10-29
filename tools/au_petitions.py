#!/usr/bin/env python3
"""Australia's petitions, from the Hansard (src/au_petitions.py says what and why).

    python3 tools/au_petitions.py                         # unread sitting days of the Parliament, newest first
    python3 tools/au_petitions.py --budget-seconds 300    # stop after five minutes, resume next run
    python3 tools/au_petitions.py --dry-run               # list the days that would be read
    python3 tools/au_petitions.py --reclassify            # re-derive areas, offline
    python3 tools/au_petitions.py --db /tmp/au.db --raw-dir /tmp/au-raw   # a scratch run

Built 29 October 2026 (Chris: "fill all gaps we can including exploring
alternative methods"): aph.gov.au refuses us, so the House's e-petitions and
the Senate's petitions pages cannot be read; the petitions the Parliament
presents are printed in its Hansard, which can.

THE DAYS. The sitting days are the scrapedxml listing the divisions read
(tools/au_rollcalls.py, data.openaustralia.org.au/scrapedxml/<chamber>_debates/):
a day not in it did not sit. Each listed day of the Parliament in the last
six months (WINDOW_DAYS: older petitions are on no page and in no edition)
not yet read, or whose listing stamp moved (OpenAustralia re-parses old
days), is read, newest first, under a budget.

NO DOUBLE DOWNLOAD. The listing and the day's scrapedxml file are taken
from today's archive when tools/au_rollcalls.py has just fetched them in the
same weekly run (feed au-rollcalls, data/raw/<today>/); only when they are
not there is the listing fetched (unarchived). The scrapedxml file says
whether the day has a PETITIONS heading at all; only then is the day's
official Hansard XML (origxml, 1-2 MB, unarchived: its URL is the
provenance) fetched, which holds the petitions themselves. A day the archive
does not hold (the backfill, a re-parsed old day) goes straight to origxml.
The robots.txt of data.openaustralia.org.au answers 404 (no rules); the
client asks it through src/robots_guard all the same, 2.5 s apart (the
divisions' collector keeps 1 s).

WHAT IS STORED. Each petition into country_petitions (cc 'au', source 'hr'
or 'sen', src/petitions.py's shape and classification with the Australian
edition's taxonomies); each House ministerial response into
au_petition_responses (subject, minister, the petition numbers its letter
cites, an excerpt of at most 600 characters, its areas), and a petition a
response cites says so in its status. au_petition_days holds each day read
with its listing stamp. Every run re-stamps the petitions presented in the
last six months (WINDOW_DAYS) as listed, so the shared petitions page
(src/country_pages.petition_rows) shows those, and records a
country_petition_runs row per chamber.

Exit 0 when every day read, 3 when something was stored with gaps (the gaps
table, feed au-petitions), never fatal to the weekly.

Separation guarantee: writes country_petitions (cc 'au' only), its
snapshots and runs, au_petition_days, au_petition_responses and the shared
gaps table. ONE WRITER AT A TIME on the store.
"""

from __future__ import annotations

import argparse
import datetime
import gzip
import importlib.util
import json
import os
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import au_petitions as A  # noqa: E402
from src import db, drain, petitions  # noqa: E402
from src.http import FetchError, HttpClient, slugify  # noqa: E402
from src.robots_guard import guard  # noqa: E402


def _rollcalls():
    spec = importlib.util.spec_from_file_location(
        "au_rollcalls", os.path.join(ROOT, "tools", "au_rollcalls.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


aur = _rollcalls()

FEED = "au-petitions"
BUDGET_S = 300.0
OA_THROTTLE_S = 2.5


def _gap(conn, today, detail):
    db.record_gap(conn, FEED, detail, today)


def archived(raw_dir, feed, slug, today):
    """The bytes another step archived today under feed/slug, or None."""
    if not raw_dir:
        return None
    path = os.path.join(raw_dir, today, "{0}_{1}.json.gz".format(feed, slugify(slug)))
    if not os.path.exists(path):
        return None
    try:
        with gzip.open(path, "rb") as fh:
            return fh.read()
    except (OSError, EOFError):
        return None


def listing(client, raw_dir, folder, today):
    """[(date, modified)] for a chamber: today's archived listing (the
    divisions' collector fetched it this run) or a fresh, unarchived one."""
    raw = archived(raw_dir, aur.FEED, "listing-" + folder, today)
    text = raw.decode("utf-8", "replace") if raw else client.get_text(
        aur.LISTING.format(folder), FEED, "listing-" + folder, archive=False)
    return aur.parse_listing(text)


def classify_response(r, taxes, wl):
    got = petitions.classify({"item_id": "response", "title": r["subject"],
                              "summary": r.get("excerpt") or ""}, taxes, wl)
    return got["areas"], got["matched_terms"], got["tier"]


def store_day(conn, chamber, date, parsed, today, taxes, wl):
    entries = [petitions.classify(e, taxes, wl) for e in parsed["petitions"]]
    petitions.store(conn, A.CC, entries, today)
    if chamber == "house":
        old = {r[0]: r[1] for r in conn.execute(
            "SELECT seq, first_seen FROM au_petition_responses WHERE date = ?", (date,))}
        conn.execute("DELETE FROM au_petition_responses WHERE date = ?", (date,))
        for seq, r in enumerate(parsed["responses"], 1):
            areas, terms, tier = classify_response(r, taxes, wl)
            conn.execute("INSERT INTO au_petition_responses (date, seq, subject, minister, cites, "
                         "excerpt, areas, matched_terms, tier, first_seen, last_seen) VALUES "
                         "(?,?,?,?,?,?,?,?,?,?,?)",
                         (date, seq, r["subject"], r["minister"], json.dumps(r["cites"]),
                          r["excerpt"], json.dumps(areas), json.dumps(terms, ensure_ascii=False),
                          tier, old.get(seq, today), today))
    conn.commit()
    return entries


def apply_responses(conn):
    """A House petition a ministerial response cites says so in its status
    (the citation is the letter's own 'Petition EN10015'; never a guess by
    subject). Idempotent: the status is rebuilt from the day it was presented."""
    cited = {}
    for date, minister, cites in conn.execute(
            "SELECT date, minister, cites FROM au_petition_responses ORDER BY date, seq"):
        for num in petitions.loads(cites):
            cited.setdefault(num, (date, minister))
    n = 0
    for item_id, opened in conn.execute(
            "SELECT item_id, opened FROM country_petitions WHERE cc = ? AND source = 'hr'", (A.CC,)).fetchall():
        status = "presented to the House {0}".format(opened)
        got = cited.get(item_id.split(":", 1)[-1])
        if got and got[0] >= (opened or ""):
            status += "; ministerial response presented {0} ({1})".format(got[0], got[1])
            n += 1
        conn.execute("UPDATE country_petitions SET status = ? WHERE cc = ? AND item_id = ?",
                     (status, A.CC, item_id))
    conn.commit()
    return n


def restamp(conn, today, window_days=A.WINDOW_DAYS):
    """Petitions presented in the window count as listed this run, so the
    shared page shows six months of them; records each chamber's run."""
    start = (datetime.date.fromisoformat(today) - datetime.timedelta(days=window_days)).isoformat()
    conn.execute("UPDATE country_petitions SET last_seen = ? WHERE cc = ? AND opened >= ?",
                 (today, A.CC, start))
    for chamber, source in A.SOURCE.items():
        listed, ground = conn.execute(
            "SELECT COUNT(*), SUM(CASE WHEN areas NOT IN ('[]', '') OR watch_keys NOT IN ('[]', '') "
            "THEN 1 ELSE 0 END) FROM country_petitions WHERE cc = ? AND source = ? AND last_seen = ?",
            (A.CC, source, today)).fetchone()
        petitions.record_run(conn, A.CC, source, today, listed or 0, ground or 0, 0,
                             "presented in the Hansard in the last {0} days; open e-petitions are on "
                             "aph.gov.au, which refuses us".format(window_days))
    conn.commit()


def pull(conn, client, today, raw_dir=None, log=print, budget=None, limit=None, dry=False,
         parliament=aur.CURRENT_PARLIAMENT, taxes=None, wl=None):
    petitions.ensure_schema(conn)
    taxes = taxes if taxes is not None else petitions.taxonomies(A.CC)
    wl = wl if wl is not None else petitions.watchlist(A.CC)
    first, last = aur.PARLIAMENTS[parliament]
    # Only the window is read: a petition presented before it is on no page
    # and in no edition (the page's six months, the edition's 30 days).
    first = max(first, (datetime.date.fromisoformat(today)
                        - datetime.timedelta(days=A.WINDOW_DAYS)).isoformat())
    stats = {"days": 0, "fetched": 0, "skipped": 0, "petitions": 0, "responses": 0, "ours": 0,
             "gaps": 0, "left": 0}
    todo = []
    for chamber, folder in aur.CHAMBERS:
        try:
            days = listing(client, raw_dir, folder, today)
        except FetchError as exc:
            _gap(conn, today, "listing {0}: {1}".format(folder, exc))
            log("  [gap] {0} listing: {1}".format(folder, str(exc)[:70]))
            stats["gaps"] += 1
            continue
        if not days:
            _gap(conn, today, "listing {0}: no day files on the page".format(folder))
            stats["gaps"] += 1
            continue
        held = dict(conn.execute("SELECT path, listed_modified FROM au_petition_days WHERE chamber=?",
                                 (chamber,)))
        for date, modified in days:
            if date < first or (last and date > last):
                continue
            path = "{0}_debates/{1}.xml".format(folder, date)
            if held.get(path) == modified:
                if not dry:
                    conn.execute("UPDATE au_petition_days SET last_seen=? WHERE path=?", (today, path))
                continue
            todo.append((date, chamber, folder, path, modified))
        if not dry:
            conn.commit()
    todo.sort(reverse=True)
    if dry:
        stats["left"] = len(todo)
        return stats
    for n, (date, chamber, folder, path, modified) in enumerate(todo):
        if (limit is not None and n >= limit) or (budget is not None and budget.exhausted()):
            stats["left"] = len(todo) - n
            log("  {0} day file(s) left for the next run (newest read first) -- disclosed, "
                "not silent".format(stats["left"]))
            break
        scraped = archived(raw_dir, aur.FEED, "{0}-{1}".format(chamber, date), today)
        parsed = {"petitions": [], "responses": []}
        if scraped is not None and not A.has_petitions(scraped):
            stats["skipped"] += 1
        else:
            try:
                raw = client.get_bytes(A.ORIGXML.format(folder, date), FEED,
                                       "{0}-{1}".format(chamber, date), archive=False)
                stats["fetched"] += 1
                parsed = A.parse(raw, chamber, date)
            except (FetchError, ET.ParseError, ValueError) as exc:
                _gap(conn, today, "origxml {0}: {1}".format(path, exc))
                log("  [gap] origxml {0}: {1}".format(path, str(exc)[:70]))
                stats["gaps"] += 1
                continue
        entries = store_day(conn, chamber, date, parsed, today, taxes, wl)
        ours = sum(1 for e in entries if petitions.on_ground(e))
        conn.execute("INSERT OR REPLACE INTO au_petition_days (path, chamber, date, listed_modified, "
                     "read_at, petitions, responses, ours, last_seen) VALUES (?,?,?,?,?,?,?,?,?)",
                     (path, chamber, date, modified, today, len(entries), len(parsed["responses"]),
                      ours, today))
        conn.commit()
        stats["days"] += 1
        stats["petitions"] += len(entries)
        stats["responses"] += len(parsed["responses"])
        stats["ours"] += ours
    apply_responses(conn)
    restamp(conn, today)
    return stats


def reclassify(conn, log=print):
    """Petitions through src/petitions.reclassify; responses here."""
    petitions.reclassify(conn, A.CC, log=log)
    taxes, wl = petitions.taxonomies(A.CC), petitions.watchlist(A.CC)
    rows = conn.execute("SELECT date, seq, subject, excerpt FROM au_petition_responses").fetchall()
    for date, seq, subject, excerpt in rows:
        areas, terms, tier = classify_response({"subject": subject, "excerpt": excerpt}, taxes, wl)
        conn.execute("UPDATE au_petition_responses SET areas=?, matched_terms=?, tier=? WHERE date=? "
                     "AND seq=?", (json.dumps(areas), json.dumps(terms, ensure_ascii=False), tier,
                                   date, seq))
    conn.commit()
    log("au-petitions: {0} response(s) reclassified".format(len(rows)))


def make_client(raw_dir=None):
    client = guard(HttpClient(raw_dir=raw_dir or os.path.join(ROOT, "data", "raw")), FEED)
    # 2.5 s apart (the divisions' collector keeps 1 s): a 1-2 MB file each, a few a week.
    client.set_host_throttle("data.openaustralia.org.au", max(aur.OA_THROTTLE_S, OA_THROTTLE_S))
    return client


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"),
                    help="where today's au-rollcalls archive is read (nothing is archived)")
    ap.add_argument("--budget-seconds", type=float, default=BUDGET_S)
    ap.add_argument("--limit", type=int, help="stop after this many day files")
    ap.add_argument("--dry-run", action="store_true", help="list the days that would be read")
    ap.add_argument("--reclassify", action="store_true", help="re-derive areas, offline")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    today = datetime.date.today().isoformat()
    if args.reclassify:
        reclassify(conn)
        return 0
    s = pull(conn, make_client(args.raw_dir), today, raw_dir=args.raw_dir,
             budget=drain.Budget(args.budget_seconds), limit=args.limit, dry=args.dry_run)
    if args.dry_run:
        print("au-petitions: {0} day file(s) to read; nothing read (dry run)".format(s["left"]))
        return 0
    n = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
    print("au-petitions: {0} day(s) read ({1} official Hansard file(s) fetched, {2} with no "
          "PETITIONS heading skipped), {3} petition(s), {4} ministerial response(s), {5} on our "
          "ground, {6} day(s) left, {7} gap(s); store: {8} AU petition(s), {9} response(s)".format(
              s["days"], s["fetched"], s["skipped"], s["petitions"], s["responses"], s["ours"],
              s["left"], s["gaps"], n("SELECT COUNT(*) FROM country_petitions WHERE cc='au'"),
              n("SELECT COUNT(*) FROM au_petition_responses")))
    conn.close()
    return 3 if s["gaps"] else 0


if __name__ == "__main__":
    sys.exit(main())
