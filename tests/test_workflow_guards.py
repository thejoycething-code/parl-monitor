"""Workflow and archive guards that lived in tests/test_vote_tracker_display.py.

Moved here unchanged when the MP vote tracker page and its tests were removed
(23 October 2026: Chris, "Remove the partner vote trackers"): these classes
guard the store publish, the skip gate and the written-question links, not
the page, and monday-publish.yml names them as its duplicate guard.
"""

import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))


class PqLinkTests(unittest.TestCase):
    """The written-question permalink, recovered offline."""

    def test_the_backfill_needs_no_network(self):
        import tools.backfill_pq_links as b
        self.assertEqual(
            b.url_for("2025-06-03", "56775"),
            "https://questions-statements.parliament.uk"
            "/written-questions/detail/2025-06-03/56775")

    def test_a_truncated_archive_does_not_lose_the_rest(self):
        import tools.backfill_pq_links as b
        missing = os.path.join(ROOT, "data", "raw", "does-not-exist.json.gz")
        self.assertEqual(b.scan([missing]), {})

    def test_ingest_stores_the_pair_going_forward(self):
        """Recovering it after the fact meant re-reading 1,040 archives."""
        path = os.path.join(ROOT, "tools", "backfill_mp_ledger.py")
        with open(path, encoding="utf-8") as fh:
            src = fh.read()
        self.assertIn("INSERT OR REPLACE INTO pq_link", src)


