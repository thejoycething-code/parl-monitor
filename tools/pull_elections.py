#!/usr/bin/env python3
"""Elections to come and council by-election results -> upcoming_elections,
council_byelections, council_elections_due (26 October 2026, for the
Elections page, src/elections_page.py).

    python3 tools/pull_elections.py                # every source
    python3 tools/pull_elections.py --if-empty     # the deploy: only if the store has none yet
    python3 tools/pull_elections.py --db PATH      # another store

Sources, all free and open, robots.txt asked at run time (src/robots_guard):

  * Democracy Club's Every Election API
    (elections.democracyclub.org.uk/api/elections/?future=1): every election
    with a poll date to come, ballot by ballot (Westminster, devolved, mayoral,
    PCC and council, by-elections included). Its robots.txt allows /api/ but
    for the /api/*/geo endpoints, which are never called. Democracy Club's
    candidates site disallows all crawling and is not used.
  * Open Council Data UK (opencouncildata.co.uk, CC BY-SA 4.0, no robots.txt):
    byelections.php (vacancies to come, with the party defending each),
    changesC.php?y=<year> (its by-election archive: from and to party, one
    page per municipal year from May) and elections.php (councils voting next
    May: seats ending, cycle and its notes).

Every table is a snapshot of what the source says now: upcoming_elections and
the upcoming by-elections are replaced whole, each archive year and the
elections page are replaced by page. A source that fails leaves its rows as
they were and the run exits 1. Nothing is inferred: a by-election is a gain
only where Open Council Data's from and to parties differ.
"""

from __future__ import annotations

import argparse
import datetime
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "elections"
EE = "https://elections.democracyclub.org.uk/api/elections/?future=1&limit=100"
EE_PAGE = "https://elections.democracyclub.org.uk/elections/{0}/"
OCD = "https://www.opencouncildata.co.uk/"
OCD_UPCOMING = OCD + "byelections.php"
OCD_ARCHIVE = OCD + "changesC.php?y={0}"
OCD_DUE = OCD + "elections.php"
FIRST_ARCHIVE_YEAR = 2024        # the 2024 general election onwards
MONTHS = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}


def _text(fragment):
    fragment = re.sub(r"<br\s*/?>", "; ", fragment or "")
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", fragment)).split())


def _int(value):
    digits = re.sub(r"[^\d]", "", value or "")
    return int(digits) if digits else None


def ocd_date(text):
    """'24 Oct 26' -> '2026-10-24'; '' or anything else -> None."""
    m = re.match(r"(\d{1,2}) ([A-Za-z]{3}) (\d{2,4})$", (text or "").strip())
    if not m or m.group(2).lower() not in MONTHS:
        return None
    year = int(m.group(3))
    year = year + 2000 if year < 100 else year
    try:
        return datetime.date(year, MONTHS[m.group(2).lower()], int(m.group(1))).isoformat()
    except ValueError:
        return None


def table_rows(page):
    """The first <tbody> of an Open Council Data page -> [[(text, title), ...] per row].
    Its rows are not always opened with <tr>, so rows are split on </tr>."""
    start, end = page.find("<tbody>"), page.find("</tbody>")
    if start < 0 or end < 0:
        return []
    out = []
    for chunk in page[start:end].split("</tr>"):
        cells = []
        for m in re.finditer(r"<td([^>]*)>(.*?)</td>", chunk, re.S):
            title = re.search(r'title="([^"]*)"', m.group(1))
            cells.append((_text(m.group(2)), html.unescape(title.group(1)) if title else ""))
        if cells:
            out.append(cells)
    return out


# -- Democracy Club ------------------------------------------------------------

def ee_rows(results, seen):
    """Every Election records -> upcoming_elections rows (ballots and organisation
    groups; the all-UK 'election' groups only list their children)."""
    out = []
    for r in results:
        level = r.get("identifier_type")
        if level not in ("ballot", "organisation") or r.get("deleted"):
            continue
        org = r.get("organisation") or {}
        div = r.get("division") or {}
        eid = r["election_id"]
        out.append({
            "election_id": eid, "poll_date": r.get("poll_open_date"),
            "kind": (r.get("election_type") or {}).get("election_type") or eid.split(".")[0],
            "level": level, "title": r.get("election_title"),
            "organisation": org.get("common_name") or org.get("official_name"),
            "org_slug": org.get("slug"), "org_type": org.get("organisation_subtype") or org.get("organisation_type"),
            "division": div.get("name"), "division_code": (div.get("official_identifier") or "").replace("gss:", "") or None,
            "seats": r.get("seats_contested"), "seats_total": div.get("seats_total"),
            "by_election": 1 if ".by." in eid else 0, "cancelled": 1 if r.get("cancelled") else 0,
            "reason": r.get("cancellation_reason") or r.get("by_election_reason") or None,
            "url": EE_PAGE.format(eid), "seen": seen,
        })
    return out


