#!/usr/bin/env python3
"""Australia's division results -> au_seat_results (29 October 2026: the
Australia Constituencies page and its seat pages, src/au_constituencies.py).

    python3 tools/pull_au_seat_results.py                     # the weekly step (jobs/au-weekly.sh)
    python3 tools/pull_au_seat_results.py --if-empty          # only when the store has none (jobs/deploy-tracker.sh)
    python3 tools/pull_au_seat_results.py --db PATH --budget-seconds N

Every run reads the AEC Tally Room's index (results.aec.gov.au; robots.txt
asked at run time through src/robots_guard, which allows everything this
reads: it disallows only some polling-place pages). Each event's results are
read ONCE (a final result does not change), newest first, under the budget:

  * a general election, 2004-2025: its page, its House downloads menu, and
    two CSVs, HouseFirstPrefsByCandidateByVoteTypeDownload (every candidate's
    first preferences in every division, with the AEC's swing) and
    HouseTcpByCandidateByVoteTypeDownload (the two-candidate-preferred count).
    2001 publishes no CSV and is not read.
  * a by-election from 2017: the division page the index links, whose
    first-preference and TCP tables are the same figures.
  * a by-election before 2017: its TCP-by-polling-place CSV, which says who
    was elected and for which party; its votes are ordinary votes only, so
    none are stored. Werriwa 2005 publishes no download; Higgins 2009's and
    Lyne 2008's menus list only their same-day twins' files: marked once.

About 75 requests the first time, 2.5 s apart, about three and a half
minutes; one a week after that, more only when the index lists a new event.
Rows are keyed on the division's name AT THAT ELECTION: a seat's history is
the same-name record (src/au_constituencies.py), as Canada's riding pages
before their transposition (#518).

A REFUSAL IS A GAP, NEVER A WORKAROUND: a refused or unreadable page is a
[gap] line and a gaps row (feed au-seat-results); what is stored stands and
the event is asked again next run. Exit 3 = stored what it could, with gaps;
0 = all read. No AI, no paid API, nothing posted. AEC data, CC BY 4.0.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import html as htmllib
import io
import os
import re
import sys
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import au_store, db, robots_guard  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "au-seat-results"
INDEX_URL = "https://results.aec.gov.au/"
PACE_S = 2.5
FIRST_CSV_YEAR = 2004


class Unreadable(ValueError):
    """A page or download that is not what was asked for."""


def fold(text):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).split())


def _plain(fragment):
    return " ".join(htmllib.unescape(re.sub(r"<[^>]+>", " ", fragment or "")).split())


def surname(s):
    """'GEORGANAS' -> 'Georganas', 'McBAIN' -> 'McBain'."""
    return re.sub(r"[A-Z]{2,}", lambda m: m.group(0)[0] + m.group(0)[1:].lower(), (s or "").strip())


def _num(text):
    try:
        return int(_plain(text).replace(",", ""))
    except ValueError:
        return None


def _float(text):
    try:
        return float(_plain(text).replace("+", ""))
    except ValueError:
        return None


# -- parsing ---------------------------------------------------------------------

_LINK = re.compile(r'<a[^>]+href="(\d{5})/([^"]+)"[^>]*>(.*?)</a>', re.S | re.I)


def parse_index(text):
    """[{event_id, kind, year, division, url}]: federal elections and House by-elections."""
    out, seen = [], set()
    for eid, path, label in _LINK.findall(text or ""):
        name = _plain(label)
        ge = re.match(r"^(\d{4}) federal election$", name, re.I)
        by = re.match(r"^(\d{4}) (.+?) by-election$", name, re.I)
        if not (ge or by) or eid in seen:
            continue
        seen.add(eid)
        out.append({"event_id": eid, "kind": "ge" if ge else "by", "year": int((ge or by).group(1)),
                    "division": by.group(2).strip() if by else None, "url": INDEX_URL + eid + "/" + path})
    if not any(e["kind"] == "ge" for e in out):
        raise Unreadable("no federal election in the Tally Room's index")
    return out


def find_link(text, pattern):
    for href in re.findall(r'href="([^"]+)"', text or "", re.I):
        if re.search(pattern, href, re.I):
            return htmllib.unescape(href)
    return None


def _csv_rows(text):
    lines = (text or "").lstrip("﻿").splitlines()
    if len(lines) < 2 or "," not in lines[1]:
        raise Unreadable("not an AEC CSV download")
    return list(csv.DictReader(io.StringIO("\n".join(lines[1:]))))


def parse_general(fp_text, tcp_text):
    """{(division, state): [candidate rows]} from a general election's two CSVs,
    each division's candidates by first preferences, the informal row left out."""
    tcp = {}
    for r in _csv_rows(tcp_text):
        tcp[(r.get("DivisionNm"), r.get("CandidateID"))] = _num(r.get("TotalVotes") or "")
    out = {}
    for r in _csv_rows(fp_text):
        if (r.get("CandidateID") or "") == "999" or (r.get("Surname") or "").lower() == "informal":
            continue
        div = (r.get("DivisionNm") or "").strip()
        if not div:
            continue
        out.setdefault((div, (r.get("StateAb") or "").strip()), []).append({
            "candidate": " ".join(x for x in ((r.get("GivenNm") or "").strip(), surname(r.get("Surname"))) if x),
            "party": (r.get("PartyNm") or "").strip() or None, "party_ab": (r.get("PartyAb") or "").strip() or None,
            "votes": _num(r.get("TotalVotes") or ""), "swing": _float(r.get("Swing") or ""),
            "elected": int((r.get("Elected") or "").strip().upper() == "Y"),
            "tcp_votes": tcp.get((r.get("DivisionNm"), r.get("CandidateID")))})
    if not out:
        raise Unreadable("no candidates in the first-preference download")
    return out


