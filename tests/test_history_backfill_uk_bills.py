"""Earlier sessions' UK bills (23 October 2026: Chris, "backfill everyone
back to 2010"). No network."""

import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import uk_bills_history as ub  # noqa: E402
from src import db  # noqa: E402


class Client:
    def __init__(self, pages):
        self.pages, self.urls = list(pages), []

    def get_json(self, url, feed, slug):
        self.urls.append(url)
        return self.pages.pop(0)


def item(bid, title, act=True):
    return {"billId": bid, "shortTitle": title, "formerShortTitle": None, "isAct": act,
            "isDefeated": False, "introducedSessionId": 24, "lastUpdate": "2012-05-01T00:00:00",
            "originatingHouse": "Commons", "currentHouse": "Unassigned",
            "currentStage": {"description": "Royal Assent"}}


class UkBillsTests(unittest.TestCase):
    def test_a_session_is_paged_and_only_ours_kept_off_the_board(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        client = Client([{"items": [item(1, "Abortion (Disability Equality) Bill")] +
                                   [item(i, "Roads Bill") for i in range(2, 51)],
                          "totalResults": 52},
                         {"items": [item(51, "Assisted Dying Bill"), item(52, "Water Bill")],
                          "totalResults": 52}])
        tax = ub.filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
        wl = ub.filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
        listed, kept, gaps = ub.pull(conn, client, 24, tax, wl, "2026-10-23", log=lambda *a: None)
        self.assertEqual((listed, gaps), (52, 0))
        self.assertIn("Session=24&Take=50&Skip=50", client.urls[1])
        rows = dict(conn.execute("SELECT bill_id, stage FROM uk_bills_history").fetchall())
        self.assertEqual(kept, len(rows))
        self.assertIn(1, rows)
        self.assertNotIn(2, rows)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM bills_board").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
