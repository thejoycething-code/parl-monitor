"""The health DM's raw archive line (13 November 2026, Chris: keep every day
for now and look again at about 50 GB)."""

import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)

import health_summary as hs  # noqa: E402


class RawSizeTests(unittest.TestCase):
    def _side(self, sizes):
        path = os.path.join(tempfile.mkdtemp(), "raw.json")
        with open(path, "w", encoding="utf-8") as h:
            json.dump({"folders": {str(i): {"bytes": b} for i, b in enumerate(sizes)}}, h)
        return path

    def test_size_line_and_warning(self):
        self.assertEqual(hs.raw_size(self._side([2 * 10 ** 9, 10 ** 9])),
                         ["• raw archive on GitHub: 3.0 GB in 2 folder(s)"])
        line = hs.raw_size(self._side([30 * 10 ** 9, 21 * 10 ** 9]))[0]
        self.assertIn(":warning:", line)
        self.assertIn("51.0 GB", line)

    def test_unreadable_or_empty(self):
        self.assertIsNone(hs.raw_size("/nonexistent/raw.json"))
        self.assertIsNone(hs.raw_size(self._side([])))

    def test_the_committed_sidecar_reads(self):
        self.assertIn("raw archive on GitHub", hs.raw_size(os.path.join(ROOT, "data", "raw.json"))[0])


if __name__ == "__main__":
    unittest.main()
