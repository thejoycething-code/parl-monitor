#!/usr/bin/env python3
"""Argentina's Congress in the news: Parlamentario.com's headlines on our ground.

    python3 tools/ar_news.py                    # read back to the newest stored date
    python3 tools/ar_news.py --since 2026-11-01
    python3 tools/ar_news.py --reclassify       # offline, after a taxonomy-es change

Chris, 19 November 2026 ("News watch and YouTube", the workaround while every
hcdn.gob.ar host is down for the Cámara's preventive maintenance): the
Diputados bills, committee meetings and votes on our ground as a parliamentary
news site reports them, until the Cámara's own register, agenda and actas
answer again (tools/ar_rollcalls.py, tools/ar_hcdn_actas.py).

Read: www.parlamentario.com/feed/, then /feed/?paged=N, the site's WordPress RSS (robots.txt
allows everything; keyless; about two days an RSS page), newest first, until a
page's oldest item is older than the cutoff. Every response goes through
src/http.py and src/robots_guard: the CitizenGO User-Agent, throttled,
robots.txt asked, archived before parsing.

WHAT IS KEPT. The site's terms (clause 12(b)) forbid copying its content
without authorisation, so only what a feed reader shows is stored: the
headline, the link, the date, the site's categories and the feed's own short
summary, clipped to SUMMARY_CHARS. The article itself (content:encoded) is
never stored or published; the edition shows a headline and a link.

Classification is the shared taxonomy-es loaded for code `ar` (accent-folded,
guards and vetoes applied), on the headline and the summary (areas) and on
the headline alone (title_areas). Nothing here is published raw: the edition
(src/editions/ar.py) lists only headlines that matched on their own words.
"""

from __future__ import annotations

import argparse
import datetime
import email.utils
import html
import json
import os
import re
import sqlite3
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ar_store, db, filter as filt  # noqa: E402

FEED = "ar-news"
SOURCE = "Parlamentario.com"
FIRST = "https://www.parlamentario.com/feed/"
LIST = FIRST + "?paged={0}"     # page 2 on; ?paged=1 is a 301 to FIRST (measured 19 November 2026)
TAXONOMY_ES = os.path.join(ROOT, "config", "taxonomy-es.yaml")
THROTTLE_S = 3.0
MAX_PAGES = 12          # about 24 days; a week is about four pages
FIRST_RUN_DAYS = 21
OVERLAP_DAYS = 2
SUMMARY_CHARS = 400
AR_UTC_OFFSET = datetime.timedelta(hours=-3)   # Argentina keeps no summer time


def _text(el):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", el or "")).split())


def _date(pub):
    """The item's date in Buenos Aires, from an RFC 822 pubDate; None if unreadable."""
    try:
        when = email.utils.parsedate_to_datetime(pub or "")
    except (TypeError, ValueError):
        return None
    if when is None:
        return None
    if when.tzinfo is not None:
        when = (when.astimezone(datetime.timezone.utc) + AR_UTC_OFFSET).replace(tzinfo=None)
    return when.date().isoformat()


def parse_feed(xml_text):
    """[{url, date, title, summary, categories}] from one RSS page, as served
    (newest first). The summary is the feed's description, tags stripped and
    the WordPress '[…]' tail dropped; content:encoded is never read."""
    try:
        root = ET.fromstring((xml_text or "").strip().encode("utf-8"))
    except ET.ParseError:
        return []
    out = []
    for item in root.iter("item"):
        url = (item.findtext("link") or "").strip()
        date = _date(item.findtext("pubDate"))
        if not url or not date:
            continue
        summary = _text(item.findtext("description"))
        summary = re.sub(r"\s*(\[(…|&#8230;|\.\.\.)\]|The post .*)$", "", summary).strip()
        cats = []
        for c in item.findall("category"):
            name = " ".join((c.text or "").split())
            if name and name not in cats:
                cats.append(name)
        out.append({"url": url, "date": date, "title": _text(item.findtext("title")),
                    "summary": summary[:SUMMARY_CHARS], "categories": cats})
    return out


def load_taxonomy(path=TAXONOMY_ES):
    return filt.load_taxonomy(path, country="ar") if os.path.exists(path) else None


_NO_WATCH = filt.Watchlist(entities=[], bill_titles=[], act_shorts=[])


