#!/usr/bin/env python3
"""Build the new countries' vote pages, the vote tracker and the bill
timelines (src/country_votes.py).

    python3 tools/make_country_votes.py                 # every country, the weekly step
    python3 tools/make_country_votes.py --country pl --country hr
    python3 tools/make_country_votes.py --db /tmp/hr.db --country hr --out /tmp/site --sample

Writes into partner_site/ (behind the partner passphrase; Monday's deploy
ships it):
  <cc>-votes.html        one page per country with votes on our ground;
  votes-countries.html   the multi-country tracker;
  bill-timelines.html    the watched bills' timelines.
A country with no vote on our ground gets no page (a stale one is removed),
so the partner index never links an empty page; the exception is a country
whose edition has no other vote page (country_votes.KEEP_EMPTY, Argentina,
21 October 2026), whose page says what the store holds and why none of it is
on our ground, and which joins the tracker only once it has a vote. With
--country, only those countries are rebuilt and the tracker and timelines
cover only them, so the weekly step runs without it.

The older editions (Germany, the US, Ireland, Australia): their bills join
the timelines and the tracker sidecar (21 October 2026), and since 23 October
2026 (Chris, 'Move them onto the shared template') this step also writes
their vote pages, de-votes.html, us-votes.html, ie-votes.html and
au-votes.html, on the shared template from their data adapter
(src/older_vote_pages.py, country_votes.ADAPTED): every field their own
pages showed (US financial disclosures, cosponsors, caucus and committee
seats; Ireland's register of interests, Private Members' bills, questions and
speeches; Australia's pairs and speeches, motions and notices; Germany's
reading states and earlier-term votes) in the template's generic sections,
automatic verdicts as the labelled fallback. Their own tools
(tools/make_de_votes.py, make_us_votes.py, make_ie_votes.py,
make_au_votes.py) and templates are gone; the addresses are unchanged, so
nothing is redirected. The docs/ copies the old US, Irish and Australian
tools wrote are no longer made.

THE PARTNER VOTE TRACKERS ARE GONE (23 October 2026: Chris, "Remove the
partner vote trackers. The old pages should fall away."). This step now also
writes the EU's eu-votes.html from its Spec, and Westminster's, Holyrood's,
the Senedd's and the NI Assembly's pages on the same template
(src/uk_vote_pages.py): uk-votes.html, sp-votes.html, sd-votes.html and
ni-votes.html, with automatic verdicts as the fallback, labelled. The old
mp-votes.html, msp-votes.html, ms-votes.html and mla-votes.html are not
built or redirected anywhere: their addresses 404. With --country, the UK
pages are built only when asked for (--country uk, sp, sd or ni).

Portraits (12 October 2026, src/portraits.py): for a country whose photo
licence is OK, the thumbnails tools/fetch_portraits.py cached under
data/portraits/<cc>/ are copied into partner_site/portraits/<cc>/ for the
members on the page (others pruned), with the licence line; party colour
chips everywhere a colour is listed. No party logos.

Read-only on the store and the config: no fetch, no post, no DM, no AI call.
Run by jobs/editions-session-judge.sh (Sundays 16:45 London, after the last
country weekly). Exit 0 when every country rendered, 1 when one failed (its
error printed; the others still rendered).
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import sqlite3
import sys
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_votes as cv  # noqa: E402
from src import portraits as pt  # noqa: E402


def _write(path, text):
    old = None
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            old = fh.read()
    if old != text:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
    return len(text.encode("utf-8"))


def _timelines(conn, cc, today, tls):
    """One country's watched bills into `tls`; 1 when they failed."""
    try:
        tl = cv.timelines(conn, cc, today)
    except Exception:
        traceback.print_exc()
        print("  [gap] bill timelines {0}: failed".format(cc))
        tls.append((cc, cv.mp.country_name(cc), []))
        return 1
    tls.append((cc, cv.mp.country_name(cc), tl))
    if cc in cv.OLDER or cc in cv.KEEP_EMPTY:
        print("bill timelines {0}: {1} bill(s), {2} dated event(s), {3} vote(s)".format(
            cc, len(tl), sum(len(b["events"]) for b in tl),
            sum(1 for b in tl for e in b["events"] if e[1] == "vote")))
    return 0


