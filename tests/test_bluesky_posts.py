"""Members' Bluesky posts (tools/bluesky_posts.py; Chris, 22 November 2026)."""

import datetime
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]

import bluesky_posts as bp  # noqa: E402
from src import filter as filt  # noqa: E402

TAX = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
WL = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))


def post(text, day="2026-11-10T09:00:00Z", handle="anmp.bsky.social", rkey="abc", repost=False):
    item = {"post": {"uri": "at://did:plc:x/app.bsky.feed.post/" + rkey, "author": {"handle": handle},
                     "record": {"text": text, "createdAt": day}}}
    if repost:
        item["reason"] = {"$type": "app.bsky.feed.defs#reasonRepost"}
    return item


class FakeClient:
    def __init__(self, feeds):
        self.feeds = feeds

    def get_json(self, url, feed, slug, archive=True):
        for handle, payload in self.feeds.items():
            if "actor=" + handle in url:
                return payload
        return {"feed": []}


def store():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE member_contact (member_id INTEGER, kind TEXT, value TEXT)")
    conn.executemany("INSERT INTO member_contact VALUES (?, ?, ?)", [
        (1, "bluesky", "https://bsky.app/profile/anmp.bsky.social"), (2, "bluesky", "@Other.bsky.social"),
        (3, "x", "someone")])
    return conn


class BlueskyTests(unittest.TestCase):
    def test_handles_from_the_official_contact_only(self):
        self.assertEqual(bp.members(store()), [(1, "anmp.bsky.social"), (2, "other.bsky.social")])

    def test_keeps_own_tier_one_posts_on_our_ground(self):
        payload = {"feed": [
            post("I voted against the Terminally Ill Adults (End of Life) Bill today", rkey="a"),
            post("Lovely day at the school fete", rkey="b"),
            post("Assisted dying is wrong", rkey="c", repost=True),
            post("Puberty blockers ban extended", rkey="d", handle="someoneelse.bsky.social"),
            post("Assisted dying vote", day="2026-01-01T00:00:00Z", rkey="e"),
            post("Immigration and Asylum Bill second reading", rkey="f")]}
        kept = bp.kept_posts(payload, "anmp.bsky.social", TAX, WL, "2026-10-23")
        self.assertEqual([u for u, _d, _t, _r in kept], ["https://bsky.app/profile/anmp.bsky.social/post/a"])

    def test_collect_then_queue_round_trip(self):
        conn = store()
        client = FakeClient({"anmp.bsky.social": {"feed": [post("Assisted dying bill: I will vote for it")]}})
        added, gaps = bp.collect(conn, client, TAX, WL, datetime.date(2026, 11, 22), log=lambda *_: None)
        self.assertEqual((added, gaps), (1, 0))
        self.assertEqual(bp.collect(conn, client, TAX, WL, datetime.date(2026, 11, 22), log=lambda *_: None)[0], 0)
        q = os.path.join(tempfile.mkdtemp(), "q.md")
        self.assertEqual(bp.queue_out(conn, q, "2026-11-22", 25, log=lambda *_: None), 1)
        text = open(q, encoding="utf-8").read()
        self.assertIn(bp.QUEUE_MARKER, text)
        with open(q, "w", encoding="utf-8") as fh:
            fh.write(text.replace("STANCE: ", "STANCE: -2").replace("WHY: ", "WHY: Says they will vote for it."))
        lines = []
        self.assertEqual(bp.queue_in(conn, q, "2026-11-22", log=lines.append), 1)
        self.assertIn("session queue: 1 item(s) scored", lines)
        self.assertEqual(conn.execute("SELECT stance, stance_by FROM member_posts").fetchone(),
                         (-2, "claude-code-session"))


if __name__ == "__main__":
    unittest.main()
