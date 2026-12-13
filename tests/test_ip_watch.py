import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import ip_watch  # noqa: E402

HU = {"name": "Hungary W-API", "address": "31.51.160.193", "contact": "api-reg2@parlament.hu"}
YT = {"name": "Yukon", "address": "31.51.160.193", "contact": "Assembly staff"}


class IpWatchTest(unittest.TestCase):
    def test_same_address_is_silent(self):
        self.assertEqual(ip_watch.lines("31.51.160.193", [HU, YT]), [])

    def test_changed_address_names_every_allowlist(self):
        out = ip_watch.lines("31.51.160.217", [HU, YT])
        self.assertEqual(len(out), 2)
        self.assertIn("31.51.160.217", out[0])
        self.assertIn("api-reg2@parlament.hu", out[0])
        self.assertIn("Yukon", out[1])

    def test_pending_address_says_awaiting(self):
        out = ip_watch.lines("31.51.160.217", [dict(HU, pending="31.51.160.217")])
        self.assertIn("awaiting", out[0])

    def test_unknown_address_is_said(self):
        self.assertIn("could not be read", ip_watch.lines(None, [HU])[0])
        self.assertEqual(ip_watch.lines(None, []), [])

    def test_public_address_falls_back_and_validates(self):
        answers = {"a": b"<html>challenge</html>", "b": b"31.51.160.217\n"}
        self.assertEqual(ip_watch.public_address(("a", "b"), opener=lambda u: answers[u]),
                         "31.51.160.217")
        self.assertIsNone(ip_watch.public_address(("a",), opener=lambda u: answers[u]))

    def test_config_loads(self):
        entries = ip_watch.load()
        self.assertTrue(any("parlament.hu" in e.get("contact", "") for e in entries))
        with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False) as f:
            f.write("allowlists:\n  - name: x\n")
        self.assertEqual(ip_watch.load(f.name), [])
        os.unlink(f.name)


if __name__ == "__main__":
    unittest.main()