def classify(tax, title, summary):
    """(areas, matched_terms, tier); areas None when there is no taxonomy."""
    if tax is None:
        return None, [], None
    res = filt.filter_item(tax, _NO_WATCH, title or "", summary or "")
    return sorted(set(res.issue_areas or [])), list(res.matched_terms or []), res.tier


def _dumps(v):
    return None if v is None else json.dumps(v, ensure_ascii=False)


def title_areas(tax, title):
    """The headline's own areas. The edition lists only these: the first live
    read (19 November 2026, 279 headlines) matched opinion pieces on the Pope
    through 'Iglesia' in their summaries, while every clear hit (the 'Latidos'
    abortion bill, ESI, suicide prevention) matched on its headline."""
    return classify(tax, title, "")[0]


def store(conn, it, tax, today):
    areas, terms, tier = classify(tax, it["title"], it["summary"])
    conn.execute(
        "INSERT INTO ar_news (url, date, title, summary, categories, source, areas, title_areas, "
        "matched_terms, tier, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(url) DO UPDATE SET date=excluded.date, title=excluded.title, "
        "summary=excluded.summary, categories=excluded.categories, areas=excluded.areas, "
        "title_areas=excluded.title_areas, matched_terms=excluded.matched_terms, "
        "tier=excluded.tier, last_seen=excluded.last_seen",
        (it["url"], it["date"], it["title"], it["summary"], _dumps(it["categories"]), SOURCE,
         _dumps(areas), _dumps(title_areas(tax, it["title"])), _dumps(terms), tier, today, today))
    return areas


def reclassify(conn, tax):
    n = 0
    for url, title, summary in conn.execute("SELECT url, title, summary FROM ar_news").fetchall():
        areas, terms, tier = classify(tax, title, summary)
        conn.execute("UPDATE ar_news SET areas=?, title_areas=?, matched_terms=?, tier=? "
                     "WHERE url=?", (_dumps(areas), _dumps(title_areas(tax, title)), _dumps(terms),
                                     tier, url))
        n += 1
    conn.commit()
    return n


def page_url(page):
    return FIRST if page == 1 else LIST.format(page)


def collect(conn, client, since, today, tax, max_pages=MAX_PAGES):
    """Walk the feed back to `since`. Returns (listed, new, on our ground among the new)."""
    listed = new = on = 0
    known = {r[0] for r in conn.execute("SELECT url FROM ar_news")}
    for page in range(1, max_pages + 1):
        items = parse_feed(client.get_text(page_url(page), FEED, "feed-p{0}".format(page)))
        if not items:
            break
        for it in items:
            if it["date"] < since:
                continue
            listed += 1
            areas = store(conn, it, tax, today)
            if it["url"] not in known:
                known.add(it["url"])
                new += 1
                on += 1 if areas else 0
        conn.commit()
        if min(it["date"] for it in items) < since:
            break
    return listed, new, on


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--since", help="ISO date; default: the newest stored item less two days")
    ap.add_argument("--reclassify", action="store_true")
    ap.add_argument("--max-pages", type=int, default=MAX_PAGES)
    args = ap.parse_args(argv)
    conn = db.connect(args.db)
    ar_store.ensure_schema(conn)
    tax = load_taxonomy()
    if args.reclassify:
        print("ar-news: reclassified {0} item(s)".format(reclassify(conn, tax)))
        return 0
    today = datetime.date.today().isoformat()
    newest = conn.execute("SELECT MAX(date) FROM ar_news").fetchone()[0]
    since = args.since or (
        (datetime.date.fromisoformat(newest) - datetime.timedelta(days=OVERLAP_DAYS)).isoformat()
        if newest else
        (datetime.date.today() - datetime.timedelta(days=FIRST_RUN_DAYS)).isoformat())
    from src.http import FetchError, HttpClient
    from src.robots_guard import guard
    client = guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"), throttle=THROTTLE_S), FEED)
    try:
        listed, new, on = collect(conn, client, since, today, tax, args.max_pages)
    except FetchError as exc:
        conn.commit()
        print("  [gap] ar-news: {0}".format(exc))
        return 3
    conn.row_factory = sqlite3.Row
    total = conn.execute("SELECT COUNT(*) FROM ar_news").fetchone()[0]
    print("ar-news: {0} headline(s) listed since {1}, {2} new ({3} on our ground); store: {4}"
          .format(listed, since, new, on, total))
    return 0


if __name__ == "__main__":
    sys.exit(main())
