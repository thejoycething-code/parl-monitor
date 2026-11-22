"""tools/mini_run.sh, step 4 (commit state), run for real in a throwaway git
repo with a bare remote and a stub `fail`.

9 October 2026: the sk backfill pushed raw-2026-10-09.tar, then lost its store
upload to a concurrent publish. Step 4 stopped at "the job changed the store
but did not publish it" BEFORE committing anything, so the raw archive's new
sidecar never reached main and every later pull refused the folder (SHA
MISMATCH). Christopher: "Fix it here". Now the raw sidecar alone is committed
and pushed, and the store failure is reported after it.

22 October 2026 (briefs-commit-fix): vote briefs and their ledgers record
DMs already sent, so they ride along with the raw sidecar, together.

22 October 2026 (deploy-nocommit): a job marked "# mini_run: build-only"
(the deploy tracker) that fails commits only the sidecars, never its pages.
"""

import os
import subprocess
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def commit_block():
    with open(os.path.join(ROOT, "tools", "mini_run.sh"), encoding="utf-8") as h:
        src = h.read()
    start = src.index('STAGE="commit state"')
    end = src.index("# 4b. Now the job's own failure")
    # The nanosecond time check the block uses (defined earlier in mini_run).
    f = src.index("newer_than() {")
    helper = src[f:src.index("\n}\n", f) + 3]
    return helper + src[start:end]


def git(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True,
                   env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"})


class CommitStateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.remote = os.path.join(self.tmp, "remote.git")
        self.clone = os.path.join(self.tmp, "clone")
        git(self.tmp, "init", "-q", "--bare", "-b", "main", self.remote)
        git(self.tmp, "clone", "-q", self.remote, self.clone)
        os.makedirs(os.path.join(self.clone, "data"))
        for name, body in (("raw.json", '{"v": 1}\n'), ("parl-monitor.db.json", '{"sha": "old"}\n'),
                           ("note.txt", "x\n")):
            with open(os.path.join(self.clone, "data", name), "w") as h:
                h.write(body)
        os.makedirs(os.path.join(self.clone, "jobs"))
        open(os.path.join(self.clone, "jobs", "demo.sh"), "w").close()
        git(self.clone, "add", "-A")
        git(self.clone, "commit", "-q", "-m", "init")
        git(self.clone, "push", "-q", "origin", "HEAD:main")

    def run_block(self, store_changed, raw_changed, sidecar_changed=False, briefs=False,
                  job_failed="", build_only=False):
        d = os.path.join(self.clone, "data")
        if build_only:
            with open(os.path.join(self.clone, "jobs", "demo.sh"), "w") as h:
                h.write("# mini_run: build-only\n")
        if briefs:
            for sub, name in (("briefs", "nl-votes-2026-10-06-x.md"), ("vote-briefs", "nl.json")):
                os.makedirs(os.path.join(d, sub), exist_ok=True)
                with open(os.path.join(d, sub, name), "w") as h:
                    h.write("sent\n")
        open(os.path.join(d, ".store-pulled"), "w").close()
        time.sleep(1.1)
        with open(os.path.join(d, "parl-monitor.db"), "w") as h:
            h.write("store" if store_changed else "")
        if not store_changed:
            os.utime(os.path.join(d, "parl-monitor.db"), (0, 0))
        if raw_changed:
            with open(os.path.join(d, "raw.json"), "w") as h:
                h.write('{"v": 2}\n')
        if sidecar_changed:
            with open(os.path.join(d, "parl-monitor.db.json"), "w") as h:
                h.write('{"sha": "new"}\n')
        with open(os.path.join(d, "note.txt"), "w") as h:
            h.write("changed by the job\n")
        script = ("set -u\nJOB=demo\nREF=main\njob_failed='{0}'\n".format(job_failed) +
                  'fail() { echo "FAILED: $*"; exit 7; }\n' + commit_block() + "\necho DONE\n")
        p = subprocess.run(["bash", "-c", script], cwd=self.clone, capture_output=True, text=True,
                           env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                                "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"})
        remote_files = subprocess.run(["git", "--git-dir", self.remote, "show", "--stat", "--format=%s", "main"],
                                      capture_output=True, text=True).stdout
        return p, remote_files

    def test_unpublished_store_still_commits_the_raw_sidecar_then_fails(self):
        p, remote = self.run_block(store_changed=True, raw_changed=True)
        self.assertEqual(p.returncode, 7, p.stdout + p.stderr)
        self.assertIn("did not publish it", p.stdout)
        self.assertIn("raw archive and sent briefs only", remote)
        self.assertIn("data/raw.json", remote)
        self.assertNotIn("note.txt", remote)      # nothing else rides along

    def test_unpublished_store_still_commits_sent_briefs_with_their_ledger(self):
        p, remote = self.run_block(store_changed=True, raw_changed=False, briefs=True)
        self.assertEqual(p.returncode, 7, p.stdout + p.stderr)
        self.assertIn("data/briefs/nl-votes-2026-10-06-x.md", remote)
        self.assertIn("data/vote-briefs/nl.json", remote)  # the same commit
        self.assertNotIn("note.txt", remote)

    def test_unpublished_store_with_no_raw_change_commits_nothing(self):
        p, remote = self.run_block(store_changed=True, raw_changed=False)
        self.assertEqual(p.returncode, 7)
        self.assertEqual(remote.splitlines()[0], "init")

    def test_a_published_store_commits_all_of_data_as_before(self):
        p, remote = self.run_block(store_changed=True, raw_changed=True, sidecar_changed=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("DONE", p.stdout)
        for f in ("data/raw.json", "data/parl-monitor.db.json", "data/note.txt"):
            self.assertIn(f, remote)
        self.assertNotIn("store not published", remote)

    def test_a_failed_build_commits_only_the_sidecars(self):
        p, remote = self.run_block(store_changed=False, raw_changed=True,
                                   job_failed="exit 1", build_only=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)  # 4b reports the failure
        self.assertIn("sidecars only; build failed", remote)
        self.assertIn("data/raw.json", remote)
        self.assertNotIn("note.txt", remote)

    def test_a_failed_build_with_no_publish_commits_nothing(self):
        p, remote = self.run_block(store_changed=False, raw_changed=False,
                                   job_failed="exit 1", build_only=True)
        self.assertEqual(remote.splitlines()[0], "init")

    def test_a_failed_job_not_marked_build_only_commits_data_as_before(self):
        p, remote = self.run_block(store_changed=False, raw_changed=True, job_failed="exit 1")
        self.assertIn("data/note.txt", remote)
        self.assertNotIn("build failed", remote)

    def test_the_deploy_tracker_is_marked_build_only(self):
        with open(os.path.join(ROOT, "jobs", "deploy-tracker.sh"), encoding="utf-8") as h:
            self.assertIn("\n# mini_run: build-only\n", h.read())


if __name__ == "__main__":
    unittest.main()