def _one(conn, cc, args):
    """One country's page and bill timelines -> (rc, its data for the tracker
    or None, its timelines)."""
    from src import older_vote_pages as ovp
    rc, tls = 0, []
    path = os.path.join(args.out, cv.page_name(cc))
    try:
        # The older editions' pages from their data adapter (23 October 2026).
        data = ovp.build(conn, cc, args.date) if cc in cv.ADAPTED else cv.build(conn, cc, args.date)
    except Exception:  # one country's failure never costs the others
        traceback.print_exc()
        print("  [gap] country-votes {0}: failed; last week's page stands".format(cc))
        rc = 1
        if cc in cv.ADAPTED:    # their bills still join the timelines, as before
            rc |= _timelines(conn, cc, args.date, tls)
        return rc, None, tls
    kept = None
    if not data["divisions"] and cc in cv.KEEP_EMPTY:
        data["empty"] = cv.empty_note(conn, cc, args.date)
        size = _write(path, cv.render_page(data, sample=args.sample))
        print("country-votes {0}: no vote on our ground; the page says so -> {1} ({2:,} "
              "bytes): {3}".format(cc, os.path.relpath(path, ROOT) if path.startswith(ROOT)
                                   else path, size, data["empty"]))
    elif not data["divisions"] and cc not in cv.ADAPTED:
        # An older edition's page always stands (it says how many votes it holds).
        if os.path.exists(path):
            os.remove(path)
        print("country-votes {0}: no vote on our ground; no page".format(cc))
    else:
        try:   # portraits (OK licences only) and party colour chips; additive
            pt.attach(data, args.out, cache_dir=args.portraits)
        except Exception:
            traceback.print_exc()
            print("  [gap] portraits {0}: not attached; the page renders without".format(cc))
        size = _write(path, cv.render_page(data, sample=args.sample))
        kept = data
        c = data["counts"]
        print("country-votes {0}: {1} vote(s) on our ground, {2} listed, {3} member(s); "
              "positions {4} recorded at the vote, {5} as listed (X6), {6} derived (X5); "
              "readings {7} confirmed, {8} awaiting -> {9} ({10:,} bytes)".format(
                  cc, data["total"], data["shown"], len(data["members"]), c["recorded"],
                  c["as_listed"], c["derived"], c["confirmed"], c["awaiting"],
                  os.path.relpath(path, ROOT) if path.startswith(ROOT) else path, size)
              + ("; {0} portrait(s)".format(len(data["portraits"])) if data.get("portraits")
                 else ""))
    rc |= _timelines(conn, cc, args.date, tls)
    return rc, kept, tls


# THE COUNTRIES SIDE BY SIDE (29 November 2026, Chris: "Do all five" of the
# next deploy speed-ups): the 30 countries are independent, and one after
# another they took 382 s of the deploy. With PM_BUILD_WORKERS above 1 (the
# deploy sets it) each is built in its own process, its printed lines held
# and shown in the usual order; unset, one after another here, as before.
WORKERS_ENV = "PM_BUILD_WORKERS"


def _work(cc, args):
    import contextlib
    import io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        conn = sqlite3.connect("file:{0}?mode=ro".format(args.db), uri=True)
        try:
            got = _one(conn, cc, args)
        finally:
            conn.close()
    return got, buf.getvalue()


