#!/usr/bin/env python3
"""Ireland's judgments from the Courts Service's own site, once a day, into
ie_rulings (src/court_sources/ie_official.py).

    python3 tools/ie_judgments.py                 # the daily read (the Mini, once switched on)
    python3 tools/ie_judgments.py --status        # switched on? read today? what is stored
    python3 tools/ie_judgments.py --fixtures DIR --db /tmp/ie-test.db
                                                  # a test collection from saved pages

SWITCHED OFF until the Courts Service's written yes (Conor O'Reilly, 23
December 2026). Off, the daily read prints why and exits 0, having made no
request; the owner scope in src/robots_guard.py refuses every courts.ie host
besides. docs/ie-judgments-reader.md says how to switch it on.

--fixtures serves the pages in DIR instead of the site (never a request):
list-IESC.html, list-IECA.html, list-IEHC.html for the three lists, and for
any other URL a file named after its path with "/" as "__"
(summaries__2026-iesc-51.html); a judgment page may drop "judgments/"
(2026-iesc-51-murphy-v-minister.html).
It is how the reader is tried on pages Chris saves by hand from a browser,
before switch-on. The once-a-day record is kept for real reads only.

The stopgap (BAILII and Irish Legal News, src/court_sources/ie.py, in the
Friday ie-weekly) carries on unchanged and leaves alone the rows written
here. ONE WRITER AT A TIME on data/parl-monitor.db.
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys
from urllib.parse import urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import courts, db  # noqa: E402
from src.court_sources import ie_official  # noqa: E402
from src.http import FetchError  # noqa: E402

FEED = "ie-courts"


class FixtureClient:
    """Pages from a folder, by the URL's last path part; never the network."""

    user_agent = ie_official.USER_AGENT

    def __init__(self, folder):
        self.folder = folder
        self.asked = []
        self.throttles = {}

    def set_host_throttle(self, host, seconds):
        self.throttles[host] = seconds

    def _path(self, url):
        for court, list_url in ie_official.LIST_URLS.items():
            if url == list_url:
                return os.path.join(self.folder, "list-{0}.html".format(court))
        path = urlsplit(url).path.strip("/")
        full = path.replace("/", "__")
        name = path.split("/", 1)[-1] if path.startswith("judgments/") else full
        for cand in (full, full + ".html", full + ".pdf", name, name + ".html", name + ".pdf"):
            if os.path.exists(os.path.join(self.folder, cand)):
                return os.path.join(self.folder, cand)
        return os.path.join(self.folder, name)

    def get_bytes(self, url, feed, slug, **kw):
        self.asked.append(url)
        path = self._path(url)
        if not os.path.exists(path):
            raise FetchError(url, feed, slug, 1, "no saved page {0}".format(os.path.basename(path)))
        with open(path, "rb") as fh:
            return fh.read()

    def get_text(self, url, feed, slug, **kw):
        return self.get_bytes(url, feed, slug).decode("utf-8", "replace")


def read_today(conn, today):
    return conn.execute("SELECT 1 FROM ie_official_reads WHERE date=?", (today,)).fetchone() is not None


def run(conn, client, today, since, log=print, env=None, enabled=None, record=True):
    """One read. Returns (requests, rows, new, gaps)."""
    known = {r[0]: r[1] for r in conn.execute(
        "SELECT ruling_key, source FROM {0}".format(courts.table("ie"))).fetchall()
        if r[1] == ie_official.SOURCE}
    rows, gaps, asked = ie_official.read(client, since, today, log=log, known=known, env=env,
                                         enabled=enabled,
                                         read_today=record and read_today(conn, today))
    tax = courts.load_taxonomy("ie")
    new = 0
    for row in rows:
        row.setdefault("court", "{0} of Ireland".format(row["formation"]))
        is_new, areas = courts.upsert(conn, "ie", row, tax, today)
        new += bool(is_new)
        if courts.on_ground(areas):
            log("  [court] ie {0} {1}: {2}".format(row.get("date"), row["ruling_key"],
                                                  (row.get("title") or "")[:90]))
    for g in gaps:
        db.record_gap(conn, FEED, g, today)
    if record and asked:
        conn.execute("INSERT OR REPLACE INTO ie_official_reads VALUES (?,?,?,?,?)",
                     (today, asked, len(rows), len(gaps),
                      datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")))
    conn.commit()
    return asked, len(rows), new, len(gaps)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--date", help="read as if on this ISO date")
    ap.add_argument("--since", help="judgments from this ISO date (default: 28 days back)")
    ap.add_argument("--fixtures", help="serve saved pages from this folder (no request is made)")
    ap.add_argument("--status", action="store_true", help="say whether it is on, and what is stored")
    args = ap.parse_args(argv)
    today = args.date or datetime.date.today().isoformat()
    since = args.since or (datetime.date.fromisoformat(today) - datetime.timedelta(days=28)).isoformat()
    why = ie_official.switch()
    if args.status:
        print("judgments.courts.ie reader: " + ("ON" if why is None else "OFF, " + why))
        if os.path.exists(args.db):
            conn = db.init_db(db.connect(args.db))
            last = conn.execute("SELECT date, requests, rows FROM ie_official_reads "
                                "ORDER BY date DESC LIMIT 1").fetchone()
            n = conn.execute("SELECT COUNT(*) FROM {0} WHERE source=?".format(courts.table("ie")),
                             (ie_official.SOURCE,)).fetchone()[0]
            print("last read: {0}; rows from the court's site: {1}".format(
                "{0} ({1} requests, {2} rows)".format(*last) if last else "never", n))
        return 0
    if args.fixtures:
        if args.db == os.path.join(ROOT, "data", "parl-monitor.db"):
            ap.error("--fixtures writes to a scratch store only: give --db")
        conn = db.init_db(db.connect(args.db))
        client = FixtureClient(args.fixtures)
        asked, n, new, gaps = run(conn, client, today, since, env={"MINI_JOB": "fixtures"},
                                  enabled=1, record=False)
        print("ie-official (fixtures {0}): {1} page(s) served, {2} judgment(s), {3} new, "
              "{4} gap(s)".format(args.fixtures, asked, n, new, gaps))
        return 3 if gaps else 0
    if why:
        print("ie-official: not read, " + why)
        return 0
    from src.http import HttpClient
    from src.robots_guard import guard
    conn = db.init_db(db.connect(args.db))
    client = guard(HttpClient(raw_dir=args.raw_dir, throttle=1.0, max_retries=1), FEED)
    asked, n, new, gaps = run(conn, client, today, since)
    print("ie-official: {0} request(s), {1} judgment(s), {2} new, {3} gap(s)".format(asked, n, new, gaps))
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
