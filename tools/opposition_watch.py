#!/usr/bin/env python3
"""What the campaigns on the other side are saying, and which members carry their lines.

    python3 tools/opposition_watch.py            # read the feeds, match Parliament, DM what is new
    python3 tools/opposition_watch.py --no-dm
    python3 tools/opposition_watch.py --status

Chris, 22 November 2026 ("build 4"): see the other side's push before the
vote, not after. Two halves:

  * THEIR OUTPUT: each organisation's news feed in config/opposition.yaml,
    read through src/http.py and the robots guard, kept in opposition_items
    when the taxonomy matches it (src/filter.py, tier 1 or a watchlist hit).
  * WHO CARRIES IT: members naming one of those organisations in a speech,
    question or motion we hold (mp_events excerpts and lines), kept in
    opposition_echoes. Naming is not agreeing: a member may cite them to
    disagree. The DM says "named", never "echoed".

Run weekly by jobs/social-posts.sh (Tuesdays). A DM to Chris lists what is
new since the last run; nothing new, no DM. Never fails the job: a feed that
does not answer is a gap line.
"""

from __future__ import annotations

import argparse
import datetime
import email.utils
import html
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt, stance  # noqa: E402

FEED = "opposition"
CONFIG = os.path.join(ROOT, "config", "opposition.yaml")
LOOK_BACK_DAYS = 60
MAX_DM_ITEMS = 12


def load(path=CONFIG):
    with open(path, encoding="utf-8") as fh:
        return (yaml.safe_load(fh) or {}).get("orgs") or []


def _text(el, tag):
    got = el.find(tag)
    return (got.text or "").strip() if got is not None and got.text else ""


def _date(raw):
    raw = (raw or "").strip()
    if not raw:
        return None
    try:
        return email.utils.parsedate_to_datetime(raw).date().isoformat()
    except (TypeError, ValueError):
        m = re.match(r"(\d{4}-\d\d-\d\d)", raw)
        return m.group(1) if m else None


def plain(text):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text or "")).split())


def parse_feed(text):
    """[(url, title, published, summary)] from RSS 2.0 or Atom."""
    try:
        root = ET.fromstring(text.encode("utf-8") if isinstance(text, str) else text)
    except ET.ParseError:
        return []
    out = []
    for it in root.iter("item"):
        out.append((_text(it, "link"), plain(_text(it, "title")), _date(_text(it, "pubDate")),
                    plain(_text(it, "description"))[:1200]))
    atom = "{http://www.w3.org/2005/Atom}"
    for it in root.iter(atom + "entry"):
        link = it.find(atom + "link")
        out.append(((link.get("href") if link is not None else "") or "", plain(_text(it, atom + "title")),
                    _date(_text(it, atom + "updated") or _text(it, atom + "published")),
                    plain(_text(it, atom + "summary") or _text(it, atom + "content"))[:1200]))
    return [r for r in out if r[0]]


def read_feeds(conn, client, orgs, tax, wl, today, log=print):
    """New items kept: [(org, title, url, published, areas)]."""
    conn.execute(db.OPPOSITION_ITEMS_SQL)
    new = []
    for org in orgs:
        if not org.get("feed"):
            continue
        try:
            text = client.get_text(org["feed"], FEED, re.sub(r"\W+", "-", org["name"].lower()).strip("-")) or ""
        except Exception as exc:                            # noqa: BLE001
            log("  [gap] {0}: {1}: {2}".format(FEED, org["name"], str(getattr(exc, "cause", exc))[:160]))
            continue
        items = parse_feed(text)
        if not items:
            log("  [gap] {0}: {1}: the feed held no items".format(FEED, org["name"]))
        for url, title, published, summary in items:
            if conn.execute("SELECT 1 FROM opposition_items WHERE url = ?", (url,)).fetchone():
                continue
            r = filt.filter_item(tax, wl, summary, title=title)
            if not (r and (r.tier == 1 or r.watchlist_hits)):
                continue
            areas = [a for a in r.issue_areas if a not in stance.HIDDEN_AREAS]
            conn.execute("INSERT INTO opposition_items (url, org, title, published, summary, areas, matched_terms, "
                         "tier, first_seen) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                         (url, org["name"], title, published, summary, json.dumps(areas),
                          json.dumps(sorted(set(r.matched_terms or []))), r.tier, today))
            new.append((org["name"], title, url, published, areas))
        conn.commit()
    return new


