"""GitHub Actions minutes (22 October 2026: Chris, "go ahead with 1-3" -- the
repo goes private, and the free plan allows 2,000 minutes a month against
about 5,500 used).

1. The staff-site deploy runs on the Mac Mini (jobs/deploy-tracker.sh, by
   tools/mini_run.sh deploy-tracker); deploy-tracker.yml is a manual fallback
   and nothing dispatches it.
2. No workflow has a schedule except the US division watch's Senate half,
   which only GitHub can read and nothing on the Mini starts.
3. alert.yml (the workflow_run Failure alert) is gone: the Mini's runner DMs
   its failures, and no probe runs on a push.
"""
import glob
import os
import re
import unittest

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKFLOWS = os.path.join(ROOT, ".github", "workflows")

# No crons left (6 November 2026). The last, the US division watch's Senate
# half, went when senate.gov began refusing GitHub's runners too: the Mini
# now briefs Senate votes from the Congressional Record after the House half.
GITHUB_ONLY_SCHEDULES = {}


def _triggers(path):
    with open(path, encoding="utf-8") as fh:
        doc = yaml.safe_load(fh)
    on = doc.get("on", doc.get(True))
    if isinstance(on, str):
        return {on: None}
    if isinstance(on, list):
        return {k: None for k in on}
    return on or {}


def _workflows():
    paths = sorted(glob.glob(os.path.join(WORKFLOWS, "*.yml")))
    assert paths, "no workflows found; the glob is wrong"
    return paths


def _chained():
    """Jobs run inside a chained Mini job (jobs/*.sh with "# mini_run: chain")."""
    import glob as _glob
    out = set()
    for path in _glob.glob(os.path.join(ROOT, "jobs", "*.sh")):
        for line in open(path, encoding="utf-8"):
            if line.startswith("# mini_run: chain "):
                out.update(line.split()[3:])
    return out


class NoSchedulesTests(unittest.TestCase):
    def test_no_workflow_but_the_github_only_list_has_a_schedule(self):
        for path in _workflows():
            name = os.path.basename(path)
            crons = [c["cron"] for c in (_triggers(path).get("schedule") or [])]
            self.assertEqual(crons, GITHUB_ONLY_SCHEDULES.get(name, []), name)

    def test_every_workflow_can_still_be_started_by_hand(self):
        for path in _workflows():
            name = os.path.basename(path)
            if name == "mini-check.yml":
                self.assertEqual(set(_triggers(path)), {"workflow_call"})
                continue
            self.assertIn("workflow_dispatch", _triggers(path), name)

    def test_no_push_or_workflow_run_triggers(self):
        allowed = {"workflow_dispatch", "workflow_call", "schedule"}
        for path in _workflows():
            self.assertEqual(set(_triggers(path)) - allowed, set(), os.path.basename(path))

    def test_every_unscheduled_job_workflow_has_its_clock_on_the_mini(self):
        """A workflow that runs a jobs/<x>.sh script and lost its cron must
        have a Mini plist that runs that job (or be a hand-only tool)."""
        rename = {"coverage-watch": "coverage", "un-calls-weekly": "un-weekday"}
        for path in _workflows():
            base = os.path.basename(path)[:-4]
            job = rename.get(base, base)
            if not os.path.exists(os.path.join(ROOT, "jobs", job + ".sh")):
                continue
            if job == "deploy-tracker":
                continue          # no slot of its own: queued by the Monday publish, or by hand
            plist = os.path.join(ROOT, "ops", "launchd", "net.citizengo.parlmonitor.{0}.plist".format(job))
            if job in _chained():
                continue          # its clock is a chained Mini job (13 November 2026)
            self.assertTrue(os.path.exists(plist), base)
            with open(plist, encoding="utf-8") as fh:
                self.assertIn("<string>{0}</string>".format(job), fh.read(), base)


