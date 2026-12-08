"""HTTP layer tests (handoff section 3).

Covers the observed-behaviour contract: User-Agent, raw archiving, retry with
backoff+jitter under a simulated timeout, throttle spacing, non-retryable 4xx,
and the per-host concurrency cap. The sleeper/clock/rng/opener are injected so
none of this touches the network or wall-clock time.
"""

import gzip
import os
import socket
import sys
import tempfile
import threading
import unittest
import urllib.error

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import http


class FakeResponse:
    def __init__(self, body):
        self._body = body if isinstance(body, bytes) else body.encode("utf-8")
        self.closed = False

    def read(self):
        return self._body

    def close(self):
        self.closed = True


class ScriptedOpener:
    """Opener that replays a queue of outcomes: FakeResponse or an exception."""

    def __init__(self, outcomes):
        self._outcomes = list(outcomes)
        self.requests = []

    def open(self, request, timeout=None):
        self.requests.append(request)
        outcome = self._outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


class Recorder:
    """Deterministic sleeper + monotonic clock; sleeping advances the clock."""

    def __init__(self, start=0.0):
        self.t = start
        self.sleeps = []

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.t += seconds

    def clock(self):
        return self.t


def make_client(tmp, opener, throttle=http.DEFAULT_THROTTLE, rng=lambda: 0.0):
    rec = Recorder()
    client = http.HttpClient(
        raw_dir=tmp,
        archive_date="2026-08-01",
        throttle=throttle,
        sleep=rec.sleep,
        clock=rec.clock,
        rng=rng,
        opener=opener,
    )
    return client, rec


class SuccessPathTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def test_sends_user_agent_and_parses_json(self):
        opener = ScriptedOpener([FakeResponse('{"ok": true, "n": 3}')])
        client, _ = make_client(self.tmp, opener)
        result = client.get_json("https://bills-api.parliament.uk/api/v1/Bills", "bills", "bills-search")
        self.assertEqual(result, {"ok": True, "n": 3})
        ua = opener.requests[0].get_header("User-agent")
        self.assertEqual(ua, "CitizenGO-ParlMonitor/1.0 (contact: cjoyce@citizengo.net)")

    def test_archives_raw_gzip_before_parsing(self):
        opener = ScriptedOpener([FakeResponse('{"a": 1}')])
        client, _ = make_client(self.tmp, opener)
        client.get_json("https://x.parliament.uk/y", "edm", "Foetal Viability!")
        path = os.path.join(self.tmp, "2026-08-01", "edm_foetal-viability.json.gz")
        self.assertTrue(os.path.exists(path), path)
        with gzip.open(path, "rb") as handle:
            self.assertEqual(handle.read(), b'{"a": 1}')

    def test_get_text_returns_decoded_body(self):
        opener = ScriptedOpener([FakeResponse("<xml>hi</xml>")])
        client, _ = make_client(self.tmp, opener)
        self.assertEqual(client.get_text("https://www.legislation.gov.uk/z", "legislation", "z"), "<xml>hi</xml>")


