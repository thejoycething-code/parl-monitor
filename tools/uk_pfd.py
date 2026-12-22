#!/usr/bin/env python3
"""Coroners' Prevention of Future Deaths reports -> uk_court_rulings
(22 December 2026, the courts and tribunals gap: a coroner's Regulation 28
report is where deaths after pills-by-post abortions, at gender clinics or
on waiting lists, and in assisted suicides abroad are put to the bodies that
could prevent the next one).

    python3 tools/uk_pfd.py                      # the weekly: published in the last 3 weeks
    python3 tools/uk_pfd.py --since 2013-01-01   # the back-fill (jobs/uk-pfd-backfill.sh)

The Courts and Tribunals Judiciary publishes every report on www.judiciary.uk,
a WordPress site whose REST API lists them (post type 'pfd', about 6,600 from
2013), newest first. Reports from about 2025 carry their full text; older ones
carry only the header (name, coroner, category, who it was sent to) and the
report itself is a PDF on the report's page, which is read instead. Each report is matched
through the courts' gate (src/court_gate.py) and stored once, areas '[]' when
off our ground, so a re-run reads only what is new. The store keeps the
report's title, date, link and the matched passage.
Exit 3 when a page could not be read (a gap, not a failure); --gaps-ok exits 0.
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

from src import court_gate, db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "uk-pfd"
API = "https://www.judiciary.uk/wp-json/wp/v2/pfd"
PAGE = 50
LOOK_BACK_DAYS = 21
FIRST = "2013-01-01"
COURT = "Coroner (Prevention of Future Deaths report)"
# Terms a coroner's report cannot rest on: the medical history recited in any
# report (a patient's earlier euthanasia request aside, these are clinical).
DROP = ()


def page_url(page, per_page=PAGE):
    params = [("per_page", str(per_page)), ("page", str(page)), ("orderby", "date"), ("order", "desc"),
              ("_fields", "id,date,link,title,content")]
    return API + "?" + urllib.parse.urlencode(params)


def text_of(rendered):
    t = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", rendered or "")
    t = re.sub(r"</(p|li|h\d|div|tr)>", "\n\n", t)
    return html.unescape(re.sub(r"<[^>]+>", " ", t))


def parse(reply):
    """A REST page -> [(id, date, link, title, text)]."""
    rows = json.loads(reply) if isinstance(reply, (str, bytes)) else (reply or [])
    out = []
    for r in rows if isinstance(rows, list) else []:
        title = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", (r.get("title") or {}).get("rendered") or "")).split())
        title = re.sub(r"\s*:\s*Prevention of Future Deaths? [Rr]eport\s*$", "", title)
        out.append((r.get("id"), (r.get("date") or "")[:10], r.get("link") or "", title,
                    text_of((r.get("content") or {}).get("rendered"))))
    return out


def report_date(text, fallback):
    m = re.search(r"Date of report:\s*(\d{1,2})/(\d{1,2})/(\d{4})", text or "")
    if m:
        try:
            return datetime.date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
        except ValueError:
            pass
    return fallback


def ref_of(text):
    m = re.search(r"Ref:\s*(\d{4}-\d{3,5})", text or "")
    return m.group(1) if m else None


SHORT = 1500                    # characters: a header only, the report is in its PDF
_PDF = re.compile(r'href="(https://www\.judiciary\.uk/wp-content/uploads/[^"]+?\.pdf)"', re.I)


def report_pdf(page):
    """The report's own PDF on its page: the first that is not a response."""
    links = [u for u in _PDF.findall(page or "") if "response" not in u.lower() and "policy" not in u.lower()]
    return links[0] if links else None


def full_text(client, row):
    """The row with the report's PDF text added when the listing gave only its header."""
    pid, published, link, title, text = row
    if len(text) >= SHORT or not link:
        return row
    from src import prov_fetch
    pdf = report_pdf(client.get_text(link, FEED, "report", archive=False, timeout=60))
    if not pdf:
        return row
    raw = client.get_bytes(pdf, FEED, "report-pdf", archive=False, timeout=120)
    return pid, published, link, title, text + "\n\n" + prov_fetch.pdf_text(raw)


def held(conn):
    return {r[0] for r in conn.execute("SELECT key FROM uk_court_rulings WHERE key LIKE 'pfd:%'")}


def store(conn, row, tax, wl, now):
    pid, published, link, title, text = row
    hit = court_gate.classify(filt, tax, wl, title, text, drop=DROP)
    if hit:
        res, terms, excerpt = hit
        areas, tier = res.issue_areas, res.tier
    else:
        areas, terms, excerpt, tier = [], [], None, None
    conn.execute(
        "INSERT INTO uk_court_rulings (key, jurisdiction, court, title, ncn, judges, decided, url, pdf_url, "
        "areas, matched_terms, tier, excerpt, read, first_seen, last_seen) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(key) DO UPDATE SET "
        "title=excluded.title, decided=excluded.decided, url=excluded.url, areas=excluded.areas, "
        "matched_terms=excluded.matched_terms, tier=excluded.tier, excerpt=excluded.excerpt, "
        "read=excluded.read, last_seen=excluded.last_seen",
        ("pfd:{0}".format(pid), "england-and-wales", COURT, title + ": prevention of future deaths report",
         ref_of(text), "[]", report_date(text, published) or None, link, None,
         json.dumps(areas), json.dumps(terms[:8]), tier, (excerpt or "")[:400] or None,
         "read" if text.strip() else "title", now, now))
    return bool(hit)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", help="published on or after (default: three weeks back)")
    ap.add_argument("--budget-seconds", type=int, default=3000)
    ap.add_argument("--gaps-ok", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    now = datetime.datetime.now().isoformat(timespec="seconds")
    since = max(args.since or (datetime.date.today() - datetime.timedelta(days=LOOK_BACK_DAYS)).isoformat(), FIRST)
    conn = db.init_db(db.connect(args.db))
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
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
            if "pfd:{0}".format(row[0]) in have:
                continue
            if time.time() > deadline:
                gaps.append("time budget spent at {0}".format(row[1]))
                break
            try:
                row = full_text(client, row)
            except (FetchError, OSError, ValueError) as exc:  # stored next run
                gaps.append("{0} not read ({1})".format(row[2], getattr(exc, "cause", exc)))
                continue
            have.add("pfd:{0}".format(row[0]))
            read += 1
            ours += store(conn, row, tax, wl, now)
        conn.commit()
        if read and read % 500 < len(rows):
            print("  ...{0} read, {1} on our ground (at {2})".format(read, ours, rows[-1][1]), flush=True)
        if older == len(rows) or (gaps and gaps[-1].startswith("time budget")):
            break
        page += 1
    print("prevention of future deaths reports since {0}: {1} read, {2} on our ground".format(since, read, ours))
    if gaps:
        db.record_gaps(conn, FEED, gaps)
    conn.commit()
    conn.close()
    return 3 if gaps and not args.gaps_ok else 0


if __name__ == "__main__":
    sys.exit(main())
