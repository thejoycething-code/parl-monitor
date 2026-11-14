"""Every other runner clone borrows the writers' git objects
(tools/mini_run.sh step 2a; 14 November 2026: each lane, judge and
read-only clone kept its own 0.6 to 0.8 GB of history)."""

import os
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def block():
    with open(os.path.join(ROOT, "tools", "mini_run.sh"), encoding="utf-8") as h:
        src = h.read()
    start = src.index('WRITERS_GIT="$RUNNER/parl-monitor/.git"')
    end = src.index("# A collect lane (step 0c) starts EVERY run", start)
    return src[start:end]


def git(*args, cwd=None):
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@x", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@x")
    return subprocess.run(["git"] + list(args), cwd=cwd, env=env, check=True,
                          capture_output=True, text=True).stdout


class SharedGitTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, self.tmp, True)
        self.origin = os.path.join(self.tmp, "origin")
        os.makedirs(self.origin)
        git("init", "-q", "-b", "main", cwd=self.origin)
        for i in range(30):
            with open(os.path.join(self.origin, "f%d.txt" % i), "w") as h:
                h.write("content %d\n" % i * 200)
            git("add", ".", cwd=self.origin)
            git("commit", "-q", "-m", "c%d" % i, cwd=self.origin)
        self.runner = os.path.join(self.tmp, "runner")
        os.makedirs(self.runner)
        git("clone", "-q", "file://" + self.origin, os.path.join(self.runner, "parl-monitor"))
        self.lane = os.path.join(self.runner, "lane-collect-1")
        git("clone", "-q", "file://" + self.origin, self.lane)

    def run_block(self, **env):
        script = 'RUNNER="{0}"\nCLONE="{1}"\n{2}'.format(self.runner, self.lane, block())
        e = dict(os.environ, LOCK_SUFFIX="-collect-1")
        e.update(env)
        return subprocess.run(["bash", "-c", script], env=e, capture_output=True, text=True)

    def own_objects(self):
        out = dict(l.split(": ") for l in git("count-objects", "-v", cwd=self.lane).splitlines())
        return int(out["count"]) + int(out["in-pack"])

    def test_an_old_clone_is_converted_once_and_still_works(self):
        before = self.own_objects()
        self.assertGreater(before, 0)
        r = self.run_block()
        self.assertIn("borrowed from the writers' clone", r.stdout, r.stderr)
        self.assertEqual(self.own_objects(), 0)
        alt = open(os.path.join(self.lane, ".git", "objects", "info", "alternates")).read()
        self.assertIn(os.path.join("parl-monitor", ".git", "objects"), alt)
        git("fsck", "--no-progress", cwd=self.lane)
        self.assertIn("c29", git("log", "--oneline", cwd=self.lane))
        # Its own fetches stay its own; a second run does nothing.
        with open(os.path.join(self.origin, "new.txt"), "w") as h:
            h.write("new\n")
        git("add", ".", cwd=self.origin)
        git("commit", "-q", "-m", "new", cwd=self.origin)
        git("pull", "-q", cwd=self.lane)
        self.assertEqual(self.run_block().stdout, "")
        git("fsck", "--no-progress", cwd=self.lane)

    def test_off_switch_and_the_writers_clone_itself(self):
        self.assertEqual(self.run_block(MINI_SHARED_GIT="0").stdout, "")
        self.lane = os.path.join(self.runner, "parl-monitor")
        self.assertEqual(self.run_block().stdout, "")
        self.assertFalse(os.path.exists(os.path.join(self.lane, ".git", "objects", "info",
                                                     "alternates")))


if __name__ == "__main__":
    unittest.main()