class HostUserAgentTests(unittest.TestCase):
    """The honest UA everywhere except the hosts Chris authorised one by one."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def test_only_the_authorised_hosts_get_the_browser_ua(self):
        client, _ = make_client(self.tmp, ScriptedOpener([]))
        self.assertEqual(
            set(client.host_user_agents),
            {"business.senedd.wales", "www.gov.wales", "www.senado.es"},
        )

    def test_senado_sends_the_browser_ua_and_the_congreso_ours(self):
        opener = ScriptedOpener([FakeResponse("<html/>"), FakeResponse("<html/>")])
        client, _ = make_client(self.tmp, opener)
        client.get_text("https://www.senado.es/web/index.html", "es_senado", "home")
        client.get_text("https://www.congreso.es/es/opendata", "es_congreso", "home")
        senado, congreso = (r.get_header("User-agent") for r in opener.requests)
        self.assertTrue(senado.startswith("Mozilla/5.0"), senado)
        self.assertEqual(congreso, client.user_agent)
        # The bare apex is not authorised: the exception is one host only.
        self.assertEqual(client._ua_for("https://senado.es/"), client.user_agent)


class RetryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def test_succeeds_after_two_timeouts(self):
        opener = ScriptedOpener([
            socket.timeout("slow"),
            socket.timeout("slow"),
            FakeResponse('{"recovered": true}'),
        ])
        client, rec = make_client(self.tmp, opener)
        result = client.get_json("https://questions-statements-api.parliament.uk/q", "pq", "home-education")
        self.assertEqual(result, {"recovered": True})
        # Two backoff sleeps at the base delays (rng==0 -> no jitter).
        self.assertEqual(rec.sleeps, [2.0, 8.0])

    def test_raises_fetcherror_after_exhausting_retries(self):
        opener = ScriptedOpener([socket.timeout("slow")] * 4)
        client, rec = make_client(self.tmp, opener)
        with self.assertRaises(http.FetchError) as ctx:
            client.get_json("https://questions-statements-api.parliament.uk/q", "pq", "cass-review")
        err = ctx.exception
        self.assertEqual(err.attempts, 4)        # 1 initial + 3 retries
        self.assertEqual(err.feed, "pq")
        self.assertEqual(err.slug, "cass-review")
        self.assertEqual(rec.sleeps, [2.0, 8.0, 20.0])

    def test_a_body_cut_off_part_way_is_retried_then_a_fetcherror(self):
        """http.client.IncompleteRead is not an OSError. It escaped the
        retries and FetchError, and crashed sp_divisions on Holyrood's 20 MB
        vote dumps for 2019 and 2020 (29 Sept 2026)."""
        import http.client as hc
        opener = ScriptedOpener([hc.IncompleteRead(b"partial", 100), FakeResponse('{"ok": 1}')])
        client, rec = make_client(self.tmp, opener)
        self.assertEqual(client.get_json("https://data.parliament.scot/api/votesmotion?year=2019",
                                         "sp", "votes-2019"), {"ok": 1})
        opener = ScriptedOpener([hc.IncompleteRead(b"partial", 100)] * 4)
        client, rec = make_client(self.tmp, opener)
        with self.assertRaises(http.FetchError):
            client.get_json("https://data.parliament.scot/api/votesmotion?year=2020", "sp", "votes-2020")

    def test_jitter_adds_up_to_a_quarter_of_base(self):
        opener = ScriptedOpener([socket.timeout("x"), FakeResponse('{"ok": 1}')])
        client, rec = make_client(self.tmp, opener, rng=lambda: 0.5)
        client.get_json("https://h.parliament.uk/q", "pq", "silent-prayer")
        self.assertEqual(rec.sleeps, [2.0 + 0.5 * 0.5])  # base 2 + 0.5*(2*0.25)

    def test_retries_on_5xx_then_succeeds(self):
        err = urllib.error.HTTPError("u", 503, "unavailable", {}, None)
        opener = ScriptedOpener([err, FakeResponse('{"ok": 1}')])
        client, rec = make_client(self.tmp, opener)
        self.assertEqual(client.get_json("https://h.parliament.uk/q", "si", "cwsa"), {"ok": 1})
        self.assertEqual(rec.sleeps, [2.0])

    def test_does_not_retry_on_4xx(self):
        # What's On returns HTTP 400 on ranges over four weeks: a caller bug,
        # not a transient fault. Must fail fast with no backoff sleeps.
        err = urllib.error.HTTPError("u", 400, "bad range", {}, None)
        opener = ScriptedOpener([err])
        client, rec = make_client(self.tmp, opener)
        with self.assertRaises(http.FetchError) as ctx:
            client.get_json("https://whatson-api.parliament.uk/x", "whatson", "range")
        self.assertEqual(ctx.exception.attempts, 1)
        self.assertEqual(rec.sleeps, [])


class ThrottleTests(unittest.TestCase):
    def test_enforces_min_spacing_per_host(self):
        opener = ScriptedOpener([FakeResponse("{}"), FakeResponse("{}")])
        tmp = tempfile.mkdtemp()
        client, rec = make_client(tmp, opener, throttle=0.2)
        client.get_json("https://same-host.parliament.uk/a", "bills", "a")
        client.get_json("https://same-host.parliament.uk/b", "bills", "b")
        # Second call to the same host had to wait out the 0.2s throttle.
        self.assertIn(0.2, rec.sleeps)


class ConcurrencyCapTests(unittest.TestCase):
    def test_no_more_than_host_concurrency_in_flight(self):
        cap = http.DEFAULT_HOST_CONCURRENCY  # 4
        n_threads = 8
        state = {"active": 0, "max": 0}
        lock = threading.Lock()
        barrier = threading.Barrier(cap, timeout=5)

        class ConcurrentOpener:
            def open(self, request, timeout=None):
                with lock:
                    state["active"] += 1
                    state["max"] = max(state["max"], state["active"])
                try:
                    # Hold until `cap` requests are simultaneously in flight.
                    barrier.wait()
                finally:
                    with lock:
                        state["active"] -= 1
                return FakeResponse("{}")

        tmp = tempfile.mkdtemp()
        # throttle=0 so timing is governed purely by the semaphore.
        client = http.HttpClient(raw_dir=tmp, archive_date="2026-08-01", throttle=0.0,
                                 opener=ConcurrentOpener(), sleep=lambda s: None)

        def worker(i):
            client.get_json("https://cap-host.parliament.uk/%d" % i, "bills", "b%d" % i)

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(n_threads)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=10)

        self.assertFalse(any(t.is_alive() for t in threads), "threads deadlocked")
        self.assertLessEqual(state["max"], cap)
        self.assertEqual(state["max"], cap)  # the cap actually bit


if __name__ == "__main__":
    unittest.main()


class LimitedRetryTests(unittest.TestCase):
    """A 500 is retried once, not to exhaustion (revised 2026-08-17).

    Measured: of twelve Written Questions terms, ten answered on the first
    call and the two that did not failed every attempt. A third attempt
    rescued nothing and cost ~45s each time, so the cap stays at two. What
    rescues a windowed failure is resweep_pq_gaps, minutes later, not another
    try ten seconds later. Gateway errors keep the full budget.
    """

    def _run(self, status):
        opener = ScriptedOpener([
            urllib.error.HTTPError("https://example.test/x", status, "boom", {}, None)
            for _ in range(6)])
        client, _rec = make_client(tempfile.mkdtemp(), opener, throttle=0.0)
        with self.assertRaises(http.FetchError) as caught:
            client.get_json("https://example.test/x", "pq", "slug")
        return len(opener.requests), caught.exception.attempts

    def test_500_gives_up_after_two_attempts(self):
        calls, attempts = self._run(500)
        self.assertEqual(calls, 2, "a 500 should cost two attempts, not four")
        self.assertEqual(attempts, 2)

    def test_503_still_retries_fully(self):
        calls, _ = self._run(503)
        self.assertGreater(calls, 2, "gateway errors are transient; keep retrying")


class TooManyRequestsTests(unittest.TestCase):
    """16 October 2026 (abgeordnetenwatch's written permission: on 429,
    throttle and retry after a short wait). A 429 is retried with the
    backoff, and waits at least the Retry-After it carries (capped)."""

    def _run(self, headers, outcomes_after):
        err = urllib.error.HTTPError("https://example.test/x", 429, "slow down", headers, None)
        opener = ScriptedOpener([err] + outcomes_after)
        client, rec = make_client(tempfile.mkdtemp(), opener, throttle=0.0)
        return client, rec, opener

    def test_429_is_retried_after_the_backoff(self):
        client, rec, opener = self._run({}, [FakeResponse('{"ok": 1}')])
        self.assertEqual(client.get_json("https://example.test/x", "de", "s"), {"ok": 1})
        self.assertEqual(len(opener.requests), 2)
        self.assertEqual(rec.sleeps, [2.0])

    def test_retry_after_is_honoured_when_longer(self):
        client, rec, _ = self._run({"Retry-After": "15"}, [FakeResponse("[]")])
        client.get_json("https://example.test/x", "de", "s")
        self.assertEqual(rec.sleeps, [15.0])

    def test_retry_after_is_capped_and_never_shortens_the_backoff(self):
        client, rec, _ = self._run({"Retry-After": "3600"}, [FakeResponse("[]")])
        client.get_json("https://example.test/x", "de", "s")
        self.assertEqual(rec.sleeps, [http.RETRY_AFTER_CAP_S])
        client, rec, _ = self._run({"Retry-After": "1"}, [FakeResponse("[]")])
        client.get_json("https://example.test/x", "de", "s")
        self.assertEqual(rec.sleeps, [2.0])
        self.assertEqual(http._retry_after_seconds({"Retry-After": "Wed, 21 Oct 2026 07:28:00 GMT"}),
                         0.0)


class ArchiveFallbackTests(unittest.TestCase):
    """14 Sept 2026: parliament.scot refused the laptop after answering CI that
    morning, and one bill page failed a whole edition render. A response archived
    today is the document this request asked for."""

    def test_a_refused_host_is_served_from_todays_archive(self):
        tmp = tempfile.mkdtemp()
        opener = ScriptedOpener([socket.timeout("slow")] * 4)
        client, rec = make_client(tmp, opener)
        os.makedirs(os.path.join(tmp, "2026-08-01"))
        with gzip.open(os.path.join(tmp, "2026-08-01", "scotland_bill-x.json.gz"), "wb") as fh:
            fh.write(b"<html>archived this morning</html>")
        body = client.get_text("https://www.parliament.scot/bills/x", "scotland", "bill-x")
        self.assertEqual(body, "<html>archived this morning</html>")

    def test_without_an_archived_copy_the_failure_still_raises(self):
        tmp = tempfile.mkdtemp()
        opener = ScriptedOpener([socket.timeout("slow")] * 4)
        client, rec = make_client(tmp, opener)
        with self.assertRaises(http.FetchError):
            client.get_text("https://www.parliament.scot/bills/x", "scotland", "bill-x")

    def test_yesterdays_archive_is_not_served(self):
        tmp = tempfile.mkdtemp()
        opener = ScriptedOpener([socket.timeout("slow")] * 4)
        client, rec = make_client(tmp, opener)
        os.makedirs(os.path.join(tmp, "2026-07-31"))
        with gzip.open(os.path.join(tmp, "2026-07-31", "scotland_bill-x.json.gz"), "wb") as fh:
            fh.write(b"old")
        with self.assertRaises(http.FetchError):
            client.get_text("https://www.parliament.scot/bills/x", "scotland", "bill-x")


class GzipOptInTests(unittest.TestCase):
    """X14 (country decisions, 10 October 2026): gzip is opt-in, off by
    default, and a compressed reply is decompressed before archiving."""

    class _Headers(dict):
        def get(self, key, default=None):
            return super().get(key, default)

    def _gz_response(self, body):
        resp = FakeResponse(gzip.compress(body))
        resp.headers = self._Headers({"Content-Encoding": "gzip"})
        return resp

    def test_off_by_default_sends_no_accept_encoding(self):
        tmp = tempfile.mkdtemp()
        opener = ScriptedOpener([FakeResponse(b"{}")])
        client, _ = make_client(tmp, opener)
        client.get_json("https://example.org/a", "feed", "a")
        self.assertIsNone(opener.requests[0].get_header("Accept-encoding"))

    def test_client_wide_opt_in_sends_header_and_decompresses(self):
        tmp = tempfile.mkdtemp()
        opener = ScriptedOpener([self._gz_response(b'{"ok": "\xc3\xb3"}')])
        client, _ = make_client(tmp, opener)
        client.accept_gzip = True
        data = client.get_json("https://example.org/a", "feed", "a")
        self.assertEqual(data, {"ok": "ó"})
        self.assertEqual(opener.requests[0].get_header("Accept-encoding"), "gzip")
        with gzip.open(os.path.join(tmp, "2026-08-01", "feed_a.json.gz"), "rb") as fh:
            self.assertEqual(fh.read(), b'{"ok": "\xc3\xb3"}')

    def test_per_host_opt_in_only_touches_that_host(self):
        tmp = tempfile.mkdtemp()
        opener = ScriptedOpener([self._gz_response(b"zipped"), FakeResponse(b"plain")])
        client, _ = make_client(tmp, opener)
        client.enable_gzip("api.example.org")
        self.assertEqual(client.get_text("https://api.example.org/x", "f", "x"), "zipped")
        self.assertEqual(client.get_text("https://other.example.org/y", "f", "y"), "plain")
        self.assertIsNone(opener.requests[1].get_header("Accept-encoding"))

    def test_uncompressed_reply_to_a_gzip_request_passes_through(self):
        tmp = tempfile.mkdtemp()
        opener = ScriptedOpener([FakeResponse(b"plain")])
        client, _ = make_client(tmp, opener)
        client.accept_gzip = True
        self.assertEqual(client.get_text("https://example.org/z", "f", "z"), "plain")

    def test_unlabelled_gzip_text_reply_is_unpacked(self):
        # edoc.sabor.hr (8 December 2026): gzip body, text/html, no Content-Encoding.
        tmp = tempfile.mkdtemp()
        resp = FakeResponse(gzip.compress("Saziv: X, sjednica: 13 \u010d".encode("utf-8")))
        resp.headers = self._Headers({"Content-Type": "text/html; charset=utf-8"})
        client, _ = make_client(tmp, ScriptedOpener([resp]))
        self.assertEqual(client.get_text("https://edoc.sabor.hr/v", "f", "v"),
                         "Saziv: X, sjednica: 13 \u010d")

    def test_unlabelled_gzip_binary_reply_is_left_alone(self):
        body = gzip.compress(b"data")
        self.assertEqual(http._maybe_gunzip(body, self._Headers({"Content-Type": "application/gzip"})),
                         body)
        self.assertEqual(http._maybe_gunzip(body, None), body)

    def test_constructor_flag(self):
        self.assertTrue(http.HttpClient(raw_dir=tempfile.mkdtemp(), accept_gzip=True).accept_gzip)
        self.assertFalse(http.HttpClient(raw_dir=tempfile.mkdtemp()).accept_gzip)
