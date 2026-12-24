#!/usr/bin/env python3
"""Ireland's employment and equality decisions -> ie_rulings (23 December
2026, Chris: "Keep working to solve gaps").

    python3 tools/ie_wrc.py                      # the weekly: decided in the last 3 weeks
    python3 tools/ie_wrc.py --since 2015-10-01   # the back-fill (jobs/ie-wrc-backfill.sh)
    python3 tools/ie_wrc.py --dry-run            # read, store nothing

WHY. The Irish counterpart of the UK's employment tribunals
(tools/uk_tribunals.py): workers dismissed or refused for their religion,
beliefs or views, and Equal Status cases against schools, churches and
services, are heard by the Workplace Relations Commission (adjudication
officers, since 1 October 2015) and on appeal by the Labour Court. Both
publish every decision on www.workplacerelations.ie (with the Equality
Tribunal's since 1996 and the Employment Appeals Tribunal's since 2007).
Nothing in the monitor read them.

THE SOURCE (probed 23 December 2026 from the cloud, honest UA, no bot check;
the reCAPTCHA script on the page belongs to its forms, the search is a plain
GET): /en/search/?decisions=1&SearchButton=&Search.Query=<words>&pageNumber=N,
ten decisions a page, newest first by date, each with its reference
(ADJ-00066052, LCR22990, EDA2651, DEC-E2019-012), date (dd/mm/yyyy), parties
and a link to its page (/en/cases/2026/november/adj-00066052/), which holds
the whole decision as HTML. The keyword search reads the full text ("religion":
673 decisions since 2015; "transgender": 18). Its date filter is unreliable,
so each lane is walked newest first until a whole page is older than --since.

LANES are the phrases a decision on our ground uses (LANES below). Every
decision listed is read once and stored once, its text passed through the
courts' gate (src/court_gate.py, as the UK tribunals): areas '[]' when off our
ground, so a re-run reads only what is new. Rows are kind 'tribunal', keyed
'ie:wrc:<reference>', court named from the reference.

PACE: 3 seconds between requests to the host. Exit 3 when a lane could not be
read to the end (a gap, recorded), 0 otherwise.
"""

from __future__ import annotations

import argparse
import datetime
import html as htmllib
import json
import os
import re
import sys
import time
from urllib.parse import quote_plus

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import court_gate, courts, db, filter as filt  # noqa: E402
from src.http import FetchError  # noqa: E402

FEED = "ie-wrc"
HOST = "www.workplacerelations.ie"
BASE = "https://" + HOST
SOURCE = "Workplace Relations Commission and Labour Court decisions (workplacerelations.ie)"
PACE = 3.0
LOOK_BACK_DAYS = 21
FIRST = "1996-01-01"
MAX_PAGES = 200                  # a lane's walk back; "religion" was 68 pages on 23 December 2026
TEXT_CHARS = 60000               # what the gate reads of one decision
LANES = (
    "religion", "religious", "religious belief", "philosophical belief", "Catholic", "Christian", "Muslim", "church",
    "transgender", "gender identity", "gender recognition", "abortion", "termination of pregnancy",
    "conscientious objection", "freedom of expression",
)
# Words an employment decision cannot rest on (the UK tribunals' list, 22
# December 2026, plus Ireland's own): a vet's euthanasia, a nursery worker's
# smacking, the Tavistock as an employer.
DROP = ("tavistock", "euthanasia", "smacking", "ihr", "organ harvesting",
        # 24 December 2026, the backfill's matches read by hand: a WRC time
        # limit ("14-day rule", a hostel's CCTV), a cabin crew member's
        # transplant (disability), not organ trafficking.
        "14-day rule", "organ transplant*", "organ donor*",
        # A fertility clinic's employee (Murphy v The Sims Clinic, 2021).
        "IVF", "egg donation")
ROW = re.compile(r'<a href="(/en/cases/[^"]+)" title="([^"]+)">.*?<span class="date">\s*(\d{1,2})/(\d{1,2})/'
                 r'(\d{4})\s*</span>.*?<p class="description" title="([^"]*)"', re.S)


