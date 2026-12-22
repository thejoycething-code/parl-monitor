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


class FasterReadTests(unittest.TestCase):
    """Reads in flight at once, and pauses on refusals (28 November 2026,
    Chris: "find a much quicker way of doing the backfill")."""

    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute(db.SOCIAL_SEEN_SQL)
        self.conn.execute(db.MEMBER_POSTS_SQL)
        for pid in range(1, 21):
            self.conn.execute("INSERT INTO social_seen (url, member_id, platform, account, post_id, found_via, "
                              "found_on, posted) VALUES (?, 1, 'X', 'AnMP', ?, 'archive', '2026-11-22', ?)",
                              ("https://x.com/AnMP/status/{0}".format(pid), str(pid),
                               "2025-01-{0:02d}".format(pid)))
        self.slept = []

    def read(self, client, **kw):
        return sp.read_queue(self.conn, client, TAX, WL, "2026-11-22", {"X": 20}, log=lambda *_: None,
                             sleep=self.slept.append, **kw)["X"]

    def unread(self):
        return self.conn.execute("SELECT COUNT(*) FROM social_seen WHERE fetched_on IS NULL").fetchone()[0]

    def test_four_in_flight_read_every_link_as_one_at_a_time_does(self):
        import threading
        live, peak, lock = [0], [0], threading.Lock()

        class C:
            def get_json(self, url, feed, slug, **kw):
                import time as _t
                with lock:
                    live[0] += 1
                    peak[0] = max(peak[0], live[0])
                _t.sleep(0.01)
                with lock:
                    live[0] -= 1
                n = int(slug.split("-")[1])
                if n % 5 == 0:
                    return oembed("Assisted dying bill: I will vote for it")
                if n == 7:
                    return oembed("Lovely day", handle="Someone")
                return oembed("Lovely day")
        t = self.read(C(), workers=4)
        self.assertEqual(self.unread(), 0)
        self.assertEqual((t["kept"], t["wrong author"], t["not ours"]), (4, 1, 15))
        self.assertGreater(peak[0], 1)
        self.assertLessEqual(peak[0], 4)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM member_posts").fetchone()[0], 4)

    def test_refusals_wait_and_go_on_when_pauses_are_allowed(self):
        state = {"calls": 0}

        class C:
            def get_json(self, url, feed, slug, **kw):
                state["calls"] += 1
                if 3 <= state["calls"] <= 5:
                    raise FetchError(url, feed, slug, 1, "HTTP Error 403: Forbidden")
                return oembed("Lovely day")
        t = self.read(C(), pauses=2)
        self.assertEqual(self.slept, [sp.PAUSE_S])
        self.assertEqual((t["gap"], t["not ours"]), (3, 17))
        self.assertEqual(self.unread(), 3)                  # the three refused go to the back

    def test_without_pauses_three_refusals_still_stop(self):
        class C:
            def get_json(self, url, feed, slug, **kw):
                raise FetchError(url, feed, slug, 1, "HTTP Error 403: Forbidden")
        t = self.read(C())
        self.assertEqual((t["gap"], self.slept), (3, []))

    def test_pauses_run_out(self):
        class C:
            def get_json(self, url, feed, slug, **kw):
                raise FetchError(url, feed, slug, 1, "HTTP Error 403: Forbidden")
        t = self.read(C(), pauses=2)
        self.assertEqual((t["gap"], len(self.slept)), (9, 2))

    def test_a_closed_host_is_reopened_after_the_wait_and_unsent_reads_retried(self):
        from src.http import HostClosed
        state = {"closed": False, "reopened": [], "calls": 0}

        class C:
            def get_json(self, url, feed, slug, **kw):
                state["calls"] += 1
                if state["calls"] == 2:
                    state["closed"] = True
                if state["closed"]:
                    raise HostClosed(url, feed, slug, "publish.twitter.com", "refused 3 request(s) in a row")
                return oembed("Lovely day")

            def reopen_host(self, url):
                state["reopened"].append(url)
                state["closed"] = False
        t = self.read(C(), pauses=1)
        self.assertEqual(len(state["reopened"]), 1)
        self.assertEqual((t["gap"], t["not ours"]), (0, 20))      # the unsent read is not a refusal
        self.assertEqual(self.unread(), 0)

    def test_robots_refusal_never_pauses(self):
        from src.http import FetchError as FE

        class Robots(FE):
            host_skipped = True

        class C:
            def get_json(self, url, feed, slug, **kw):
                raise Robots(url, feed, slug, 1, "robots.txt disallows")
        self.read(C(), pauses=5)
        self.assertEqual(self.slept, [])