_CAP = re.compile(r"First preference count for the division of ([^(<]+?) \((\w+)\)", re.S)
_FP = re.compile(r'<td headers="fpCan">(.*?)</td>\s*<td headers="fpPty">(.*?)</td>\s*<td headers="fpVot"[^>]*>(.*?)</td>'
                 r'\s*<td headers="fpPct"[^>]*>(.*?)</td>\s*<td headers="fpSwg"[^>]*>(.*?)</td>\s*<td headers="fpSts">(.*?)</td>', re.S)
_TCP = re.compile(r'<td headers="tcpCnd">(.*?)</td><td headers="tcpPty">(.*?)</td><td headers="tcpVot"[^>]*>(.*?)</td>', re.S)


def _name(cell):
    sur, _, given = _plain(cell).partition(",")
    return " ".join(x for x in (given.strip(), surname(sur)) if x)


def parse_division_page(text):
    """{(division, state): [candidate rows]} from a by-election's division page."""
    m = _CAP.search(text or "")
    if not m:
        raise Unreadable("no first-preference table on the page")
    i = text.find("Two candidate preferred (TCP) for")
    tcp = {_name(c): _num(v) for c, _p, v in _TCP.findall(text[i:i + 8000])} if i >= 0 else {}
    rows = []
    end = text.find("</table>", m.end())
    for cand, party, votes, _pct, swing, status in _FP.findall(text[m.end():end if end > 0 else None]):
        if _plain(cand).lower().split(" ")[0] in ("formal", "informal", "total"):
            continue
        name = _name(cand)
        if not name.strip(". "):                  # a party's swing row with no candidate this time ('......')
            continue
        rows.append({"candidate": name, "party": _plain(party) or None, "party_ab": None, "votes": _num(votes),
                     "swing": _float(swing), "elected": int("elected" in _plain(status).lower()), "tcp_votes": tcp.get(name)})
    if not rows:
        raise Unreadable("no candidates in the first-preference table")
    return {(htmllib.unescape(m.group(1).strip()), m.group(2).strip()): rows}


