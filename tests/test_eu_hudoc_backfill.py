"""ECHR judgments from HUDOC's RSS feed (16 December 2026). No network."""

import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import eu_hudoc_backfill as hb  # noqa: E402
from src import db  # noqa: E402

RSS = ("<?xml version='1.0'?><rss version='2.0'><channel>"
       "<item><title>CASE OF A.P., GARÇON AND NICOT v. FRANCE</title>"
       "<link>https://hudoc.echr.coe.int/eng?i=001-172913</link>"
       "<description>79885/12 - Chamber Judgment</description>"
       "<pubDate>Thu, 06 Apr 2017 00:00:00 GMT</pubDate></item>"
       "<item><title>X v. FRANCE</title><link>https://hudoc.echr.coe.int/eng?i=001-170000</link>"
       "<description>1/15 - Communicated Case</description>"
       "<pubDate>Mon, 02 Jan 2017 00:00:00 GMT</pubDate></item></channel></rss>")


class Client:
    def __init__(self):
        self.urls = []

    def get_text(self, url, feed, slug, archive=True):
        self.urls.append(url)
        return RSS


class HudocTests(unittest.TestCase):
    def test_the_feed_url_names_the_term_and_the_year(self):
        url = hb.feed_url("gender reassignment", 2017, 50)
        self.assertIn("start=50", url)
        import urllib.parse
        q = urllib.parse.unquote(url)
        self.assertIn('"gender reassignment"', q)
        self.assertIn('kpdate>="2017-01-01"', q)
        self.assertIn('kpdate<="2017-12-31"', q)

    def test_only_judgments_on_our_ground_are_stored_once(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        client = Client()
        read, stored, gaps = hb.run(conn, client, [2017], "2026-12-16", terms=["gender reassignment"],
                                    log=lambda *a: None, sleep=lambda s: None)
        self.assertEqual((read, stored, gaps, len(client.urls)), (2, 1, [], 1))
        row = conn.execute("SELECT item_id, doc_type, date, conclusion FROM eu_judgments").fetchone()
        self.assertEqual(tuple(row), ("001-172913", "Chamber Judgment", "2017-04-06",
                                      "found by search term: gender reassignment"))
        hb.run(conn, Client(), [2017], "2026-12-17", terms=["gender reassignment"],
               log=lambda *a: None, sleep=lambda s: None)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM eu_judgments").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