def pull_ee(client, conn, seen, log=print):
    url, results, pages = EE, [], 0
    while url:
        if "/geo" in url:                     # robots.txt: never the geo endpoints
            break
        got = client.get_json(url, FEED, "ee-future-%d" % pages, archive=False)
        results += got.get("results") or []
        url, pages = got.get("next"), pages + 1
        if pages > 200:
            break
    rows = ee_rows(results, seen)
    with conn:
        conn.execute("DELETE FROM upcoming_elections")
        conn.executemany("INSERT OR REPLACE INTO upcoming_elections (election_id, poll_date, kind, level, title, organisation, org_slug, "
                         "org_type, division, division_code, seats, seats_total, by_election, cancelled, reason, url, seen) VALUES "
                         "(:election_id, :poll_date, :kind, :level, :title, :organisation, :org_slug, :org_type, :division, "
                         ":division_code, :seats, :seats_total, :by_election, :cancelled, :reason, :url, :seen)", rows)
    log("upcoming_elections: {0} ballots and groups ({1} by-elections) from Democracy Club, {2} page(s)".format(
        len(rows), sum(r["by_election"] for r in rows if r["level"] == "ballot"), pages))
    return len(rows)


# -- Open Council Data ---------------------------------------------------------

def upcoming_rows(page, seen):
    """byelections.php: Date, Council, Ward, Control, Defending (its title is the party)."""
    out = []
    for cells in table_rows(page):
        if len(cells) < 5 or not cells[1][0] or not cells[2][0]:
            continue
        out.append({"status": "upcoming", "poll_date": ocd_date(cells[0][0]), "council": cells[1][0], "ward": cells[2][0],
                    "defending": cells[4][1] or cells[4][0] or None, "winner": None, "result": None,
                    "control": cells[3][0] or None, "url": OCD_UPCOMING, "seen": seen})
    return out


def archive_rows(page, url, seen):
    """changesC.php: Date, Council, Ward, From, To. A gain where From and To differ."""
    out = []
    for cells in table_rows(page):
        if len(cells) < 5:
            continue
        when = ocd_date(cells[0][0])
        if not when or not cells[1][0] or not cells[2][0]:
            continue
        frm, to = cells[3][0] or None, cells[4][0] or None
        out.append({"status": "result", "poll_date": when, "council": cells[1][0], "ward": cells[2][0],
                    "defending": frm, "winner": to, "result": ("hold" if frm == to else "gain") if frm and to else None,
                    "control": None, "url": url, "seen": seen})
    return out


def due_rows(page, seen):
    """elections.php: Council, Model, Cycle, Seats ending <year>, Total seats, Control, note.
    The year is the page's own heading ('Elections Scheduled for 6th May 2027')."""
    m = re.search(r"Elections Scheduled for \d{1,2}\w{0,2} \w+ (\d{4})", _text(page))
    year = int(m.group(1)) if m else None
    head = re.search(r"Seats Ending (\d{4})", page)
    year = year or (int(head.group(1)) if head else None)
    if not year:
        return None, []
    out = []
    for cells in table_rows(page):
        if len(cells) < 6 or not cells[0][0]:
            continue
        out.append({"year": year, "council": cells[0][0], "model": cells[1][0] or "", "cycle": cells[2][0] or None,
                    "seats_up": _int(cells[3][0]), "total": _int(cells[4][0]), "control": cells[5][0] or None,
                    "note": (cells[6][0] if len(cells) > 6 else "") or None, "url": OCD_DUE, "seen": seen})
    # The page's note above the table, kept whole, and the single-authority
    # mayors it names ("Single authority Mayors will be elected in: A, B and C").
    lead = page[:page.find("<table")] if "<table" in page else ""
    lead = lead[lead.rfind("</style>") + 8:] if "</style>" in lead else lead
    text = _text(re.sub(r"<(script|style)\b.*?</\1>", "", lead, flags=re.S))
    m = re.search(r"(Elections Scheduled for .*)$", text)
    if m and len(m.group(1)) < 2000:
        out.append({"year": year, "council": "", "model": "Note", "cycle": None, "seats_up": None, "total": None,
                    "control": None, "note": m.group(1), "url": OCD_DUE, "seen": seen})
    mayors = re.search(r"Single authority Mayors will be elected in:\s*([^.;]*?)(?:\s*$|\.|;)", text)
    if mayors:
        for name in re.split(r",\s*|\s+and\s+", mayors.group(1).strip()):
            if name.strip():
                out.append({"year": year, "council": name.strip(), "model": "Mayor", "cycle": "Mayoral", "seats_up": 1,
                            "total": None, "control": None, "note": "Single-authority mayor", "url": OCD_DUE, "seen": seen})
    return year, out


