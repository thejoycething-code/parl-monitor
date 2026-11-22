#!/usr/bin/env python3
"""Ireland: every Dáil constituency's seat holders back to the 1st Dáil and its
election results from English Wikipedia -> ie_seat_holders, ie_seat_results,
ie_seat_articles (29 October 2026, the Ireland edition's Constituencies page,
src/ie_constituencies.py).

    python3 tools/pull_ie_seat_history.py               # the weekly step (jobs/ie-weekly.sh)
    python3 tools/pull_ie_seat_history.py --all-dails   # read every Dáil's members again
    python3 tools/pull_ie_seat_history.py --db PATH     # another store

TODAY'S CONSTITUENCIES are the 43 of data/geo/ie-dail.geojson
(tools/fetch_ie_boundaries.py: the Electoral (Amendment) Act 2023 lines).

SEAT HOLDERS, the Oireachtas members API (api.oireachtas.ie/v1/members?
chamber=dail&house_no=N, a documented API): every membership of each Dáil
from the 1st (1919) to the 34th, with its constituency (`represents`),
party and dates. Each Dáil's list is read once, and the current Dáil every
week (a by-election changes it): 34 requests the first time, one a week
after. A membership is history for TODAY'S constituency OF THE SAME NAME
(folded: accents, dashes and case): Galway West's holders are every
member returned for a constituency called Galway West, since 1937. A
constituency's boundaries change at every review, so this is the seat of
that name, not of these lines; the page says so.

RESULTS, English Wikipedia (Chris approved it on 29 October 2026), through
the MediaWiki Action API only (en.wikipedia.org/w/api.php, prop=revisions:
wikitext and revision ids; maxlag=5; never rendered pages), as
tools/pull_ca_wiki_history.py does for Canada. Each constituency's article
"<name> (Dáil constituency)" (all 43 resolve, some through a redirect), read
only when it carries {{Infobox constituency}} and names Dáil Éireann. Each
election section is one {{STV Election box begin2}} block: a
{{STV Election box candidate2}} per candidate (candidate, party, percentage
and count1, the first-preference votes; the elected candidate is printed
bold, ''' ... '''), and {{STV Election box end2}} with the electorate, valid
poll, quota and turnout. Facts only, never prose; each row keeps the
article and its revision, and the pages say "Results: Wikipedia, CC BY-SA
4.0" with a link to each article. Each week one request asks every article's
current revision id; only an article whose revision changed is read again
(ARTICLE_BATCH to a request).

A refused or unreadable source is a [gap] line and a gaps row (feed
ie-seat-history); the rows stored stand. Exit 3 = stored what it could, with
gaps; 0 = all read. No AI, no paid API, nothing posted.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, robots_guard  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "ie-seat-history"
MEMBERS_URL = "https://api.oireachtas.ie/v1/members?chamber=dail&house_no={0}&limit=500"
CURRENT_DAIL = 34
WIKI = ("https://en.wikipedia.org/w/api.php?action=query&format=json&formatversion=2&maxlag=5"
        "&prop=revisions&rvprop=ids{0}&rvslots=main&redirects=1&titles={1}")
WIKI_PAGE = "https://en.wikipedia.org/w/index.php?title={0}&oldid={1}"
ARTICLE_BATCH = 10                  # ~160 KB of wikitext each; the API drops content from big batches
PACE_S = 2.5
GEO = os.path.join(ROOT, "data", "geo", "ie-dail.geojson")
MONTHS = {m: i + 1 for i, m in enumerate("January February March April May June July August September October "
                                         "November December".split())}


def fold(text):
    import unicodedata
    s = unicodedata.normalize("NFKD", text or "").replace("–", "-").replace("—", "-")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def constituencies(path=GEO):
    """[(cd, name)] of today's constituencies, from the boundary file."""
    try:
        with open(path, encoding="utf-8") as handle:
            feats = json.load(handle)["features"]
    except (OSError, ValueError, KeyError):
        return []
    return sorted((f["properties"]["cd"], f["properties"]["n"]) for f in feats)


# -- the Oireachtas members API ---------------------------------------------------

