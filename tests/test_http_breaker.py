"""The host circuit breaker (src/http.py, 22 October 2026).

On 22 October the House of Commons' hosts answered 403 to everything from
the Mac Mini and ca-weekly still sent them some 230 requests, one gap each.
A host that refuses three requests in a row is now closed for the run (and,
on the Mini, for the rest of the job); a robots.txt that answers 401/403 is
read as unreachable and closes its host at once. No network: scripted
openers, as tests/test_http.py.
"""

import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stdout
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import http, prov_fetch  # noqa: E402
from src.robots_guard import GuardedClient  # noqa: E402

HOUSE = "https://www.ourcommons.ca"


def refused(url, code=403):
    return urllib.error.HTTPError(url, code, "Forbidden", {}, None)


class Body:
    def __init__(self, body=b"ok"):
        self.body = body

    def read(self):
        return self.body

    def close(self):
        pass


class HostOpener:
    """Answers per host: an int status is raised as an HTTPError, else a body.
    `answers` maps host -> a list of outcomes (the last one repeats)."""

    def __init__(self, answers):
        self.answers = {h: list(v) for h, v in answers.items()}
        self.sent = []

    def open(self, request, timeout=None):
        url = request.full_url
        self.sent.append(url)
        host = url.split("/")[2]
        queue = self.answers[host]
        got = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(got, int):
            raise urllib.error.HTTPError(url, got, "status {0}".format(got), {}, None)
        return Body(got)


def client_for(tmp, opener):
    return http.HttpClient(raw_dir=tmp, archive_date="2026-10-22", throttle=0.0,
                           sleep=lambda s: None, clock=lambda: 0.0, rng=lambda: 0.0,
                           opener=opener)


class BreakerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        patcher = mock.patch.dict(os.environ, {}, clear=False)
        patcher.start()
        os.environ.pop(http.BREAKER_ENV, None)
        self.addCleanup(patcher.stop)

    def test_three_refusals_in_a_row_close_the_host_and_nothing_more_is_sent(self):
        opener = HostOpener({"www.ourcommons.ca": [403], "sencanada.ca": [b"<ok/>"]})
        client = client_for(self.tmp, opener)
        out = io.StringIO()
        with redirect_stdout(out):
            for n in range(184):        # one per petition number, as on 22 October
                with self.assertRaises(http.FetchError) as cm:
                    client.get_text(HOUSE + "/petitions/{0}".format(n), "ca-petitions", "p{0}".format(n),
                                    archive=False)
            # the other hosts of the run are untouched
            self.assertEqual(client.get_text("https://sencanada.ca/x", "f", "s", archive=False),
                             "<ok/>")
        house = [u for u in opener.sent if "ourcommons" in u]
        self.assertEqual(len(house), 3)
        self.assertIsInstance(cm.exception, http.HostClosed)
        self.assertTrue(cm.exception.host_skipped)
        self.assertEqual(cm.exception.attempts, 0)
        self.assertIn("www.ourcommons.ca not asked: refused 3 request(s) in a row (HTTP 403)",
                      str(cm.exception))
        self.assertEqual(client.breaker_lines(), [
            "  [gap] host www.ourcommons.ca closed for this run: refused 3 request(s) in a row "
            "(HTTP 403); 181 request(s) not sent"])
        self.assertIn("[breaker] www.ourcommons.ca", out.getvalue())

    def test_an_answer_between_refusals_resets_the_count(self):
        # 403, 403, 404 (an answer), 403, 403: never three in a row
        opener = HostOpener({"www.ourcommons.ca": [403, 403, 404, 403, 403, b"x"]})
        client = client_for(self.tmp, opener)
        for n in range(5):
            with self.assertRaises(http.FetchError) as cm:
                client.get_text(HOUSE + "/d/{0}".format(n), "f", "s{0}".format(n), archive=False)
            self.assertNotIsInstance(cm.exception, http.HostClosed)
        self.assertIsNone(client.host_closed("www.ourcommons.ca"))
        self.assertEqual(client.get_text(HOUSE + "/d/5", "f", "s5", archive=False), "x")
        self.assertEqual(client.breaker_lines(), [])

    def test_429_after_its_retries_counts_as_a_refusal(self):
        opener = HostOpener({"api.example.org": [429]})
        client = client_for(self.tmp, opener)
        with redirect_stdout(io.StringIO()):
            for n in range(4):
                with self.assertRaises(http.FetchError):
                    client.get_text("https://api.example.org/{0}".format(n), "f", "s", archive=False)
        # three requests of 1 + 3 retries each, then closed
        self.assertEqual(len(opener.sent), 12)
        self.assertIn("HTTP 429", client.host_closed("api.example.org"))

    def test_a_closed_host_does_not_wait_out_its_crawl_delay(self):
        sleeps = []
        opener = HostOpener({"legnb.ca": [403]})
        client = http.HttpClient(raw_dir=self.tmp, throttle=0.0, sleep=sleeps.append,
                                 clock=lambda: 100.0, rng=lambda: 0.0, opener=opener)
        client.set_host_throttle("legnb.ca", 10)
        with redirect_stdout(io.StringIO()):
            client.close_host("legnb.ca", "refused 3 request(s) in a row (HTTP 403)")
        for n in range(20):
            with self.assertRaises(http.HostClosed):
                client.get_bytes("https://legnb.ca/{0}".format(n), "f", "s", first_bytes=64)
        self.assertEqual((opener.sent, sleeps), ([], []))

    def test_the_job_file_closes_the_host_for_the_steps_after(self):
        shared = os.path.join(self.tmp, "ca-weekly.json")
        os.environ[http.BREAKER_ENV] = shared
        first = client_for(self.tmp, HostOpener({"www.ourcommons.ca": [403]}))
        with redirect_stdout(io.StringIO()):
            for n in range(3):
                with self.assertRaises(http.FetchError):
                    first.get_text(HOUSE + "/{0}".format(n), "f", "s", archive=False)
        with open(shared, encoding="utf-8") as fh:
            self.assertIn("www.ourcommons.ca", json.load(fh))
        # the next step of the same job: a new process, a new client
        opener = HostOpener({"www.ourcommons.ca": [b"would answer"]})
        second = client_for(self.tmp, opener)
        with self.assertRaises(http.HostClosed) as cm:
            second.get_text(HOUSE + "/committees", "f", "s", archive=False)
        self.assertEqual(opener.sent, [])
        self.assertIn("closed earlier in this job", str(cm.exception))
        self.assertEqual(len(second.breaker_lines()), 1)

    def test_post_requests_are_counted_and_refused_too(self):
        opener = HostOpener({"www.example.qc.ca": [403]})
        client = client_for(self.tmp, opener)
        with redirect_stdout(io.StringIO()):
            for n in range(5):
                with self.assertRaises(http.FetchError):
                    client.post_form("https://www.example.qc.ca/f", {"a": n}, "f", "s")
        self.assertEqual(len(opener.sent), 3)

    def test_closed_hosts_fold_a_loops_refusals_into_one_gap(self):
        closed = http.ClosedHosts()
        for n in range(6):
            self.assertTrue(closed.take(http.HostClosed(HOUSE + "/{0}".format(n), "f", "s",
                                                        "www.ourcommons.ca", "refused 3 (HTTP 403)")))
        self.assertFalse(closed.take(http.FetchError("u", "f", "s", 1, "timeout")))
        self.assertEqual(closed.gaps("report list(s)"), [
            "www.ourcommons.ca not asked for 6 report list(s) this run: refused 3 (HTTP 403)"])


