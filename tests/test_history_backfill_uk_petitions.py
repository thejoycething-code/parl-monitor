"""The UK petitions archive for the history backfill (23 October 2026:
Chris, "backfill everyone back to 2010"). No network."""

import datetime
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import uk_petitions as up  # noqa: E402
from src import db  # noqa: E402


class Client:
    def __init__(self, pages):
        self.pages, self.urls = list(pages), []

    def get_json(self, url, feed, slug, archive=True):
        self.urls.append(url)
        return self.pages.pop(0)


def row(pid, action):
    return {"id": pid, "type": "archived-petition", "attributes": {
        "action": action, "background": "", "state": "closed", "signature_count": 20000,
        "opened_at": "2016-01-01T00:00:00Z", "closed_at": "2016-07-01T00:00:00Z"}}


class ArchiveTests(unittest.TestCase):
    def test_archive_keeps_ours_with_the_archive_url(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        conn.row_factory = sqlite3.Row
        client = Client([{"data": [row(1, "Ban abortion after 12 weeks"), row(2, "Fix the potholes")],
                          "links": {"next": "https://petition.parliament.uk/archived/petitions.json?page=2"}},
                         {"data": [], "links": {"next": None}}])
        tax = up.filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
        wl = up.filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
        sweep = up.Sweep(client, conn, tax, wl, datetime.date(2026, 10, 23), log=lambda *a: None)
        pages, kept = sweep.archive()
        self.assertEqual(pages, 2)
        self.assertIn("/archived/petitions.json", client.urls[0])
        urls = [r[0] for r in conn.execute("SELECT url FROM uk_petitions")]
        self.assertEqual(kept, len(urls))
        self.assertEqual(kept, 1)
        self.assertTrue(all(u.startswith(up.ARCHIVE_PAGE.format("")) for u in urls))


if __name__ == "__main__":
    unittest.main()
