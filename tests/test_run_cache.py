"""One deploy's cache of the heavy read-only builds (src/run_cache.py; 28
November 2026, Chris: "Do all 5" of the deploy speed-ups)."""

import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import run_cache  # noqa: E402


class RunCacheTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.db = os.path.join(self.tmp, "store.db")
        conn = sqlite3.connect(self.db)
        conn.execute("CREATE TABLE t (v INTEGER)")
        conn.execute("INSERT INTO t VALUES (1)")
        conn.commit()
        conn.close()
        self.calls = []
        self.old = os.environ.pop(run_cache.ENV, None)
        self.addCleanup(self.restore_env)

        @run_cache.cached("test.build", row_factory=sqlite3.Row)
        def build(conn, cc, today, extra=None):
            self.calls.append(cc)
            conn.row_factory = sqlite3.Row
            return {"cc": cc, "total": conn.execute("SELECT SUM(v) FROM t").fetchone()[0], "items": [1, 2]}
        self.build = build

    def restore_env(self):
        if self.old is None:
            os.environ.pop(run_cache.ENV, None)
        else:
            os.environ[run_cache.ENV] = self.old

    def test_off_without_the_folder(self):
        conn = sqlite3.connect(self.db)
        self.build(conn, "ca", "2026-11-28")
        self.build(conn, "ca", "2026-11-28")
        self.assertEqual(self.calls, ["ca", "ca"])

    def test_a_second_process_reads_the_first_ones_build(self):
        os.environ[run_cache.ENV] = os.path.join(self.tmp, "cache")
        first = self.build(sqlite3.connect(self.db), "ca", "2026-11-28")
        conn = sqlite3.connect(self.db)
        again = self.build(conn, "ca", "2026-11-28")
        self.assertEqual(self.calls, ["ca"])
        self.assertEqual(first, again)
        self.assertIs(conn.row_factory, sqlite3.Row)       # as the build would have left it
        again["items"].append(3)                            # a fresh copy: no caller sees another's change
        self.assertEqual(self.build(conn, "ca", "2026-11-28")["items"], [1, 2])

    def test_other_arguments_are_other_entries(self):
        os.environ[run_cache.ENV] = os.path.join(self.tmp, "cache")
        conn = sqlite3.connect(self.db)
        self.build(conn, "ca", "2026-11-28")
        self.build(conn, "au", "2026-11-28")
        self.build(conn, "ca", "2026-11-29")
        self.build(conn, "ca", "2026-11-28", extra="x")
        self.assertEqual(self.calls, ["ca", "au", "ca", "ca"])

    def test_a_store_written_since_is_a_miss_never_stale(self):
        os.environ[run_cache.ENV] = os.path.join(self.tmp, "cache")
        conn = sqlite3.connect(self.db)
        self.assertEqual(self.build(conn, "ca", "2026-11-28")["total"], 1)
        time.sleep(0.01)
        conn.execute("INSERT INTO t VALUES (41)")
        conn.commit()
        self.assertEqual(self.build(conn, "ca", "2026-11-28")["total"], 42)
        self.assertEqual(self.calls, ["ca", "ca"])

    def test_an_in_memory_store_is_never_cached(self):
        os.environ[run_cache.ENV] = os.path.join(self.tmp, "cache")
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE t (v INTEGER)")
        self.build(conn, "ca", "2026-11-28")
        self.build(conn, "ca", "2026-11-28")
        self.assertEqual(self.calls, ["ca", "ca"])

    def test_what_will_not_pickle_is_built_each_time(self):
        os.environ[run_cache.ENV] = os.path.join(self.tmp, "cache")
        calls = []

        @run_cache.cached("test.unpicklable")
        def build(conn, cc):
            calls.append(cc)
            return {"f": lambda: 1}
        conn = sqlite3.connect(self.db)
        build(conn, "ca")
        build(conn, "ca")
        self.assertEqual(calls, ["ca", "ca"])

    def test_the_heavy_builds_are_cached(self):
        from src import country_votes, member_profiles, older_vote_pages
        for fn in (country_votes.build, country_votes.timelines, older_vote_pages.build,
                   member_profiles.edition_items):
            self.assertTrue(hasattr(fn, "uncached"), fn.__name__)