class StorePublishGuardTests(unittest.TestCase):
    """A store the pull REFUSED must never be published.

    2026-08-28. `python3 tools/db_state.py --pull` refused a download whose
    sha did not match the committed sidecar -- correctly -- and left the
    downloaded bytes on disk, as its own message says it does. The next step,
    guarded only by `always()`, uploaded those bytes straight back as the
    official asset. "Commit state", properly guarded, then did NOT run, so
    the sidecar still named the old sha.

    Every later run therefore mismatched too, against a different sha each
    time, and four runs across three workflows failed inside half an hour.
    The store itself was never corrupt; the guard was.
    """

    WORKFLOWS = os.path.join(ROOT, ".github", "workflows")

    def _publishing_workflows(self):
        import glob
        out = []
        for path in glob.glob(os.path.join(self.WORKFLOWS, "*.yml")):
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            if "db_state.py --push" in text:
                out.append((os.path.basename(path), text))
        return out

    def test_every_publisher_guards_on_the_fetch(self):
        found = self._publishing_workflows()
        self.assertGreaterEqual(len(found), 8, "expected the full set")
        for name, text in found:
            self.assertIn("steps.fetch.outcome == 'success'", text,
                          "{0} can publish a store the pull refused".format(name))

    def test_no_publisher_is_guarded_by_always_alone(self):
        for name, text in self._publishing_workflows():
            block = text[text.index("- name: Publish the store"):]
            block = block[:block.index("run:")]
            self.assertNotRegex(
                block, r"if:\s*always\(\)\s*\n",
                "{0}: `always()` alone is what caused the cascade".format(name))

    def test_the_step_the_guard_names_exists(self):
        import yaml
        for name, text in self._publishing_workflows():
            spec = yaml.safe_load(text)
            for job in (spec.get("jobs") or {}).values():
                steps = job.get("steps") or []
                if not any("db_state.py --push" in str(s.get("run") or "") for s in steps):
                    continue
                ids = {s.get("id") for s in steps if s.get("id")}
                self.assertIn("fetch", ids,
                              "{0}: guard names steps.fetch, no such id".format(name))

    def test_the_raw_archive_publish_is_paired_with_the_commit_too(self):
        """28 September 2026: monday-publish's duplicate guard was on the
        store publish and the commit but not the raw archive publish, so a
        redundant retry slot uploaded today's raw tar and recorded nothing,
        and the next run's raw pull refused it. Every workflow that publishes
        the raw archive must do so under exactly the condition of the step
        that commits data/raw.json."""
        import glob
        import yaml
        norm = lambda step: " ".join(str(step.get("if") or "").split())
        checked = 0
        for path in glob.glob(os.path.join(self.WORKFLOWS, "*.yml")):
            with open(path, encoding="utf-8") as fh:
                spec = yaml.safe_load(fh)
            for job in (spec.get("jobs") or {}).values():
                steps = job.get("steps") or []
                raw = next((x for x in steps
                            if "raw_state.py --push" in str(x.get("run") or "")), None)
                if raw is None:
                    continue
                com = next((x for x in steps if "git add" in str(x.get("run") or "")
                            and ("data/raw.json" in str(x.get("run")) or
                                 "data/" in str(x.get("run")))), None)
                self.assertIsNotNone(com, "{0}: publishes the raw archive and "
                                     "commits nothing".format(os.path.basename(path)))
                self.assertEqual(norm(raw), norm(com), "{0}: raw archive publish and "
                                 "commit conditions differ".format(os.path.basename(path)))
                checked += 1
        self.assertGreaterEqual(checked, 15)

    def test_publish_and_commit_are_always_paired(self):
        """Where the cascade actually began.

        "Commit state" carried no condition, so it was skipped whenever ANY
        earlier step failed -- one WAF-blocked Senedd feed was enough --
        while "Publish the store" still uploaded a new asset. New sha on the
        release, old sha in the repo, and every workflow's next pull refuses
        the store its own sibling just published.

        Publishing without recording is the fault. The two conditions must
        be identical, in both directions.
        """
        import yaml
        for name, text in self._publishing_workflows():
            spec = yaml.safe_load(text)
            for job in (spec.get("jobs") or {}).values():
                steps = job.get("steps") or []
                pub = next((x for x in steps
                            if "db_state.py --push" in str(x.get("run") or "")), None)
                if pub is None:
                    continue
                com = next((x for x in steps
                            if "git commit" in str(x.get("run") or "")), None)
                self.assertIsNotNone(com, "{0}: publishes but never commits".format(name))
                self.assertEqual(
                    " ".join(str(pub.get("if") or "").split()),
                    " ".join(str(com.get("if") or "").split()),
                    "{0}: publish and commit can diverge".format(name))

    def test_written_question_links_do_not_depend_on_a_laptop(self):
        """The links were backfilled by hand once. A store published by any
        workflow would have dropped them again."""
        with open(os.path.join(self.WORKFLOWS, "monday-publish.yml"),
                  encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("tools/backfill_pq_links.py", text)


class SkipGateGuardTests(unittest.TestCase):
    """A sibling the DST guard skips must run NOTHING, and stay green.

    2026-08-30. Both paired cron slots fire and the London-hour guard sets
    SKIP=1 on the wrong one; every step then sits behind
    `if: env.SKIP != '1'` so the sibling costs a few seconds and goes quiet.

    "Fetch the store" was added without that guard when the store moved to a
    release asset (d6e9738), and it is the first step after the gate. So on
    the sibling it ran with no repo checked out, `python3 tools/db_state.py
    --pull` was not there to run, and the step exited 2. The run went RED,
    the failure alert DM'd Christopher at 02:03, and a manual dispatch
    followed at 03:40 -- for a run whose whole purpose was to do nothing.

    Nothing was damaged: publish and commit stand down on a failed fetch.
    The cost is a false alarm every week, which is exactly what makes a real
    one easy to miss. monday-publish.yml carried the identical hole.
    """

    WORKFLOWS = os.path.join(ROOT, ".github", "workflows")

    GUARD = "env.SKIP != '1'"

    def _gated_workflows(self):
        """Every workflow whose guard can set SKIP=1, with its parsed steps."""
        import glob
        import yaml
        out = []
        for path in sorted(glob.glob(os.path.join(self.WORKFLOWS, "*.yml"))):
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            if "SKIP=1" not in text:
                continue
            spec = yaml.safe_load(text)
            for job in (spec.get("jobs") or {}).values():
                steps = job.get("steps") or []
                gate = next(
                    (i for i, s in enumerate(steps)
                     if "SKIP=1" in str(s.get("run") or "")), None)
                if gate is None:
                    continue
                out.append((os.path.basename(path), steps, gate))
        return out

    def test_the_paired_workflows_are_gated_at_all(self):
        """Both DST-paired workflows must reach these assertions."""
        names = {name for name, _, _ in self._gated_workflows()}
        for want in ("sunday-pull.yml", "monday-publish.yml"):
            self.assertIn(want, names,
                          "{0} lost its London-hour gate".format(want))

    def test_every_step_after_the_skip_gate_carries_the_guard(self):
        """The rule that broke. One unguarded step is enough to go red."""
        for name, steps, gate in self._gated_workflows():
            for step in steps[gate + 1:]:
                label = step.get("name") or step.get("uses") or "<unnamed>"
                self.assertIn(
                    self.GUARD, str(step.get("if") or ""),
                    "{0}: step {1!r} runs on a sibling the gate skipped; "
                    "it has no checkout, so it fails and the run goes red "
                    "for a skip that should have been silent"
                    .format(name, label))

    def test_the_gate_itself_never_fails_the_run(self):
        """Setting SKIP=1 records a decision; it must not exit non-zero.

        Failing the gate would be the same false alarm by a shorter route.
        """
        for name, steps, gate in self._gated_workflows():
            run = str(steps[gate].get("run") or "")
            skip_line = next(l for l in run.splitlines() if "SKIP=1" in l)
            self.assertNotIn("exit 1", skip_line,
                             "{0}: the gate fails instead of skipping"
                             .format(name))




class RunnerDiskGuardTests(unittest.TestCase):
    """24 October 2026: mx-weekly GitHub half ran out of disk. Run
    40116859340 died in raw_state.py --pull with Errno 28: the store is
    ~2.9 GB and the raw archive 7.7 GB against ~14 GB free on an
    ubuntu-latest runner. Every job that pulls the store frees the runner
    first, through one shared action."""

    WORKFLOWS = os.path.join(ROOT, ".github", "workflows")
    ACTION = "./.github/actions/free-disk"
    SCRIPT = os.path.join(ROOT, "tools", "free_runner_disk.sh")
    PULL = re.compile(r"(db_state|raw_state)\.py --pull")

    def _jobs(self):
        import glob
        import yaml
        for path in sorted(glob.glob(os.path.join(self.WORKFLOWS, "*.yml"))):
            with open(path, encoding="utf-8") as fh:
                flow = yaml.safe_load(fh) or {}
            for name, job in (flow.get("jobs") or {}).items():
                yield os.path.basename(path), name, job.get("steps") or []

    def test_every_job_that_pulls_frees_the_runner_first(self):
        pulling = 0
        for flow, name, steps in self._jobs():
            pulls = [i for i, st in enumerate(steps) if self.PULL.search(st.get("run") or "")]
            if not pulls:
                continue
            pulling += 1
            frees = [i for i, st in enumerate(steps) if st.get("uses") == self.ACTION]
            where = "{0} job {1}".format(flow, name)
            self.assertTrue(frees, where + " pulls the store without freeing the runner")
            self.assertLess(frees[0], pulls[0], where + " frees the runner after its pull")
            checkout = [i for i, st in enumerate(steps)
                        if str(st.get("uses", "")).startswith("actions/checkout")]
            self.assertTrue(checkout and checkout[0] < frees[0],
                            where + ": a local action needs the checkout first")
        self.assertGreaterEqual(pulling, 49, "expected every store-pulling job")

    def test_the_action_runs_the_shared_script(self):
        with open(os.path.join(ROOT, ".github", "actions", "free-disk", "action.yml"),
                  encoding="utf-8") as fh:
            src = fh.read()
        self.assertIn("using: composite", src)
        self.assertIn("tools/free_runner_disk.sh", src)

    def test_the_script_removes_only_unused_toolchains_and_prints_df(self):
        with open(self.SCRIPT, encoding="utf-8") as fh:
            src = fh.read()
        for gone in ("/usr/share/dotnet", "/usr/local/lib/android", "/opt/ghc",
                     "/opt/hostedtoolcache/CodeQL", "docker image prune"):
            self.assertIn(gone, src)
        removed = re.findall(r"(/[\w./-]+)", src[src.index("for dir in"):src.index("wait")])
        for path in removed:
            self.assertNotIn("Python", path)
            self.assertNotIn("node", path.lower())
            self.assertNotEqual(path, "/opt/hostedtoolcache")
        self.assertGreaterEqual(src.count("df -h /"), 2, "df -h before and after")

    def test_the_script_refuses_off_a_github_hosted_runner(self):
        import subprocess
        base = {k: v for k, v in os.environ.items()
                if k not in ("GITHUB_ACTIONS", "RUNNER_OS", "RUNNER_ENVIRONMENT")}
        for extra in ({}, {"GITHUB_ACTIONS": "true", "RUNNER_OS": "macOS",
                           "RUNNER_ENVIRONMENT": "github-hosted"},
                      {"GITHUB_ACTIONS": "true", "RUNNER_OS": "Linux",
                       "RUNNER_ENVIRONMENT": "self-hosted"}):
            env = dict(base, PATH="/nonexistent", **extra)      # no sudo reachable either way
            out = subprocess.run(["/bin/bash", self.SCRIPT], env=env, capture_output=True,
                                 text=True, timeout=30)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertIn("nothing removed", out.stdout, extra)

    def test_the_github_halves_pull_only_recent_raw_folders(self):
        halves = {"mx-weekly.yml", "us-weekly.yml", "br-weekly.yml", "gt-weekly.yml"}
        seen = set()
        for flow, _name, steps in self._jobs():
            for st in steps:
                run = st.get("run") or ""
                if "raw_state.py --pull" not in run:
                    continue
                if flow in halves:
                    seen.add(flow)
                    self.assertIn("--since-days 1", run, flow)
                if flow == "deploy-tracker.yml":
                    self.fail("deploy-tracker pulls the archive in its job script")
        self.assertEqual(seen, halves)
        with open(os.path.join(ROOT, "jobs", "deploy-tracker.sh"), encoding="utf-8") as fh:
            self.assertNotIn("--since-days", fh.read(),
                             "the tracker build reads old folders (member photos, quotes)")


if __name__ == "__main__":
    unittest.main()