def parse_tcp_pp(text, division):
    """{(division, state): [the two TCP candidates, elected flag, no votes]} from
    a by-election's TCP-by-polling-place download, the event's own division only."""
    out = {}
    for r in _csv_rows(text):
        if fold(r.get("DivisionNm")) != fold(division) or not r.get("CandidateID"):
            continue
        key = ((r.get("DivisionNm") or "").strip(), (r.get("StateAb") or "").strip())
        got = out.setdefault(key, {})
        row = got.setdefault(r["CandidateID"], {
            "candidate": " ".join(x for x in ((r.get("GivenNm") or "").strip(), surname(r.get("Surname"))) if x),
            "party": (r.get("PartyNm") or "").strip() or None, "party_ab": (r.get("PartyAb") or "").strip() or None,
            "votes": None, "swing": None, "elected": 0, "tcp_votes": None})
        row["elected"] = row["elected"] or int((r.get("Elected") or "").strip().upper() == "Y")
    return {k: list(v.values()) for k, v in out.items()}


# -- storing ---------------------------------------------------------------------

def store(conn, event, divisions, source, url, stamp):
    """Replace one event's rows: per division, candidates by votes (the
    elected first where there are none), shares and the TCP margin worked
    out from the AEC's counts."""
    conn.execute("DELETE FROM au_seat_results WHERE event_id = ?", (event["event_id"],))
    n = 0
    for (division, state), rows in divisions.items():
        if not any(r["elected"] for r in rows) and any(r["tcp_votes"] for r in rows):
            # The 2004 download leaves Elected blank: the TCP count's winner is the member elected.
            max(rows, key=lambda r: r["tcp_votes"] or 0)["elected"] = 1
        rows = sorted(rows, key=lambda r: (-(r["votes"] or 0), -r["elected"]))
        if not any(r["votes"] for r in rows):
            rows = sorted(rows, key=lambda r: -r["elected"])
        total = sum(r["votes"] or 0 for r in rows)
        tcp = sorted((r["tcp_votes"] for r in rows if r["tcp_votes"]), reverse=True)
        tcp_total = sum(tcp[:2])
        majority = tcp[0] - tcp[1] if len(tcp) >= 2 else None
        for pos, r in enumerate(rows, 1):
            n += 1
            conn.execute(
                "INSERT OR REPLACE INTO au_seat_results (event_id, kind, year, seat, state, position, candidate, party, "
                "party_ab, votes, share, swing, elected, tcp_votes, tcp_share, majority, total_votes, source, url, last_seen) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (event["event_id"], event["kind"], event["year"], division, state, pos, r["candidate"], r["party"],
                 r["party_ab"], r["votes"], round(100.0 * r["votes"] / total, 2) if r["votes"] is not None and total else None,
                 r["swing"], r["elected"], r["tcp_votes"],
                 round(100.0 * r["tcp_votes"] / tcp_total, 2) if r["tcp_votes"] and tcp_total else None,
                 majority if r["elected"] else None, total or None, source, url, stamp))
    conn.execute("INSERT OR REPLACE INTO au_seat_events (event_id, kind, year, division, url, source, rows, read_at) "
                 "VALUES (?,?,?,?,?,?,?,?)", (event["event_id"], event["kind"], event["year"], event.get("division"),
                                              event["url"], source, n, stamp))
    conn.commit()
    return n


def mark_none(conn, event, why, stamp):
    conn.execute("DELETE FROM au_seat_results WHERE event_id = ?", (event["event_id"],))
    conn.execute("INSERT OR REPLACE INTO au_seat_events (event_id, kind, year, division, url, source, rows, read_at) "
                 "VALUES (?,?,?,?,?,?,0,?)", (event["event_id"], event["kind"], event["year"], event.get("division"),
                                              event["url"], "none: " + why, stamp))
    conn.commit()


# -- the run ---------------------------------------------------------------------

def make_client():
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    client.set_host_throttle("results.aec.gov.au", PACE_S)
    return robots_guard.guard(client, FEED)


