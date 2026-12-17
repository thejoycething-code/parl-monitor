"""UN General Assembly and Security Council votes from the UN Digital
Library's voting data (17 December 2026). No network."""

import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import un_dl_votes as u  # noqa: E402
from src import db  # noqa: E402

FIXTURE = os.path.join(ROOT, "tests", "fixtures", "un_dl", "votes-2015.xml")
EMPTY = b'<collection xmlns="http://www.loc.gov/MARC21/slim"/>'


class Client:
    def __init__(self):
        self.urls = []

    def get_bytes(self, url, feed, slug, archive=True):
        self.urls.append(url)
        with open(FIXTURE, "rb") as fh:
            return fh.read()


class UnDlVotesTests(unittest.TestCase):
    def test_parse_reads_tally_and_every_state(self):
        with open(FIXTURE, "rb") as fh:
            recs = u.parse(fh.read())
        self.assertEqual(len(recs), 2)
        voted = next(r for r in recs if r["states"])
        self.assertEqual(voted["body"], "General Assembly")
        self.assertTrue(voted["symbol"].startswith("A/RES/70/"))
        counts = {}
        for _, _, pos in voted["states"]:
            counts[pos] = counts.get(pos, 0) + 1
        self.assertEqual(counts.get("for", 0), voted["yes"])
        self.assertEqual(counts.get("against", 0), voted["no"])
        self.assertEqual(counts.get("abstain", 0), voted["abstain"])
        self.assertEqual(len(voted["states"]), voted["members"])
        unvoted = next(r for r in recs if not r["states"])
        self.assertEqual(unvoted["vote_note"], "ADOPTED WITHOUT VOTE")

    def test_run_stores_once_and_stops_on_a_short_page(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        client = Client()
        totals, gaps = u.run(conn, client, [2015], "2026-12-17", log=lambda *a: None)
        self.assertEqual(gaps, [])
        self.assertEqual(len(client.urls), 1)          # 2 < 100: one page
        self.assertIn("992__a%3A2015%2A", client.urls[0])
        self.assertEqual(totals["records"], 2)
        self.assertEqual(totals["recorded"], 1)
        n = conn.execute("SELECT COUNT(*) FROM un_state_votes").fetchone()[0]
        self.assertEqual(n, totals["positions"])
        u.run(conn, Client(), [2015], "2026-12-18", log=lambda *a: None)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM un_resolutions").fetchone()[0], 2)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM un_state_votes").fetchone()[0], n)
        self.assertEqual(conn.execute("SELECT DISTINCT first_seen FROM un_resolutions").fetchone()[0],
                         "2026-12-17")

    def test_dry_run_keeps_nothing(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        u.run(conn, Client(), [2015], "2026-12-17", dry_run=True, log=lambda *a: None)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM un_resolutions").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