class LibyamlTests(unittest.TestCase):
    def test_safe_load_is_the_c_parser_when_there_is_one(self):
        import yaml
        import src  # noqa: F401
        self.assertEqual(yaml.safe_load("a: [1, 2]\nb: 2026-11-28\n")["a"], [1, 2])
        if hasattr(yaml, "CSafeLoader"):
            self.assertTrue(getattr(yaml.safe_load, "_pm_libyaml", False))


class DeployLayoutTests(unittest.TestCase):
    """jobs/deploy-tracker.sh: the builds side by side, the gate beside the
    build on a copy of the tree, and a staged upload promoted only when green."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROOT, "jobs", "deploy-tracker.sh"), encoding="utf-8") as fh:
            cls.script = fh.read()

    def test_the_run_cache_is_set_for_the_deploy(self):
        self.assertIn('export PM_RUN_CACHE="$WORK/run-cache"', self.script)

    def test_heavy_builds_run_side_by_side(self):
        self.assertIn("side_by_side tracker python3 tools/make_country_tracker.py", self.script)
        self.assertIn("-- votes python3 tools/make_country_votes.py", self.script)
        self.assertIn("side_by_side politicians python3 tools/make_politicians.py partner_site", self.script)

    def test_the_upload_is_staged_and_promoted_only_after_the_gate(self):
        s = self.script
        staged = s.index("--prod --skip-domain")
        gate = s.index("gate_finish", staged)
        promote = s.index('promote "$STAGED_URL"')
        self.assertLess(staged, gate)
        self.assertLess(gate, promote)

    def test_side_by_side_keeps_each_steps_output_and_exit_code(self):
        start = self.script.index("side_by_side() {")
        end = self.script.index("\n}\n", start) + 3
        fn = self.script[start:end]
        work = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, work, True)
        script = ("t() { \"$@\"; }\nWORK=" + work + "\n" + fn +
                  "side_by_side a sh -c 'sleep 0.2; echo A; exit 3' -- b sh -c 'echo B'\n"
                  "echo \"rc a=$SIDE_RC_a b=$SIDE_RC_b\"\n")
        out = subprocess.run(["bash", "-c", script], capture_output=True, text=True, timeout=30).stdout
        self.assertEqual(out.split(), ["A", "B", "rc", "a=3", "b=0"])

    def test_the_work_folder_is_beside_the_clone_off_github(self):
        # 29 November 2026: in the temp folder (another disk on the Mini) the
        # test tree's clones fell back to full copies, 164 s.
        start = self.script.index("WORK=\n")
        block = self.script[start:self.script.index("restore() {", start)]
        self.assertIn('mktemp -d "$(cd -P .. && pwd -P)/.deploy-work.XXXXXX"', block)
        self.assertIn('[ -z "${GITHUB_ACTIONS:-}" ]', block)
        self.assertIn('|| WORK="$(mktemp -d -t deploy-tracker.XXXXXX)"', block)
        self.assertIn('export PM_BUILD_WORKERS="${PM_BUILD_WORKERS:-2}"', self.script)

    def test_the_test_tree_clones_all_but_links_the_raw_archive(self):
        start = self.script.index("clone_entry() {")
        end = self.script.index("\n}\n", self.script.index("test_tree() {")) + 3
        fn = self.script[start:end]
        top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, top, True)
        repo = os.path.join(top, "repo")
        for d in ("src", "data/raw/some-day", "data/briefs"):
            os.makedirs(os.path.join(repo, d))
        for f in ("src/a.py", "data/raw/some-day/x.json.gz", "data/briefs/b.md", "top.txt"):
            with open(os.path.join(repo, f), "w") as fh:
                fh.write("x")
        dest = os.path.join(top, "tree")
        r = subprocess.run(["bash", "-c", fn + 'test_tree "$1"', "_", dest], cwd=repo, timeout=30)
        self.assertEqual(r.returncode, 0)
        for f in ("src/a.py", "data/briefs/b.md", "top.txt"):
            self.assertTrue(os.path.isfile(os.path.join(dest, f)), f)
        self.assertTrue(os.path.islink(os.path.join(dest, "data", "raw")))
        # Whole-directory clones (29 November 2026): a copy, not a link, so a
        # test writing in the tree never touches the build's.
        self.assertFalse(os.path.islink(os.path.join(dest, "src")))
        with open(os.path.join(dest, "src", "a.py"), "w") as fh:
            fh.write("changed")
        with open(os.path.join(repo, "src", "a.py")) as fh:
            self.assertEqual(fh.read(), "x")



if __name__ == "__main__":
    unittest.main()
