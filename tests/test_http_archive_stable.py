"""The raw archive writes the same bytes for the same reply (13 November 2026).

A re-read of a page already archived that day used to rewrite its file with
a new gzip timestamp, so tools/raw_state.py re-sent the whole day folder
instead of an add-on part.
"""

import gzip
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.http import HttpClient  # noqa: E402


class StableArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.client = HttpClient(raw_dir=self.tmp.name, archive_date="2026-11-13")

    def tearDown(self):
        self.tmp.cleanup()

    def test_same_reply_same_bytes_and_untouched_file(self):
        path = self.client._archive(b'{"a": 1}', "edm", "detail-1")
        first = open(path, "rb").read()
        os.utime(path, (1, 1))
        self.assertEqual(self.client._archive(b'{"a": 1}', "edm", "detail-1"), path)
        self.assertEqual(os.stat(path).st_mtime, 1)          # not rewritten
        os.remove(path)
        self.client._archive(b'{"a": 1}', "edm", "detail-1")
        self.assertEqual(open(path, "rb").read(), first)     # deterministic bytes
        with gzip.open(path, "rb") as handle:
            self.assertEqual(handle.read(), b'{"a": 1}')

    def test_changed_reply_is_written(self):
        path = self.client._archive(b"one", "edm", "detail-2")
        self.client._archive(b"two", "edm", "detail-2")
        with gzip.open(path, "rb") as handle:
            self.assertEqual(handle.read(), b"two")
        self.assertEqual(sorted(os.listdir(os.path.dirname(path))), ["edm_detail-2.json.gz"])

    def test_damaged_copy_is_replaced(self):
        path = self.client._archive(b"one", "edm", "detail-3")
        with open(path, "wb") as handle:
            handle.write(b"not gzip")
        self.client._archive(b"one", "edm", "detail-3")
        with gzip.open(path, "rb") as handle:
            self.assertEqual(handle.read(), b"one")


if __name__ == "__main__":
    unittest.main()
