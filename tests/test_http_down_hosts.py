"""Unreachable hosts in a daily sweep (src/http.py, 17 December 2026).

In the first Europe daily sweep two hosts never answered and each request
waited out its timeout on every rung of the retry ladder (6-7 minutes each).
With SWEEP_MODE=daily a host left unanswered DOWN_TO_CLOSE requests in a row
is closed for the run; a weekly keeps asking. No network.
"""

import io
import os
import socket
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stdout
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import http  # noqa: E402


class Body:
    def __init__(self, body=b"ok"):
        self.body = body

    def read(self):
        return self.body

    def close(self):
        pass


class Opener:
    """`outcomes` per host: 'timeout', 'refused' (connection), an int status, or bytes."""

    def __init__(self, outcomes):
        self.outcomes = {h: list(v) for h, v in outcomes.items()}
        self.sent = []

    def open(self, request, timeout=None):
        url = request.full_url
        self.sent.append(url)
        q = self.outcomes[url.split("/")[2]]
        got = q.pop(0) if len(q) > 1 else q[0]
        if got == "timeout":
            raise urllib.error.URLError(socket.timeout("timed out"))
        if got == "refused":
            raise urllib.error.URLError(ConnectionRefusedError(61, "Connection refused"))
        if isinstance(got, int):
            raise urllib.error.HTTPError(url, got, "status", {}, None)
        return Body(got)


def client_for(tmp, opener):
    return http.HttpClient(raw_dir=tmp, archive_date="2026-12-17", throttle=0.0,
                           sleep=lambda s: None, clock=lambda: 0.0, rng=lambda: 0.0,
                           opener=opener)


class DownHostTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        p = mock.patch.dict(os.environ, {}, clear=False)
        p.start()
        self.addCleanup(p.stop)
        for k in (http.BREAKER_ENV, http.DOWN_ENV, "SWEEP_MODE"):
            os.environ.pop(k, None)

    def ask(self, client, n, host="edziennik.gdansk.uw.gov.pl"):
        errs = []
        with redirect_stdout(io.StringIO()):
            for i in range(n):
                try:
                    client.get_text("https://{0}/p/{1}".format(host, i), "f", "s{0}".format(i),
                                    archive=False)
                except http.FetchError as exc:
                    errs.append(exc)
        return errs

    def test_daily_sweep_closes_a_host_after_two_unanswered_requests(self):
        os.environ["SWEEP_MODE"] = "daily"
        opener = Opener({"edziennik.gdansk.uw.gov.pl": ["timeout"]})
        client = client_for(self.tmp, opener)
        errs = self.ask(client, 6)
        self.assertEqual(len(errs), 6)
        # two requests of four attempts each, then nothing more sent
        self.assertEqual(len(opener.sent), 8)
        self.assertIsInstance(errs[-1], http.HostClosed)
        self.assertIn("no answer to 2 request(s) in a row", client.breaker_lines()[0])

    def test_connection_errors_count_too(self):
        os.environ["SWEEP_MODE"] = "daily"
        opener = Opener({"ogd.parl.apps.be.ch": ["refused"]})
        client = client_for(self.tmp, opener)
        errs = self.ask(client, 4, host="ogd.parl.apps.be.ch")
        self.assertIsInstance(errs[-1], http.HostClosed)

    def test_a_weekly_keeps_asking(self):
        opener = Opener({"edziennik.gdansk.uw.gov.pl": ["timeout"]})
        client = client_for(self.tmp, opener)
        errs = self.ask(client, 4)
        self.assertEqual(len(opener.sent), 16)
        self.assertFalse(any(isinstance(e, http.HostClosed) for e in errs))
        self.assertEqual(client.breaker_lines(), [])

    def test_an_answer_resets_the_count(self):
        os.environ["SWEEP_MODE"] = "daily"
        os.environ[http.DOWN_ENV] = "2"
        # timeout x4 (one request), then a page, then timeouts again
        seq = ["timeout"] * 4 + [b"ok"] + ["timeout"] * 4 + [b"ok"] + ["timeout"]
        opener = Opener({"edziennik.gdansk.uw.gov.pl": seq})
        client = client_for(self.tmp, opener)
        errs = self.ask(client, 4)
        self.assertEqual(len(errs), 2)
        self.assertFalse(any(isinstance(e, http.HostClosed) for e in errs))

    def test_http_statuses_are_not_unreachable(self):
        os.environ["SWEEP_MODE"] = "daily"
        opener = Opener({"edziennik.gdansk.uw.gov.pl": [503]})
        client = client_for(self.tmp, opener)
        errs = self.ask(client, 4)
        self.assertFalse(any(isinstance(e, http.HostClosed) for e in errs))

    def test_env_sets_the_count(self):
        self.assertEqual(http.down_to_close({}), 0)
        self.assertEqual(http.down_to_close({"SWEEP_MODE": "daily"}), 2)
        self.assertEqual(http.down_to_close({"SWEEP_MODE": "daily", "PM_DOWN_TO_CLOSE": "0"}), 0)
        self.assertEqual(http.down_to_close({"PM_DOWN_TO_CLOSE": "3"}), 3)


if __name__ == "__main__":
    unittest.main()