def _plain(fragment):
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", fragment or ""))).strip()


def body_of(ref):
    """The deciding body, from the reference's shape."""
    r = ref.upper().replace(" ", "")
    if r.startswith("ADJ-") or r.startswith("IR-") or r.startswith("CA-"):
        return "Workplace Relations Commission"
    if r.startswith("DEC-"):
        return "Equality Tribunal"
    if re.match(r"^(LCR|EDA|ADE|UDD|DWT|PWD|TED|FTD|PTD|AWD|HSD|MWD|INT|REA|RPD|CD|AD|LCD|PD|EET|EAD|DIR)\d",
                r):
        return "Labour Court"
    if r.isdigit() or re.match(r"^(UD|RP|MN|PW|TE|WT)\d", r):
        return "Employment Appeals Tribunal"
    return "Workplace Relations Commission"


def list_url(query, page=1):
    """A phrase is searched in quotes (24 December 2026): unquoted, the search
    matches any of its words, so "termination of pregnancy" listed almost every
    dismissal ("termination" of employment) and used four hours for one match;
    quoted it lists two decisions."""
    if " " in query.strip() and not query.startswith('"'):
        query = '"{0}"'.format(query.strip())
    url = "{0}/en/search/?decisions=1&SearchButton=&Search.Query={1}".format(BASE, quote_plus(query))
    return url if page == 1 else url + "&pageNumber={0}".format(page)


def parse_list(page_html):
    """A results page -> [{ref, url, date, parties}], in page order."""
    out = []
    for href, ref, d, m, y, parties in ROW.findall(page_html or ""):
        out.append({"ref": _plain(ref), "url": BASE + htmllib.unescape(href),
                    "date": "{0}-{1:02d}-{2:02d}".format(y, int(m), int(d)),
                    "parties": _plain(parties) or None})
    return out


def parse_case(page_html):
    """A decision's page -> its text (the content block, plain)."""
    page_html = page_html or ""
    i = page_html.find('<div class="content">')
    if i < 0:
        i = page_html.find('<h1 class="page-title">')
    if i < 0:
        return ""
    j = page_html.find("</main>", i)
    return _plain(page_html[i:j if j > 0 else None])[:TEXT_CHARS]


def key_of(ref):
    return "ie:wrc:" + re.sub(r"\s+", "", ref).upper()


def held(conn):
    return {r[0] for r in conn.execute(
        "SELECT ruling_key FROM {0} WHERE ruling_key LIKE 'ie:wrc:%'".format(courts.table("ie")))}


def store(conn, row, text, tax, wl, today):
    """Upsert one decision; areas from the courts' gate, not the loose classifier."""
    hit = court_gate.classify(filt, tax, wl, row["parties"] or "", text, drop=DROP)
    if hit:
        res, terms, excerpt = hit
        areas, tier = sorted(res.issue_areas), res.tier
    else:
        areas, terms, excerpt, tier = [], [], None, None
    ruling = {
        "ruling_key": key_of(row["ref"]), "court": body_of(row["ref"]), "kind": "tribunal",
        "case_no": row["ref"], "date": row["date"], "title": row["parties"] or row["ref"],
        "summary": excerpt, "decision": None, "formation": body_of(row["ref"]),
        "url": row["url"], "source": SOURCE,
    }
    courts.upsert(conn, "ie", ruling, courts.load_taxonomy("ie"), today)
    conn.execute("UPDATE {0} SET areas=?, matched_terms=?, tier=? WHERE ruling_key=?".format(
        courts.table("ie")), (json.dumps(areas), json.dumps(terms, ensure_ascii=False), tier,
                              ruling["ruling_key"]))
    return bool(areas)


def regate(conn, drop=DROP):
    """Held decisions whose every stored term is one this source cannot rest
    on go off our ground (areas '[]'); nothing is deleted. Returns how many."""
    drop = {d.lower() for d in drop}
    n = 0
    for key, terms in conn.execute("SELECT ruling_key, matched_terms FROM {0} WHERE ruling_key LIKE "
                                   "'ie:wrc:%' AND areas <> '[]'".format(courts.table("ie"))).fetchall():
        got = [t.lower() for t in json.loads(terms or "[]")]
        if got and all(t in drop for t in got):
            conn.execute("UPDATE {0} SET areas='[]', tier=NULL WHERE ruling_key=?".format(
                courts.table("ie")), (key,))
            n += 1
    conn.commit()
    return n