class ReopenHostTests(unittest.TestCase):
    def test_reopen_clears_the_breaker_and_the_jobs_shared_file(self):
        import tempfile
        from src import http
        d = tempfile.mkdtemp()
        shared = os.path.join(d, "breaker.json")
        old = os.environ.get(http.BREAKER_ENV)
        os.environ[http.BREAKER_ENV] = shared
        try:
            c = http.HttpClient(raw_dir=d)
            c.close_host("publish.twitter.com", "refused 3 request(s) in a row (HTTP 403)")
            self.assertTrue(c.host_closed("publish.twitter.com"))
            c.reopen_host("https://publish.twitter.com/oembed?url=x")
            self.assertIsNone(c.host_closed("publish.twitter.com"))
            self.assertNotIn("publish.twitter.com", json.load(open(shared)))
        finally:
            if old is None:
                os.environ.pop(http.BREAKER_ENV, None)
            else:
                os.environ[http.BREAKER_ENV] = old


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

    def test_reads_stop_short_of_the_jobs_deadline(self):
        from unittest import mock
        seen = []

        class C:
            def get_json(self, url, feed, slug, **kw):
                seen.append(slug)
                return oembed("Lovely day")
        with mock.patch.dict(os.environ, {"JOB_DEADLINE": "1000", "JOB_RESERVE_S": "100"}):
            self.run_with(C())              # 1970: long past
        self.assertEqual(seen, [])
        with mock.patch.dict(os.environ, {"JOB_DEADLINE": "0"}):
            self.run_with(C(), cap=1)       # no deadline: reads as before
        self.assertEqual(seen, ["x-2"])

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


