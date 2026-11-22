#!/usr/bin/env python3
"""Belgium's Senate: the sitting senators, for the member cards and portraits.

    python3 tools/be_senators.py                  # read the roster, store it
    python3 tools/be_senators.py --dry-run        # read and print, store nothing
    python3 tools/be_senators.py --db /tmp/be.db --raw-dir /tmp/be-raw   # a scratch run

28 October 2026 (Chris: "Store senators, cards and portraits"). The Senate's
own site answers every program, robots.txt included, with a Cloudflare
challenge (www.senate.be and senate.be, our honest user agent and a browser
one alike, 28 October 2026). A challenge is a bot check, and none is ever
bypassed (docs/api-notes.md). So the roster comes from elsewhere:

  * THE ROSTER: the Dutch Wikipedia's "Samenstelling Belgische Senaat
    2024-2029", section "Lijst van de senatoren": one row per sitting
    senator (60), with party, language group and designation ("Gecoöpteerd",
    "Door en uit het Vlaams Parlement" ...). A senator who left has no row;
    the successor's remarks name them ("Vervangt vanaf ..."). Read through
    the MediaWiki Action API (action=parse, the page's wikitext), a
    documented API for programs (src/robots_guard.DOCUMENTED_APIS).
  * THE KEY: each row's article, resolved to its Wikidata item through the
    page's links (generator=links, prop=pageprops, wikibase_item; redirects
    followed). The item is the senator's key in be_senators: never a name.
    A row whose article has no item is a [gap] line and is not stored.
    Wikidata's own position statements are NOT the roster: on 28 October
    2026 they listed 41 "current" senators of 60, 8 of them gone.
  * THE SENATE'S OWN ID: the Belgian Senate person ID (Wikidata P3298),
    where Wikidata records it, for the link to the senator's page on
    senate.be (a link only; never fetched). One SPARQL request.

A roster that parses to fewer than MIN_ROSTER senators is refused (a
changed page must not empty the Senate): nothing is stored, the run exits 1.

Weekly, a step of jobs/be-weekly.sh. Three requests. Writes be_senators and
the shared gaps table only. ONE WRITER AT A TIME on the store.
"""

from __future__ import annotations

import argparse
import datetime
import html
import os
import re
import sys
from urllib.parse import quote, urlencode

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import be_store, db  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

FEED = "be-senators"
API = "https://nl.wikipedia.org/w/api.php"
SPARQL = "https://query.wikidata.org/sparql"
PAGE = "Samenstelling Belgische Senaat 2024-2029"
SECTION = "Lijst van de senatoren"
LEGISLATURE = 8                     # the Senate's 8th legislature, 2024-2029
MIN_ROSTER = 50                     # of 60 seats
SENATE_ID_PROP = "P3298"            # Belgian Senate person ID
SENATE_PAGE = "https://www.senate.be/www/?MIval=showSenator&ID={0}&LANG=nl"
WIKI_PAGE = "https://nl.wikipedia.org/wiki/" + quote(PAGE.replace(" ", "_"))

_LINK = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]*))?\]\]")
_SORTNAAM = re.compile(r"\{\{\s*SortNaam\s*\|([^}]*)\}\}", re.I)


def parse_url(page=PAGE):
    return API + "?" + urlencode([("format", "json"), ("action", "parse"),
                                  ("prop", "wikitext|revid"), ("formatversion", "2"),
                                  ("page", page)])


def links_url(page=PAGE):
    return API + "?" + urlencode([("format", "json"), ("action", "query"),
                                  ("formatversion", "2"), ("redirects", "1"),
                                  ("generator", "links"), ("gplnamespace", "0"),
                                  ("gpllimit", "max"), ("prop", "pageprops"),
                                  ("ppprop", "wikibase_item"), ("titles", page)])


def plain(text):
    """Wikitext to plain text: links to their label, entities decoded."""
    text = _LINK.sub(lambda m: m.group(2) if m.group(2) is not None else m.group(1), text or "")
    return " ".join(html.unescape(text).split())