def pull_lane(client, query, since, until, have, read_case, gaps, deadline, log=print,
              max_pages=None):
    """Walk one lane newest first; read_case(row) for each decision not held.
    Returns (listed, read)."""
    listed = got = 0
    max_pages = max_pages or MAX_PAGES
    for page in range(1, max_pages + 1):
        if time.monotonic() > deadline:
            gaps.append("{0!r}: out of time at page {1}; the next run carries on".format(query, page))
            return listed, got
        try:
            rows = parse_list(client.get_text(list_url(query, page), FEED,
                                              "wrc-{0}-{1}".format(re.sub(r"\W+", "-", query), page),
                                              archive=False))
        except FetchError as exc:
            gaps.append("{0!r} page {1} unreadable: {2}".format(query, page, str(exc)[:140]))
            return listed, got
        if not rows:
            if page == 1:
                gaps.append("{0!r}: no decision on the first page (its markup changed?)".format(query))
            return listed, got
        for r in rows:
            if not since <= r["date"] <= until:
                continue
            listed += 1
            if key_of(r["ref"]) in have:
                continue
            have.add(key_of(r["ref"]))
            if read_case(r):
                got += 1
        if min(r["date"] for r in rows) < since:              # newest first: the rest is older
            return listed, got
    gaps.append("{0!r}: stopped at the {1}-page cap".format(query, max_pages))
    return listed, got


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--since", help="decided on or after (default: three weeks back)")
    ap.add_argument("--until", default=datetime.date.today().isoformat())
    ap.add_argument("--budget-seconds", type=int, default=1800)
    ap.add_argument("--lanes", help="comma-separated phrases instead of LANES")
    ap.add_argument("--max-pages", type=int, help="a lane's walk back (default MAX_PAGES)")
    ap.add_argument("--regate", action="store_true",
                    help="only take off our ground held decisions resting on DROP terms (offline)")
    ap.add_argument("--dry-run", action="store_true", help="read and report, store nothing")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    since = max(args.since or (datetime.date.today()
                               - datetime.timedelta(days=LOOK_BACK_DAYS)).isoformat(), FIRST)
    conn = db.init_db(db.connect(":memory:" if args.dry_run else args.db))
    if args.regate:
        print("ie-wrc re-gate: {0} held decision(s) taken off our ground".format(regate(conn)))
        conn.close()
        return 0
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    from src.http import HttpClient
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=1.0, max_retries=2)
    client.set_host_throttle(HOST, PACE)
    deadline = time.monotonic() + args.budget_seconds
    have, gaps = held(conn), []
    stats = {"listed": 0, "read": 0, "ours": 0}

    def read_case(r):
        try:
            text = parse_case(client.get_text(r["url"], FEED, "wrc-" + key_of(r["ref"])[7:],
                                              archive=False))
        except FetchError as exc:
            gaps.append("{0} unreadable: {1}".format(r["url"], str(exc)[:100]))
            return False
        stats["read"] += 1
        if store(conn, r, text, tax, wl, today):
            stats["ours"] += 1
            print("  [tribunal] ie {0} {1}: {2}".format(r["date"], r["ref"], (r["parties"] or "")[:80]))
        return True

    lanes = tuple(x.strip() for x in args.lanes.split(",")) if args.lanes else LANES
    for q in lanes:
        n, _got = pull_lane(client, q, since, args.until, have, read_case, gaps, deadline,
                            max_pages=args.max_pages)
        stats["listed"] += n
        conn.commit()
    print("ie employment decisions {0}..{1}: {2} listed, {3} read, {4} on our ground{5}".format(
        since, args.until, stats["listed"], stats["read"], stats["ours"],
        " (dry run, nothing stored)" if args.dry_run else ""))
    for g in gaps:
        db.record_gap(conn, FEED, g, today)
    conn.commit()
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
