#!/usr/bin/env python3
"""Statements to Parliament on our issues, back to July 2024 -> statements
(26 October 2026), for the Statements and publications archive
(src/statements_page.py).

    python3 tools/pull_statements.py                 # since the newest stored, less three weeks
    python3 tools/pull_statements.py --if-empty      # the deploy: only if the table is empty
    python3 tools/pull_statements.py --since 2024-07-01 --no-oral

The weekly pull (run_weekly.py) keeps only the week just ended in items, so
the store had six statements. This fills the history:

  * WRITTEN MINISTERIAL STATEMENTS from the UK Parliament Written Statements
    API (questions-statements-api.parliament.uk/api/writtenstatements/
    statements, keyless; the host has no robots.txt, answering 404). The list
    is read a month at a time; its text is cut at about 255 characters, so
    each statement is read in full (statements/<id>) before the taxonomy
    (config/taxonomy.yaml, config/watchlist.yaml, src/filter.py) is asked.
    The same statement made in both Houses is two rows, linked; the page
    shows it once with both Houses.
  * ORAL STATEMENTS AND URGENT QUESTIONS from the Hansard API
    (hansard-api.parliament.uk, keyless; no robots.txt either), as
    src/ingest/oral.py reads them: the sitting days come from the month's
    calendar, the Commons section tree tags each statement and UQ
    (hs_2cStatement, hs_2cUrgentQuestion), and each is read for its opener
    and the minister's first contribution, which the taxonomy is asked of.
    The Lords tree carries no tags, so reading every Lords item since 2024
    would be thousands of calls: a Lords item is read only when its title
    matches the taxonomy or is the title of a Commons statement kept here
    (the Lords repeat of it). A Lords-only oral statement whose title says
    nothing on our issues is therefore not collected.

Kept: whatever filter_item matches (tier 1 or 2, or a watchlist entity),
with its areas, terms and tier, and the passage that matched as the
excerpt. Nothing is scored or summarised: no AI, no paid API.

Devolved government statements (Scottish Government, Welsh Government,
Northern Ireland Executive) are not collected by this tool, and the store
has none: the page's footer says so.

Archive: the monthly list pages and section trees go to data/raw as every
pull's do; the per-statement reads (some 4,000 on a first run) are not
archived, as backfill_pq_text does for questions.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.ingest import oral  # noqa: E402
from src.ingest.wms import WMS_API  # noqa: E402

START = datetime.date(2024, 7, 1)        # the 2024 Parliament first met on 9 July
OVERLAP = 21                             # days re-read before the newest stored statement
TAKE = 100
WORKERS = 4                              # HttpClient caps each host at four at once
PUBLIC_WMS = "https://questions-statements.parliament.uk/written-statements/detail/{0}/{1}"
_TAG = re.compile(r"<[^>]+>")


def clean(html_text):
    return " ".join(_TAG.sub(" ", html_text or "").replace("&nbsp;", " ").split())


def excerpt_for(tax, wl, title, text, cap=320):
    """The passage that matched (src/filter.aggregate_passages), else the opening."""
    _areas, _terms, best = filt.aggregate_passages(filt.match_passages(tax, wl, text or "", title=None), max_excerpt=cap)
    if best:
        return best
    text = " ".join((text or "").split())
    return text if len(text) <= cap else text[:cap].rsplit(" ", 1)[0] + "..."


def months(start, end):
    d = start.replace(day=1)
    while d <= end:
        nxt = (d.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)
        yield max(d, start), min(nxt - datetime.timedelta(days=1), end)
        d = nxt


def save(conn, row, today):
    conn.execute(
        "INSERT INTO statements (id, kind, house, made, title, department, minister, uin, url, excerpt, areas, "
        "matched_terms, tier, linked, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(id) DO UPDATE SET kind=excluded.kind, house=excluded.house, made=excluded.made, title=excluded.title, "
        "department=excluded.department, minister=excluded.minister, uin=excluded.uin, url=excluded.url, "
        "excerpt=excluded.excerpt, areas=excluded.areas, matched_terms=excluded.matched_terms, tier=excluded.tier, "
        "linked=excluded.linked, last_seen=excluded.last_seen",
        (row["id"], row["kind"], row.get("house"), row["made"], row["title"], row.get("department"), row.get("minister"),
         row.get("uin"), row.get("url"), row.get("excerpt"), json.dumps(row.get("areas") or []),
         json.dumps(row.get("terms") or []), row.get("tier"), json.dumps(row.get("linked") or []), today, today))


# ------------------------------------------------------------------ written

def written(client, conn, tax, wl, since, until, today, log=print):
    listed, failed = [], 0
    for a, b in months(since, until):
        skip = 0
        while True:
            url = "{0}?madeWhenFrom={1}&madeWhenTo={2}&take={3}&skip={4}".format(WMS_API, a, b, TAKE, skip)
            try:
                payload = client.get_json(url, "wms", "statements-{0}-s{1}".format(a, skip))
            except FetchError as exc:
                log("  [gap] written statements {0}..{1} from {2}: {3}".format(a, b, skip, exc))
                failed += 1
                break
            rows = payload.get("results") or []
            listed.extend((r.get("value") or r) for r in rows)
            skip += len(rows)
            if not rows or skip >= (payload.get("totalResults") or 0):
                break
        if a.month == 12 or b == until:
            log("  written statements listed to {0}: {1}".format(b, len(listed)))

    def full(v):
        try:
            got = client.get_json("{0}/{1}?expandMember=true".format(WMS_API, v["id"]), "wms",
                                  "statement-{0}".format(v["id"]), archive=False)
            return v, (got.get("value") or got), None
        except FetchError as exc:
            return v, None, exc

    kept = 0
    with concurrent.futures.ThreadPoolExecutor(WORKERS) as pool:
        for v, detail, exc in pool.map(full, listed):
            if exc is not None:
                log("  [gap] written statement {0}: {1}; matched on the list's shortened text".format(v.get("id"), exc))
                failed += 1
            d = detail or v
            title = d.get("title") or ""
            text = clean(d.get("text"))
            r = filt.filter_item(tax, wl, title, text)
            if not r.matched():
                continue
            made = (d.get("dateMade") or "")[:10]
            member = (d.get("member") or {}).get("name")
            role = d.get("memberRole")
            save(conn, {
                "id": "wms:{0}".format(d["id"]), "kind": "written", "house": d.get("house"), "made": made, "title": title,
                "department": d.get("answeringBodyName"),
                "minister": ("{0} ({1})".format(role, member) if role and member else role or member),
                "uin": d.get("uin"), "url": PUBLIC_WMS.format(made, d.get("uin")) if made and d.get("uin") else None,
                "excerpt": excerpt_for(tax, wl, title, text), "areas": r.issue_areas,
                "terms": r.matched_terms + r.watchlist_hits, "tier": r.tier,
                "linked": ["wms:{0}".format(x.get("linkedStatementId")) for x in (d.get("linkedStatements") or [])
                           if x.get("linkedStatementId")]}, today)
            kept += 1
            if kept % 25 == 0:
                conn.commit()           # the live store is shared: never hold its write lock for the whole run
    conn.commit()
    log("written statements: {0} listed {1}..{2}, {3} on our issues; {4} gap(s)".format(len(listed), since, until, kept, failed))
    return kept, failed


# ------------------------------------------------------------------ oral

def sitting_days(client, house, since, until, log=print):
    days, failed = [], 0
    for a, _b in months(since, until):
        try:
            got = client.get_json("{0}/overview/calendar.json?year={1}&month={2}&house={3}".format(
                oral.API, a.year, a.month, house), "hansard", "calendar-{0}-{1}-{2:02d}".format(house, a.year, a.month))
        except FetchError as exc:
            log("  [gap] Hansard calendar {0} {1}-{2:02d}: {3}".format(house, a.year, a.month, exc))
            failed += 1
            continue
        for x in got or []:
            d = datetime.date.fromisoformat(str(x.get("ItemDate"))[:10])
            if since <= d <= until:
                days.append(d)
    return sorted(set(days)), failed


def minister_text(payload):
    """The first ministerial contribution in full, for the taxonomy (src/ingest/oral
    keeps 700 characters of it for display)."""
    for i in payload.get("Items") or []:
        who = i.get("AttributedTo") or ""
        if i.get("ItemType") == "Contribution" and who and oral._MINISTER.search(who):
            return clean(i.get("Value"))
    return ""


def _tree(client, house, day):
    return client.get_json("{0}/overview/sectiontrees.json?section=Debate&date={1}&house={2}".format(
        oral.API, day.isoformat(), house), "hansard", "tree-{0}-{1}-Debate".format(house, day.isoformat()))


def _debate(client, ext):
    return client.get_json("{0}/debates/debate/{1}.json".format(oral.API, ext), "hansard", "debate-{0}".format(ext),
                           archive=False)


def oral_kept(tax, wl, item, payload, departments):
    full = minister_text(payload)
    r = filt.filter_item(tax, wl, item.title or "", item.opener_text or "", full)
    if not r.matched():
        return None
    who = item.minister_name or item.opener_name
    role = re.sub(r"\s*\([^)]*\)\s*$", "", who or "").strip()
    role = re.sub(r"^The\s+", "", role)
    return {
        "id": "oral:{0}".format(item.ext_id), "kind": "urgent" if item.kind in ("Urgent Question", "Private Notice Question") else "oral",
        "house": item.house, "made": item.date.isoformat(), "title": (item.title or "").strip(),
        "department": departments.get(role.lower()), "minister": who, "url": item.url,
        "excerpt": excerpt_for(tax, wl, item.title, full or item.minister_text or item.opener_text),
        "areas": r.issue_areas, "terms": r.matched_terms + r.watchlist_hits, "tier": r.tier}


def role_departments(conn):
    """{minister's role, lower case, no leading 'The': department} from the written
    statements stored, so an oral statement by the same office carries the
    department its written statements give. A role with two departments is left out."""
    seen = {}
    for minister, dept in conn.execute("SELECT minister, department FROM statements WHERE kind = 'written' AND department IS NOT NULL"):
        role = re.sub(r"\s*\([^)]*\)\s*$", "", minister or "").strip()
        role = re.sub(r"^The\s+", "", role).lower()
        if role:
            seen.setdefault(role, set()).add(dept)
    return {k: next(iter(v)) for k, v in seen.items() if len(v) == 1}


def spoken(client, conn, tax, wl, since, until, today, log=print):
    departments = role_departments(conn)
    kept, failed, seen = 0, 0, 0
    commons_titles = {t.strip().lower() for (t,) in conn.execute(
        "SELECT title FROM statements WHERE kind IN ('oral', 'urgent') AND house = 'Commons'")}

    def commons_day(day):
        out, gaps = [], []
        try:
            tree = _tree(client, "Commons", day)
        except FetchError as exc:
            return out, ["Commons {0}: {1}".format(day, exc)]
        for title, tag, ext in oral.sections(tree):
            try:
                payload = _debate(client, ext)
            except FetchError as exc:
                gaps.append("Commons {0} {1!r}: {2}".format(day, title, exc))
                continue
            out.append((oral.parse_debate(payload, "Commons", day, title, tag, ext), payload))
        return out, gaps

    def lords_day(day, titles):
        out, gaps = [], []
        try:
            tree = _tree(client, "Lords", day)
        except FetchError as exc:
            return out, ["Lords {0}: {1}".format(day, exc)]
        for title, _tag, ext in oral.lords_sections(tree):
            t = (title or "").strip()
            if t.lower() not in titles and not filt.filter_item(tax, wl, t).matched():
                continue
            try:
                payload = _debate(client, ext)
            except FetchError as exc:
                gaps.append("Lords {0} {1!r}: {2}".format(day, title, exc))
                continue
            kind = oral.classify_lords(payload)
            if kind:
                out.append((oral.parse_debate(payload, "Lords", day, title, kind, ext), payload))
        return out, gaps

    for house in ("Commons", "Lords"):
        days, f = sitting_days(client, house, since, until, log=log)
        failed += f
        with concurrent.futures.ThreadPoolExecutor(WORKERS) as pool:
            jobs = (pool.map(commons_day, days) if house == "Commons"
                    else pool.map(lambda d: lords_day(d, set(commons_titles)), days))
            for got, gaps in jobs:
                for g in gaps:
                    log("  [gap] Hansard " + g)
                failed += len(gaps)
                for item, payload in got:
                    seen += 1
                    row = oral_kept(tax, wl, item, payload, departments)
                    if row:
                        save(conn, row, today)
                        conn.commit()
                        kept += 1
                        if house == "Commons":
                            commons_titles.add(row["title"].lower())
        conn.commit()
    log("oral statements and urgent questions: {0} read {1}..{2}, {3} on our issues; {4} gap(s)".format(
        seen, since, until, kept, failed))
    return kept, failed


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--since", help="YYYY-MM-DD (default: the newest stored less three weeks; 1 July 2024 when empty)")
    ap.add_argument("--if-empty", action="store_true", help="do nothing if the table already has statements")
    ap.add_argument("--no-oral", action="store_true")
    ap.add_argument("--no-written", action="store_true")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    if args.if_empty and conn.execute("SELECT 1 FROM statements LIMIT 1").fetchone():
        print("statements: the store has them; nothing pulled (--if-empty)")
        return 0
    today = datetime.date.today()
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))

    def since_for(kinds):
        if args.since:
            return datetime.date.fromisoformat(args.since)
        got = conn.execute("SELECT MAX(made) FROM statements WHERE kind IN ({0})".format(
            ",".join("?" * len(kinds))), kinds).fetchone()[0]
        return max(START, datetime.date.fromisoformat(got) - datetime.timedelta(days=OVERLAP)) if got else START

    failed = 0
    if not args.no_written:
        failed += written(client, conn, tax, wl, since_for(("written",)), today, today.isoformat())[1]
    if not args.no_oral:
        failed += spoken(client, conn, tax, wl, since_for(("oral", "urgent")), today, today.isoformat())[1]
    total = conn.execute("SELECT kind, COUNT(*) FROM statements GROUP BY kind").fetchall()
    print("statements stored: " + ", ".join("{0} {1}".format(n, k) for k, n in total))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
