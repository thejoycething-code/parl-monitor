"""A collect lane clones the raw archive's recent days and links the older
ones (tools/mini_run.sh lane_raw, 11 December 2026). `cp -c` is not a clone
on Linux, so a shim drops the flag."""

import datetime
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tools import collect_stage, raw_state  # noqa: E402


def day(n):
    return (datetime.datetime.utcnow().date() - datetime.timedelta(days=n)).isoformat()


class LaneRawTests(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.writers, self.lane = os.path.join(self.tmp, "writers x"), os.path.join(self.tmp, "lane")
        for name in (day(0), day(1), day(5), "2026-08-01", "member-photos"):
            os.makedirs(os.path.join(self.writers, "data", "raw", name))
            open(os.path.join(self.writers, "data", "raw", name, "pq_a.json.gz"), "w").close()
        bin_ = os.path.join(self.tmp, "bin")
        os.makedirs(bin_)
        with open(os.path.join(bin_, "cp"), "w") as h:
            h.write('#!/bin/bash\nargs=(); for a in "$@"; do [ "$a" = -cR ] && a=-R; args+=("$a"); done\n'
                    'exec /bin/cp "${args[@]}"\n')
        os.chmod(os.path.join(bin_, "cp"), 0o755)
        with open(os.path.join(ROOT, "tools", "mini_run.sh"), encoding="utf-8") as h:
            src = h.read()
        start = src.index("lane_raw() {")
        self.block = src[start:src.index("# EVERY lane's store starts", start)]
        self.env = {"PATH": bin_ + ":/usr/bin:/bin"}
        self.raw = os.path.join(self.lane, "data", "raw")

    def run_lane(self, phase="collect", **env):
        script = 'set -u\nCLONE="{0}"; WRITERS_CLONE="{1}"; COLLECT_PHASE={2}\n{3}'.format(
            self.lane, self.writers, phase, self.block)
        r = subprocess.run(["bash", "-c", script], env=dict(self.env, **env), capture_output=True,
                           text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def links(self):
        return sorted(n for n in os.listdir(self.raw) if os.path.islink(os.path.join(self.raw, n)))

    def test_older_days_are_links_and_the_rest_are_copies(self):
        self.assertIn("3 recent or undated folder(s) cloned", self.run_lane())
        self.assertEqual(self.links(), sorted([day(5), "2026-08-01"]))
        self.assertEqual(sorted(os.listdir(self.raw)),
                         sorted([day(0), day(1), day(5), "2026-08-01", "member-photos"]))
        self.assertTrue(os.path.exists(os.path.join(self.raw, day(5), "pq_a.json.gz")))

    def test_clearing_the_lane_leaves_the_writers_copy(self):
        self.run_lane()
        self.run_lane()                             # each run clears the last one's first
        subprocess.run(["rm", "-rf", self.raw], check=True)
        for name in (day(0), day(5), "2026-08-01"):
            self.assertTrue(os.path.exists(os.path.join(self.writers, "data", "raw", name, "pq_a.json.gz")))

    def test_a_run_outside_a_lane_is_left_alone(self):
        self.run_lane(phase="save")
        self.assertFalse(os.path.exists(self.raw))

    def test_the_switch_clones_them_all(self):
        self.run_lane(MINI_RAW_LINKS="0")
        self.assertEqual(self.links(), [])
        self.assertEqual(len(os.listdir(self.raw)), 5)

    def test_the_stage_sees_today_and_not_the_linked_days(self):
        self.run_lane()
        with mock.patch.object(collect_stage, "RAW", self.raw):
            self.assertNotIn(os.path.join(day(5), "pq_a.json.gz"), collect_stage.raw_written(0))
            self.assertIn(os.path.join(day(0), "pq_a.json.gz"), collect_stage.raw_written(0))

    def test_a_pull_leaves_a_linked_folder_alone(self):
        self.run_lane()
        side = {"folders": {day(5): {"sha256": "another digest", "files": 9}}}
        with mock.patch.object(raw_state, "RAW", self.raw), \
                mock.patch.object(raw_state, "PULLED", os.path.join(self.lane, ".raw-pulled")), \
                mock.patch.object(raw_state, "PARTIAL", os.path.join(self.lane, ".raw-partial.json")), \
                mock.patch.object(raw_state, "INDEX", os.path.join(self.lane, ".raw-index.json")), \
                mock.patch.object(raw_state, "install_merge_driver"), \
                mock.patch.object(raw_state, "have_gh", return_value=True), \
                mock.patch.object(raw_state, "load_sidecar", return_value=side), \
                mock.patch.object(raw_state, "_fetch_verified", side_effect=AssertionError("downloaded")):
            self.assertEqual(raw_state.pull(log=lambda *_: None), 0)
        self.assertEqual(self.links(), sorted([day(5), "2026-08-01"]))


if __name__ == "__main__":
    unittest.main()
