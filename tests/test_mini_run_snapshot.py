"""The published store's copy every lane starts from (tools/mini_run.sh
snapshot_store; 14 November 2026). On Linux `cp -c` is not a clone, so a
shim drops the flag."""

import os
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def block():
    with open(os.path.join(ROOT, "tools", "mini_run.sh"), encoding="utf-8") as h:
        src = h.read()
    start = src.index('SNAP="$RUNNER/cache/store-published"')
    end = src.index('cd "$CLONE" || fail', start)
    return src[start:end]


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, self.tmp, True)
        self.runner = os.path.join(self.tmp, "runner")
        self.writers = os.path.join(self.tmp, "writers")
        self.lane = os.path.join(self.tmp, "lane")
        os.makedirs(os.path.join(self.writers, "data"))
        self.shim = os.path.join(self.tmp, "bin")
        os.makedirs(self.shim)
        with open(os.path.join(self.shim, "cp"), "w") as h:
            h.write('#!/bin/bash\nargs=(); for a in "$@"; do [ "$a" = -c ] || args+=("$a"); done\n'
                    'exec /bin/cp "${args[@]}"\n')
        os.chmod(os.path.join(self.shim, "cp"), 0o755)

    def write(self, path, text, age=0):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as h:
            h.write(text)
        t = os.path.getmtime(path) - age
        os.utime(path, (t, t))

    def sh(self, where, script, **env):
        e = {"PATH": self.shim + ":/usr/bin:/bin", "RUNNER": self.runner}
        e.update(env)
        full = 'RUNNER="{0}"\nCLONE="{1}"\n{2}\n{3}'.format(self.runner, self.lane, block(), script)
        return subprocess.run(["bash", "-c", full], cwd=where, env=e, capture_output=True,
                              text=True, timeout=30)

    def published(self, sha="sha1"):
        d = os.path.join(self.writers, "data")
        self.write(os.path.join(d, "parl-monitor.db"), "store " + sha, age=60)
        self.write(os.path.join(d, ".store-pulled"), sha + "\n")

    def snap(self, *names):
        return os.path.join(self.runner, "cache", "store-published", *names)

    def test_writers_snapshot_after_a_pull_and_a_lane_starts_from_it(self):
        self.published()
        r = self.sh(self.writers, "snapshot_store")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(open(self.snap("parl-monitor.db")).read(), "store sha1")
        r = self.sh(self.writers, "", LOCK_SUFFIX="-collect-1", COLLECT_PHASE="collect")
        self.assertIn("store starts as a clone of the last published store", r.stdout)
        self.assertEqual(open(os.path.join(self.lane, "data", "parl-monitor.db")).read(), "store sha1")
        self.assertEqual(open(os.path.join(self.lane, "data", ".store-pulled")).read(), "sha1\n")

    def test_a_changed_unpublished_store_is_not_snapshotted(self):
        self.published()
        db = os.path.join(self.writers, "data", "parl-monitor.db")
        self.write(db, "half-written")
        # Within the same second as the pull's record (macOS's bash 3.2
        # compares -nt to the whole second; 14 November 2026).
        t = 1794700000 * 10 ** 9
        os.utime(os.path.join(self.writers, "data", ".store-pulled"), ns=(t + 10 ** 8, t + 10 ** 8))
        os.utime(db, ns=(t + 5 * 10 ** 8, t + 5 * 10 ** 8))
        self.sh(self.writers, "snapshot_store")
        self.assertFalse(os.path.exists(self.snap("parl-monitor.db")))

    def test_a_lane_never_snapshots_and_a_current_readonly_store_is_kept(self):
        self.published()
        self.sh(self.writers, "snapshot_store")
        lane_data = os.path.join(self.lane, "data")
        self.write(os.path.join(lane_data, "parl-monitor.db"), "readonly's own")
        self.write(os.path.join(lane_data, ".store-pulled"), "sha1\n")
        r = self.sh(self.lane, "snapshot_store", LOCK_SUFFIX="-readonly")
        self.assertNotIn("clone of the last published", r.stdout)
        self.assertEqual(open(os.path.join(lane_data, "parl-monitor.db")).read(), "readonly's own")
        self.assertEqual(open(self.snap("parl-monitor.db")).read(), "store sha1")
        # A new publish: the read-only clone starts again from the new copy.
        self.published("sha2")
        self.sh(self.writers, "snapshot_store")
        r = self.sh(self.lane, "", LOCK_SUFFIX="-readonly")
        self.assertIn("clone of the last published", r.stdout)
        self.assertEqual(open(os.path.join(lane_data, "parl-monitor.db")).read(), "store sha2")


if __name__ == "__main__":
    unittest.main()