def title_key(title):
    """MediaWiki's own title form: spaces, first letter upper case."""
    t = " ".join((title or "").replace("_", " ").split())
    return t[:1].upper() + t[1:]


def section(wikitext, heading=SECTION):
    """The text of one == heading == section, up to the next heading of the same level."""
    m = re.search(r"^==\s*" + re.escape(heading) + r"\s*==\s*$", wikitext or "", re.M)
    if not m:
        return ""
    rest = wikitext[m.end():]
    nxt = re.search(r"^==[^=].*==\s*$", rest, re.M)
    return rest[:nxt.start()] if nxt else rest


def parse_roster(wikitext):
    """[{name, title, party, language_group, designation, coopted, notes}] from
    the senators table, in the page's order."""
    body = section(wikitext)
    start = body.find("{|")
    end = body.find("\n|}", start)
    if start < 0:
        return []
    table = body[start:end if end > 0 else len(body)]
    out = []
    for chunk in re.split(r"\n\|-[^\n]*", table)[1:]:
        line = " ".join(l.strip() for l in chunk.strip().splitlines())
        if not line.startswith("|") or line.startswith("|}"):
            continue
        cells = [c.strip() for c in line[1:].split("||")]
        if len(cells) < 4:
            continue
        m = _SORTNAAM.search(cells[0])
        if m:
            parts = [p.strip() for p in m.group(1).split("|")]
            name = " ".join(p for p in parts[:2] if p)
            title = parts[2] if len(parts) > 2 and parts[2] else name
        else:
            link = _LINK.search(cells[0])
            if not link:
                continue
            title = link.group(1).strip()
            name = plain(cells[0])
        designation = plain(cells[3])
        out.append({"name": name, "title": title_key(title), "party": plain(cells[1]) or None,
                    "language_group": plain(cells[2]) or None, "designation": designation or None,
                    "coopted": int(designation.lower().startswith("gecoöpteerd")),
                    "notes": plain(cells[4]) if len(cells) > 4 and cells[4] else None})
    return out


def parse_items(reply):
    """{title: QID} from the links reply, with each redirect's source title too."""
    q = (reply or {}).get("query") or {}
    items = {}
    for p in q.get("pages") or []:
        qid = ((p.get("pageprops") or {}).get("wikibase_item") or "")
        if re.fullmatch(r"Q\d+", qid):
            items[title_key(p.get("title"))] = qid
    for kind in ("normalized", "redirects"):
        for r in q.get(kind) or []:
            to = items.get(title_key(r.get("to")))
            if to:
                items.setdefault(title_key(r.get("from")), to)
    return items


def resolve(rows, items):
    """(rows with 'key', unresolved rows): each row's article to its item."""
    got, missing = [], []
    for r in rows:
        qid = items.get(r["title"])
        (got if qid else missing).append(dict(r, key=qid) if qid else r)
    keys = [r["key"] for r in got]
    dup = {k for k in keys if keys.count(k) > 1}
    if dup:
        # Two rows on one item is a page error: neither is trusted.
        missing += [r for r in got if r["key"] in dup]
        got = [r for r in got if r["key"] not in dup]
    return got, missing


def senate_ids_query(qids):
    return ("SELECT ?item ?id WHERE {\n  VALUES ?item { " + " ".join("wd:" + q for q in qids)
            + " }\n  ?item wdt:" + SENATE_ID_PROP + " ?id .\n}")


def parse_senate_ids(reply):
    out = {}
    for b in ((reply or {}).get("results") or {}).get("bindings") or []:
        qid = ((b.get("item") or {}).get("value") or "").rsplit("/", 1)[-1]
        sid = ((b.get("id") or {}).get("value") or "").strip()
        if qid and re.fullmatch(r"\d{1,6}", sid):
            out.setdefault(qid, sid)
    return out


def read_roster(client):
    """(rows, unresolved, revid) from the two Wikipedia requests."""
    parsed = client.get_json(parse_url(), FEED, "nl-parse")
    p = (parsed or {}).get("parse") or {}
    rows = parse_roster(p.get("wikitext") or "")
    items = parse_items(client.get_json(links_url(), FEED, "nl-links"))
    got, missing = resolve(rows, items)
    return got, missing, p.get("revid")