def _insert_byelections(conn, rows):
    conn.executemany("INSERT INTO council_byelections (status, poll_date, council, ward, defending, winner, result, control, url, seen) "
                     "VALUES (:status, :poll_date, :council, :ward, :defending, :winner, :result, :control, :url, :seen)", rows)


def pull_ocd(client, conn, seen, years, log=print):
    gaps = 0
    try:
        rows = upcoming_rows(client.get_text(OCD_UPCOMING, FEED, "ocd-byelections", archive=False), seen)
        with conn:
            conn.execute("DELETE FROM council_byelections WHERE status = 'upcoming'")
            _insert_byelections(conn, rows)
        log("council_byelections: {0} to come ({1} dated) from Open Council Data".format(len(rows), sum(1 for r in rows if r["poll_date"])))
    except FetchError as exc:
        gaps += 1
        log("[gap] Open Council Data by-elections to come: {0}".format(exc))
    for year in years:
        url = OCD_ARCHIVE.format(year)
        try:
            rows = archive_rows(client.get_text(url, FEED, "ocd-changes-%d" % year, archive=False), url, seen)
        except FetchError as exc:
            gaps += 1
            log("[gap] Open Council Data by-election archive {0}: {1}".format(year, exc))
            continue
        with conn:
            conn.execute("DELETE FROM council_byelections WHERE status = 'result' AND url = ?", (url,))
            _insert_byelections(conn, rows)
        log("council_byelections: {0} results for {1}-{2} ({3} gains)".format(
            len(rows), year, str(year + 1)[2:], sum(1 for r in rows if r["result"] == "gain")))
    try:
        year, rows = due_rows(client.get_text(OCD_DUE, FEED, "ocd-elections", archive=False), seen)
        if year and rows:
            with conn:
                conn.execute("DELETE FROM council_elections_due WHERE year = ?", (year,))
                conn.executemany("INSERT OR REPLACE INTO council_elections_due (year, council, model, cycle, seats_up, total, control, "
                                 "note, url, seen) VALUES (:year, :council, :model, :cycle, :seats_up, :total, :control, :note, :url, :seen)", rows)
            log("council_elections_due: {0} councils for May {1} ({2} seats), {3} mayors".format(
                sum(1 for r in rows if r["model"] not in ("Mayor", "Note")), year,
                sum(r["seats_up"] or 0 for r in rows if r["model"] not in ("Mayor", "Note")), sum(1 for r in rows if r["model"] == "Mayor")))
        else:
            gaps += 1
            log("[gap] Open Council Data elections page: no year or no rows read; left as it was")
    except FetchError as exc:
        gaps += 1
        log("[gap] Open Council Data elections page: {0}".format(exc))
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--if-empty", action="store_true", help="do nothing if upcoming_elections already has rows (the deploy)")
    ap.add_argument("--from-year", type=int, default=FIRST_ARCHIVE_YEAR, help="first by-election archive year (municipal year from May)")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    if args.if_empty and conn.execute("SELECT 1 FROM upcoming_elections LIMIT 1").fetchone():
        print("upcoming_elections: already filled; nothing to do")
        return 0
    from src.robots_guard import GuardedClient
    client = GuardedClient(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=1.5), FEED)
    seen = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    today = datetime.date.today()
    municipal = today.year if today.month >= 5 else today.year - 1
    rc = 0
    try:
        pull_ee(client, conn, seen)
    except FetchError as exc:
        rc = 1
        print("[gap] Democracy Club Every Election: {0}".format(exc))
    if pull_ocd(client, conn, seen, range(args.from_year, municipal + 1)):
        rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
