"""raw_state: a download is cut when it STALLS, not when it is merely long (30 Nov 2026)."""
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)
import raw_state as rs  # noqa: E402


class TestGuard(unittest.TestCase):
    def test_a_slow_download_that_keeps_moving_is_not_cut(self):
        with tempfile.TemporaryDirectory() as d:
            dest = os.path.join(d, "x.tar")
            code = ("import time,sys\nf=open(sys.argv[1],'wb')\n"
                    "for i in range(6):\n f.write(b'x'*1000); f.flush(); time.sleep(1)\n")
            out = rs._gh_download_guarded([sys.executable, "-c", code, dest], dest,
                                          stall_s=3, max_s=60, poll_s=0.5)
            self.assertEqual(out.returncode, 0)
            self.assertEqual(os.path.getsize(dest), 6000)

    def test_a_stalled_download_is_killed(self):
        with tempfile.TemporaryDirectory() as d:
            dest = os.path.join(d, "x.tar")
            code = ("import time,sys\nf=open(sys.argv[1],'wb'); f.write(b'x'); f.flush(); time.sleep(60)\n")
            with self.assertRaises(subprocess.TimeoutExpired) as cm:
                rs._gh_download_guarded([sys.executable, "-c", code, dest], dest,
                                        stall_s=2, max_s=60, poll_s=0.5)
            self.assertIn("no progress", cm.exception.output)

    def test_an_overlong_download_is_killed_even_if_moving(self):
        with tempfile.TemporaryDirectory() as d:
            dest = os.path.join(d, "x.tar")
            code = ("import time,sys\nf=open(sys.argv[1],'wb')\n"
                    "while True:\n f.write(b'x'); f.flush(); time.sleep(0.2)\n")
            with self.assertRaises(subprocess.TimeoutExpired) as cm:
                rs._gh_download_guarded([sys.executable, "-c", code, dest], dest,
                                        stall_s=30, max_s=2, poll_s=0.5)
            self.assertIn("over", cm.exception.output)


if __name__ == "__main__":
    unittest.main()
