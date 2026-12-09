"""HttpClient.get_bytes_in_parts (9 December 2026): a large file read in
Range parts, because data.assemblee-nationale.fr drops the connection 3 to
12 MB into the 14th legislature's 134 MB questions dump. No network."""
import http.client as httpclient
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import http  # noqa: E402

BLOB = bytes(range(256)) * 40          # 10,240 bytes
URL = "https://data.assemblee-nationale.fr/static/openData/repository/14/x.json.zip"


class Server:
    """Stands in for _request_once: honours Range, cuts chosen parts once."""

    def __init__(self, client, blob=BLOB, etags=None, cut=(), ranges=True):
        self.client, self.blob, self.etags, self.cut, self.ranges = client, blob, etags, set(cut), ranges
        self.asked = []

    def __call__(self, url, timeout, extra_headers=None):
        spec = (extra_headers or {}).get("Range")
        self.asked.append(spec)
        if not self.ranges or not spec:
            self.client.last_headers = {"Content-Length": str(len(self.blob))}
            return self.blob
        a, b = (int(x) for x in spec.split("=")[1].split("-"))
        if a in self.cut:
            self.cut.discard(a)
            raise httpclient.IncompleteRead(self.blob[a:a + 3], b - a - 2)
        b = min(b, len(self.blob) - 1)
        tag = self.etags.pop(0) if self.etags else '"v1"'
        self.client.last_headers = {"Content-Range": "bytes {0}-{1}/{2}".format(a, b, len(self.blob)),
                                    "ETag": tag}
        return self.blob[a:b + 1]


class PartsTests(unittest.TestCase):
    def client(self, **kw):
        c = http.HttpClient(raw_dir=tempfile.mkdtemp(), throttle=0, sleep=lambda s: None)
        c._request_once = Server(c, **kw)
        return c

    def test_whole_file_in_parts(self):
        c = self.client()
        got = c.get_bytes_in_parts(URL, "fr-chamber", "q14", part_bytes=4096)
        self.assertEqual(got, BLOB)
        self.assertEqual(c._request_once.asked, ["bytes=0-4095", "bytes=4096-8191", "bytes=8192-12287"])

    def test_a_cut_part_is_retried_whole(self):
        c = self.client(cut=(4096,))
        self.assertEqual(c.get_bytes_in_parts(URL, "fr-chamber", "q14", part_bytes=4096), BLOB)
        self.assertEqual(c._request_once.asked.count("bytes=4096-8191"), 2)

    def test_a_file_replaced_mid_read_is_never_spliced(self):
        c = self.client(etags=['"v1"', '"v2"'])
        with self.assertRaises(http.FetchError):
            c.get_bytes_in_parts(URL, "fr-chamber", "q14", part_bytes=4096)

    def test_a_server_ignoring_range_gives_the_whole_file(self):
        c = self.client(ranges=False)
        self.assertEqual(c.get_bytes_in_parts(URL, "fr-chamber", "q14", part_bytes=4096), BLOB)
        self.assertEqual(len(c._request_once.asked), 1)

    def test_too_many_parts(self):
        c = self.client()
        with self.assertRaises(http.FetchError):
            c.get_bytes_in_parts(URL, "fr-chamber", "q14", part_bytes=1024, max_parts=3)


if __name__ == "__main__":
    unittest.main()
