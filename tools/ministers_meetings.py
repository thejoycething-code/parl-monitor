"""Ministers' meetings with groups on our issues -> ministerial_meetings (G2;
22 November 2026).

    python3 tools/ministers_meetings.py [--db PATH] [--today YYYY-MM-DD]

Every department publishes, each quarter, "ministers' gifts, hospitality,
travel and meetings" on GOV.UK as a transparency release with CSV
attachments; the meetings file lists minister, date, organisation and
purpose. Read through GOV.UK's documented APIs (the Search API for the
releases, the Content API for their attachments; www.gov.uk answered GitHub's
runners on 22 November 2026, probe-hosts.yml runs 79 to 81: the query ranks
DCMS, DWP, DSIT, DfT, MHCLG, NIO and Home Office releases first, and the Mini reads it
every week for tools/govuk_docs.py), with the robots guard.

A meeting is kept when its organisation or purpose names a group on our
issues (src/issue_orgs: ours or the other side) or its purpose is on our
ground (the English taxonomy, tier 1 or a watchlist name). Each release is
read once (ministerial_meeting_docs); a release that changes is read again.
New meetings with the other side put one line on the Today page.

Run by the Sunday pull. A failure is a gap, never fatal to the pull.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import io
import json
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt, issue_orgs, robots_guard  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "ministers_meetings"
SEARCH = "https://www.gov.uk/api/search.json"
CONTENT = "https://www.gov.uk/api/content{0}"
TITLE = re.compile(r"minist\w*\b.*\bmeetings", re.I)
FIRST_RUN_DAYS = 400          # a year of quarterly releases, published a quarter or more late
SINCE_DAYS = 60
MAX_DOCS = 120

MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep",
                                       "oct", "nov", "dec"], 1)}


def search_url(since, start=0, count=100):
    q = [("q", "ministers gifts hospitality travel meetings"),
         ("filter_content_store_document_type", "transparency"),
         ("filter_public_timestamp", "from:" + since),
         ("count", str(count)), ("start", str(start)),          # by relevance: an order hides the query
         ("fields", "link"), ("fields", "title"), ("fields", "public_timestamp"), ("fields", "organisations")]
    return SEARCH + "?" + urllib.parse.urlencode(q)


def parse_search(payload):
    out = []
    for r in payload.get("results") or []:
        link, title = r.get("link") or "", (r.get("title") or "").strip()
        if not link.startswith("/") or not TITLE.search(title):
            continue
        orgs = [o.get("title") for o in (r.get("organisations") or []) if isinstance(o, dict) and o.get("title")]
        out.append({"path": link, "title": title, "published": (r.get("public_timestamp") or "")[:10],
                    "department": "; ".join(orgs)})
    return out, payload.get("total") or 0


def meeting_files(payload):
    """The CSV attachments of a release that hold meetings (or its only CSV)."""
    d = payload.get("details") or {}
    atts = [a for a in (d.get("attachments") or []) if isinstance(a, dict)]
    csvs = [a for a in atts if "csv" in (a.get("content_type") or "").lower()
            or (a.get("url") or "").lower().endswith(".csv")]
    named = [a for a in csvs if re.search(r"meeting", (a.get("title") or "") + " " + (a.get("filename") or a.get("url") or ""), re.I)]
    picked = named or (csvs if len(csvs) == 1 else [])
    return [a.get("url") for a in picked if a.get("url")]


def _col(header, *words):
    for i, h in enumerate(header):
        low = h.lower()
        if any(w in low for w in words):
            return i
    return None


def iso_date(text):
    t = (text or "").strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", t)
    if m:
        return m.group(0)
    m = re.match(r"^(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})$", t)
    if m:
        y = int(m.group(3)) + (2000 if len(m.group(3)) == 2 else 0)
        try:
            return datetime.date(y, int(m.group(2)), int(m.group(1))).isoformat()
        except ValueError:
            return None
    m = re.match(r"^(\d{1,2})\s+([A-Za-z]{3})[a-z]*\.?\s+(\d{4})$", t)
    if m and m.group(2).lower() in MONTHS:
        try:
            return datetime.date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1))).isoformat()
        except ValueError:
            return None
    m = re.match(r"^([A-Za-z]{3})[a-z]*\s+(\d{4})$", t)                   # "May 2026": month only
    if m and m.group(1).lower() in MONTHS:
        return "{0}-{1:02d}".format(m.group(2), MONTHS[m.group(1).lower()])
    return None


def parse_meetings(text):
    """CSV text -> [{minister, date, organisation, purpose}]. Departments differ:
    the header is found by its columns, wherever it sits, and a blank minister
    cell carries the one above (several files list a minister once)."""
    rows = list(csv.reader(io.StringIO(text.lstrip("﻿"))))
    head_at = None
    for i, r in enumerate(rows[:15]):
        low = " ".join(r).lower()
        if "organisation" in low or ("purpose" in low and "minister" in low):
            head_at = i
            break
    if head_at is None:
        return []
    header = rows[head_at]
    c_min = _col(header, "minister")
    c_date = _col(header, "date")
    c_org = _col(header, "organisation", "individual", "name of")
    c_pur = _col(header, "purpose")
    if c_org is None:
        return []
    out, minister = [], ""
    for r in rows[head_at + 1:]:
        cell = lambda c: (r[c].strip() if c is not None and c < len(r) else "")  # noqa: E731
        if not any(x.strip() for x in r):
            continue
        minister = cell(c_min) or minister
        org = cell(c_org)
        if not org or org.lower() in ("nil return", "nil", "none"):
            continue
        out.append({"minister": minister, "date": iso_date(cell(c_date)), "organisation": org,
                    "purpose": cell(c_pur)})
    return out


def keep(row, orgs, tax, wl):
    """(groups, areas) when the meeting is ours to show, else None."""
    groups = issue_orgs.match(row["organisation"] + " | " + row["purpose"], orgs)
    r = filt.filter_item(tax, wl, row["purpose"], title="") if row["purpose"] and tax else None
    on_ground = bool(r and r.matched() and (r.tier == 1 or r.watchlist_hits))
    if not groups and not on_ground:
        return None
    return groups, sorted(getattr(r, "issue_areas", None) or []) if on_ground else []


def store(conn, doc, url, rows, orgs, tax, wl, today):
    conn.execute("DELETE FROM ministerial_meetings WHERE doc_path = ?", (doc["path"],))
    kept = []
    for n, row in enumerate(rows):
        got = keep(row, orgs, tax, wl)
        if not got:
            continue
        groups, areas = got
        conn.execute(
            "INSERT OR REPLACE INTO ministerial_meetings (doc_path, n, department, minister, date, organisation, "
            "purpose, groups, areas, url, first_seen) VALUES (?,?,?,?,?,?,?,?,?,?, COALESCE("
            "(SELECT first_seen FROM ministerial_meeting_seen WHERE key = ?), ?))",
            (doc["path"], n, doc["department"], row["minister"], row["date"], row["organisation"], row["purpose"],
             json.dumps(groups), json.dumps(areas), "https://www.gov.uk" + doc["path"],
             seen_key(doc, row), today.isoformat()))
        conn.execute("INSERT OR IGNORE INTO ministerial_meeting_seen (key, first_seen) VALUES (?, ?)",
                     (seen_key(doc, row), today.isoformat()))
        kept.append((row, groups))
    conn.execute("INSERT OR REPLACE INTO ministerial_meeting_docs (path, title, department, published, files, read_on, rows) "
                 "VALUES (?,?,?,?,?,?,?)", (doc["path"], doc["title"], doc["department"], doc["published"],
                                             url, today.isoformat(), len(rows)))
    return kept


def seen_key(doc, row):
    return "|".join([doc["department"], row["minister"], row["date"] or "", row["organisation"]]).lower()


def run(client, conn, today, orgs=None, tax=None, wl=None, log=print):
    orgs = issue_orgs.load() if orgs is None else orgs
    have = {p: pub for p, pub in conn.execute("SELECT path, published FROM ministerial_meeting_docs")}
    since = (today - datetime.timedelta(days=SINCE_DAYS if have else FIRST_RUN_DAYS)).isoformat()
    gaps, docs, start = [], [], 0
    while len(docs) < MAX_DOCS:
        try:
            payload = client.get_json(search_url(since, start), FEED, "search-{0}".format(start))
        except FetchError as exc:
            gaps.append("GOV.UK search failed: {0}".format(str(exc)[:160]))
            break
        found, total = parse_search(payload)
        docs.extend(found)
        start += 100
        if start >= total or not found:                  # relevance order: past the releases, stop
            break
    new_other = []
    for doc in docs[:MAX_DOCS]:
        if have.get(doc["path"]) == doc["published"]:
            continue
        try:
            files = meeting_files(client.get_json(CONTENT.format(doc["path"]), FEED, "content-" + doc["path"].rsplit("/", 1)[-1][:60]))
        except FetchError as exc:
            gaps.append("{0}: {1}".format(doc["path"], str(exc)[:120]))
            continue
        rows = []
        for url in files:
            try:
                rows.extend(parse_meetings(client.get_text(url, FEED, "csv-" + url.rsplit("/", 1)[-1][:60])))
            except FetchError as exc:
                gaps.append("{0}: {1}".format(url, str(exc)[:120]))
        before = {k for (k,) in conn.execute("SELECT key FROM ministerial_meeting_seen")}
        for row, groups in store(conn, doc, " ".join(files), rows, orgs, tax, wl, today):
            if any(side == "other" for _n, side in groups) and seen_key(doc, row) not in before:
                new_other.append((doc, row, groups))
        conn.commit()
    if new_other and have:                                  # the first run is a backfill: no Today lines
        try:
            from src import today_feed
            names = sorted({n for _d, _r, g in new_other for n, s in g if s == "other"})
            today_feed.add("*Ministers met the other side*: {0} meeting{1} with {2}. {3}/meetings.html".format(
                len(new_other), "" if len(new_other) == 1 else "s", ", ".join(names), SITE), source="ministers_meetings")
        except Exception as exc:                            # noqa: BLE001
            log("  [gap] today line: {0}".format(exc))
    for g in gaps:
        log("  [gap] {0}: {1}".format(FEED, g))
    log("ministers_meetings: {0} release(s) found, {1} new meeting(s) with the other side, {2} gap(s)".format(
        len(docs), len(new_other), len(gaps)))
    return gaps


SITE = "https://parliamentary-monitor.vercel.app"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--today", help="YYYY-MM-DD (tests and replays)")
    args = ap.parse_args(argv)
    today = datetime.date.fromisoformat(args.today) if args.today else datetime.date.today()
    conn = db.init_db(db.connect(args.db))
    client = robots_guard.guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), FEED)
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    try:
        gaps = run(client, conn, today, tax=tax, wl=wl)
    except Exception as exc:                                # noqa: BLE001
        print("  [gap] {0}: failed: {1}".format(FEED, str(exc)[:200]))
        return 1
    return 1 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
