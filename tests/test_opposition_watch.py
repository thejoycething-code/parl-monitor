"""tools/opposition_watch.py: the other side's output, and members naming them (Chris, 22 November 2026: "build 4")."""
import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]

import opposition_watch as ow  # noqa: E402
from src import db, filter as filt  # noqa: E402

TAX = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
WL = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))

RSS = """<?xml version="1.0"?><rss version="2.0"><channel>
<item><title>MPs must back the assisted dying bill</title><link>https://ex.org/a</link>
<pubDate>Tue, 17 Nov 2026 09:00:00 +0000</pubDate><description>&lt;p&gt;The Terminally Ill Adults Bill gives
dying people choice. Write to your MP about assisted dying.&lt;/p&gt;</description></item>
<item><title>Our summer fete</title><link>https://ex.org/b</link><description>Cakes.</description></item>
</channel></rss>"""


class Client:
    def __init__(self, text):
        self.text = text

    def get_text(self, url, feed, slug):
        return self.text


def store():
    conn = sqlite3.connect(":memory:")
    conn.executescript(db.SCHEMA)
    return conn


class WatchTests(unittest.TestCase):
    ORGS = [{"name": "Example Campaign", "feed": "https://ex.org/feed/", "names": ["Example Campaign"]},
            {"name": "Stonewall", "names": ["Stonewall"]}]

    def test_feed_items_on_our_issues_are_kept_once(self):
        conn = store()
        new = ow.read_feeds(conn, Client(RSS), self.ORGS, TAX, WL, "2026-11-22", log=lambda *_: None)
        self.assertEqual([(o, u, d) for o, _t, u, d, _a in new], [("Example Campaign", "https://ex.org/a", "2026-11-17")])
        self.assertIn(2, new[0][4])
        self.assertEqual(ow.read_feeds(conn, Client(RSS), self.ORGS, TAX, WL, "2026-11-22", log=lambda *_: None), [])

    def test_an_empty_feed_is_a_gap_not_a_failure(self):
        lines = []
        ow.read_feeds(store(), Client("<html>challenge</html>"), self.ORGS, TAX, WL, "2026-11-22", log=lines.append)
        self.assertIn("held no items", lines[0])

    def test_members_naming_them_by_proper_name_only(self):
        conn = store()
        conn.executemany("INSERT INTO mp_events (member_id, date, kind, ref, line, areas, excerpt) VALUES (?, ?, ?, ?, ?, ?, ?)", [
            (1, "2026-11-10", "debate", "hansard:1", "Spoke: Conversion Practices", "[4]", "as Stonewall has said"),
            (2, "2026-11-10", "debate", "hansard:2", "Spoke: Planning", "[]", "the minister will stonewall us"),
            (3, "2025-01-01", "debate", "hansard:3", "Spoke: x", "[]", "Stonewall"),        # too old
        ])
        new = ow.find_echoes(conn, self.ORGS, "2026-11-22")
        self.assertEqual([(o, m) for o, m, _d, _l, _r in new], [("Stonewall", 1)])
        self.assertEqual(ow.find_echoes(conn, self.ORGS, "2026-11-22"), [])

    def test_the_dm_says_naming_not_agreeing_and_is_silent_when_nothing_is_new(self):
        self.assertIsNone(ow.message([], [], {}, "2026-11-22"))
        text = ow.message([("X", "T", "https://u", "2026-11-17", [2])], [("Stonewall", 1, "2026-11-10", "Spoke", "r")],
                          {1: "Jo Bloggs"}, "2026-11-22")
        self.assertIn("naming is not agreeing", text)
        self.assertIn("Jo Bloggs named Stonewall", text)
        self.assertNotIn("—", text)

    def test_the_config_reads(self):
        orgs = ow.load()
        self.assertTrue(any(o.get("feed") for o in orgs))
        self.assertTrue(all(o.get("names") for o in orgs))


if __name__ == "__main__":
    unittest.main()