def parse_holders(reply, house_no):
    """[{house_no, member_code, name, seat, party, start, end}] for one Dáil."""
    results = (reply or {}).get("results")
    if not isinstance(results, list) or not results:
        raise ValueError("no members in the answer")
    out = []
    for r in results:
        m = r.get("member") or {}
        for ms in m.get("memberships") or []:
            x = ms.get("membership") or {}
            house = x.get("house") or {}
            if house.get("houseCode") != "dail" or str(house.get("houseNo")) != str(house_no):
                continue
            rng = x.get("dateRange") or {}
            parties = sorted((p.get("party") or {} for p in x.get("parties") or []),
                             key=lambda p: ((p.get("dateRange") or {}).get("start") or ""))
            for rp in x.get("represents") or []:
                seat = (rp.get("represent") or {}).get("showAs")
                if seat and m.get("memberCode"):
                    out.append({"house_no": int(house_no), "member_code": m["memberCode"], "name": m.get("fullName"),
                                "seat": seat, "party": parties[0].get("showAs") if parties else None,
                                "party_end": parties[-1].get("showAs") if parties else None,
                                "start": (rng.get("start") or "")[:10] or None, "end": (rng.get("end") or "")[:10] or None})
    return out


def store_holders(conn, rows, names, stamp):
    """Upsert one Dáil's memberships, each under today's constituency of its
    name (`current` NULL where none has that name). Returns the count linked."""
    by_name = {fold(n): cd for cd, n in names}
    linked = 0
    for r in rows:
        cd = by_name.get(fold(r["seat"]))
        linked += cd is not None
        conn.execute(
            "INSERT INTO ie_seat_holders (house_no, member_code, seat, current, name, party, party_end, start, end, last_seen) "
            "VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(house_no, member_code, seat) DO UPDATE SET current = excluded.current, "
            "name = excluded.name, party = excluded.party, party_end = excluded.party_end, start = excluded.start, "
            "end = excluded.end, last_seen = excluded.last_seen",
            (r["house_no"], r["member_code"], r["seat"], cd, r["name"], r["party"], r["party_end"], r["start"], r["end"], stamp))
    return linked


# -- Wikipedia ---------------------------------------------------------------------

def _template_at(text, i):
    """(name, {named}, end) of the template opening at text[i] ('{{'), its
    nested templates and links kept whole; None when it never closes."""
    n, depth, j = len(text), 0, i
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
    if depth:
        return None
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
    named = {}
    for p in parts[1:]:
        m = re.match(r"\s*([A-Za-z_][\w -]*?)\s*=(.*)$", p, re.S)
        if m:
            named[m.group(1).strip().lower()] = m.group(2).strip()
    return parts[0].strip(), named, j


def _templates(text):
    """Every {{STV Election ...}} template in order, as (name, {named}, offset).
    Each is read from its own opening, so a stray brace elsewhere in the
    article cannot swallow the rest (Dublin North-West's did)."""
    out = []
    for m in re.finditer(r"\{\{\s*STV Election", text or ""):
        got = _template_at(text, m.start())
        if got:
            out.append((got[0], got[1], m.start()))
    return out


def plain(value):
    s = re.sub(r"<ref[^>]*/>|<ref.*?</ref>", "", value or "", flags=re.S)
    s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"<[^>]+>|'''?|&nbsp;", " ", s)
    return " ".join(s.split())


def _num(value):
    s = re.sub(r"[^\d.]", "", plain(value))
    if not s or s == ".":
        return None
    return float(s) if "." in s else int(s)


def label_of(heading):
    """'2024 general election' -> '2024'; 'February 1982 general election' ->
    'Feb 1982'; '1975 by-election' -> '1975 by-election'; None otherwise."""
    h = " ".join(heading.split())
    m = re.match(r"^(?:([A-Z][a-z]+) )?(\d{4}) general election$", h)
    if m:
        return ("{0} {1}".format(m.group(1)[:3], m.group(2)) if m.group(1) in MONTHS else m.group(2))
    m = re.match(r"^(?:([A-Z][a-z]+) )?(\d{4}) by-elections?$", h)
    if m:
        return ("{0} {1} by-election".format(m.group(1)[:3], m.group(2)) if m.group(1) in MONTHS
                else "{0} by-election".format(m.group(2)))
    return None


