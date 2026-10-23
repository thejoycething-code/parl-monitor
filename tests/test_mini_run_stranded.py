"""tools/mini_run.sh, step 2 (update clone), run for real in a throwaway git
repo with a bare remote and a stub `fail`.

17-18 October 2026: fr-weekly lost the store race and left its briefs,
editions and profiles uncommitted in the runner clone; GitHub's backup
committed the same paths to main, and every Mini job after it failed at
"update clone" (untracked files would be overwritten) for 31 hours. Step 2
now moves such files aside, keeping a copy, and the update goes through.
"""

import os
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
       "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}


def update_block():
    with open(os.path.join(ROOT, "tools", "mini_run.sh"), encoding="utf-8") as h:
        src = h.read()
    start = src.index('STAGE="update clone"')
    end = src.index("# The update brought a different wrapper")
    return src[start:end]


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True, env=ENV)


def write(path, body):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as h:
        h.write(body)


class StrandedFilesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.remote = os.path.join(self.tmp, "remote.git")
        self.clone = os.path.join(self.tmp, "clone")
        self.other = os.path.join(self.tmp, "other")
        self.runner = os.path.join(self.tmp, "runner")
        os.makedirs(self.runner)
        git(self.tmp, "init", "-q", "--bare", "-b", "main", self.remote)
        git(self.tmp, "clone", "-q", self.remote, self.clone)
        write(os.path.join(self.clone, "jobs", "demo.sh"), "")
        git(self.clone, "add", "-A")
        git(self.clone, "commit", "-q", "-m", "init")
        git(self.clone, "push", "-q", "origin", "HEAD:main")
        # GitHub's backup commits the edition the Mini left untracked.
        git(self.tmp, "clone", "-q", self.remote, self.other)
        write(os.path.join(self.other, "editions", "fr-monitor-2026-10-17.md"), "from GitHub\n")
        git(self.other, "add", "-A")
        git(self.other, "commit", "-q", "-m", "fr-weekly (GitHub)")
        git(self.other, "push", "-q", "origin", "HEAD:main")
        # The Mini's lost-race leftovers: one path origin now tracks, one it does not.
        write(os.path.join(self.clone, "editions", "fr-monitor-2026-10-17.md"), "from the Mini\n")
        write(os.path.join(self.clone, "briefs", "only-here.md"), "local only\n")

    def run_block(self):
        script = ('set -u\nJOB=demo\nREF=main\nRUNNER="{0}"\nCLONE="{1}"\n'
                  'fail() {{ echo "FAILED: $*"; exit 7; }}\n').format(self.runner, self.clone) \
            + update_block() + "\necho DONE\n"
        return subprocess.run(["bash", "-c", script], cwd=self.clone, capture_output=True, text=True, env=ENV)

    def test_untracked_files_origin_now_tracks_are_moved_aside(self):
        p = self.run_block()
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("DONE", p.stdout)
        self.assertIn("moved 1 untracked file(s)", p.stdout)
        with open(os.path.join(self.clone, "editions", "fr-monitor-2026-10-17.md")) as h:
            self.assertEqual(h.read(), "from GitHub\n")          # origin's copy wins
        kept = [os.path.join(d, f) for d, _s, fs in os.walk(self.runner) for f in fs]
        self.assertEqual(len(kept), 1)
        with open(kept[0]) as h:
            self.assertEqual(h.read(), "from the Mini\n")         # the Mini's copy is kept
        self.assertTrue(os.path.exists(os.path.join(self.clone, "briefs", "only-here.md")))

    def test_nothing_stranded_says_nothing(self):
        os.remove(os.path.join(self.clone, "editions", "fr-monitor-2026-10-17.md"))
        p = self.run_block()
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertNotIn("moved", p.stdout)
        self.assertEqual(os.listdir(self.runner), [])


if __name__ == "__main__":
    unittest.main()


class SiteLeftoversTests(unittest.TestCase):
    """23 October 2026: a weekly that commits partner_site/ swept in 739 pages
    a deploy had left behind. Untracked build output there goes before every
    job, after the clone is brought up to date."""

    def test_untracked_site_output_is_cleared_before_the_job(self):
        with open(os.path.join(ROOT, "tools", "mini_run.sh"), encoding="utf-8") as h:
            src = h.read()
        clean = src.index("git clean -q -fd -- partner_site")
        self.assertGreater(clean, src.index('git rebase -q "origin/$REF"'))
        self.assertLess(clean, src.index('STAGE="fetch the store"'))