class AlertTests(unittest.TestCase):
    def test_the_failure_alert_workflow_is_gone(self):
        self.assertFalse(os.path.exists(os.path.join(WORKFLOWS, "alert.yml")))
        for path in _workflows():
            self.assertNotIn("workflow_run", _triggers(path), os.path.basename(path))

    def test_the_github_only_runs_still_report_failure(self):
        # The Senate half alerts from its own job.
        with open(os.path.join(WORKFLOWS, "us-division-watch.yml"), encoding="utf-8") as fh:
            senate = yaml.safe_load(fh)["jobs"]["senate"]
        self.assertEqual(senate["steps"][-1]["if"], "failure()")
        self.assertIn("tools/alert_failure.py", senate["steps"][-1]["run"])
        # The runs the Mini dispatches and waits for fail their Mini job (and
        # mini_run.sh DMs it) when GitHub's pull job does not pass.
        for job in ("gt-weekly", "us-senate-catchup"):
            with open(os.path.join(ROOT, "jobs", job + ".sh"), encoding="utf-8") as fh:
                src = fh.read()
            self.assertIn('select(.name == "pull")', src, job)
            self.assertIn("exit 1", src.split('select(.name == "pull")', 1)[1], job)
        # Mexico's two (15 November 2026, save-only locking) ask through
        # tools/github_half.sh, which judges the pull job, and fail on its 1.
        for job, wf in (("mx-weekly", "mx-weekly.yml"), ("mx-history-backfill", "mx-history.yml"),
                        ("gt-history-backfill", "gt-history.yml")):
            with open(os.path.join(ROOT, "jobs", job + ".sh"), encoding="utf-8") as fh:
                src = fh.read()
            self.assertIn("github_half " + wf, src, job)
            self.assertIn("exit 1", src.split("github_half " + wf, 1)[1], job)
        with open(os.path.join(ROOT, "tools", "github_half.sh"), encoding="utf-8") as fh:
            half = fh.read()
        self.assertIn("return 1", half)


class DeployOnTheMiniTests(unittest.TestCase):
    CODE_DIRS = ("jobs", "tools", "ops", "src", ".github")

    def test_nothing_dispatches_the_deploy_workflow(self):
        hits = []
        for top in self.CODE_DIRS:
            for dirpath, _dirs, files in os.walk(os.path.join(ROOT, top)):
                for f in files:
                    if not f.endswith((".sh", ".py", ".yml", ".yaml", ".mjs", ".js", ".md", ".txt", ".plist")):
                        continue
                    path = os.path.join(dirpath, f)
                    with open(path, encoding="utf-8", errors="replace") as fh:
                        for n, line in enumerate(fh, 1):
                            if line.lstrip().startswith("#"):
                                continue
                            if re.search(r"workflow run\s+deploy-tracker|deploy-tracker\.yml/dispatches", line):
                                hits.append("{0}:{1}".format(os.path.relpath(path, ROOT), n))
        for f in glob.glob(os.path.join(ROOT, "*.py")):
            with open(f, encoding="utf-8") as fh:
                if re.search(r"workflow run\s+deploy-tracker", fh.read()):
                    hits.append(os.path.basename(f))
        self.assertEqual(hits, [])

    def test_the_mini_job_exists_and_the_workflow_runs_it(self):
        job = os.path.join(ROOT, "jobs", "deploy-tracker.sh")
        self.assertTrue(os.path.exists(job))
        with open(os.path.join(WORKFLOWS, "deploy-tracker.yml"), encoding="utf-8") as fh:
            flow = fh.read()
        self.assertIn("bash jobs/deploy-tracker.sh", flow)
        self.assertEqual(set(_triggers(os.path.join(WORKFLOWS, "deploy-tracker.yml"))), {"workflow_dispatch"})
        with open(job, encoding="utf-8") as fh:
            src = fh.read()
        # mini_run.sh commits what the workflow commits outside data/.
        # The UK's and the EU's vote pages on the shared template since 23 October 2026: Chris, "Remove the partner vote trackers".
        self.assertRegex(src, r"(?m)^# mini_run: commit partner_site/uk-votes\.html partner_site/sp-votes\.html "
                              r"partner_site/sd-votes\.html partner_site/ni-votes\.html partner_site/eu-votes\.html$")
        self.assertNotIn("mp-votes.html", src.split("set -o pipefail")[0].split("mini_run: commit")[-1])
        # The token check comes before the first real step.
        self.assertLess(src.index("VERCEL_TOKEN is not set"), src.index("tools/raw_state.py --pull"))
        # The token is passed, never echoed.
        for line in src.splitlines():
            if line.lstrip().startswith("echo"):
                self.assertNotIn("$VERCEL_TOKEN", line)
                self.assertNotIn("${VERCEL_TOKEN", line)


if __name__ == "__main__":
    unittest.main()
