"""Members' X and Facebook posts (tools/social_posts.py; Chris, 22 November 2026)."""

import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]

import social_posts as sp  # noqa: E402
from src import db, filter as filt, robots_guard  # noqa: E402
from src.http import FetchError  # noqa: E402

TAX = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
WL = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
# Post IDs whose time falls after and before 4 July 2024.
NEW_ID, NEWER_ID, OLD_ID = "1820000000000000000", "1830000000000000000", "1600000000000000000"


def oembed(text, handle="AnMP"):
    return {"author_url": "https://twitter.com/" + handle,
            "html": '<blockquote class="twitter-tweet"><p lang="en" dir="ltr">{0}</p>&mdash; Someone '
                    '(@{1}) <a href="https://x.com/{1}/status/1">August 1, 2024</a></blockquote>'.format(text, handle)}


class FakeClient:
    def __init__(self):
        self.urls = []

    def get_text(self, url, feed, slug, **kw):
        self.urls.append(url)
        if url.startswith(sp.CDX):
            if "x.com%2FAnMP" in url:
                return json.dumps([["original", "timestamp", "statuscode"],
                                   ["https://x.com/AnMP/status/{0}?ref_src=x".format(NEW_ID), "20260101000000", "200"],
                                   ["https://x.com/AnMP/status/{0}/photo/1".format(OLD_ID), "20260101000000", "200"],
                                   ["https://x.com/Other/status/{0}".format(NEWER_ID), "20260101000000", "200"]])
            if "facebook.com%2FAnMPpage" in url:
                return json.dumps([["original", "timestamp", "statuscode"],
                                   ["https://www.facebook.com/AnMPpage/posts/assisted-dying/123456789012/",
                                    "20260301120000", "200"],
                                   ["https://www.facebook.com/AnMPpage/posts/987654321098", "20260302120000", "302"]])
            return "[]"
        if "web.archive.org/web/20260301120000id_/" in url:
            return '<meta property="og:description" content="I will vote against the assisted dying bill" />'
        if url == "https://anmp.example/":
            return '<a href="https://twitter.com/AnMP/status/{0}">a post</a>'.format(NEWER_ID)
        raise AssertionError(url)

    def get_json(self, url, feed, slug, **kw):
        self.urls.append(url)
        if NEW_ID in url:
            return oembed("Assisted dying bill: I will vote for it")
        if NEWER_ID in url:
            raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")
        raise AssertionError(url)


def store():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE member_contact (member_id INTEGER, kind TEXT, value TEXT)")
    conn.executemany("INSERT INTO member_contact VALUES (?, ?, ?)", [
        (1, "x", "https://twitter.com/AnMP"), (1, "facebook", "https://www.facebook.com/AnMPpage"),
        (1, "website", "https://anmp.example/"), (2, "x", "https://twitter.com/intent/follow?x=1"),
        (3, "facebook", "https://www.facebook.com/profile.php?id=6155")])
    return conn


class HandleTests(unittest.TestCase):
    def test_only_real_handles(self):
        self.assertEqual(sp.accounts(store()), {(1, "X"): "AnMP", (1, "Facebook"): "AnMPpage"})
        self.assertEqual(sp.x_handle("@Some_MP"), "Some_MP")

    def test_x_ids_carry_their_day(self):
        self.assertEqual(sp.x_posted("2108470978200076303"), "2026-10-09")

    def test_links_are_canonical_and_owned(self):
        self.assertEqual(sp.x_link("https://twitter.com/AnMP/status/123456789?s=20", "anmp"),
                         ("https://x.com/AnMP/status/123456789", "123456789"))
        self.assertIsNone(sp.x_link("https://x.com/Other/status/123456789", "AnMP"))
        self.assertEqual(sp.fb_link("https://www.facebook.com/SomeMP/posts/some-words/1387505946066473/?_rdr")[1],
                         "1387505946066473")


class RunTests(unittest.TestCase):
    def setUp(self):
        self.conn, self.client = store(), FakeClient()
        self.lines = []
        sp.run(self.conn, self.client, TAX, WL, "2026-11-22", log=self.lines.append)

    def outcomes(self):
        return dict(self.conn.execute("SELECT url, outcome FROM social_seen").fetchall())

    def test_finds_reads_and_keeps(self):
        got = self.outcomes()
        self.assertEqual(got, {
            "https://x.com/AnMP/status/" + NEW_ID: "kept",
            "https://x.com/AnMP/status/" + NEWER_ID: "gone",
            "https://www.facebook.com/AnMPpage/posts/assisted-dying/123456789012/": "kept"})
        rows = self.conn.execute("SELECT platform, posted, source FROM member_posts ORDER BY platform").fetchall()
        self.assertEqual(rows, [("Facebook", "2026-03-01", "facebook-archive"), ("X", "2024-08-04", "x-oembed")])

    def test_posts_before_the_parliament_and_others_are_never_queued(self):
        urls = " ".join(self.outcomes())
        self.assertNotIn(OLD_ID, urls)
        self.assertNotIn("Other", urls)
        self.assertNotIn("987654321098", urls)            # a capture that was not a 200

    def test_a_second_run_reads_nothing_again(self):
        n = len(self.client.urls)
        sp.run(self.conn, self.client, TAX, WL, "2026-11-29", log=lambda *_: None)
        self.assertFalse([u for u in self.client.urls[n:] if "oembed" in u or "id_/" in u])

    def test_the_cap_leaves_the_rest_for_next_run(self):
        conn, client = store(), FakeClient()
        sp.run(conn, client, TAX, WL, "2026-11-22", caps={"X": 1, "Facebook": 0}, log=lambda *_: None)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM social_seen WHERE fetched_on IS NULL").fetchone()[0], 2)

    def test_summary_says_what_is_left(self):
        self.assertIn("social posts: 0 link(s) still to read; 2 account(s) still to backfill", self.lines)


