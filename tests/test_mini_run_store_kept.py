"""tools/mini_run.sh, "fetch the store": a no-store job sets the store aside
instead of deleting it, and the next job that wants the store puts it back
before db_state --pull (13 November 2026: the 06:45 deploy downloaded all 48
shards after vote-briefs-daily deleted an unchanged store)."""

import os
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def store_block():
    with open(os.path.join(ROOT, "tools", "mini_run.sh"), encoding="utf-8") as h:
        src = h.read()
    start = src.index('KEPT="$RUNNER/cache/store-kept"')
    end = src.index('python3 tools/db_state.py --pull || fail "db_state --pull"\n')
    end = src.index("\nfi\n", end) + 4
    # snapshot_store (the published store's copy for the lanes) is defined
    # earlier in mini_run and has its own tests.
    return "snapshot_store() { :; }\n" + src[start:end].replace(
        'python3 tools/db_state.py --pull || fail "db_state --pull"', "echo PULL")


class StoreKeptTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.runner = os.path.join(self.tmp, "runner")
        self.clone = os.path.join(self.tmp, "clone")
        os.makedirs(os.path.join(self.clone, "data"))
        os.makedirs(os.path.join(self.clone, "jobs"))
        for job, body in (("briefs", "# mini_run: no-store\n"), ("deploy", "")):
            with open(os.path.join(self.clone, "jobs", job + ".sh"), "w") as h:
                h.write(body)

    def put(self, name, body):
        with open(os.path.join(self.clone, "data", name), "w") as h:
            h.write(body)

    def run_job(self, job, prefix=""):
        script = "set -u\n{3}RUNNER={0}\nJOB={1}\n{2}".format(self.runner, job, store_block(),
                                                             prefix)
        out = subprocess.run(["bash", "-c", script], cwd=self.clone, capture_output=True,
                             text=True, check=True)
        return out.stdout

    def data(self, name):
        path = os.path.join(self.clone, "data", name)
        return open(path).read() if os.path.exists(path) else None

    def test_no_store_job_sets_it_aside_and_next_job_gets_it_back(self):
        self.put("parl-monitor.db", "store")
        self.put(".store-pulled", "id\n")
        self.put(".store-local.json", "{}")
        out = self.run_job("briefs")
        self.assertIn("waits in cache/store-kept", out)
        self.assertIsNone(self.data("parl-monitor.db"))
        self.assertIsNone(self.data(".store-pulled"))
        out = self.run_job("deploy")
        self.assertIn("put back the store", out)
        self.assertIn("PULL", out)
        self.assertEqual(self.data("parl-monitor.db"), "store")
        self.assertEqual(self.data(".store-pulled"), "id\n")
        self.assertEqual(self.data(".store-local.json"), "{}")
        self.assertFalse(os.path.exists(os.path.join(self.runner, "cache", "store-kept")))

    def test_a_store_already_in_place_wins_over_a_kept_one(self):
        kept = os.path.join(self.runner, "cache", "store-kept")
        os.makedirs(kept)
        with open(os.path.join(kept, "parl-monitor.db"), "w") as h:
            h.write("old")
        self.put("parl-monitor.db", "new")
        out = self.run_job("deploy")
        self.assertNotIn("put back", out)
        self.assertEqual(self.data("parl-monitor.db"), "new")
        self.assertFalse(os.path.exists(kept))

    def test_no_store_job_without_a_store_is_fine(self):
        out = self.run_job("briefs")
        self.assertIn("no store needed", out)
        self.assertNotIn("waits", out)


if __name__ == "__main__":
    unittest.main()

    def _stage(self, record):
        import json
        stage = os.path.join(self.tmp, "stage")
        os.makedirs(stage, exist_ok=True)
        with open(os.path.join(stage, "s1.json"), "w") as h:
            json.dump(record, h)
        for d in ("tools", "src"):
            link = os.path.join(self.clone, d)
            if not os.path.exists(link):
                os.symlink(os.path.join(ROOT, d), link)
        return "export COLLECT_STAGE={0} COLLECT_PHASE=save\n".format(stage)

    def test_no_store_save_fetches_the_store_when_its_stage_holds_rows(self):
        """15 November 2026: the Mexico history shards' GitHub runs staged
        store rows for a no-store job; its save found no store and stopped."""
        out = self.run_job("briefs", self._stage({"id": "s1", "db": "s1.db"}))
        self.assertIn("fetching the store to save it", out)
        self.assertIn("PULL", out)

    def test_no_store_save_without_store_rows_stays_storeless(self):
        out = self.run_job("briefs", self._stage({"id": "s1"}))
        self.assertIn("no store needed", out)
        self.assertNotIn("PULL", out)
