#!/usr/bin/env python3
"""Westminster general election results for every current seat -> seat_results
(Christopher, 25 October 2026: seat pages with results history and our own
vote-share chart; "if we need to scrape and store historic data do that").

    python3 tools/pull_seat_results.py               # both sources, all 650 seats
    python3 tools/pull_seat_results.py --limit 5     # a quick sample
    python3 tools/pull_seat_results.py --no-wiki     # Parliament's results only
    python3 tools/pull_seat_results.py --if-empty    # the deploy: only if the store has none yet

Two sources, both free and open:

  * Parliament's results site (electionresults.parliament.uk, robots allow):
    one candidacies CSV per general election, 2010 to 2024, plus its notional
    2019 results on the 2024 boundaries. A 2010-2019 seat counts as history
    for the 2024 seat of the same name, which is how the seat's own record
    reads (boundaries move; the name carries the seat).
  * Each 2024 seat's English Wikipedia article (CC BY-SA, credited on the
    page) for general elections before 2010: its "Election box" templates,
    read through the MediaWiki API. Only facts are kept (names, parties,
    votes, shares), never prose; the source URL is stored on every row.

Rows are replaced per seat and source, so a re-run corrects without
duplicating. A seat whose article cannot be found or does not show its 2024
winner is skipped and reported, never guessed.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import html
import io
import os
import re
import sys
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "seat_results"
RESULTS = "https://electionresults.parliament.uk/general-elections/{0}/candidacies.csv"
# Parliament's ids: 1 2010, 2 2015, 3 2017, 4 2019, 5 2019 notional (2024 seats), 6 2024.
ELECTIONS = ((6, "2024"), (5, "2019 notional"), (4, "2019"), (3, "2017"), (2, "2015"), (1, "2010"))
API = ("https://en.wikipedia.org/w/api.php?action=query&format=json&formatversion=2"
       "&prop=revisions&rvprop=content&rvslots=main&redirects=1&titles={0}")
BATCH = 50
WIKI = "https://en.wikipedia.org/wiki/{0}"
FIRST_PARLIAMENT_YEAR = 2010


def norm(name):
    """Seat names as both sources spell them: 'Weston-super-Mare' = 'Weston Super Mare'."""
    s = (name or "").lower().replace("&", "and").replace("St.", "st")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return " ".join(s.split())


def _int(value):
    digits = re.sub(r"[^\d]", "", value or "")
    return int(digits) if digits else None


def _float(value):
    m = re.search(r"[-+−–]?\s*\d+(?:\.\d+)?", (value or "").replace("−", "-").replace("–", "-"))
    if not m:
        return None
    try:
        return float(m.group(0).replace(" ", ""))
    except ValueError:
        return None


# -- Parliament's results ----------------------------------------------------

def parliament_rows(text, label):
    """One CSV (as text) -> rows keyed by the seat's normalised name."""
    out = []
    for r in csv.DictReader(io.StringIO(text.lstrip("﻿"))):
        if r.get("Election is by-election") == "true":
            continue
        name = " ".join(x for x in (r.get("Candidate given name"), r.get("Candidate family name")) if x)
        party = r.get("Main party name") or ""
        if r.get("Candidate is standing as independent") == "true":
            party = "Independent"
        if r.get("Candidate is standing as Commons Speaker") == "true":
            party = "Speaker"
        share = _float(r.get("Candidate vote share"))
        change = _float(r.get("Candidate vote change"))
        out.append({
            "code": r.get("Constituency geographic code"), "seat": r.get("Constituency name"),
            "election": label, "poll_date": r.get("Election polling date"),
            "candidate": name or party, "party": party,
            "votes": _int(r.get("Candidate vote count")),
            "share": round(share * 100, 2) if share is not None else None,
            "change": round(change * 100, 2) if change is not None else None,
            "position": _int(r.get("Candidate result position")),
            "elected": 1 if r.get("Candidate result position") == "1" else 0,
            "electorate": _int(r.get("Electorate")),
            "turnout": _int(r.get("Election valid vote count")),
            "majority": _int(r.get("Majority")),
            "url": r.get("Election URL"),
        })
    return out


# -- Wikipedia's Election boxes ------------------------------------------------

