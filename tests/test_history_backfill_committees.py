"""UK and EU committee history for the backfill (23 October 2026: Chris,
"backfill everyone back to 2010"). No network."""

import os
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import eu_committees  # noqa: E402
import uk_committees_history as ukc  # noqa: E402
from src import db  # noqa: E402


class Client:
    def __init__(self, pages):
        self.pages, self.urls = list(pages), []

    def get_json(self, url, feed, slug, archive=True, timeout=None):
        self.urls.append(url)
        return self.pages.pop(0)


def pub(i, desc):
    return {"id": i, "description": desc, "type": {"id": 1, "name": "Report"},
            "committee": {"name": "Health Committee", "house": "Commons"},
            "publicationStartDate": "2014-03-01T00:00:00"}


class CommitteesTests(unittest.TestCase):
    def test_uk_a_year_of_reports_on_our_ground_apart_from_items(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        client = Client([{"items": [pub(1, "Abortion services in England"), pub(2, "Bus fares")],
                          "totalResults": 2}])
        tax = ukc.filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
        wl = ukc.filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
        listed, kept = ukc.pull(conn, client, 2014, tax, wl, "2026-10-23")
        self.assertEqual((listed, kept), (2, 1))
        self.assertIn("StartDate=2014-01-01&EndDate=2014-12-31", client.urls[0])
        self.assertEqual(conn.execute("SELECT publication_id FROM uk_committee_pubs_history")
                         .fetchall(), [(1,)])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM items").fetchone()[0], 0)

    def test_eu_documents_of_a_past_year(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        client = Client([{"data": []}])
        with mock.patch.object(eu_committees.filt, "load_taxonomy"), \
                mock.patch.object(eu_committees.filt, "load_watchlist"):
            got = eu_committees.pull_docs(conn, client, "2026-10-23", year=2015, cap=3000)
        self.assertEqual(got, (0, 0, 0))
        self.assertIn("year=2015", client.urls[0])


    def test_eu_an_empty_body_past_the_last_page_ends_the_list(self):
        # 8 December 2026: past its last page the API answers 200 with no
        # body; a list of exactly 1,000 documents read as "0 documents, 1 gap".
        conn = db.init_db(sqlite3.connect(":memory:"))

        class EndClient(Client):
            def get_json(self, url, feed, slug, archive=True, timeout=None):
                self.urls.append(url)
                if len(self.urls) > 1:
                    raise ValueError("Expecting value: line 1 column 1 (char 0)")
                return {"data": [{"identifier": "AFCO-AD-{0}".format(i)} for i in range(1000)]}
        client = EndClient([])
        with mock.patch.object(eu_committees.filt, "load_taxonomy"), \
                mock.patch.object(eu_committees.filt, "load_watchlist"):
            got = eu_committees.pull_docs(conn, client, "2026-10-23", year=2015, cap=3000)
        self.assertEqual(got, (0, 0, 0))          # AFCO is not a watched committee
        self.assertEqual(len(client.urls), 2)

if __name__ == "__main__":
    unittest.main()
