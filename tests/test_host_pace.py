"""src/http.py shared_gap: one pace per host across the Mini's jobs (14 November 2026)."""

import multiprocessing
import os
import shutil
import tempfile
import time
import unittest

from src import http


def _hit(folder, host, gap, out):
    http.shared_gap(host, gap, env={http.HOST_PACE_ENV: folder})
    out.put(time.time())


class SharedGapTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.env = {http.HOST_PACE_ENV: self.dir}

    def test_off_without_the_folder(self):
        slept = []
        self.assertFalse(http.shared_gap("a.example", 5, sleep=slept.append, env={}))
        self.assertEqual(slept, [])

    def test_a_second_request_waits_out_the_gap(self):
        clock = [1000.0]
        slept = []

        def sleep(s):
            slept.append(round(s, 3))
            clock[0] += s

        wall = lambda: clock[0]  # noqa: E731
        self.assertFalse(http.shared_gap("a.example", 2, sleep=sleep, wall=wall, env=self.env))
        clock[0] += 0.5
        self.assertTrue(http.shared_gap("a.example", 2, sleep=sleep, wall=wall, env=self.env))
        self.assertEqual(slept, [1.5])
        # Another host is not held back.
        self.assertFalse(http.shared_gap("b.example", 2, sleep=sleep, wall=wall, env=self.env))

    def test_two_processes_keep_the_gap(self):
        ctx = multiprocessing.get_context("fork") if hasattr(os, "fork") else None
        if ctx is None:
            self.skipTest("no fork")
        out = ctx.Queue()
        procs = [ctx.Process(target=_hit, args=(self.dir, "c.example", 0.4, out)) for _ in range(3)]
        for p in procs:
            p.start()
        for p in procs:
            p.join(10)
        times = sorted(out.get() for _ in procs)
        self.assertGreaterEqual(times[2] - times[0], 0.7)

    def test_the_wrapper_sets_the_folder(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "tools", "mini_run.sh"), encoding="utf-8") as h:
            self.assertIn('export PM_HOST_PACE_DIR="$RUNNER/hostpace"', h.read())


if __name__ == "__main__":
    unittest.main()
