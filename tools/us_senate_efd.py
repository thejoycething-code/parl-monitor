#!/usr/bin/env python3
"""US Senators' annual financial disclosure reports from the Senate's eFD.

    python3 tools/us_senate_efd.py                 # the Senate half of the US weekly (GitHub)
    python3 tools/us_senate_efd.py --probe         # what the site serves; no store, no rows printed
    python3 tools/us_senate_efd.py --dry-run       # read and count, store untouched

src/us_senate_efd.py has the source, the terms (accepted in code on Chris's
word, 25 November 2026) and the family rule. Senate disclosure data is never
used in a donation ask: 5 U.S.C. 13107(c). Exit 0 read in full, 1 gaps
(a [gap] line says which; last run's rows stand when nothing was read).
"""

from __future__ import annotations

import argparse
import datetime
import http.cookiejar
import os
import sqlite3
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import member_intel as mi, robots_guard  # noqa: E402
from src import us_senate_efd as efd  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402


def session(raw_dir):
    """(guarded client, cookie jar) with the terms accepted for this session."""
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    client = robots_guard.guard(HttpClient(raw_dir=raw_dir, opener=opener), efd.FEED)
    home = client.get_text(efd.HOME, efd.FEED, "us-efd-home", archive=False)
    if efd.agreement_form(home):
        token = efd.form_token(home)
        if not token:
            raise ValueError("eFD home page has no form token")
        # The terms, accepted on Chris's word (25 November 2026).
        client.post_form(efd.HOME, [("prohibition_agreement", "1"), ("csrfmiddlewaretoken", token)],
                         efd.FEED, "us-efd-agree", headers={"Referer": efd.HOME})
    page = client.get_text(efd.SEARCH, efd.FEED, "us-efd-search", archive=False)
    if efd.agreement_form(page):
        raise ValueError("eFD still shows the terms after the agreement was posted")
    return client, jar, page


def csrf(jar, page):
    for c in jar:
        if c.name == "csrftoken":
            return c.value
    return efd.form_token(page)


def listing(client, jar, page, since, log=print):
    token = csrf(jar, page)
    out, start, total = [], 0, None
    while total is None or start < total:
        raw = client.post_form(efd.DATA, efd.search_fields(token, start, since), efd.FEED,
                               "us-efd-list-{0}".format(start), archive=True,
                               headers={"Referer": efd.SEARCH,
                                        "X-Requested-With": "XMLHttpRequest"})
        total, got = efd.parse_listing(raw)
        out += got
        if not got:
            break
        start += len(got)
    return out


def probe(args):
    """The site's shape for the scoping probe: forms, options, a listing's
    first rows' kinds and a report's Part titles and column headers. No
    report row is printed (they carry family holdings)."""
    client, jar, page = session(args.raw)
    print("terms accepted; search page {0} bytes".format(len(page)))
    for name in ("report_types", "filer_types"):
        print("  {0}: {1}".format(name, efd.form_options(page, name)))
    since = "{0}-01-01".format(int(args.date[:4]) - 1)
    reps = listing(client, jar, page, since)
    kinds = {}
    for r in reps:
        kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
    print("  {0} filing(s) since {1}: {2}".format(len(reps), since, kinds))
    for r in reps[:5]:
        print("    {0} {1} | {2} | {3} | {4}".format(r["first"], r["last"], r["title"], r["filed"],
                                                  r["kind"]))
    for r in [r for r in reps if r["kind"] == "annual"][:2]:
        html = client.get_text(r["url"], efd.FEED, "us-efd-report", archive=False)
        print("  report {0} ({1} bytes)".format(r["title"], len(html)))
        for number, title, headers, rows in efd.parts(html):
            print("    Part {0}: {1} | kept as {2} | columns {3} | {4} row(s)".format(
                number, title, efd.category(title), headers, len(rows)))
            # The cells' shape only (never their text), and the owner column's values.
            shapes = sorted({tuple("num" if c.strip().isdigit() else "empty" if not c.strip()
                                   else "text" for c in row) for row in rows})[:3]
            owner = next((i for i, h in enumerate(headers) if efd.OWNER_HEAD.match(h or "")), None)
            owners = sorted({row[owner] for row in rows if owner is not None and owner < len(row)})
            print("      row shapes {0}; owner values {1}; kept {2}".format(
                shapes, owners, len(efd.entries(number, title, headers, rows))))
        time.sleep(1)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    ap.add_argument("--budget-seconds", type=float,
                    default=float(os.environ.get("US_EFD_BUDGET", efd.BUDGET_S)))
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    try:
        if args.probe:
            return probe(args)
        client, jar, page = session(args.raw)
        year = int(args.date[:4])
        reps = efd.latest(listing(client, jar, page, "{0}-01-01".format(year - 2)))
    except (FetchError, ValueError, KeyError) as exc:
        print("  [gap] us-efd: the Senate's eFD not read: {0}; last run's rows kept".format(
            str(exc)[:200]))
        return 1
    reps = [r for r in reps if r["year"] and int(r["year"]) >= year - 2]
    conn = mi.ensure(sqlite3.connect(args.db))
    keys = efd.senate_keys(conn)
    old = {}
    conn.row_factory = sqlite3.Row
    for r in conn.execute("SELECT * FROM mi_interests WHERE cc='us' AND source=?", (efd.SOURCE,)):
        old.setdefault(r["url"], []).append({k: r[k] for k in r.keys()
                                            if k not in ("cc", "source", "id")})
    conn.row_factory = None
    started, rows, read, kept, waiting, unmatched, failed = time.time(), [], 0, 0, 0, 0, 0
    # Each Senator's latest report year only, as the House reader keeps one report.
    mine = {}
    for r in reps:
        key = efd.match(r, keys)
        if not key:
            unmatched += 1
            continue
        if key not in mine or (r["year"], r["filed"] or "") > (mine[key]["year"],
                                                               mine[key]["filed"] or ""):
            mine[key] = dict(r, member_key=key)
    for r in sorted(mine.values(), key=lambda r: r["filed"] or "", reverse=True):
        key = r["member_key"]
        if r["url"] in old:
            rows += old[r["url"]]
            kept += 1
            continue
        if time.time() - started > args.budget_seconds:
            waiting += 1
            continue
        try:
            # archive=False: the report lists the spouse's and children's holdings.
            html = (client.get_text(r["url"], efd.FEED, "us-efd-report", archive=False)
                    if r["kind"] == "annual" else None)
        except FetchError as exc:
            print("  [gap] us-efd: {0} {1} not read: {2}".format(r["first"], r["last"],
                                                              str(exc)[:120]))
            failed += 1
            continue
        rows += efd.parse_report(html, r, key)
        read += 1
    print("us-efd: {0} annual filing(s) of {1}-{2}; {3} not matched to a Senator; {4} Senator(s); "
          "{5} read now, {6} kept from earlier runs; {7} row(s)".format(
              len(reps), year - 2, year, unmatched, len(mine), read, kept, len(rows)))
    if waiting:
        print("  [gap] us-efd: {0} report(s) left for the next run (budget {1:.0f} s)".format(
            waiting, args.budget_seconds))
    if args.dry_run:
        return 0 if not (waiting or failed) else 1
    full = not (waiting or failed)
    mi.replace(conn, "us", efd.SOURCE, args.date, interests=rows, full=full,
               note="Senate annual reports {0}-{1} (eFD, terms accepted)".format(year - 2, year))
    conn.close()
    return 0 if full else 1


if __name__ == "__main__":
    sys.exit(main())
