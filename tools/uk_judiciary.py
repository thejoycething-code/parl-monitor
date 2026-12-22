#!/usr/bin/env python3
"""Judgments and sentencing remarks published on www.judiciary.uk ->
uk_court_rulings (22 December 2026, the courts and tribunals gap: the courts of
England and Wales before the Find Case Law sweep began in September 2026).

    python3 tools/uk_judiciary.py                      # the weekly: published in the last 3 weeks
    python3 tools/uk_judiciary.py --since 2019-01-01   # the back-fill (jobs/uk-judiciary-backfill.sh)

The Courts and Tribunals Judiciary publishes the judgments of public interest
(about 10,400 since May 2019: Court of Appeal and High Court judgments, Crown
Court sentencing remarks, anonymity orders) under the Open Government Licence
(www.judiciary.uk/copyright, "unless otherwise indicated"). HELD, 22 December
2026: the Open Justice Licence says it covers court judgments in which Crown
copyright subsists and asks for a separate licence for computational
analysis, so this reader runs only once that licence is granted (not in the
Sunday pull; jobs/uk-judiciary-backfill.sh needs UK_JUD_LICENSED=1). The site
is WordPress: its REST API (post type 'judgment') gives each judgment's text,
or a front page and its PDF, which is then read. Each is matched through the
courts' gate (src/court_gate.py) and stored once, areas '[]' when off our
ground, so a re-run reads only what is new. A judgment Find Case Law also holds
shows once on the courts page (src/courts_page.py, by neutral citation).
Exit 3 when a page or a PDF could not be read (a gap); --gaps-ok exits 0.
"""

from __future__ import annotations

import argparse
import datetime
import html
import json
import os
import re
import sys
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import uk_pfd  # noqa: E402
from src import court_gate, db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "uk-judiciary"
API = "https://www.judiciary.uk/wp-json/wp/v2/judgment"
PAGE = 50
LOOK_BACK_DAYS = 21
FIRST = "2019-01-01"
DROP = ()
_NCN = re.compile(r"\[(\d{4})\]\s+(UKSC|UKPC|EWCA\s+(?:Civ|Crim)|EWHC|EWFC|EWCOP|UKUT|UKFTT|EAT)\s+(\d+)(\s+\([A-Za-z ]+\))?")
_DAY = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(January|February|March|April|May|June|July|August|September|"
                  r"October|November|December)\s+(\d{4})\b")
_COURTS = (("crown court", "Crown Court"), ("court of appeal", "Court of Appeal"), ("family court", "Family Court"),
           ("court of protection", "Court of Protection"), ("high court", "High Court"),
           ("magistrates", "Magistrates' Court"), ("coroner", "Coroner's court"), ("tribunal", "Tribunal"))


def page_url(page, per_page=PAGE):
    params = [("per_page", str(per_page)), ("page", str(page)), ("orderby", "date"), ("order", "desc"),
              ("_fields", "id,date,link,title,content")]
    return API + "?" + urllib.parse.urlencode(params)


def parse(reply):
    """A REST page -> [(id, date, link, title, text)]."""
    rows = json.loads(reply) if isinstance(reply, (str, bytes)) else (reply or [])
    out = []
    for r in rows if isinstance(rows, list) else []:
        title = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", (r.get("title") or {}).get("rendered") or "")).split())
        out.append((r.get("id"), (r.get("date") or "")[:10], r.get("link") or "", title,
                    uk_pfd.text_of((r.get("content") or {}).get("rendered"))))
    return out


def ncn_of(text):
    m = _NCN.search((text or "")[:3000])
    if not m:
        return None
    return " ".join("[{0}] {1} {2}{3}".format(m.group(1), " ".join(m.group(2).split()), m.group(3),
                                               " " + " ".join(m.group(4).split()) if m.group(4) else "").split())


def decided_of(text, fallback):
    m = _DAY.search((text or "")[:3000])
    if m:
        try:
            return datetime.datetime.strptime(" ".join(m.groups()), "%d %B %Y").date().isoformat()
        except ValueError:
            pass
    return fallback


def court_of(text, ncn):
    c = (ncn or "").upper()
    if "EWCA" in c:
        return "Court of Appeal"
    if "EWHC" in c:
        return "High Court"
    if "EWFC" in c:
        return "Family Court"
    if "EWCOP" in c:
        return "Court of Protection"
    head = (text or "")[:1200].lower()
    for needle, name in _COURTS:
        if needle in head:
            return name
    return "Courts of England and Wales"