def senate_ids(client, qids):
    if not qids:
        return {}
    url = SPARQL + "?format=json&query=" + quote(senate_ids_query(sorted(qids)), safe="")
    return parse_senate_ids(client.get_json(url, FEED, "wikidata-senate-ids"))


def store(conn, rows, ids, today, legislature=LEGISLATURE):
    if len(rows) < MIN_ROSTER:
        raise ValueError("the roster parsed to {0} senator(s), fewer than {1}: nothing "
                         "stored".format(len(rows), MIN_ROSTER))
    for r in rows:
        conn.execute(
            "INSERT INTO be_senators (senator_key, name, party, language_group, designation, "
            "coopted, notes, senate_id, legislature, current, first_seen, last_seen) "
            "VALUES (?,?,?,?,?,?,?,?,?,1,?,?) ON CONFLICT(senator_key) DO UPDATE SET "
            "name=excluded.name, party=excluded.party, language_group=excluded.language_group, "
            "designation=excluded.designation, coopted=excluded.coopted, notes=excluded.notes, "
            "senate_id=COALESCE(excluded.senate_id, be_senators.senate_id), "
            "legislature=excluded.legislature, current=1, last_seen=excluded.last_seen",
            (r["key"], r["name"], r["party"], r["language_group"], r["designation"],
             r["coopted"], r["notes"], ids.get(r["key"]), legislature, today, today))
    now = sorted(r["key"] for r in rows)
    conn.execute("UPDATE be_senators SET current=0 WHERE senator_key NOT IN ({0})".format(
        ",".join("?" * len(now))), now)
    conn.commit()
    return len(rows)


def _gap(conn, today, detail):
    conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)",
                 (today, FEED, detail))


def make_client(raw_dir=None):
    client = guard(HttpClient(raw_dir=raw_dir or os.path.join(ROOT, "data", "raw")), FEED)
    for host in ("nl.wikipedia.org", "query.wikidata.org"):
        client.set_host_throttle(host, 1.0)
    return client


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", help="archive raw payloads here instead of data/raw")
    ap.add_argument("--dry-run", action="store_true", help="read and print, store nothing")
    args = ap.parse_args()
    client = make_client(args.raw_dir)
    today = datetime.date.today().isoformat()
    try:
        rows, missing, revid = read_roster(client)
    except (FetchError, ValueError) as exc:
        print("  [gap] be-senators: the roster was not read ({0})".format(str(exc)[:100]))
        if not args.dry_run:
            conn = db.init_db(db.connect(args.db))
            _gap(conn, today, "roster: {0}".format(exc))
            conn.commit()
            conn.close()
        return 1
    try:
        ids = senate_ids(client, [r["key"] for r in rows])
    except (FetchError, ValueError) as exc:
        ids = {}
        print("  [gap] be-senators: the Senate IDs were not read ({0})".format(str(exc)[:100]))
    print("be-senators: {0} senator(s) on {1} (revision {2}), {3} with the Senate's ID, "
          "{4} unresolved".format(len(rows), PAGE, revid, len(ids), len(missing)))
    for r in missing:
        print("  [gap] be-senators: no Wikidata item for {0!r} ({1})".format(r["name"], r["title"]))
    if args.dry_run:
        for r in rows:
            print("  {0:<11} {1:<28} {2:<14} {3:<10} {4}".format(
                r["key"], r["name"], r["party"] or "-", r["language_group"] or "-",
                r["designation"] or "-"))
        return 0
    conn = db.init_db(db.connect(args.db))
    be_store.ensure_schema(conn)
    for r in missing:
        _gap(conn, today, "no Wikidata item for {0}".format(r["title"]))
    try:
        n = store(conn, rows, ids, today)
    except ValueError as exc:
        _gap(conn, today, str(exc))
        conn.commit()
        conn.close()
        print("  [gap] be-senators: {0}".format(exc))
        return 1
    conn.commit()
    conn.close()
    print("be-senators: {0} sitting senator(s) stored".format(n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
