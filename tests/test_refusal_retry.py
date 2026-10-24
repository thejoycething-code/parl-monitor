"""A refused door is asked again, twice (src/http.retry_refused; 24 October
2026: Chris, "add the retry"). senate.gov refused one GitHub runner the
Senate's session menu and the US division watch failed on that one request.
No network, no wall-clock waits: the sleeper is a recorder."""

import io
import os
import sqlite3
import sys
import tempfile
import unittest
import urllib.error
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, http  # noqa: E402
from src.http import FetchError, HostClosed, RobotsRefused  # noqa: E402
import us_division_brief as usb  # noqa: E402
import us_rollcalls as usr  # noqa: E402
from tools import us_states_github as ghs  # noqa: E402

MENU = usr.SENATE_MENU.format(119, 2)


def http_error(code, retry_after=None, url=MENU):
    headers = {"Retry-After": str(retry_after)} if retry_after is not None else {}
    return urllib.error.HTTPError(url, code, "HTTP Error {0}".format(code), headers, io.BytesIO(b""))


def refused(code=403, retry_after=None, url=MENU):
    return FetchError(url, "us-division-brief", "senate-menu-119-2", 1, http_error(code, retry_after, url))


class Sleeps:
    def __init__(self):
        self.waits = []

    def __call__(self, seconds):
        self.waits.append(seconds)


class Script:
    """call() replays outcomes in order: an exception is raised, else returned."""

    def __init__(self, *outcomes):
        self.outcomes = list(outcomes)
        self.calls = 0

    def __call__(self):
        self.calls += 1
        out = self.outcomes.pop(0)
        if isinstance(out, Exception):
            raise out
        return out


def quiet(*_a):
    pass


class RetryRefusedTests(unittest.TestCase):
    def test_succeeds_on_the_second_attempt_after_a_20s_wait(self):
        sleep, call, lines = Sleeps(), Script(refused(403), b"<menu/>"), []
        got = http.retry_refused(None, call, "Senate menu 119-2", sleep=sleep, log=lines.append)
        self.assertEqual(got, b"<menu/>")
        self.assertEqual((call.calls, sleep.waits), (2, [20.0]))
        self.assertIn("[retry] Senate menu 119-2: attempt 1 of 3", lines[0])

    def test_gives_up_after_three_attempts_counting_them_all(self):
        sleep = Sleeps()
        call = Script(refused(403), refused(403), refused(403), b"never")
        with self.assertRaises(FetchError) as cm:
            http.retry_refused(None, call, "Senate menu 119-2", sleep=sleep, log=quiet)
        self.assertEqual((call.calls, sleep.waits), (3, [20.0, 60.0]))
        self.assertEqual(cm.exception.attempts, 3)
        self.assertIn("fetch failed after 3 attempt(s) for us-division-brief/senate-menu-119-2",
                      str(cm.exception))

    def test_retry_after_is_honoured_when_longer_and_capped(self):
        sleep = Sleeps()
        call = Script(refused(429, retry_after=45), refused(429, retry_after=900), b"ok")
        http.retry_refused(None, call, "x", sleep=sleep, log=quiet)
        # 45 s asked > 20 s; 900 s asked is cut to the 60 s cap (= the 60 s wait).
        self.assertEqual(sleep.waits, [45.0, http.RETRY_AFTER_CAP_S])

    def test_a_short_retry_after_never_shortens_the_wait(self):
        sleep = Sleeps()
        http.retry_refused(None, Script(refused(503, retry_after=1), b"ok"), "x", sleep=sleep, log=quiet)
        self.assertEqual(sleep.waits, [20.0])

    def test_network_errors_and_5xx_are_retried(self):
        for cause in (urllib.error.URLError("connection reset"), TimeoutError("slow"),
                      http_error(500), http_error(502), http_error(408)):
            sleep = Sleeps()
            err = FetchError(MENU, "f", "s", 1, cause)
            self.assertEqual(http.retry_refused(None, Script(err, b"ok"), "x", sleep=sleep, log=quiet),
                             b"ok", cause)
            self.assertEqual(sleep.waits, [20.0])

    def test_what_is_not_a_refusal_is_not_retried(self):
        not_retried = [
            refused(404), refused(400), refused(401),
            FetchError(MENU, "f", "s", 1, "HTTP 403"),          # no cause to read: left alone
            RobotsRefused(MENU, "f", "s", "robots.txt disallows"),
            HostClosed(MENU, "f", "s", "www.senate.gov", "refused 3 request(s) in a row (HTTP 403)"),
        ]
        for exc in not_retried:
            sleep, call = Sleeps(), Script(exc, b"never")
            with self.assertRaises(FetchError):
                http.retry_refused(None, call, "x", sleep=sleep, log=quiet)
            self.assertEqual((call.calls, sleep.waits), (1, []), repr(exc))