def _read(client, e):
    """(divisions, source, url) or (None, 'why', url) for an event the AEC publishes nothing for."""
    eid, url = e["event_id"], e["url"]
    if e["kind"] == "by" and "HouseDivisionPage-" in url:
        return parse_division_page(client.get_text(url, FEED, "by-" + eid)), "aec-division-page", url
    page = client.get_text(url, FEED, "event-" + eid)
    menu = find_link(page, r"HouseDownloadsMenu-\d+-csv\.htm$")
    if not menu:
        return None, "the Tally Room publishes no House download for this event", url
    menu_url = urllib.parse.urljoin(url, menu)
    listing = client.get_text(menu_url, FEED, "menu-" + eid)
    if e["kind"] == "ge":
        fp = find_link(listing, r"HouseFirstPrefsByCandidateByVoteTypeDownload-{0}\.csv$".format(eid))
        tcp = find_link(listing, r"HouseTcpByCandidateByVoteTypeDownload-{0}\.csv$".format(eid))
        if not (fp and tcp):
            return None, "the downloads menu lists no first-preference or TCP download", menu_url
        fp_url, tcp_url = urllib.parse.urljoin(menu_url, fp), urllib.parse.urljoin(menu_url, tcp)
        return parse_general(client.get_text(fp_url, FEED, "fp-" + eid),
                             client.get_text(tcp_url, FEED, "tcp-" + eid)), "aec-csv", fp_url
    link = find_link(listing, r"HouseTcpByCandidateByPollingPlaceDownload-{0}\.csv$".format(eid))
    if not link:
        return None, "the downloads menu lists only another event's files", menu_url
    csv_url = urllib.parse.urljoin(menu_url, link)
    got = parse_tcp_pp(client.get_text(csv_url, FEED, "tcppp-" + eid), e["division"])
    if not got:
        return None, "its download names no candidate in {0}".format(e["division"]), csv_url
    return got, "aec-tcp-polling-places", csv_url


def run(conn, client, stamp, budget=300.0, log=print, clock=time.monotonic):
    """Returns the gap details recorded (an empty list when all was read)."""
    gaps = []
    try:
        events = parse_index(client.get_text(INDEX_URL, FEED, "index"))
    except (FetchError, Unreadable) as exc:
        gaps.append("the Tally Room's index ({0}) unreadable: {1}; the results stored stand".format(INDEX_URL, str(exc)[:160]))
        events = []
    done = {r[0] for r in conn.execute("SELECT event_id FROM au_seat_events")}
    todo = sorted((e for e in events if e["event_id"] not in done and (e["kind"] == "by" or e["year"] >= FIRST_CSV_YEAR)),
                  key=lambda e: (e["year"], e["event_id"]), reverse=True)
    start, read, rows, left = clock(), 0, 0, 0
    for e in todo:
        if clock() - start > budget:
            left += 1
            continue
        try:
            got, source, url = _read(client, e)
        except (FetchError, Unreadable) as exc:
            gaps.append("event {0} ({1}) unreadable: {2}; asked again next run".format(e["event_id"], e["url"], str(exc)[:160]))
            continue
        if got is None:
            mark_none(conn, e, source, stamp)
            log("au-seat-results: event {0}: none: {1}".format(e["event_id"], source))
            continue
        rows += store(conn, e, got, source, url, stamp)
        read += 1
    log("au-seat-results: {0} event(s) in the index, {1} read this run ({2} row(s)){3}".format(
        len(events), read, rows, "; {0} left for next run (budget)".format(left) if left else ""))
    if gaps:
        db.record_gaps(conn, FEED, gaps, edition=stamp[:10])
        for g in gaps:
            log("  [gap] {0}: {1}".format(FEED, g))
    conn.commit()
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--budget-seconds", type=float, default=300.0)
    ap.add_argument("--if-empty", action="store_true", help="do nothing when the store already has results")
    args = ap.parse_args(argv)
    conn = au_store.ensure_schema(db.init_db(db.connect(args.db)))
    if args.if_empty and conn.execute("SELECT 1 FROM au_seat_results LIMIT 1").fetchone():
        print("au-seat-results: the store has results; nothing to do (--if-empty)")
        return 0
    stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    gaps = run(conn, make_client(), stamp, budget=args.budget_seconds)
    n = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
    print("  store: {0} event(s) read, {1} result row(s), {2} division(s) of the 2025 election".format(
        n("SELECT COUNT(*) FROM au_seat_events"), n("SELECT COUNT(*) FROM au_seat_results"),
        n("SELECT COUNT(DISTINCT seat) FROM au_seat_results WHERE kind = 'ge' AND year = 2025")))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
