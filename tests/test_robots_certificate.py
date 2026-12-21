"""A robots.txt behind a broken TLS certificate is not retried (21 December 2026).

Panama's and Rio's hosts answered every daily sweep with an expired or
unverifiable certificate, and read_robots waited 5 s and 15 s before giving
up each time. A certificate fault does not mend in seconds.
"""

import os
import ssl
import sys
import unittest
import urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import prov_fetch  # noqa: E402
from src.http import FetchError  # noqa: E402


def cert_error():
    inner = ssl.SSLCertVerificationError(1, "[SSL: CERTIFICATE_VERIFY_FAILED] certificate "
                                            "verify failed: certificate has expired")
    return FetchError("https://x.example/robots.txt", "f", "robots-x", 1,
                      urllib.error.URLError(inner))


class Client:
    def __init__(self, exc):
        self.exc, self.calls, self.sleeps = exc, 0, []

    def _sleep(self, s):
        self.sleeps.append(s)

    def get_text(self, url, feed, slug, **kw):
        self.calls += 1
        raise self.exc


class CertificateTests(unittest.TestCase):
    def test_a_certificate_fault_is_recognised(self):
        self.assertTrue(prov_fetch._bad_certificate(cert_error()))
        self.assertFalse(prov_fetch._bad_certificate(
            FetchError("u", "f", "s", 1, urllib.error.URLError("timed out"))))

    def test_a_certificate_fault_is_asked_once(self):
        c = Client(cert_error())
        prov_fetch.read_robots(c, "https", "x.example", "f", log=lambda *a: None, cache_dir=None)
        self.assertEqual(c.calls, 1)
        self.assertEqual(c.sleeps, [])

    def test_a_timeout_is_still_retried(self):
        c = Client(FetchError("u", "f", "s", 1, urllib.error.URLError("timed out")))
        prov_fetch.read_robots(c, "https", "x.example", "f", log=lambda *a: None, cache_dir=None)
        self.assertEqual(c.calls, prov_fetch.ROBOTS_ATTEMPTS)


if __name__ == "__main__":
    unittest.main()