def party_name(value):
    """The article's party link text as the page shows it: 'Social Democrats
    (Ireland)' -> 'Social Democrats', 'Independent politician (Ireland)' ->
    'Independent'."""
    p = re.sub(r"\s*\((?:Ireland|Irish|Republic of Ireland)\)$", "", plain(value))
    return "Independent" if p.lower() in ("independent politician", "independent") else p


def is_dail_article(text):
    return "{{infobox constituency" in (text or "").lower() and "Dáil" in (text or "")


def parse_results(text):
    """{label: [row]} for each election section of a constituency article:
    row {candidate, party, votes (first preferences), share, elected, position,
    electorate, valid, quota, turnout}; rows in the article's order (most
    first preferences first)."""
    out = {}
    heads = [(m.start(), m.group(1).strip()) for m in re.finditer(r"\n===\s*([^=\n]+?)\s*===", text or "")]
    current, rows, totals, uncontested = None, [], {}, False

    def flush():
        if current and rows:
            for r in rows:
                r.update(totals)
            out.setdefault(current, rows[:])
    for name, named, at in _templates(text or ""):
        low = name.lower()
        if not low.startswith("stv election box"):
            continue
        heading = next((h for pos, h in reversed(heads) if pos < at), None)
        if "begin" in low:
            flush()
            current, rows, totals = label_of(heading or ""), [], {}
            uncontested = "uncontested" in low          # every candidate returned without a poll
        elif "candidate" in low and current:
            cand = named.get("candidate", "")
            elected = cand.lstrip().startswith("'''") or (named.get("elected") or "").lower() in ("yes", "y") or uncontested
            votes = _num(named.get("count1"))
            if not plain(cand):
                continue
            rows.append({"candidate": plain(re.sub(r"\{\{cref\|[^}]*\}\}", "", cand)), "party": party_name(named.get("party")),
                         "votes": int(votes) if votes is not None else None,
                         "share": float(_num(named.get("percentage"))) if _num(named.get("percentage")) is not None else None,
                         "elected": 1 if elected else 0, "position": len(rows) + 1})
        elif "end" in low and current:
            t = _num(named.get("turnout"))
            totals = {"electorate": _num(named.get("electorate")), "valid": _num(named.get("valid")),
                      "quota": _num(named.get("quota")), "turnout": float(t) if t is not None else None}
            flush()
            current, rows, totals = None, [], {}
    flush()
    return {k: v for k, v in out.items() if k}


def store_results(conn, cd, title, rev, results, stamp):
    url = WIKI_PAGE.format(quote(title.replace(" ", "_")), rev)
    conn.execute("DELETE FROM ie_seat_results WHERE current = ?", (cd,))
    n = 0
    for label, rows in results.items():
        for r in rows:
            n += 1
            conn.execute(
                "INSERT OR REPLACE INTO ie_seat_results (current, election, position, candidate, party, votes, share, elected, "
                "electorate, valid, quota, turnout, source, url, rev, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (cd, label, r["position"], r["candidate"], r["party"], r["votes"], r["share"], r["elected"],
                 r.get("electorate"), r.get("valid"), r.get("quota"), r.get("turnout"), "wikipedia", url, rev, stamp))
    return n


def _pages(reply):
    q = (reply or {}).get("query") or {}
    redirects = {r["from"]: r["to"] for r in q.get("redirects") or []}
    pages = {p["title"]: p for p in q.get("pages") or []}
    return redirects, pages


def make_client():
    client = HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))
    for host in ("api.oireachtas.ie", "en.wikipedia.org"):
        client.set_host_throttle(host, PACE_S)
    return robots_guard.guard(client, FEED)


