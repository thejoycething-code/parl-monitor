#!/usr/bin/env python3
"""Canada: riding results before 2004 from English Wikipedia -> ca_seat_results
(source 'wikipedia'), for the Constituencies pages' history (Chris, 28 October
2026: Wikipedia approved for riding results before 2004).

    python3 tools/pull_ca_wiki_history.py             # every 2023 riding the store holds
    python3 tools/pull_ca_wiki_history.py --limit 5   # a quick sample
    python3 tools/pull_ca_wiki_history.py --if-empty  # the deploy: only if no Wikipedia row is held

Through the MediaWiki API only (en.wikipedia.org/w/api.php, action=query,
prop=revisions: wikitext and revision ids), never rendered pages; the
project's User-Agent with contact, maxlag=5, one request at a time and at
least 2 s apart. Facts only (names, parties, votes, shares), never prose;
each row keeps the page it came from and its revision id, and the pages say
"Results before 2004: Wikipedia, CC BY-SA 4.0".

LINKING, the predecessor approach of tools/pull_ca_seat_results.py: a 2023
riding's history is its English article's, found under its own name ("<name>
(federal electoral district)", then "<name> (electoral district)", then the
bare name), read only when the article's Canada electoral district infobox
names the riding's province and its short description says it is a federal
one. So a riding inherits the results of the riding of the same name, as the
UK's seat pages do. A riding whose article is not found under its name, or
is not a federal riding of that province, is recorded (printed and
one gap row) and left without history, never guessed.

THE TEMPLATES. Most general-election results are not in the article but in
templates it transcludes ({{1997 Canadian federal election/Halifax}}); each
is read too (50 to a request). A result is a {{Canadian election result/top}}
or {{CANelec/top}} block (positional: country, the year or polling day; by=yes
for a by-election) with one {{CANelec|CA|party|candidate|votes|%|change}} per
candidate ("acclaimed" for no contest) and its totals. A general election's
templates rarely mark the winner: the most votes won, except before 1968
where two parties each ran two candidates (the two-member ridings, Halifax
until 1968), where the top two did. Only elections before 2004 are stored.

OFFICIAL DATA IS AUTHORITATIVE. A Wikipedia row never overwrites an
Elections Canada one (INSERT OR IGNORE; the election labels do not meet).
Where the article also gives an election we hold officially (2015-2025), its
winner and votes are compared with ours; a disagreement is a gap.
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import sys
import time
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

import pull_ca_seat_results as official  # noqa: E402

FEED = "ca-seat-wiki"
SOURCE = "wikipedia"
API = ("https://en.wikipedia.org/w/api.php?action=query&format=json&formatversion=2&maxlag=5"
       "&prop=revisions&rvprop=ids%7Ccontent&rvslots=main&redirects=1&titles={0}")
PAGE = "https://en.wikipedia.org/w/index.php?title={0}&oldid={1}"
BEFORE = 2004
ARTICLE_BATCH = 20                   # articles are long; the API drops content from big batches
TEMPLATE_BATCH = 50
PATTERNS = ("{0} (federal electoral district)", "{0} (electoral district)", "{0}")
TRANSCLUDED = re.compile(r"\{\{\s*(\d{4} Canadian federal (?:election|by-elections?)/[^{}|\n]+?)\s*\}\}")
MONTHS = ("January February March April May June July August September October November December").split()
# CANelec's party codes -> the names the pages use
PARTIES = {"PC": "Progressive Conservative", "Conservative (historical)": "Conservative", "Alliance": "Canadian Alliance",
           "Green": "Green Party", "NDP": "NDP", "CCF": "CCF", "Reform": "Reform", "BQ": "Bloc Québécois",
           "Liberal-Conservative": "Liberal-Conservative", "Ind": "Independent", "Independent": "Independent",
           "Socred": "Social Credit", "Social Credit": "Social Credit", "Rhino": "Rhinoceros", "Unknown": "Unknown"}


# -- wikitext ----------------------------------------------------------------------

def templates(text):
    """Top-level {{...}} templates in order, as (name, [positional], {named})."""
    out, i, n = [], 0, len(text or "")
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
        pos, named = [], {}
        for p in parts[1:]:
            m = re.match(r"\s*([A-Za-z_][\w -]*?)\s*=(.*)$", p, re.S)
            if m:
                named[m.group(1).strip().lower()] = m.group(2).strip()
            else:
                pos.append(p.strip())
        out.append((parts[0].strip(), pos, named))
        i = j


def plain(value):
    s = re.sub(r"<ref[^>]*/>|<ref.*?</ref>", "", value or "", flags=re.S)
    s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"<[^>]+>|'''?|&nbsp;", " ", s)
    return " ".join(s.split())


def _int(v):
    d = re.sub(r"[^\d]", "", plain(v))
    return int(d) if d else None


def _float(v):
    m = re.search(r"[-+−–]?\s*\d+(?:\.\d+)?", plain(v).replace("−", "-").replace("–", "-"))
    try:
        return float(m.group(0).replace(" ", "")) if m else None
    except ValueError:
        return None


def when(value):
    """'1997' -> ('1997', None); 'October 27, 1911' / '27 October 1911' -> ('1911', '1911-10-27')."""
    t = plain(value)
    y = re.search(r"\b(1[89]\d\d|20\d\d)\b", t)
    if not y:
        return None, None
    m = re.search(r"(%s)\s+(\d{1,2}),?\s+(\d{4})|(\d{1,2})\s+(%s)\s+(\d{4})" % ("|".join(MONTHS), "|".join(MONTHS)), t)
    if m:
        month, day, year = (m.group(1), m.group(2), m.group(3)) if m.group(1) else (m.group(5), m.group(4), m.group(6))
        return year, "{0}-{1:02d}-{2:02d}".format(year, MONTHS.index(month) + 1, int(day))
    return y.group(1), None


def party(code):
    c = plain(code)
    return PARTIES.get(c, c or "Unknown")


def results(text, riding=None):
    """[{label, day, by, rows: [{candidate, party, votes, share, change, elected}], valid, electorate}] in the text's order.
    A block whose top names another riding (its third and fourth fields) is left out."""
    out, cur = [], None
    for name, pos, named in templates(text):
        low = name.lower()
        if low in ("canadian election result/top", "canelec/top"):
            cur = None
            names_ = [official.fold(re.sub(r"\s*\((?:federal )?electoral district\)", "", plain(x))) for x in pos[2:4] if plain(x)]
            if riding and names_ and official.fold(riding) not in names_:
                continue
            year, day = when(pos[1] if len(pos) > 1 else "")
            by = named.get("by", "").lower() in ("yes", "y", "1", "true")
            cur = None
            if year:
                label = "{0} {1} by-election".format(MONTHS[int(day[5:7]) - 1][:3], year) if by and day else (
                    year + " by-election" if by else year)
                cur = {"label": label, "day": day, "by": by, "rows": [], "valid": None, "electorate": None}
                out.append(cur)
        elif cur is None:
            continue
        elif low == "canelec" and len(pos) >= 3:
            votes_raw = pos[3] if len(pos) > 3 else ""
            cur["rows"].append({"candidate": plain(pos[2]), "party": party(pos[1]),
                                "votes": None if "acclaim" in votes_raw.lower() else _int(votes_raw),
                                "share": _float(pos[4]) if len(pos) > 4 else None,
                                "change": _float(pos[5]) if len(pos) > 5 else None,
                                "elected": named.get("elected", "").lower() in ("yes", "y", "1", "true"),
                                "acclaimed": "acclaim" in votes_raw.lower()})
        elif low in ("canadian election result/total", "canelec/total") and pos:
            what = plain(pos[0]).lower()
            if "valid" in what:
                cur["valid"] = _int(pos[1]) if len(pos) > 1 else None
            elif "eligible" in what or "electors" in what:
                cur["electorate"] = _int(pos[1]) if len(pos) > 1 else None
        elif low in ("canadian election result/source", "canelec/source", "canelec/note", "canadian election result/note") \
                and any(w in (" ".join(pos) + " ".join(named.values())).lower() for w in SKIP_WORDS):
            cur["student"] = True           # Student Vote Canada's mock result, whatever heading it sits under
        elif low == "end":
            cur = None
    return [r for r in out if r["rows"] and not r.get("student")]


HEADING = re.compile(r"^(={2,6})\s*(.*?)\s*\1\s*$", re.M)
SKIP_WORDS = ("student", "mock")
GENERIC = re.compile(r"^(?:\d{4}(?:\s*by-elections?)?|.*\bby-elections?\b.*|.*\belection results?\b.*|results?|"
                     r"federal elections?|general elections?|elections?|electoral history)$", re.I)


def own_text(text, name):
    """The parts of an article that are this riding's results: the whole
    article less any section under a heading that names another riding (a
    predecessor's results: "===Grand Falls—White Bay—Labrador===" in
    Labrador's article) or a student or mock vote."""
    want = official.fold(name)
    out, skip_level, last = [], None, 0
    for m in HEADING.finditer(text or ""):
        level, head = len(m.group(1)), plain(m.group(2))
        if skip_level is None:
            out.append(text[last:m.start()])
        if skip_level is not None and level <= skip_level:
            skip_level = None
            out.append("")
        if skip_level is None:
            low = head.lower()
            if any(w in low for w in SKIP_WORDS):
                skip_level = level
            elif level >= 3 and not GENERIC.match(head) and official.fold(head) != want and _riding_like(head):
                skip_level = level
        last = m.end()
    if skip_level is None:
        out.append(text[last:])
    return "".join(out)


def _riding_like(head):
    """A heading that is a riding's name rather than a topic: not one of an
    article's usual sections."""
    low = head.lower()
    return not any(w in low for w in ("member", "history", "geograph", "demograph", "see also", "reference", "note",
                                      "external", "link", "boundar", "riding association", "chart", "summary", "candidates"))


def winners(res):
    """How many won: the marked ones; else two where a party ran two (the
    two-member ridings), else one; the acclaimed all won."""
    rows = res["rows"]
    if any(r["elected"] for r in rows):
        return
    if all(r["acclaimed"] for r in rows):
        for r in rows:
            r["elected"] = True
        return
    rows.sort(key=lambda r: -(r["votes"] or 0))
    counts = {}
    for r in rows:
        if r["party"] not in ("Independent", "Unknown") and not r["party"].lower().startswith("independent"):
            counts[r["party"]] = counts.get(r["party"], 0) + 1
    year = int(re.search(r"\d{4}", res["label"]).group(0))
    # two members: before 1968 (the last two-member ridings), with two parties each running two
    seats = 2 if year < 1968 and sum(1 for n in counts.values() if n >= 2) >= 2 else 1
    for r in rows[:seats]:
        r["elected"] = True


def is_federal(text, province):
    head = (text or "")[:6000]
    short = (re.search(r"\{\{\s*short description\s*\|([^}]*)\}\}", head, re.I) or [None, ""])[1].lower()
    if "provincial" in short or ("federal" not in short and "(federal electoral district)" not in head):
        return False                        # a provincial riding of the same name, or not a riding at all
    return "Infobox Canada electoral district" in head and fold_prov(province) in official.fold(plain(
        (re.search(r"\|\s*province\s*=\s*([^\n|]*)", head) or [None, ""])[1]))


def fold_prov(name):
    return official.fold(name)


# -- the API -------------------------------------------------------------------------

def fetch_pages(client, titles, batch, log=print):
    """{asked title: (text, final title, revid)} for the pages that exist."""
    found = {}
    for i in range(0, len(titles), batch):
        chunk = titles[i:i + batch]
        data = None
        for attempt in range(3):
            try:
                data = client.get_json(API.format("|".join(quote(t) for t in chunk)), FEED, "batch", archive=False)
            except FetchError as exc:
                log("  [gap] wiki batch: %s" % exc)
                break
            if (data.get("error") or {}).get("code") != "maxlag":
                break
            time.sleep(5 * (attempt + 1))          # API:Etiquette: the servers are lagged, wait and ask again
            data = None
        if not data:
            continue
        q = data.get("query") or {}
        alias = {s["from"]: s["to"] for s in (q.get("normalized") or []) + (q.get("redirects") or [])}
        pages = {p.get("title"): p for p in q.get("pages") or []}
        for t in chunk:
            final = t
            for _ in range(3):
                final = alias.get(final, final)
            pg = pages.get(final) or {}
            if pg and not pg.get("missing") and not pg.get("revisions"):
                try:          # the API leaves content out of a batch that grows too big: ask again alone
                    one = client.get_json(API.format(quote(final)), FEED, "one", archive=False)
                    pg = ((one.get("query") or {}).get("pages") or [{}])[0]
                except FetchError as exc:
                    log("  [gap] wiki page %s: %s" % (final, exc))
            revs = pg.get("revisions") or []
            if revs:
                found[t] = (((revs[0].get("slots") or {}).get("main") or {}).get("content") or "", final, revs[0].get("revid"))
    return found


def ridings(conn):
    """{2023 number: (today's name, province)} from the official 2025 rows and the boundary file."""
    out = {}
    for code, seat in conn.execute("SELECT current, seat FROM ca_seat_results WHERE source = ? AND election = '2025' "
                                   "AND position = 1", (official.SOURCE,)):
        out[code] = seat
    for f in official._geo():
        p = f.get("properties") or {}
        if p.get("cd"):
            out[p["cd"]] = p.get("n") or out.get(p["cd"])
    from src.ca_constituencies import PROVINCES
    return {c: (n, PROVINCES.get(c[:2], "")) for c, n in out.items() if n}


def find_articles(client, seats, log=print):
    """{2023 number: (text, title, revid)} for each riding with a federal article under its name; and the rest."""
    found, todo = {}, dict(seats)
    for pattern in PATTERNS:
        asked = {pattern.format(n): c for c, (n, _p) in todo.items()}
        got = fetch_pages(client, list(asked), ARTICLE_BATCH, log)
        for title, (text, final, rev) in got.items():
            code = asked[title]
            if is_federal(text, todo[code][1]):
                found[code] = (text, final, rev)
        todo = {c: v for c, v in todo.items() if c not in found}
        if not todo:
            break
    return found, todo


def history(client, articles, names, log=print):
    """{2023 number: [(result, url, revid), ...]} from each article and the templates it transcludes."""
    wanted = {}
    for code, (text, _t, _r) in articles.items():
        for name in TRANSCLUDED.findall(own_text(text, names.get(code, ""))):
            wanted.setdefault("Template:" + name.strip(), set()).add(code)
    tpl = fetch_pages(client, sorted(wanted), TEMPLATE_BATCH, log)
    out = {}
    for code, (text, title, rev) in articles.items():
        mine = own_text(text, names.get(code, ""))
        got = [(r, PAGE.format(quote(title.replace(" ", "_")), rev), rev) for r in results(mine, names.get(code))]
        for name in TRANSCLUDED.findall(mine):
            t = tpl.get("Template:" + name.strip())
            if t:
                got += [(r, PAGE.format(quote(t[1].replace(" ", "_")), t[2]), t[2]) for r in results(t[0], names.get(code))]
        out[code] = got
    return out


def rows_for(code, seat, got):
    """Rows before BEFORE for one riding (one result per election label: the first read wins)."""
    out, seen = [], set()
    for res, url, rev in got:
        year = int(re.search(r"\d{4}", res["label"]).group(0))
        if year >= BEFORE or res["label"] in seen:
            continue
        seen.add(res["label"])
        winners(res)
        rows = sorted(res["rows"], key=lambda r: (not r["elected"], -(r["votes"] or 0)))
        valid = res["valid"] or sum(r["votes"] or 0 for r in rows) or None
        won = [r for r in rows if r["elected"]]
        lost = [r for r in rows if not r["elected"]]
        majority = (won[-1]["votes"] - lost[0]["votes"]) if len(won) == 1 and lost and won[0]["votes"] and lost[0]["votes"] is not None else None
        for i, r in enumerate(rows, 1):
            out.append({"current": code, "election": res["label"], "poll_date": res["day"], "seat": seat,
                        "seat_code": None, "candidate": r["candidate"] or r["party"], "party": r["party"],
                        "votes": r["votes"], "share": r["share"], "change": r["change"], "position": i,
                        "elected": 1 if r["elected"] else 0, "incumbent": 0, "electorate": res["electorate"],
                        "turnout": valid, "majority": majority if i == 1 else None, "link": "same name",
                        "source": SOURCE, "url": url, "rev": str(rev) if rev else None})
    return out


def disagreements(conn, code, got):
    """Gap lines where the article gives an election we hold officially and differs from it."""
    out = []
    held = {}
    for el, cand, votes in conn.execute("SELECT election, candidate, votes FROM ca_seat_results WHERE current = ? "
                                        "AND source = ? AND position = 1", (code, official.SOURCE)):
        held[el] = (cand, votes)
    for res, url, _rev in got:
        if res["label"] not in held or not res["rows"]:
            continue
        top = max(res["rows"], key=lambda r: r["votes"] or 0)
        cand, votes = held[res["label"]]
        surname = (cand or "").split()[-1].lower() if cand else ""
        if (top["votes"] is not None and votes is not None and top["votes"] != votes) or \
                (surname and surname not in (top["candidate"] or "").lower()):
            out.append("{0} {1}: Wikipedia {2} {3}, Elections Canada {4} {5} ({6})".format(
                code, res["label"], top["candidate"], top["votes"], cand, votes, url))
    return out


def store(conn, code, rows, today):
    """This riding's Wikipedia rows replaced; an official row is never touched."""
    conn.execute("DELETE FROM ca_seat_results WHERE current = ? AND source = ?", (code, SOURCE))
    conn.executemany("INSERT OR IGNORE INTO ca_seat_results ({0}) VALUES ({1})".format(
        ", ".join(official.COLS), ", ".join("?" * len(official.COLS))),
        [tuple(dict(r, last_seen=today).get(c) for c in official.COLS) for r in rows])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--if-empty", action="store_true")
    args = ap.parse_args(argv)
    conn = db.init_db(db.connect(args.db))
    if args.if_empty and conn.execute("SELECT 1 FROM ca_seat_results WHERE source = ? LIMIT 1", (SOURCE,)).fetchone():
        print("ca_seat_results: Wikipedia history already held; nothing to do")
        return 0
    seats = ridings(conn)
    if not seats:
        print("ca_seat_results: no official 2025 rows yet (tools/pull_ca_seat_results.py first); nothing to do")
        return 0
    codes = sorted(seats)[:args.limit] if args.limit else sorted(seats)
    seats = {c: seats[c] for c in codes}
    client = guard(HttpClient(raw_dir=args.raw_dir, throttle=2.0), FEED)      # api.php is a documented API (robots_guard)
    gaps = []
    articles, missing = find_articles(client, seats, lambda m: gaps.append(m.replace("  [gap] ", "")))
    got = history(client, articles, {c: seats[c][0] for c in seats}, lambda m: gaps.append(m.replace("  [gap] ", "")))
    today = datetime.date.today().isoformat()
    total, with_rows, oldest = 0, 0, None
    for code in codes:
        rows = rows_for(code, seats[code][0], got.get(code, []))
        if code in articles:
            store(conn, code, rows, today)
            gaps += disagreements(conn, code, got.get(code, []))
        total += len(rows)
        with_rows += bool(rows)
        for r in rows:
            y = int(re.search(r"\d{4}", r["election"]).group(0))
            oldest = y if oldest is None or y < oldest else oldest
    conn.commit()
    print("ca_seat_results (wikipedia): {0} ridings asked, {1} articles, {2} with results before {3}, {4} rows, back to {5}".format(
        len(codes), len(articles), with_rows, BEFORE, total, oldest))
    if missing:
        names = sorted(n for n, _p in missing.values())
        print("  {0} ridings with no federal article under their name (no history, not guessed):".format(len(names)))
        for n in names:
            print("    " + n)
        gaps.append("{0} ridings with no federal Wikipedia article under their name: {1}".format(
            len(names), "; ".join(names)[:900]))
    for g in gaps:
        db.record_gap(conn, FEED, g)
        print("[gap] " + g)
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