def templates(text):
    """Top-level {{...}} templates in order, as (name, {param: value})."""
    out, i, n = [], 0, len(text)
    while True:
        i = text.find("{{", i)
        if i < 0:
            return out
        depth, j = 0, i
        while j < n:
            if text.startswith("{{", j):
                depth += 1
                j += 2
            elif text.startswith("}}", j):
                depth -= 1
                j += 2
                if depth == 0:
                    break
            else:
                j += 1
        body = text[i + 2:j - 2]
        parts, buf, d, k = [], [], 0, 0
        while k < len(body):
            two = body[k:k + 2]
            if two in ("{{", "[["):
                d += 1
                buf.append(two)
                k += 2
            elif two in ("}}", "]]"):
                d -= 1
                buf.append(two)
                k += 2
            elif body[k] == "|" and d == 0:
                parts.append("".join(buf))
                buf = []
                k += 1
            else:
                buf.append(body[k])
                k += 1
        parts.append("".join(buf))
        params = {}
        for p in parts[1:]:
            if "=" in p:
                key, value = p.split("=", 1)
                params[key.strip().lower()] = value.strip()
        out.append((parts[0].strip(), params))
        i = j


def plain(value):
    """Wikitext -> plain text: links to their label, refs, templates and markup gone."""
    s = re.sub(r"<ref[^>]*/>|<ref.*?</ref>", "", value or "", flags=re.S)
    s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"<[^>]+>|'''?", "", s)
    return " ".join(s.split())


def party_name(value):
    s = plain(value)
    s = re.sub(r"\s*\((UK|Scotland|Northern Ireland|Wales|Great Britain|1912|1988)\)", "", s)
    return s.strip()


MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def election_label(title):
    """'[[1974 ...|General election October 1974]]: Blackburn' -> 'Oct 1974';
    'By-election, 2 Oct 1875' or '[[2025 Runcorn and Helsby by-election]]'
    -> 'Oct 1875 by-election' / '2025 by-election'."""
    t = plain(title)
    m = re.search(r"\b(1[6-9]\d\d|20\d\d)\b", t)
    if not m:
        return None
    year, low = m.group(1), t.lower()
    if "by-election" in low or "by election" in low:
        d = re.search(r"\b\d{1,2}(?:st|nd|rd|th)?\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(\d{4})", t)
        if not d:
            d = re.search(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(\d{4})", t)
        return "{0} {1} by-election".format(d.group(1), d.group(2)) if d else year + " by-election"
    if "general election" not in low:
        return None
    if year == "1974" or year == "1910":
        if re.search(r"\bFeb|January|Jan\b", t):
            return ("Jan " if year == "1910" else "Feb ") + year
        if re.search(r"\bOct|December|Dec\b", t):
            return ("Dec " if year == "1910" else "Oct ") + year
    return year


def label_year(label):
    return int(re.search(r"\d{4}", label).group(0))


INFOBOX = {"year": "created", "abolished": "abolished", "type": "type", "previous": "previous",
           "county": "county", "towns": "towns", "elects_howmany": "members"}


def infobox(text):
    """The article's Infobox UK constituency, facts only: {created, type, previous, county, towns, ...}."""
    for name, p in templates(text):
        if name.lower().startswith("infobox uk"):
            out = {}
            for key, col in INFOBOX.items():
                value = plain(p.get(key, ""))
                if col == "created":
                    m = re.search(r"\d{4}", value)
                    value = m.group(0) if m else ""
                if value:
                    out[col] = value[:400]
            return out
    return {}


# -- Parliament's by-elections (2010 onwards) ------------------------------------

PERIODS = (55, 56, 57, 58, 59)     # the 2010, 2015, 2017, 2019 and 2024 Parliaments
PERIOD = "https://electionresults.parliament.uk/parliament-periods/{0}"
ELECTION = "https://electionresults.parliament.uk/elections/{0}"


def by_election(page, text, url):
    """One by-election page (HTML) and its candidate-results CSV -> rows, or [] if it is not one."""
    t = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", page)).split())
    m = re.search(r"By-election for the constituency of (.+?) on (\d{1,2} [A-Z][a-z]+ \d{4})", t)
    if not m:
        return []
    seat, when = m.group(1).strip(), datetime.datetime.strptime(m.group(2), "%d %B %Y").date()
    label = "{0} {1} by-election".format(MONTHS[when.month - 1], when.year)
    pick = lambda pattern: _int((re.search(pattern, t) or [None, ""])[1])       # noqa: E731
    majority, electorate, valid = pick(r"majority of ([\d,]+)"), pick(r"electorate of ([\d,]+)"), pick(r"valid vote count of ([\d,]+)")
    out = []
    for r in csv.DictReader(io.StringIO(text.lstrip("\ufeff"))):
        name = " ".join(x for x in (r.get("Candidate given name"), r.get("Candidate family name")) if x)
        party = r.get("Main party name") or ""
        if r.get("Candidate is standing as independent") == "true":
            party = "Independent"
        share, change = _float(r.get("Candidate vote share")), _float(r.get("Candidate vote change"))
        pos = _int(r.get("Candidate result position"))
        out.append({"seat": seat, "election": label, "poll_date": when.isoformat(), "candidate": name or party, "party": party,
                    "votes": _int(r.get("Candidate vote count")),
                    "share": round(share * 100, 2) if share is not None else None,
                    "change": round(change * 100, 2) if change is not None else None,
                    "position": pos, "elected": 1 if pos == 1 else 0, "electorate": electorate, "turnout": valid,
                    "majority": majority if pos == 1 else None, "url": url})
    return out


def parliament_by_elections(client):
    rows = []
    for period in PERIODS:
        page = client.get_text(PERIOD.format(period), FEED, "period-%d" % period, archive=False)
        for eid in dict.fromkeys(re.findall(r'/elections/(\d+)"', page)):
            url = ELECTION.format(eid)
            try:
                rows += by_election(client.get_text(url, FEED, "by-%s" % eid, archive=False),
                                    client.get_text(url + "/candidate-results.csv", FEED, "by-%s-csv" % eid, archive=False), url)
            except FetchError as exc:
                print("  by-election %s not read: %s" % (eid, exc))
    return rows


def wiki_results(text):
    """Every general election and by-election box in an article -> {label: (candidates, majority, turnout)}."""
    out, current = {}, None
    for name, p in templates(text):
        low = name.lower()
        if low.startswith("election box begin"):
            label = election_label(p.get("title", ""))
            current = None
            if label and label not in out:
                current = out.setdefault(label, {"rows": [], "majority": None, "turnout": None,
                                                 "electorate": None})
        elif current is None:
            continue
        elif "candidate" in low and low.startswith("election box"):
            cand = plain(p.get("candidate", ""))
            if not cand:
                continue
            current["rows"].append({
                "candidate": cand, "elected": 1 if "winning" in low else 0, "party": party_name(p.get("party", "")),
                "votes": _int(plain(p.get("votes", ""))),
                "share": _float(plain(p.get("percentage", ""))),
                "change": _float(plain(p.get("change", ""))),
            })
        elif low.startswith("election box majority"):
            current["majority"] = _int(plain(p.get("votes", "")))
        elif low.startswith("election box turnout"):
            current["turnout"] = _int(plain(p.get("votes", "")))
        elif low.startswith("election box registered electors"):
            current["electorate"] = _int(plain(p.get("reg. electors", "") or p.get("votes", "")))
        elif low.startswith("election box end"):
            current = None
    for res in out.values():
        res["rows"].sort(key=lambda r: -(r["votes"] or 0))
        for i, r in enumerate(res["rows"], 1):
            r["position"] = i
    return out


def _usable(text, winner):
    low = (text or "").lower()
    surname = (winner or "").split()[-1].lower() if winner else ""
    # Either half of a double-barrelled name: Parliament's "Lewell-Buck" is Wikipedia's "Lewell".
    names = [surname] + [part for part in surname.split("-") if len(part) >= 4]
    return ("election box" in low and ("infobox uk constituency" in low or "infobox uk parliament constituency" in low)
            and (not surname or any(n in low for n in names)))


def wiki_articles(client, seats, batch=BATCH):
    """{code: (text, title)} for each seat whose article shows its 2024 winner.

    Up to BATCH titles per API call (prop=revisions, redirects followed), trying
    '<seat> (UK Parliament constituency)', then '<seat> (constituency)', then
    the bare name for the seats still without one.
    """
    found, todo = {}, dict(seats)
    for pattern in ("{0} (UK Parliament constituency)", "{0} (constituency)", "{0}"):
        items = [(code, pattern.format(w["seat"])) for code, w in todo.items()]
        for i in range(0, len(items), batch):
            chunk = items[i:i + batch]
            url = API.format("|".join(quote(t) for _c, t in chunk))
            try:
                data = client.get_json(url, FEED, "wiki-batch", archive=False)
            except FetchError as exc:
                print("  wiki batch failed: %s" % exc)
                continue
            q = data.get("query") or {}
            alias = {}
            for step in (q.get("normalized") or []) + (q.get("redirects") or []):
                alias[step["from"]] = step["to"]
            pages = {pg.get("title"): pg for pg in q.get("pages") or []}
            for code, title in chunk:
                t = title
                for _ in range(3):
                    t = alias.get(t, t)
                pg = pages.get(t) or {}
                if pg and not pg.get("missing") and not pg.get("revisions"):
                    # The API leaves content out once a batch grows too big
                    # (South Shields' article alone has 400 election boxes): ask again on its own.
                    try:
                        one = client.get_json(API.format(quote(t)), FEED, "wiki-one", archive=False)
                        pg = ((one.get("query") or {}).get("pages") or [{}])[0]
                    except FetchError as exc:
                        print("  wiki page failed: %s (%s)" % (t, exc))
                revs = pg.get("revisions") or []
                text = ((revs[0].get("slots") or {}).get("main") or {}).get("content") if revs else None
                if text and _usable(text, todo[code]["candidate"]):
                    found[code] = (text, t)
        todo = {c: w for c, w in todo.items() if c not in found}
        if not todo:
            break
    return found, todo


# -- Store ---------------------------------------------------------------------

COLS = ("current", "election", "poll_date", "seat", "candidate", "party", "votes", "share",
        "change", "position", "elected", "electorate", "turnout", "majority", "source", "url")


def store(conn, current, source, rows):
    conn.execute("DELETE FROM seat_results WHERE current = ? AND source = ?", (current, source))
    conn.executemany(
        "INSERT OR REPLACE INTO seat_results (%s) VALUES (%s)" % (", ".join(COLS), ", ".join("?" * len(COLS))),
        [tuple(r.get(c) for c in COLS) for r in rows])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="seats to read (0: all)")
    ap.add_argument("--no-wiki", action="store_true", help="Parliament's results only")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--if-empty", action="store_true", help="do nothing if seat_results already has rows (the deploy)")
    args = ap.parse_args(argv)
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=1.0)
    conn = db.init_db(db.connect(args.db))   # seat_results is in src/db.py's schema
    if args.if_empty and conn.execute("SELECT 1 FROM seat_results WHERE election LIKE '%by-election' LIMIT 1").fetchone() \
            and conn.execute("SELECT 1 FROM seat_info LIMIT 1").fetchone():
        print("seat_results: already filled; nothing to do")
        return 0

    by_election = {}
    for gid, label in ELECTIONS:
        text = client.get_text(RESULTS.format(gid), FEED, "ge-%d" % gid, archive=False)
        by_election[label] = parliament_rows(text, label)
    seats = {r["code"]: r for r in by_election["2024"] if r["position"] == 1}
    codes = sorted(seats)
    if args.limit:
        codes = codes[:args.limit]
    by_name = {}
    for label, rows in by_election.items():
        for r in rows:
            by_name.setdefault((label, norm(r["seat"]), r["code"]), []).append(r)
    byes = {}
    for r in parliament_by_elections(client):     # a by-election counts for the 2024 seat of the same name
        byes.setdefault(norm(r["seat"]), []).append(r)

    linked = wiki_rows = 0
    for code in codes:
        key = norm(seats[code]["seat"])
        rows = []
        for (label, name, c), group in by_name.items():
            if (label in ("2024", "2019 notional") and c == code) or \
               (label not in ("2024", "2019 notional") and name == key):
                for r in group:
                    rows.append(dict(r, current=code, source="parliament"))
        rows += [dict(r, current=code, source="parliament") for r in byes.get(key, [])]
        store(conn, code, "parliament", rows)
        linked += len(rows)
    conn.commit()
    missing = {}
    if not args.no_wiki:
        articles, missing = wiki_articles(client, {code: seats[code] for code in codes})
        for code, (text, title) in articles.items():
            url = WIKI.format(quote(title.replace(" ", "_")))
            out = []
            facts = infobox(text)
            conn.execute("INSERT OR REPLACE INTO seat_info (current, created, abolished, type, previous, county, towns, members, url) "
                         "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (code, facts.get("created"), facts.get("abolished"), facts.get("type"),
                                                               facts.get("previous"), facts.get("county"), facts.get("towns"),
                                                               facts.get("members"), url))
            for label, res in wiki_results(text).items():
                if label_year(label) >= FIRST_PARLIAMENT_YEAR:      # Parliament's results from 2010, by-elections too
                    continue
                for r in res["rows"]:
                    out.append(dict(r, current=code, election=label, poll_date=None, seat=seats[code]["seat"],
                                    electorate=res["electorate"], turnout=res["turnout"],
                                    majority=res["majority"] if r["position"] == 1 else None,
                                    source="wikipedia", url=url))
            store(conn, code, "wikipedia", out)
            wiki_rows += len(out)
        conn.commit()
    print("seat_results: %d seats, %d Parliament rows (%d by-elections), %d Wikipedia rows" % (
        len(codes), linked, len({r["url"] for v in byes.values() for r in v}), wiki_rows))
    for code, w in sorted(missing.items()):
        print("  no Wikipedia article showing its 2024 winner: %s" % w["seat"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