class OneRequestPerAttemptTests(unittest.TestCase):
    """Never hammer: the client's own ladder is held at no retries, so three
    attempts are three requests, and it is restored afterwards."""

    class Opener:
        def __init__(self, outcomes):
            self.outcomes, self.sent = list(outcomes), 0

        def open(self, request, timeout=None):
            self.sent += 1
            out = self.outcomes.pop(0)
            if isinstance(out, Exception):
                raise out
            return out

    class Body:
        def __init__(self, body):
            self.body = body

        def read(self):
            return self.body

        def close(self):
            pass

    class Wrapper:
        """Stands in for GuardedClient: the HttpClient sits under _client."""

        def __init__(self, client):
            self._client = client

        def get_bytes(self, *a, **kw):
            return self._client.get_bytes(*a, **kw)

    def client(self, outcomes):
        opener = self.Opener(outcomes)
        c = http.HttpClient(raw_dir=tempfile.mkdtemp(), archive_date="2026-10-24",
                            sleep=lambda s: None, rng=lambda: 0.0, opener=opener)
        c.refusals_to_close = 0          # the breaker is tested elsewhere
        return c, opener

    def test_three_refusals_are_three_requests(self):
        c, opener = self.client([http_error(403)] * 12)
        w, sleep = self.Wrapper(c), Sleeps()
        with self.assertRaises(FetchError) as cm:
            http.retry_refused(w, lambda: w.get_bytes(MENU, "f", "menu", archive=False), "m",
                               sleep=sleep, log=quiet)
        self.assertEqual((opener.sent, cm.exception.attempts, sleep.waits), (3, 3, [20.0, 60.0]))
        self.assertEqual(c.max_retries, http.DEFAULT_MAX_RETRIES)

    def test_a_5xx_is_not_retried_by_both_ladders(self):
        c, opener = self.client([http_error(503), self.Body(b"<menu/>")])
        sleep = Sleeps()
        got = http.retry_refused(c, lambda: c.get_bytes(MENU, "f", "menu", archive=False), "m",
                                 sleep=sleep, log=quiet)
        self.assertEqual((got, opener.sent, sleep.waits), (b"<menu/>", 2, [20.0]))


class FakeClient:
    def __init__(self, outcomes_by_url):
        self.outcomes = {u: list(o) for u, o in outcomes_by_url.items()}
        self.asked = []

    def get_bytes(self, url, feed, slug, archive=True, **kw):
        self.asked.append(url)
        queue = self.outcomes.get(url)
        if not queue:
            raise FetchError(url, feed, slug, 1, "HTTP Error 404: no fixture")
        out = queue.pop(0)
        if isinstance(out, Exception):
            raise out
        return out

    def get_json(self, url, feed, slug, archive=True, **kw):
        return []


EMPTY_MENU = (b"<?xml version='1.0'?><vote_summary><congress>119</congress><session>2</session>"
              b"<votes></votes></vote_summary>")


