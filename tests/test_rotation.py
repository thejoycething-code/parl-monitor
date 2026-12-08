"""Fair turns for budgeted multi-source steps (src/rotation.py). No network."""

import os
import sqlite3
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import rotation  # noqa: E402


class RotationTests(unittest.TestCase):
    def test_least_recently_tried_goes_first(self):
        conn = sqlite3.connect(":memory:")
        keys = ["abr", "mar", "tn", "tos"]
        self.assertEqual(rotation.order(conn, "it-regions", keys), keys)
        rotation.tried(conn, "it-regions", "abr", "2026-12-05")
        rotation.tried(conn, "it-regions", "mar", "2026-11-28")
        # Never tried first (tn, tos, in their order), then the oldest try.
        self.assertEqual(rotation.order(conn, "it-regions", keys), ["tn", "tos", "mar", "abr"])
        rotation.tried(conn, "it-regions", "tn", "2026-12-12")
        rotation.tried(conn, "it-regions", "tos", "2026-12-12")
        self.assertEqual(rotation.order(conn, "it-regions", keys), ["mar", "abr", "tn", "tos"])

    def test_feeds_are_apart(self):
        conn = sqlite3.connect(":memory:")
        rotation.tried(conn, "be-regions", "cocof", "2026-12-05")
        self.assertEqual(rotation.order(conn, "it-regions", ["cocof", "x"]), ["cocof", "x"])
        self.assertEqual(rotation.order(conn, "be-regions", ["cocof", "x"]), ["x", "cocof"])


if __name__ == "__main__":
    unittest.main()
