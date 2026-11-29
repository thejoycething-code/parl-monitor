"""Lords divisions: the list is paged, and a bare omnibus Bill title opens nothing."""

import datetime
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import filter as filt
from src.ingest import divisions

TAX = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
WL = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))


class PagedClient:
    def __init__(self, total):
        self.total, self.urls = total, []

    def get_json(self, url, feed, slug, timeout=None):
        self.urls.append((url, slug))
        q = dict(p.split("=", 1) for p in url.split("?", 1)[1].split("&"))
        skip, take = int(q["skip"]), int(q["take"])
        return [{"divisionId": i, "date": "2026-03-02T00:00:00", "number": i,
                 "title": "Crime and Policing Bill"}
                for i in range(skip, min(skip + take, self.total))]


class LordsListTests(unittest.TestCase):
    def test_every_page_is_read(self):
        # Unpaged, the API returns 25 and says nothing of the rest.
        client = PagedClient(230)
        got = divisions.fetch_lords_divisions(client, "2026-03-01", "2026-03-31")
        self.assertEqual(len(got), 230)
        self.assertEqual(len(client.urls), 3)
        # The first page keeps the slug the weekly has always archived under.
        self.assertEqual(client.urls[0][1], "lords-2026-03-01-2026-03-31")
        self.assertEqual(len({slug for _, slug in client.urls}), 3)

    def test_an_exact_page_asks_once_more(self):
        client = PagedClient(100)
        self.assertEqual(len(divisions.fetch_lords_divisions(client, "2026-03-01", "2026-03-31")), 100)
        self.assertEqual(len(client.urls), 2)


class BroadOnlyTests(unittest.TestCase):
    def check(self, title):
        return filt.broad_only(filt.filter_item(TAX, WL, title), WL)

    def test_omnibus_bills_named_alone(self):
        self.assertTrue(self.check("Crime and Policing Bill"))
        self.assertTrue(self.check("Children’s Wellbeing and Schools Bill"))

    def test_single_issue_bills_and_terms_still_open_the_title_route(self):
        self.assertFalse(self.check("Terminally Ill Adults (End of Life) Bill"))
        self.assertFalse(self.check("Border Security, Asylum and Immigration Bill"))
        self.assertFalse(self.check("Abortion (Northern Ireland) Regulations 2020"))

    def test_no_match_is_not_broad_only(self):
        self.assertFalse(self.check("Railways Bill"))
        self.assertFalse(filt.broad_only(None, WL))


if __name__ == "__main__":
    unittest.main()