class BackfillBatchTests(unittest.TestCase):
    def test_batches_walk_the_accounts_and_each_is_marked_once_read(self):
        conn, client = store(), FakeClient()
        lines = []
        sp.run(conn, client, TAX, WL, "2026-11-22", backfill=True, batch=1, caps={"X": 0, "Facebook": 0},
               log=lines.append)
        self.assertIn("social posts: backfill batch of 1 account(s); 1 more after it", lines)
        self.assertEqual(sp.left(conn), (1, 1))
        sp.run(conn, client, TAX, WL, "2026-11-22", backfill=True, batch=1, caps={"X": 0, "Facebook": 0},
               log=lambda *_: None)
        self.assertEqual(sp.left(conn)[0], 0)
        n = len(client.urls)
        sp.run(conn, client, TAX, WL, "2026-11-22", backfill=True, batch=1, caps={"X": 0, "Facebook": 0},
               log=lambda *_: None)
        self.assertFalse([u for u in client.urls[n:] if u.startswith(sp.CDX)])

    def test_an_account_whose_index_failed_is_not_marked(self):
        class Failing(FakeClient):
            def get_text(self, url, feed, slug, **kw):
                if url.startswith(sp.CDX) and "facebook" in url:
                    raise FetchError(url, feed, slug, 1, "HTTP Error 504")
                return FakeClient.get_text(self, url, feed, slug, **kw)
        conn = store()
        sp.run(conn, Failing(), TAX, WL, "2026-11-22", backfill=True, caps={"X": 0, "Facebook": 0},
               log=lambda *_: None)
        self.assertEqual([r[0] for r in conn.execute("SELECT platform FROM social_scan")], ["X"])

    def test_left_never_writes(self):
        conn = store()
        self.assertEqual(sp.left(conn), (2, 0))
        self.assertFalse(conn.execute("SELECT 1 FROM sqlite_master WHERE name LIKE 'social_%'").fetchone())


class RulesTests(unittest.TestCase):
    def test_the_two_oembeds_are_documented_apis_and_the_syndication_feed_is_not(self):
        apis = robots_guard.DOCUMENTED_APIS
        self.assertTrue(robots_guard.is_documented_api(sp.X_OEMBED + "?url=x"))
        self.assertTrue(robots_guard.is_documented_api("https://publish.x.com/oembed?url=x"))
        self.assertFalse(any("syndication" in a for a in apis))
        self.assertFalse(robots_guard.is_documented_api("https://x.com/AnMP"))

    def test_the_table_is_the_schema_s(self):
        self.assertIn("social_seen", db.TABLES)


if __name__ == "__main__":
    unittest.main()


class QueueOrderTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute(db.SOCIAL_SEEN_SQL)
        self.conn.execute(db.MEMBER_POSTS_SQL)
        for pid, posted in (("1", "2024-08-01"), ("2", "2026-11-01"), ("3", "2025-05-01")):
            self.conn.execute("INSERT INTO social_seen (url, member_id, platform, account, post_id, found_via, "
                              "found_on, posted) VALUES (?, 1, 'X', 'AnMP', ?, 'archive', '2026-11-22', ?)",
                              ("https://x.com/AnMP/status/" + pid, pid, posted))

    def run_with(self, client, cap=3):
        return sp.read_queue(self.conn, client, TAX, WL, "2026-11-22", {"X": cap}, log=lambda *_: None)["X"]

    def test_newest_first(self):
        seen = []

        class C:
            def get_json(self, url, feed, slug, **kw):
                seen.append(slug)
                return oembed("Lovely day")
        self.run_with(C(), cap=2)
        self.assertEqual(seen, ["x-2", "x-3"])

    def test_a_refused_post_goes_back_then_is_unavailable(self):
        class C:
            def get_json(self, url, feed, slug, **kw):
                if slug == "x-2":
                    raise FetchError(url, feed, slug, 1, "HTTP Error 403: Forbidden")
                return oembed("Lovely day")
        t = self.run_with(C())
        self.assertEqual((t["gap"], t["not ours"]), (1, 2))
        self.assertEqual(self.conn.execute("SELECT outcome, fetched_on FROM social_seen WHERE post_id = '2'")
                         .fetchone(), ("refused once", None))
        t = self.run_with(C())
        self.assertEqual(t["unavailable"], 1)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM social_seen WHERE fetched_on IS NULL").fetchone()[0], 0)

    def test_three_refusals_in_a_row_stop_the_platform(self):
        calls = []

        class C:
            def get_json(self, url, feed, slug, **kw):
                calls.append(slug)
                raise FetchError(url, feed, slug, 1, "HTTP Error 429: Too Many Requests")
        self.conn.execute("INSERT INTO social_seen (url, member_id, platform, account, post_id, found_via, "
                          "found_on, posted) VALUES ('https://x.com/AnMP/status/4', 1, 'X', 'AnMP', '4', "
                          "'archive', '2026-11-22', '2024-07-10')")
        self.run_with(C(), cap=10)
        self.assertEqual(len(calls), 3)