def _parallel(countries, args, workers):
    import concurrent.futures
    import multiprocessing
    out = []
    ctx = multiprocessing.get_context("spawn")
    with concurrent.futures.ProcessPoolExecutor(max_workers=workers, mp_context=ctx) as pool:
        futures = [pool.submit(_work, cc, args) for cc in countries]
        for cc, fut in zip(countries, futures):
            try:
                got, text = fut.result()
            except Exception:
                traceback.print_exc()
                print("  [gap] country-votes {0}: its process failed; built here instead".format(cc))
                conn = sqlite3.connect("file:{0}?mode=ro".format(args.db), uri=True)
                try:
                    got, text = _one(conn, cc, args), ""
                finally:
                    conn.close()
            sys.stdout.write(text)
            sys.stdout.flush()
            out.append(got)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--country", action="append", help="country code (repeatable); default "
                    "every country: " + " ".join(cv.TIMELINE_COUNTRIES) + ", and the UK's "
                    "chambers uk, sp, sd, ni")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--out", default=os.path.join(ROOT, "partner_site"))
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    ap.add_argument("--portraits", default=pt.CACHE_DIR,
                    help="the portrait cache and manifests (tools/fetch_portraits.py)")
    ap.add_argument("--sample", action="store_true",
                    help="mark every page SAMPLE (a scoping store, never published)")
    args = ap.parse_args(argv)
    from src import uk_vote_pages as uvp
    asked = args.country or list(cv.TIMELINE_COUNTRIES) + list(uvp.CODES)
    uk_codes = [c for c in asked if c in uvp.CODES]
    countries = [c for c in asked if c not in uvp.CODES]
    bad = [c for c in countries if c not in cv.TIMELINE_COUNTRIES]
    if bad:
        ap.error("no vote page or timeline for: " + ", ".join(bad))
    if not os.path.exists(args.db):
        print("country-votes: no store at {0}".format(args.db))
        return 1
    os.makedirs(args.out, exist_ok=True)
    conn = sqlite3.connect("file:{0}?mode=ro".format(args.db), uri=True)
    rc, datas, tls = 0, [], []
    workers = max(1, int(os.environ.get(WORKERS_ENV) or 1))
    if workers > 1 and len(countries) > 1:
        results = _parallel(countries, args, workers)
    else:
        results = [_one(conn, cc, args) for cc in countries]
    for got_rc, data, got_tls in results:
        rc |= got_rc
        if data is not None:
            datas.append(data)
        tls.extend(got_tls)
    if uk_codes:   # Westminster and the devolved chambers (src/uk_vote_pages.py)
        got = uvp.build_all(conn, args.date, args.out, sample=args.sample, codes=tuple(uk_codes))
        rc |= int(any(v is None for v in got.values()))
    if not countries:
        conn.close()
        return rc
    tracker = os.path.join(args.out, "votes-countries.html")
    size = _write(tracker, cv.render_tracker(datas, args.date, sample=args.sample))
    print("country-votes: tracker, {0} -> {1} ({2:,} bytes)".format(
        cv.plural(len(datas), "country", "countries"), tracker, size))
    timeline = os.path.join(args.out, "bill-timelines.html")
    tls.sort(key=lambda t: re.sub(r"^the ", "", t[1]))    # "the European Union" among the Es
    size = _write(timeline, cv.render_timelines(tls, args.date, sample=args.sample))
    print("country-votes: bill timelines, {0} watched bill(s) -> {1} ({2:,} bytes)".format(
        sum(len(t) for _c, _n, t in tls), timeline, size))
    # The tracker app's other parliaments (src/tracker_app.py): written only by
    # a real run into partner_site/, never by a sample or a test's scratch site.
    if not args.sample and os.path.abspath(args.out) == os.path.join(ROOT, "partner_site"):
        from src import tracker_app
        tracker_app.write_country_sidecar(tls, args.date)
    if not any(d["readings"]["confirmed"] for d in datas):
        print("NO CONFIRMED READINGS: every page shows the record and labels nobody.")
    conn.close()
    return rc


if __name__ == "__main__":
    sys.exit(main())
