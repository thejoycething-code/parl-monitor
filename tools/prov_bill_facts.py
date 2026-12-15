#!/usr/bin/env python3
"""Stages and sponsors for the stored provincial bills that have none.

    python3 tools/prov_bill_facts.py --prov sk               # the earlier sessions' Progress of Bills
    python3 tools/prov_bill_facts.py --prov ns --budget-seconds 4800
    python3 tools/prov_bill_facts.py --prov sk ns --dry-run  # read and count, store nothing

The weekly reads a bill's dates and sponsor for the current session
(Saskatchewan) or for bills on our ground (Nova Scotia), so the rest of the
store's bills named nobody (15 December 2026: 830 of 867 and 2,070 of 2,192).

SASKATCHEWAN: the bills page links one chart a session. The charts before 2014
print no session, so one is stored only when its first readings fall on that
session's stored sitting days (AGREE of them, at least MIN_CHECKED); no chart
is stored that disagrees with the readings the Minutes gave the store.
NOVA SCOTIA: each bill's own page, one request every two seconds, newest
first; a re-run carries on where the clock stopped.

Only empty fields are filled: a stored stage, sponsor, type, page or date is
never replaced, no bill is added or removed, and no area is touched. The
sponsor is then linked to a member by prov_names.link_sponsors, unique or
nothing.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, drain, prov_names as pn, prov_store as ps  # noqa: E402
from src.http import HttpClient  # noqa: E402
from src.ingest import prov_ns, prov_sk  # noqa: E402
from src.prov_fetch import Context, Unreadable, pdf_rows  # noqa: E402

SINCE = (26, 3)                 # Saskatchewan's first session in the store (2009-2010)
AGREE, MIN_CHECKED = 0.9, 10
THROTTLE = 2.0
READING_ORDER = ("First Reading", "Second Reading", "Third Reading", "Royal Assent")


def fill(conn, key, rec):
    """Fill the empty fields of one stored bill. True when anything changed."""
    cur = conn.execute("SELECT stages, sponsor, sponsor_key, bill_type, is_government, page_url, royal_assent, latest_stage "
                       "FROM prov_bills WHERE bill_key=?", (key,)).fetchone()
    if cur is None:
        return False
    new = {}
    if cur[0] in (None, "", "[]") and rec.get("stages"):
        new["stages"] = json.dumps(rec["stages"])
    for i, col in enumerate(("sponsor", "sponsor_key", "bill_type", "is_government", "page_url", "royal_assent",
                             "latest_stage"), 1):
        if cur[i] in (None, "") and rec.get(col) not in (None, ""):
            new[col] = rec[col]
    if not new:
        return False
    conn.execute("UPDATE prov_bills SET {0} WHERE bill_key=?".format(", ".join(c + "=?" for c in new)),
                 tuple(new.values()) + (key,))
    return True


def agreement(conn, records):
    """(agreeing, checked) of the records' readings against the Minutes'."""
    good = checked = 0
    for r in records:
        read = prov_sk.minutes_readings(conn, r["bill_key"])
        for s in r["stages"]:
            if s["stage"] in read:
                checked += 1
                good += s["date"] in read[s["stage"]]
    return good, checked


def on_sitting_days(conn, code, records):
    """(on a stored sitting day of the session, checked) of the first readings."""
    leg, sess = prov_sk.parse_session(code)
    days = {r[0] for r in conn.execute("SELECT date FROM prov_sittings WHERE prov='sk' AND sitting_key LIKE ?",
                                       ("sk-{0}-{1}-%".format(leg, sess),))}
    # The store's sittings start in 2010, inside the 2009-2010 session.
    first = [s["date"] for r in records for s in r["stages"] if s["stage"] == "First Reading"
             and days and s["date"] >= min(days)]
    return sum(d in days for d in first), len(first)


def sk_records(pages, code, url):
    """(store records, whether the chart prints its session) from either kind."""
    leg, sess = prov_sk.parse_session(code)
    printed, items, _problems = prov_sk.parse_progress(pages)
    if printed:
        if printed != code:
            raise ValueError("the chart prints session {0}".format(printed))
        return [prov_sk.bill_record(it, leg, sess, url)[0] for it in items], True
    out = []
    for b in prov_sk.parse_old_progress(pages):
        stages = [{"stage": s, "date": d, "status": "passed", "division": None} 
                  for s, d in sorted(b["stages"].items(), key=lambda x: (x[1], READING_ORDER.index(x[0])))]
        out.append({"bill_key": ps.bill_key("sk", leg, sess, b["number"]), "sponsor": b["member"] or None,
                    "stages": stages, "royal_assent": b["stages"].get("Royal Assent"),
                    "latest_stage": stages[-1]["stage"] if stages else None, "page_url": url})
    return out, False


def run_sk(ctx):
    charts = prov_sk.older_charts(ctx.text(prov_sk.BILLS_PAGE, "bills-page"))
    if not charts:
        ctx.gap("sk bills page: no earlier session's chart linked")
    filled = 0
    for code in sorted((c for c in charts if prov_sk.parse_session(c) >= SINCE), key=prov_sk.parse_session):
        if ctx.stop():
            break
        raw = ctx.bytes(charts[code], "progress-of-bills-" + code)
        if raw is None:
            continue
        try:
            records, printed = sk_records(pdf_rows(raw), code, charts[code])
        except (Unreadable, ValueError) as exc:
            ctx.gap("sk Progress of Bills {0} {1}: {2}".format(code, charts[code], exc))
            continue
        good, checked = agreement(ctx.conn, records)
        sat, first = on_sitting_days(ctx.conn, code, records)
        if good < AGREE * checked * (checked >= MIN_CHECKED) or (
                not printed and (first < MIN_CHECKED or sat < AGREE * first)):
            ctx.gap("sk Progress of Bills {0}: {1} of {2} readings agree with the Minutes, {3} of {4} first "
                    "readings on a sitting day; nothing stored".format(code, good, checked, sat, first))
            continue
        n = 0 if ctx.dry_run else sum(fill(ctx.conn, r["bill_key"], r) for r in records)
        ctx.conn.commit()
        filled += n
        ctx.log("  sk {0}: {1} bill(s) on the chart, {2} of {3} readings agree with the Minutes, {4} of {5} first "
                "readings on a sitting day, {6} filled".format(code, len(records), good, checked, sat, first, n))
    return filled


def run_ns(ctx):
    rows = ctx.conn.execute(
        "SELECT bill_key, legislature, session, number, page_url FROM prov_bills WHERE prov='ns' "
        "AND COALESCE(stages, '') IN ('', '[]') AND page_url IS NOT NULL "
        "ORDER BY legislature DESC, session DESC, CAST(number AS INTEGER)").fetchall()
    filled = read = 0
    for key, leg, sess, number, url in rows:
        if ctx.stop():
            break
        html = ctx.text(url, "bill-{0}-{1}-{2}".format(leg, sess, number))
        if html is None:
            continue
        read += 1
        page = prov_ns.parse_bill_page(html)
        if not page["stages"]:
            ctx.gap("{0}: no stages parsed from the bill page {1}".format(key, url))
        if not ctx.dry_run:
            page["royal_assent"] = next((s["date"] for s in page["stages"] if s["stage"] == "Royal Assent"), None)
            filled += fill(ctx.conn, key, page)
            if read % 50 == 0:
                ctx.conn.commit()
    ctx.conn.commit()
    ctx.log("  ns: {0} bill(s) lacked stages, {1} page(s) read, {2} filled".format(len(rows), read, filled))
    return filled


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--prov", nargs="+", choices=("sk", "ns"), required=True)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--budget-seconds", type=float, default=drain.DEFAULT_S)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    conn = db.connect(args.db)
    budget = drain.Budget(args.budget_seconds)
    for prov in args.prov:
        ctx = Context(conn, HttpClient(raw_dir=args.raw_dir, throttle=THROTTLE), prov, feed="prov-" + prov, raw_feed="prov-" + prov,
                      budget=budget, dry_run=args.dry_run, log=print)
        n = {"sk": run_sk, "ns": run_ns}[prov](ctx)
        if not args.dry_run:
            pn.link_sponsors(conn, prov)
            conn.commit()
        print("{0}: {1} bill(s) filled".format(prov, n))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