class DivisionWatchTests(unittest.TestCase):
    """tools/us_division_brief.py --chamber senate: the job that failed."""

    def test_the_menu_answers_on_the_second_attempt(self):
        client = FakeClient({MENU: [refused(403), EMPTY_MENU]})
        sleep, lines = Sleeps(), []
        votes = usb.senate_votes(client, "2026-10-20", "2026-10-24", None, None,
                                 log=lines.append, sleep=sleep)
        self.assertEqual(votes, [])
        self.assertEqual((client.asked, sleep.waits), ([MENU, MENU], [20.0]))
        self.assertFalse([ln for ln in lines if "[gap]" in ln])

    def test_three_refusals_keep_the_gap_and_the_failure(self):
        client = FakeClient({MENU: [refused(403)] * 3})
        sleep, lines = Sleeps(), []
        with self.assertRaises(FetchError):
            usb.senate_votes(client, "2026-10-20", "2026-10-24", None, None,
                             log=lines.append, sleep=sleep)
        self.assertEqual((len(client.asked), sleep.waits), (3, [20.0, 60.0]))
        gap = [ln for ln in lines if "[gap]" in ln]
        self.assertEqual(len(gap), 1)
        self.assertIn("[gap] Senate menu 119-2: fetch failed after 3 attempt(s)", gap[0])
        self.assertIn("senate.gov refuses some networks", gap[0])

    def test_main_still_exits_1_when_every_attempt_fails(self):
        client = FakeClient({MENU: [refused(403)] * 3})
        with mock.patch.object(usb, "guard", return_value=client), \
                mock.patch.object(http.time, "sleep") as slept, \
                mock.patch.object(sys, "argv", ["us_division_brief.py", "--chamber", "senate",
                                                "--today", "2026-10-24", "--no-dm"]), \
                mock.patch("builtins.print"):
            self.assertEqual(usb.main(), 1)
        self.assertEqual([c.args[0] for c in slept.call_args_list], [20.0, 60.0])


class SenateStepTests(unittest.TestCase):
    """tools/us_rollcalls.py pull_senate (us-weekly's senate_only half)."""

    def store(self):
        return db.init_db(sqlite3.connect(":memory:"))

    def test_the_menu_answers_on_the_second_attempt(self):
        conn = self.store()
        menu1 = usr.SENATE_MENU.format(119, 1)
        client = FakeClient({menu1: [EMPTY_MENU], MENU: [refused(403), EMPTY_MENU]})
        sleep = Sleeps()
        stored, _o, gaps = usr.pull_senate(conn, client, "2026-10-24", congress=119, tax={}, wl={},
                                           log=quiet, sleep=sleep)
        self.assertEqual((stored, gaps, sleep.waits), (0, 0, [20.0]))

    def test_three_refusals_are_one_gap(self):
        conn = self.store()
        menu1 = usr.SENATE_MENU.format(119, 1)
        client = FakeClient({menu1: [EMPTY_MENU], MENU: [refused(403)] * 3})
        sleep = Sleeps()
        _s, _o, gaps = usr.pull_senate(conn, client, "2026-10-24", congress=119, tax={}, wl={},
                                       log=quiet, sleep=sleep)
        self.assertEqual((gaps, sleep.waits), (1, [20.0, 60.0]))
        detail = conn.execute("SELECT detail FROM gaps").fetchone()[0]
        self.assertIn("after 3 attempt(s)", detail)


class StatesDoorTests(unittest.TestCase):
    """tools/us_states_github.py: each state's first request is retried too."""

    def test_michigan_search_answers_on_the_second_attempt(self):
        class Client:
            asked = 0

            def get_text(self, url, feed, slug, **kw):
                Client.asked += 1
                if Client.asked == 1:
                    raise refused(403, url=url)
                return "<html></html>"

        conn = db.init_db(sqlite3.connect(":memory:"))
        with mock.patch.object(http.time, "sleep") as slept:
            c = ghs.read_michigan(conn, Client(), {}, {}, "2026-10-24", ghs.drain.Budget(600),
                                  log=quiet)
        self.assertEqual(Client.asked, 2)
        self.assertEqual([x.args[0] for x in slept.call_args_list], [20.0])
        self.assertNotIn("[gap]", c.note or "")
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM gaps").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