def find_echoes(conn, orgs, today, look_back=LOOK_BACK_DAYS):
    """New members naming an organisation in Parliament: [(org, member_id, date, line, ref)]."""
    conn.execute(db.OPPOSITION_ECHOES_SQL)
    since = (datetime.date.fromisoformat(today) - datetime.timedelta(days=look_back)).isoformat()
    rows = conn.execute("SELECT ref, member_id, date, line, COALESCE(excerpt, '') FROM mp_events "
                        "WHERE kind IN ('debate', 'pq', 'edm') AND date >= ?", (since,)).fetchall()
    new = []
    for org in orgs:
        pats = [re.compile(r"\b{0}\b".format(re.escape(n)))          # proper names: case kept ("stonewall" is a verb)
                for n in org.get("names") or [org["name"]]]
        for ref, mid, date, line, excerpt in rows:
            if not any(p.search(line or "") or p.search(excerpt) for p in pats):
                continue
            cur = conn.execute("INSERT OR IGNORE INTO opposition_echoes (ref, member_id, org, date, line, first_seen) "
                               "VALUES (?, ?, ?, ?, ?, ?)", (ref, mid, org["name"], date, line, today))
            if cur.rowcount:
                new.append((org["name"], mid, date, line, ref))
    conn.commit()
    return new


def message(items, echoes, names, today):
    if not (items or echoes):
        return None
    out = ["*The other side this week* ({0})".format(today)]
    if items:
        out.append("\n*What they published on our issues* ({0})".format(len(items)))
        for org, title, url, published, _areas in items[:MAX_DM_ITEMS]:
            out.append("• {0}: <{1}|{2}>{3}".format(org, url, title.replace("|", "/").replace(">", ""),
                                                    " ({0})".format(published) if published else ""))
        if len(items) > MAX_DM_ITEMS:
            out.append("• and {0} more (opposition_items)".format(len(items) - MAX_DM_ITEMS))
    if echoes:
        out.append("\n*Members naming them in Parliament* ({0}; naming is not agreeing)".format(len(echoes)))
        for org, mid, date, line, _ref in echoes[:MAX_DM_ITEMS]:
            out.append("• {0} named {1}, {2}: {3}".format(names.get(mid, "member {0}".format(mid)), org, date,
                                                          (line or "")[:140]))
        if len(echoes) > MAX_DM_ITEMS:
            out.append("• and {0} more (opposition_echoes)".format(len(echoes) - MAX_DM_ITEMS))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-dm", action="store_true")
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args(argv)
    conn = db.connect(os.path.join(ROOT, "data", "parl-monitor.db"))
    conn.execute(db.OPPOSITION_ITEMS_SQL)
    conn.execute(db.OPPOSITION_ECHOES_SQL)
    if args.status:
        for org, n, last in conn.execute("SELECT org, COUNT(*), MAX(published) FROM opposition_items GROUP BY 1"):
            print("{0}: {1} item(s), latest {2}".format(org, n, last))
        print("{0} naming(s) in Parliament".format(conn.execute("SELECT COUNT(*) FROM opposition_echoes").fetchone()[0]))
        return 0
    from src import publish, robots_guard
    from src.http import HttpClient
    today = datetime.date.today().isoformat()
    orgs = load()
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    client = robots_guard.guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), FEED)
    items = read_feeds(conn, client, orgs, tax, wl, today)
    echoes = find_echoes(conn, orgs, today)
    print("opposition watch: {0} new item(s) on our issues, {1} new naming(s) in Parliament".format(
        len(items), len(echoes)))
    text = message(items, echoes, dict(conn.execute("SELECT id, name FROM members")), today)
    if text and not args.no_dm:
        try:
            result = publish.slack_dm(publish.load_secrets(), text)
            print("DM: {0}".format(result.get("error") or result.get("skipped") or "sent"))
        except Exception as exc:                            # noqa: BLE001
            print("  [gap] {0}: DM not sent ({1})".format(FEED, exc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
