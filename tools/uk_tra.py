#!/usr/bin/env python3
"""Teacher misconduct panel outcomes (the Teaching Regulation Agency) -> uk_court_rulings
(22 December 2026, the courts and tribunals gap: teachers disciplined over
their beliefs, such as Joshua Sutcliffe's prohibition order for his views on
gender, reach a professional conduct panel, not an employment tribunal).

    python3 tools/uk_tra.py                      # the weekly: published in the last 3 weeks
    python3 tools/uk_tra.py --since 2012-01-01   # the back-fill (jobs/uk-tra-backfill.sh)

GOV.UK lists every outcome (search API: the agency's "decision" documents,
about 1,700 since 2012). The outcome page says only who and what; the panel's
reasons are in its PDF, so each new outcome's PDF is read and its words
matched through the courts' gate (src/court_gate.py). Every outcome listed is
stored once, areas '[]' when off our ground, so a re-run reads only what is
new. The store keeps the page's link, the matched passage and the outcome
type: never the teacher's date of birth or reference number. Exit 3 when the
listing or a PDF could not be read (a gap, not a failure); --gaps-ok exits 0.
"""

from __future__ import annotations

import argparse
import datetime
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

FEED = "uk-tra"
SITE = "https://www.gov.uk"
SEARCH = SITE + "/api/search.json"
CONTENT = SITE + "/api/content"
PAGE = 100
LOOK_BACK_DAYS = 21
FIRST = "2012-01-01"
COURT = "Teaching Regulation Agency panel"
# Terms a misconduct outcome cannot rest on (22 December 2026): a teacher's own
# visits to a brothel, or a teacher who hit a pupil, are misconduct cases, not
# the law on prostitution or on smacking.
DROP = ("brothel*", "reasonable chastisement")
# A teacher charged over their views (26 December 2026, Chris: the teacher panel
# fix). The gate asks for two passages, but a panel states the charge once and
# the rest is procedure, so it missed five of seven such cases in three years.
# When it finds nothing, one of these words in the charges alone marks the row
# with CHARGED_LABEL. The areas stay '[]': the courts page and --regate ignore
# the row, and James Bot's court watch, which reads the terms, picks it up.
CHARGED_LABEL = "teacher charged over views"
# Most panels write "It was alleged that"; about one in thirty only "The panel considered the allegation(s) ...".
_CHARGES = re.compile(r"(?:It was alleged|The panel considered the (?:following )?allegations?).*?"
                      r"(?=Summary of evidence|Preliminary applications|$)", re.S)
CHARGES_MAX = 8000
_VIEWS = re.compile(
    r"\btransgender\w*|\btrans (?:kids|people|pupils?|flags?)\b|\bgender[- ]question\w*|\bgender identity\b"
    r"|\bgender ideology\b|\bmisgender\w*|\bpronouns\b|\bgay marriage\b|\bsame-sex marriage\b|\bhomosexual\w*"
    r"|\bsodomit\w*|\babortion\w*|\bpro-life\b|\bcatholicism\b|\b(?:hamas|palestin\w*)\b|\banti-?semit\w*"
    r"|\brelated to immigration\b|\bstonewall\b|\bpreach(?:ed|ing)\b|\bsilent prayer\b|\bbible\b", re.I)
_PREFIX = re.compile(r"^\s*Teacher misconduct(?: panel)? outcome:\s*", re.I)


def search_url(start=0, count=PAGE):
    params = [("filter_organisations", "teaching-regulation-agency"),
              ("filter_content_store_document_type", "decision"), ("order", "-public_timestamp"),
              ("count", str(count)), ("start", str(start)), ("fields", "title,link,public_timestamp")]
    return SEARCH + "?" + urllib.parse.urlencode(params)


def parse_listing(reply):
    """A search reply -> ([(link, title, published)], total)."""
    data = json.loads(reply) if isinstance(reply, (str, bytes)) else (reply or {})
    out = []
    for r in data.get("results") or []:
        link = r.get("link") or ""
        if link.startswith("/"):
            out.append((link, " ".join((r.get("title") or "").split()), (r.get("public_timestamp") or "")[:10]))
    return out, int(data.get("total") or 0)


def outcome_page(reply):
    """The content API's answer -> (pdf url or None, outcome type or None)."""
    data = json.loads(reply) if isinstance(reply, (str, bytes)) else (reply or {})
    details = data.get("details") or {}
    pdf = None
    for a in details.get("attachments") or []:
        if (a.get("content_type") or "").endswith("pdf") and a.get("url"):
            pdf = a["url"]
            break
    m = re.search(r"Outcome type:\s*([^<]+)", details.get("body") or "")
    return pdf, (" ".join(m.group(1).split()).rstrip(".") if m else None)