def full_text(client, row):
    """The row with the judgment's PDF read when the page gave only its front sheet."""
    pid, published, link, title, text = row
    if len(text) >= 4000 or not link:
        return row
    from src import prov_fetch
    page = client.get_text(link, FEED, "judgment", archive=False, timeout=60)
    pdfs = uk_pfd._PDF.findall(page or "")
    if not pdfs:
        return row
    raw = client.get_bytes(pdfs[0], FEED, "judgment-pdf", archive=False, timeout=120)
    return pid, published, link, title, text + "\n\n" + prov_fetch.pdf_text(raw)


def held(conn):
    return {r[0] for r in conn.execute("SELECT key FROM uk_court_rulings WHERE key LIKE 'jud:%'")}


def store(conn, row, tax, wl, now):
    pid, published, link, title, text = row
    hit = court_gate.classify(filt, tax, wl, title, text, drop=DROP)
    if hit:
        res, terms, excerpt = hit
        areas, tier = res.issue_areas, res.tier
    else:
        areas, terms, excerpt, tier = [], [], None, None
    ncn = ncn_of(text)
    conn.execute(
        "INSERT INTO uk_court_rulings (key, jurisdiction, court, title, ncn, judges, decided, url, pdf_url, "
        "areas, matched_terms, tier, excerpt, read, first_seen, last_seen) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(key) DO UPDATE SET "
        "title=excluded.title, ncn=excluded.ncn, decided=excluded.decided, url=excluded.url, areas=excluded.areas, "
        "matched_terms=excluded.matched_terms, tier=excluded.tier, excerpt=excluded.excerpt, "
        "read=excluded.read, last_seen=excluded.last_seen",
        ("jud:{0}".format(pid), "england-and-wales", court_of(text, ncn), title, ncn, "[]",
         decided_of(text, published) or None, link, None,
         json.dumps(areas), json.dumps(terms[:8]), tier, (excerpt or "")[:400] or None,
         "read" if text.strip() else "title", now, now))
    return bool(hit)


def regate(conn, tax, wl):
    before, off = court_gate.regate_held(conn, "jud:", tax, wl, drop=DROP)
    print("re-gate judiciary.uk judgments: {0} on our ground, {1} taken off".format(before, off))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", help="published on or after (default: three weeks back)")
    ap.add_argument("--budget-seconds", type=int, default=3000)
    ap.add_argument("--gaps-ok", action="store_true")
    ap.add_argument("--regate", action="store_true", help="re-gate held judgments only, then stop")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    now = datetime.datetime.now().isoformat(timespec="seconds")
    conn = db.init_db(db.connect(args.db))
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    if args.regate:
        regate(conn, tax, wl)
        conn.commit()
        return 0
    since = max(args.since or (datetime.date.today() - datetime.timedelta(days=LOOK_BACK_DAYS)).isoformat(), FIRST)
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    deadline = time.time() + args.budget_seconds
    have, gaps = held(conn), []
    read = ours = 0
    page = 1
    while True:
        if time.time() > deadline:
            gaps.append("time budget spent at page {0}".format(page))
            break
        try:
            rows = parse(client.get_text(page_url(page), FEED, "page-{0}".format(page), timeout=120))
        except FetchError as exc:
            if getattr(exc.cause, "code", None) == 400:       # past the last page
                break
            gaps.append("page {0} not read ({1})".format(page, exc.cause))
            break
        if not rows:
            break
        older = 0
        for row in rows:
            if row[1] and row[1] < since:
                older += 1
                continue
            if "jud:{0}".format(row[0]) in have:
                continue
            if time.time() > deadline:
                gaps.append("time budget spent at {0}".format(row[1]))
                break
            try:
                row = full_text(client, row)
            except (FetchError, OSError, ValueError) as exc:  # stored next run
                gaps.append("{0} not read ({1})".format(row[2], getattr(exc, "cause", exc)))
                continue
            have.add("jud:{0}".format(row[0]))
            read += 1
            ours += store(conn, row, tax, wl, now)
        conn.commit()
        if read and read % 500 < len(rows):
            print("  ...{0} read, {1} on our ground (at {2})".format(read, ours, rows[-1][1]), flush=True)
        if older == len(rows) or (gaps and gaps[-1].startswith("time budget")):
            break
        page += 1
    print("judiciary.uk judgments since {0}: {1} read, {2} on our ground".format(since, read, ours))
    if gaps:
        db.record_gaps(conn, FEED, gaps)
    conn.commit()
    conn.close()
    return 3 if gaps and not args.gaps_ok else 0


if __name__ == "__main__":
    sys.exit(main())
