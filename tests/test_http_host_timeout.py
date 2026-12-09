"""HOST_TIMEOUT_FLOOR (9 December 2026): nslegislature.ca's Hansard pages
take 18 to 39 s to the first byte, so its requests wait at least 150 s. No
network."""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import http  # noqa: E402


class Reply:
    headers = {}

    def read(self):
        return b"<html>ok</html>"

    def geturl(self):
        return self.url


class Opener:
    def __init__(self):
        self.timeouts = []

    def open(self, request, timeout=None):
        self.timeouts.append(timeout)
        r = Reply()
        r.url = request.full_url
        return r


class HostTimeoutTests(unittest.TestCase):
    def test_floor(self):
        self.assertEqual(http.host_timeout("https://nslegislature.ca/legislative-business/hansard-debates", 60), 150.0)
        self.assertEqual(http.host_timeout("https://www.nslegislature.ca/x", 300), 300)
        self.assertEqual(http.host_timeout("https://www.legnb.ca/en/house-business/hansard", 60), 60)

    def test_the_request_waits_the_floor(self):
        c = http.HttpClient(raw_dir=tempfile.mkdtemp(), throttle=0, sleep=lambda s: None)
        c._opener = Opener()
        c.get_text("https://nslegislature.ca/legislative-business/hansard-debates", "prov-ns", "idx",
                   archive=False)
        c.get_text("https://www.legnb.ca/en/house-business/hansard", "prov-nb", "idx", archive=False)
        self.assertEqual(c._opener.timeouts, [150.0, http.DEFAULT_TIMEOUT])


if __name__ == "__main__":
    unittest.main()
