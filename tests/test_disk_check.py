"""The Mini's free-disk line and alert (14 November 2026: free disk fell
from 27 GB to 8 GB in an afternoon and nothing said so)."""

import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import disk_check as dc  # noqa: E402


class DiskCheckTests(unittest.TestCase):
    def test_health_line(self):
        # 22 December 2026: the internal disk is read live, so pin it; with the
        # Mini's internal disk under the warning this failed the deploy gate.
        pin = mock.patch.object(dc, "internal_free", return_value=(100.0, 228.0))
        pin.start()
        self.addCleanup(pin.stop)
        self.assertEqual(dc.health_line(54.2, 245.1), "• Mini disk: 54 GB free of 245 GB")
        line = dc.health_line(8.0, 245.0)
        self.assertIn(":warning:", line)
        self.assertIn("8 GB free", line)

    def test_biggest_lists_runner_folders_largest_first(self):
        runner = tempfile.mkdtemp()
        for name, size in (("small", 10), ("big", 300000)):
            os.makedirs(os.path.join(runner, name))
            with open(os.path.join(runner, name, "f"), "wb") as h:
                h.write(b"x" * size)
        with mock.patch.object(dc, "EXTRA", ()):
            got = dc.biggest(runner, n=5)
        self.assertEqual([os.path.basename(p) for _gb, p in got], ["big", "small"])

    def test_biggest_measures_folders_linked_to_the_ssd(self):
        # 15 November 2026: ~/runner is internal, its folders link to the SSD.
        ssd, runner = tempfile.mkdtemp(), tempfile.mkdtemp()
        os.makedirs(os.path.join(ssd, "parl-monitor"))
        with open(os.path.join(ssd, "parl-monitor", "f"), "wb") as h:
            h.write(b"x" * 300000)
        os.symlink(os.path.join(ssd, "parl-monitor"), os.path.join(runner, "parl-monitor"))
        os.makedirs(os.path.join(runner, "logs"))
        with mock.patch.object(dc, "EXTRA", ()):
            got = dc.biggest(runner, n=5)
        self.assertEqual(os.path.basename(dc.short(got[0][1])), "parl-monitor")
        self.assertGreater(got[0][0], 0.0002)
        self.assertEqual(dc.data_path(runner), os.path.join(runner, "parl-monitor"))

    def test_a_full_internal_disk_is_said_though_the_ssd_is_roomy(self):
        # 15 December 2026: eight jobs stopped, the check saw 661 GB free.
        stamp, sent = os.path.join(tempfile.mkdtemp(), "locks", "disk-alerted"), []
        with mock.patch.object(dc, "STAMP", stamp), mock.patch.object(dc, "free_gb", lambda: (661.0, 931.0)):
            with mock.patch.object(dc, "internal_free", lambda: (22.0, 228.0)):
                dc.alert(send=sent.append)
                self.assertEqual(dc.health_line(), "• Mini disk: 661 GB free of 931 GB")
            self.assertEqual(sent, [])
            with mock.patch.object(dc, "internal_free", lambda: (0.4, 228.0)):
                dc.alert(send=sent.append)
                self.assertIn("internal disk: 0 GB free", dc.health_line())
        self.assertEqual(len(sent), 1)
        self.assertIn("internal disk: 0.4 GB free", sent[0])

    def test_one_disk_is_measured_once(self):
        runner = tempfile.mkdtemp()
        os.makedirs(os.path.join(runner, "logs"))
        os.makedirs(os.path.join(runner, "parl-monitor"))
        self.assertEqual(dc.internal_free(runner), (None, None))

    def test_alert_only_under_the_floor_and_once_in_the_window(self):
        stamp = os.path.join(tempfile.mkdtemp(), "locks", "disk-alerted")
        sent = []
        # internal_free is pinned: on the Mini ~/runner/logs is on another disk from the data, so the real one
        # would call the patched free_gb with a path (the deploy gate's failure on 17 December 2026).
        with mock.patch.object(dc, "STAMP", stamp), mock.patch.object(dc, "biggest", lambda: []), \
                mock.patch.object(dc, "internal_free", lambda: (None, None)):
            with mock.patch.object(dc, "free_gb", lambda: (50.0, 245.0)):
                dc.alert(send=sent.append)
            self.assertEqual(sent, [])
            with mock.patch.object(dc, "free_gb", lambda: (8.0, 245.0)):
                dc.alert(send=sent.append)
                dc.alert(send=sent.append)          # within six hours: quiet
            self.assertEqual(len(sent), 1)
            self.assertIn("8.0 GB free", sent[0])
            self.assertIn("Nothing was deleted", sent[0])
            with mock.patch.object(dc, "free_gb", lambda: (8.0, 245.0)):
                dc.alert(send=sent.append, now=os.path.getmtime(stamp) + 7 * 3600)
            self.assertEqual(len(sent), 2)


if __name__ == "__main__":
    unittest.main()