class HostBlockTests(unittest.TestCase):
    """Three refusals in a row are X refusing us, not the posts (28 November
    2026, Chris: "yes, fix it")."""

    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute(db.SOCIAL_SEEN_SQL)
        self.conn.execute(db.MEMBER_POSTS_SQL)
        for pid in range(1, 7):
            self.conn.execute("INSERT INTO social_seen (url, member_id, platform, account, post_id, found_via, "
                              "found_on, posted, outcome) VALUES (?, 1, 'X', 'AnMP', ?, 'archive', '2026-11-22', ?, ?)",
                              ("https://x.com/AnMP/status/{0}".format(pid), str(pid), "2025-01-{0:02d}".format(pid),
                               sp.REFUSED_ONCE if pid % 2 else None))

    def read(self, client):
        return sp.read_queue(self.conn, client, TAX, WL, "2026-11-28", {"X": 6}, log=lambda *_: None)["X"]

    def outcomes(self):
        return dict(self.conn.execute("SELECT post_id, COALESCE(outcome, '-') || '/' || COALESCE(fetched_on, '-') "
                                      "FROM social_seen"))

    def test_a_host_block_leaves_every_refused_link_as_it_was(self):
        before = self.outcomes()

        class C:
            def get_json(self, url, feed, slug, **kw):
                raise FetchError(url, feed, slug, 1, "HTTP Error 403: Forbidden")
        t = self.read(C())
        self.assertEqual((t["gap"], t["unavailable"]), (3, 0))
        self.assertEqual(self.outcomes(), before)

    def test_one_refusal_between_answers_still_counts(self):
        class C:
            def get_json(self, url, feed, slug, **kw):
                if slug in ("x-5", "x-4"):                # x-5 was refused once already, x-4 not
                    raise FetchError(url, feed, slug, 1, "HTTP Error 403: Forbidden")
                return oembed("Lovely day")
        t = self.read(C())
        self.assertEqual(t["unavailable"], 1)
        got = self.outcomes()
        self.assertEqual((got["5"], got["4"]), ("unavailable/2026-11-28", sp.REFUSED_ONCE + "/-"))

    def test_the_streak_after_answers_is_put_back_and_the_answers_kept(self):
        class C:
            def get_json(self, url, feed, slug, **kw):
                if slug == "x-6":
                    return oembed("Lovely day")
                raise FetchError(url, feed, slug, 1, "HTTP Error 403: Forbidden")
        before = self.outcomes()
        t = self.read(C())
        got = self.outcomes()
        self.assertEqual((t["not ours"], t["unavailable"]), (1, 0))
        self.assertEqual(got["6"], "not ours/2026-11-28")
        self.assertEqual({k: v for k, v in got.items() if k != "6"}, {k: v for k, v in before.items() if k != "6"})

    def test_requeue_puts_the_days_unavailable_back_and_no_others(self):
        self.conn.execute("UPDATE social_seen SET outcome = 'unavailable', fetched_on = '2026-11-28' WHERE post_id IN ('1', '2')")
        self.conn.execute("UPDATE social_seen SET outcome = 'unavailable', fetched_on = '2026-11-20' WHERE post_id = '3'")
        self.assertEqual(sp.requeue_unavailable(self.conn, "2026-11-28"), 2)
        got = self.outcomes()
        self.assertEqual((got["1"], got["2"], got["3"]),
                         (sp.REFUSED_ONCE + "/-", sp.REFUSED_ONCE + "/-", "unavailable/2026-11-20"))


class BackfillLoopTests(unittest.TestCase):
    def test_the_loop_waits_after_a_pass_that_reads_nothing(self):
        src = open(os.path.join(ROOT, "tools", "social_backfill_loop.sh")).read()
        self.assertIn('SOCIAL_READ_BIG:-3450', src)
        self.assertIn('nothing read this pass; waiting', src)
        self.assertIn('SOCIAL_IDLE_WAIT_MAX:-14400', src)

    def test_the_loop_stops_when_the_backlog_grows_while_x_refuses(self):
        # 28 Nov to 4 Dec 2026: the weekly added links, so the unread count
        # never stayed EQUAL and the loop asked X for 5 days without a pause.
        import subprocess
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            tools = os.path.join(tmp, "parl-monitor", "tools")
            os.makedirs(tools)
            with open(os.path.join(tools, "mini_run.sh"), "w") as fh:
                fh.write("#!/bin/bash\nexit 0\n")
            with open(os.path.join(tools, "social_posts.py"), "w") as fh:
                fh.write("import os\np = os.path.join(os.path.dirname(__file__), 'n')\n"
                         "n = int(open(p).read()) if os.path.exists(p) else 100\n"
                         "open(p, 'w').write(str(n + 5))\nprint(0, n)\n")
            env = dict(os.environ, RUNNER=tmp, SOCIAL_IDLE_WAIT="0", SOCIAL_IDLE_STOP="3",
                       SOCIAL_LOOP_MAX="20")
            out = subprocess.run(["bash", os.path.join(ROOT, "tools", "social_backfill_loop.sh")],
                                 env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("3 passes in a row read nothing", out.stdout)
        self.assertEqual(out.stdout.count("social backfill: pass "), 3)

    def test_the_job_passes_the_requeue_day_through(self):
        src = open(os.path.join(ROOT, "jobs", "social-backfill.sh")).read()
        self.assertIn('--requeue-unavailable "$SOCIAL_REQUEUE_SINCE"', src)