def title_of(title, outcome):
    name = _PREFIX.sub("", title or "").strip() or "Teacher misconduct panel outcome"
    return "{0}: teacher misconduct panel{1}".format(name, " ({0})".format(outcome) if outcome else "")


def charged_over_views(text):
    """The part of the charges that names the teacher's views, or None."""
    m = _CHARGES.search(text or "")
    charges = m.group(0)[:CHARGES_MAX] if m else ""
    hit = _VIEWS.search(charges)
    return charges[max(0, hit.start() - 150):hit.end() + 200].strip() if hit else None


def held(conn):
    return {r[0] for r in conn.execute("SELECT key FROM uk_court_rulings WHERE key LIKE 'tra:%'")}


def store(conn, link, title, published, text, now):
    tax, wl = _lists()
    hit = court_gate.classify(filt, tax, wl, title, text, drop=DROP) if text else None
    if hit:
        res, terms, excerpt = hit
        areas, tier = res.issue_areas, res.tier
    else:
        excerpt = charged_over_views(text)
        areas, terms, tier = [], [CHARGED_LABEL] if excerpt else [], None
    conn.execute(
        "INSERT INTO uk_court_rulings (key, jurisdiction, court, title, ncn, judges, decided, url, pdf_url, "
        "areas, matched_terms, tier, excerpt, read, first_seen, last_seen) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(key) DO UPDATE SET "
        "title=excluded.title, decided=excluded.decided, areas=excluded.areas, "
        "matched_terms=excluded.matched_terms, tier=excluded.tier, excerpt=excluded.excerpt, "
        "read=excluded.read, last_seen=excluded.last_seen",
        ("tra:" + link, "england", COURT, title, None, "[]", published or None, SITE + link, None,
         json.dumps(areas), json.dumps(terms[:8]), tier, (excerpt or "")[:400] or None,
         "read" if text else "title", now, now))
    return bool(hit)


_LISTS = {}


def _lists():
    if not _LISTS:
        _LISTS["tax"] = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
        _LISTS["wl"] = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    return _LISTS["tax"], _LISTS["wl"]


def read_one(client, link):
    from src import prov_fetch
    pdf, outcome = outcome_page(client.get_text(CONTENT + link, FEED, "outcome", archive=False, timeout=60))
    text = ""
    if pdf:
        raw = client.get_bytes(pdf, FEED, "outcome-pdf", archive=False, timeout=120)
        text = " ".join(prov_fetch.pdf_text(raw).split())
    return text, outcome


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", help="published on or after (default: three weeks back)")
    ap.add_argument("--budget-seconds", type=int, default=3000)
    ap.add_argument("--gaps-ok", action="store_true")
    ap.add_argument("--regate", action="store_true", help="only narrow the held outcomes by their stored terms")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    now = datetime.datetime.now().isoformat(timespec="seconds")
    since = max(args.since or (datetime.date.today() - datetime.timedelta(days=LOOK_BACK_DAYS)).isoformat(), FIRST)
    conn = db.init_db(db.connect(args.db))
    if args.regate:
        tax, wl = _lists()
        held_ours, off = court_gate.regate_held(conn, "tra:", tax, wl, DROP)
        print("teacher misconduct re-gate: {0} held on our ground, {1} now off".format(held_ours, off))
        conn.commit()
        return 0
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    deadline = time.time() + args.budget_seconds
    have, gaps = held(conn), []
    read = ours = 0
    start = 0
    while True:
        try:
            rows, total = parse_listing(client.get_text(search_url(start), FEED, "list-{0}".format(start),
                                                        archive=(start == 0), timeout=120))
        except FetchError as exc:
            gaps.append("listing at {0} not read ({1})".format(start, exc.cause))
            break
        if not rows:
            break
        older = 0
        for link, title, published in rows:
            if published and published < since:
                older += 1
                continue
            if "tra:" + link in have:
                continue
            if time.time() > deadline:
                gaps.append("time budget spent at {0}".format(published))
                break
            try:
                text, outcome = read_one(client, link)
            except (FetchError, OSError, ValueError) as exc:
                gaps.append("{0} not read ({1})".format(link, getattr(exc, "cause", exc)))
                continue
            have.add("tra:" + link)
            read += 1
            ours += store(conn, link, title_of(title, outcome), published, text, now)
            if read % 50 == 0:
                conn.commit()
                print("  ...{0} read, {1} on our ground (at {2})".format(read, ours, published), flush=True)
        conn.commit()
        if older == len(rows) or (gaps and gaps[-1].startswith("time budget")):
            break
        start += len(rows)
        if start >= total:
            break
    print("teacher misconduct outcomes since {0}: {1} read, {2} on our ground".format(since, read, ours))
    if gaps:
        db.record_gaps(conn, FEED, gaps)
    conn.commit()
    conn.close()
    return 3 if gaps and not args.gaps_ok else 0


if __name__ == "__main__":
    sys.exit(main())
