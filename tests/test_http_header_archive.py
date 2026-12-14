"""get_bytes with headers (14 December 2026): a request that sends only an
Accept header is archived like any other (Belgium's open data asked that
way and none of its pages reached data/raw); a keyed request is not. No
network: scripted opener, as tests/test_http_breaker.py."""

import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from src import http  # noqa: E402
from test_http_breaker import HostOpener, client_for  # noqa: E402


def files(tmp):
    return [f for _, _, fs in os.walk(tmp) for f in fs]


class HeaderArchiveTests(unittest.TestCase):
    def test_an_accept_header_only_is_archived(self):
        tmp = tempfile.mkdtemp()
        client = client_for(tmp, HostOpener({"data.lachambre.be": [b'{"q": 1}']}))
        got = client.get_bytes("https://data.lachambre.be/v0/qrva/1", "be-questions", "qrva-1",
                               headers={"Accept": "application/json"})
        self.assertEqual(got, b'{"q": 1}')
        self.assertTrue(any("qrva-1" in f for f in files(tmp)), files(tmp))

    def test_a_keyed_request_is_not(self):
        tmp = tempfile.mkdtemp()
        client = client_for(tmp, HostOpener({"api.congress.gov": [b"{}"]}))
        client.get_bytes("https://api.congress.gov/v3/x", "us", "x", headers={"X-Api-Key": "k"})
        self.assertEqual(files(tmp), [])

    def test_plain_headers(self):
        self.assertTrue(http.plain_headers({"Accept": "a", "Accept-Language": "fr"}))
        for h in ({"Authorization": "Bearer t"}, {"Range": "bytes=0-9"},
                  {"If-Modified-Since": "x"}, {"Accept": "a", "Cookie": "c"}):
            self.assertFalse(http.plain_headers(h), h)


if __name__ == "__main__":
    unittest.main()