class RobotsRefusalTests(unittest.TestCase):
    """A robots.txt that answers 401/403 is the host refusing us: unreachable."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        os.environ.pop(http.BREAKER_ENV, None)

    def test_robots_403_is_unreachable_at_once_and_closes_the_host(self):
        opener = HostOpener({"www.ourcommons.ca": [403], "sencanada.ca": [b"User-agent: *\nAllow: /\n"]})
        raw = client_for(os.path.join(self.tmp, "raw"), opener)
        logs = []
        g = GuardedClient(raw, "ca-committees", log=logs.append)
        with redirect_stdout(io.StringIO()):
            for acr in ("JUST", "HESA", "FEWO", "ETHI", "SECU", "HUMA", "CHPC", "SDIR", "AMAD"):
                with self.assertRaises(http.RobotsRefused) as cm:
                    g.get_text(HOUSE + "/Committees/en/{0}/Work".format(acr), "ca-committees", acr)
                self.assertTrue(cm.exception.host_skipped)
        # ONE request to the House in all: its robots.txt, never retried
        self.assertEqual(opener.sent, [HOUSE + "/robots.txt"])
        self.assertIn("answered HTTP 403", str(cm.exception))
        self.assertIn("robots.txt answered HTTP 403", raw.host_closed("www.ourcommons.ca"))
        self.assertFalse(any("retrying" in str(m) for m in logs))
        self.assertEqual(raw.breaker_lines(), [
            "  [gap] host www.ourcommons.ca closed for this run: robots.txt answered HTTP 403; "
            "9 request(s) not sent"])

    def test_robots_401_too_but_404_still_means_no_rules(self):
        for code, unreachable in ((401, True), (403, True), (404, False), (410, False)):
            client = client_for(self.tmp, HostOpener({"h.example": [code]}))
            with redirect_stdout(io.StringIO()):
                _text, why = prov_fetch.read_robots(client, "https", "h.example", "f",
                                                    log=lambda *a: None, cache_dir=None)
            self.assertEqual(bool(why), unreachable, code)

    def test_a_host_closed_earlier_is_not_asked_for_robots_txt(self):
        opener = HostOpener({"www.parl.ca": [b"User-agent: *\nAllow: /\n"]})
        client = client_for(self.tmp, opener)
        with redirect_stdout(io.StringIO()):
            client.close_host("www.parl.ca", "refused 3 request(s) in a row (HTTP 403)")
        text, why = prov_fetch.read_robots(client, "https", "www.parl.ca", "f",
                                           log=lambda *a: None, cache_dir=None)
        self.assertEqual(opener.sent, [])
        self.assertIn("not asked", why)
        self.assertEqual(text, prov_fetch.DISALLOW_ALL)

    def test_a_refusal_saved_in_the_robots_cache_is_not_a_good_read(self):
        cache = os.path.join(self.tmp, "robots-cache")
        prov_fetch._save_cache(cache, "https", "www.ourcommons.ca", "", 403, 1000.0)
        self.assertIsNone(prov_fetch._load_cache(cache, "https", "www.ourcommons.ca", 1100.0))
        prov_fetch._save_cache(cache, "https", "sencanada.ca", "", 200, 1000.0)
        self.assertEqual(prov_fetch._load_cache(cache, "https", "sencanada.ca", 1100.0)[0], "")


if __name__ == "__main__":
    unittest.main()