def run(conn, client, stamp, names=None, all_dails=False, log=print):
    names = constituencies() if names is None else names
    today = stamp[:10]
    gaps = []
    if not names:
        gaps.append("no boundary file (data/geo/ie-dail.geojson): run tools/fetch_ie_boundaries.py")
    have = {n for (n,) in conn.execute("SELECT DISTINCT house_no FROM ie_seat_holders")}
    for no in range(1, CURRENT_DAIL + 1):
        if no in have and no != CURRENT_DAIL and not all_dails:
            continue
        try:
            rows = parse_holders(client.get_json(MEMBERS_URL.format(no), FEED, "dail-{0}".format(no)), no)
        except (FetchError, ValueError) as exc:
            gaps.append("the {0} Dáil's members unreadable: {1}".format(no, str(exc)[:160]))
            continue
        linked = store_holders(conn, rows, names, stamp)
        log("ie-seat-history: Dáil {0}: {1} membership(s), {2} under a constituency of today's name".format(no, len(rows), linked))
    conn.commit()

    titles = {cd: "{0} (Dáil constituency)".format(n) for cd, n in names}
    known = {cd: rev for cd, rev in conn.execute("SELECT current, rev FROM ie_seat_articles")}
    todo = []
    keys = sorted(titles)
    for k in range(0, len(keys), 50):
        chunk = keys[k:k + 50]
        try:
            redirects, pages = _pages(client.get_json(WIKI.format("", quote("|".join(titles[c] for c in chunk))), FEED,
                                                      "wiki-ids-{0}".format(k)))
        except (FetchError, ValueError) as exc:
            gaps.append("Wikipedia's revision ids unreadable: {0}; the results stored stand".format(str(exc)[:160]))
            continue
        for cd in chunk:
            p = pages.get(redirects.get(titles[cd], titles[cd]))
            if not p or p.get("missing"):
                gaps.append("{0}: no Wikipedia article under that title; no results".format(titles[cd]))
                continue
            rev = str(p["revisions"][0]["revid"])
            if known.get(cd) != rev:
                todo.append(cd)
    for k in range(0, len(todo), ARTICLE_BATCH):
        chunk = todo[k:k + ARTICLE_BATCH]
        try:
            redirects, pages = _pages(client.get_json(
                WIKI.format("%7Ccontent", quote("|".join(titles[c] for c in chunk))), FEED, "wiki-{0}".format(k)))
        except (FetchError, ValueError) as exc:
            gaps.append("Wikipedia articles unreadable: {0}; the results stored stand".format(str(exc)[:160]))
            continue
        for cd in chunk:
            title = redirects.get(titles[cd], titles[cd])
            p = pages.get(title) or {}
            try:
                rev = str(p["revisions"][0]["revid"])
                text = p["revisions"][0]["slots"]["main"]["content"]
            except (KeyError, IndexError, TypeError):
                gaps.append("{0}: the article came back without its text; the results stored stand".format(title))
                continue
            if not is_dail_article(text):
                gaps.append("{0}: not a Dáil constituency article (no constituency infobox); not read".format(title))
                continue
            results = parse_results(text)
            if not results:
                gaps.append("{0}: no STV results in the article; the results stored stand".format(title))
                continue
            n = store_results(conn, cd, title, rev, results, stamp)
            conn.execute("INSERT OR REPLACE INTO ie_seat_articles (current, title, rev, elections, read_at) VALUES (?,?,?,?,?)",
                         (cd, title, rev, len(results), stamp))
            log("ie-seat-history: {0} (rev {1}): {2} election(s), {3} candidate row(s)".format(title, rev, len(results), n))
    conn.execute("UPDATE ie_seat_articles SET last_seen = ?", (stamp,))
    if gaps:
        db.record_gaps(conn, FEED, gaps, edition=today)
        for g in gaps:
            log("  [gap] {0}: {1}".format(FEED, g))
    conn.commit()
    return gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--all-dails", action="store_true", help="read every Dáil's members again")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    gaps = run(conn, make_client(), stamp, all_dails=args.all_dails)
    n = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
    print("  store: {0} membership(s) ({1} under today's constituencies); {2} result row(s) for {3} constituenc(ies)".format(
        n("SELECT COUNT(*) FROM ie_seat_holders"), n("SELECT COUNT(*) FROM ie_seat_holders WHERE current IS NOT NULL"),
        n("SELECT COUNT(*) FROM ie_seat_results"), n("SELECT COUNT(DISTINCT current) FROM ie_seat_results")))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
