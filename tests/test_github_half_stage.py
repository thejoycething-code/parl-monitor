"""A GitHub half asked for from a collect lane stages its change instead of
publishing it (tools/github_half.sh; 14 November 2026). gh is a stub."""

import os
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

GH = r'''#!/bin/bash
echo "gh $*" >> "$GH_LOG"
case "$1 $2" in
  "workflow run") exit 0 ;;
  "run list") echo 4242 ;;
  "run watch") exit 0 ;;
  "run view")
    case "$*" in
      *"--json status"*)
        n=$(cat "$GH_LOG.views" 2>/dev/null || echo 0); echo $((n + 1)) > "$GH_LOG.views"
        if [ "$n" -lt "${GH_FAIL_VIEWS:-0}" ]; then echo "HTTP 403: API rate limit exceeded" >&2; exit 1; fi
        echo completed ;;
      *) echo success ;;
    esac ;;
  "run download")
    while [ $# -gt 0 ]; do [ "$1" = -D ] && d=$2; shift; done
    mkdir -p "$d/20261114T010000Z-ab12.raw"
    echo '{"id": "20261114T010000Z-ab12"}' > "$d/20261114T010000Z-ab12.json"
    echo db > "$d/20261114T010000Z-ab12.db"
    ;;
esac
'''


class HalfStageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, self.tmp, True)
        self.bin = os.path.join(self.tmp, "bin")
        os.makedirs(self.bin)
        for name, body in (("gh", GH), ("sleep", "#!/bin/bash\nexit 0\n"),
                           ("python3", '#!/bin/bash\necho "python3 $*" >> "$GH_LOG"\n')):
            with open(os.path.join(self.bin, name), "w") as h:
                h.write(body)
            os.chmod(os.path.join(self.bin, name), 0o755)
        self.repo = os.path.join(self.tmp, "repo")
        os.makedirs(self.repo)
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=self.repo, check=True)
        self.log = os.path.join(self.tmp, "gh.log")
        self.stage = os.path.join(self.tmp, "stage")
        os.makedirs(self.stage)

    def half(self, **env):
        e = {"PATH": self.bin + ":/usr/bin:/bin", "GH_TOKEN": "t", "GH_LOG": self.log,
             "HOME": self.tmp}
        e.update(env)
        script = 'source "{0}/tools/github_half.sh"\ngithub_half us-weekly.yml -f senate_only=true'.format(ROOT)
        r = subprocess.run(["bash", "-c", script], cwd=self.repo, env=e, capture_output=True,
                           text=True, timeout=60)
        calls = open(self.log).read() if os.path.exists(self.log) else ""
        return r, calls

    def test_in_a_lane_the_half_stages_and_nothing_is_pulled(self):
        r, calls = self.half(COLLECT_PHASE="collect", COLLECT_STAGE=self.stage)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("staged its change for this job's save", r.stdout)
        self.assertIn("-f senate_only=true -f stage_only=true", calls)
        self.assertNotIn("db_state.py --pull", calls)
        self.assertEqual(sorted(os.listdir(self.stage)),
                         ["20261114T010000Z-ab12.db", "20261114T010000Z-ab12.json",
                          "20261114T010000Z-ab12.raw"])

    def test_it_polls_without_gh_run_watch_and_rides_out_api_errors(self):
        """15 November 2026: three halves each running `gh run watch` (a call
        every 3 s) spent the account's API allowance; on the first 403 each
        read "staged nothing" while its run was still working."""
        r, calls = self.half(COLLECT_PHASE="collect", COLLECT_STAGE=self.stage, GH_FAIL_VIEWS="3")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("run watch", calls)
        self.assertIn("staged its change for this job's save", r.stdout)
        self.assertIn("20261114T010000Z-ab12.json", os.listdir(self.stage))

    def test_under_the_lock_it_publishes_and_pulls_as_before(self):
        r, calls = self.half()
        self.assertNotIn("stage_only", calls)
        self.assertIn("python3 tools/db_state.py --pull", calls)
        self.assertEqual(os.listdir(self.stage), [])

    def test_failed_looks_are_logged_and_the_wait_ends_before_the_job_clock(self):
        """19 November 2026: every status look failed silently until the job's
        6,000 s timeout killed it, 51 minutes after GitHub's run had ended,
        and the staged change was never fetched."""
        r, calls = self.half(COLLECT_PHASE="collect", COLLECT_STAGE=self.stage,
                             GH_FAIL_VIEWS="1000", JOB_TIMEOUT="600")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("status look 1 failed: HTTP 403", r.stdout)
        self.assertIn("of the job's clock left; fetching what it staged", r.stdout)
        self.assertIn("20261114T010000Z-ab12.json", os.listdir(self.stage))


if __name__ == "__main__":
    unittest.main()
