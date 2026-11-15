"""A new lane goes where the writers' clone is (15 November 2026): since the
SSD move ~/runner is an internal folder whose entries link to the SSD, and
lane-deploy made straight in ~/runner filled the internal disk."""

import os
import re
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def block():
    src = open(os.path.join(ROOT, "tools", "mini_run.sh")).read()
    m = re.search(r'\nif \[ -n "\$\{LOCK_SUFFIX:-\}" \] && \[ ! -e "\$CLONE" \].*?\nfi\n', src, re.S)
    assert m, "the data-volume block is missing from mini_run.sh"
    return m.group(0)


class DataVolumeTests(unittest.TestCase):
    def run_block(self, runner, clone):
        env = dict(os.environ, RUNNER=runner, CLONE=clone, LOCK_SUFFIX="-deploy")
        script = 'RUNNER="$RUNNER"; CLONE="$CLONE"; LOCK_SUFFIX="$LOCK_SUFFIX"\n' + block()
        return subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True)

    def test_new_lane_is_made_on_the_ssd_and_linked(self):
        tmp = tempfile.mkdtemp()
        ssd, runner = os.path.join(tmp, "ssd", "runner"), os.path.join(tmp, "runner")
        os.makedirs(os.path.join(ssd, "parl-monitor"))
        os.makedirs(runner)
        os.symlink(os.path.join(ssd, "parl-monitor"), os.path.join(runner, "parl-monitor"))
        clone = os.path.join(runner, "lane-deploy")
        r = self.run_block(runner, clone)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.islink(clone))
        self.assertEqual(os.path.realpath(clone), os.path.realpath(os.path.join(ssd, "lane-deploy")))
        self.assertIn("on the data volume", r.stdout)

    def test_a_runner_without_links_is_left_alone(self):
        runner = tempfile.mkdtemp()
        os.makedirs(os.path.join(runner, "parl-monitor"))
        clone = os.path.join(runner, "lane-deploy")
        r = self.run_block(runner, clone)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(os.path.exists(clone))


    def test_a_lane_clone_gets_the_writers_secrets(self):
        src = open(os.path.join(ROOT, "tools", "mini_run.sh")).read()
        m = re.search(r'\n# 2b\. THE SECRETS.*?\nfi\n', src, re.S)
        self.assertTrue(m)
        runner = tempfile.mkdtemp()
        os.makedirs(os.path.join(runner, "parl-monitor", "config"))
        with open(os.path.join(runner, "parl-monitor", "config", "secrets.yaml"), "w") as h:
            h.write("slack_bot_token: x\n")
        clone = os.path.join(runner, "lane-deploy")
        os.makedirs(clone)
        env = dict(os.environ, RUNNER=runner, CLONE=clone, LOCK_SUFFIX="-deploy")
        r = subprocess.run(["bash", "-c", 'RUNNER="$RUNNER"; CLONE="$CLONE"; LOCK_SUFFIX="$LOCK_SUFFIX"\n' + m.group(0)],
                           env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(open(os.path.join(clone, "config", "secrets.yaml")).read(), "slack_bot_token: x\n")

    def test_a_failure_before_the_secrets_link_alerts_from_the_writers_clone(self):
        # The deploy lane's failure DM had no Slack token (15 November 2026):
        # fail() ran the alerter in a clone with no config/secrets.yaml.
        src = open(os.path.join(ROOT, "tools", "mini_run.sh")).read()
        m = re.search(r'\nfail\(\) \{.*?\n\}\n', src, re.S)
        self.assertTrue(m)
        runner = tempfile.mkdtemp()
        for name, has_secrets in (("parl-monitor", True), ("lane-deploy", False)):
            os.makedirs(os.path.join(runner, name, "tools"))
            os.makedirs(os.path.join(runner, name, "config"))
            with open(os.path.join(runner, name, "tools", "alert_failure.py"), "w") as h:
                h.write("import os; print('alerted from', os.path.basename(os.getcwd()))\n")
            if has_secrets:
                open(os.path.join(runner, name, "config", "secrets.yaml"), "w").write("slack_bot_token: x\n")
        script = ('RUNNER="$R"; CLONE="$R/lane-deploy"; JOB=deploy-tracker; STAGE=test; TICKET=; '
                  'LOCK="$R/nolock"; UPPER=DEPLOY_TRACKER\n' + m.group(0) + 'fail boom\n')
        r = subprocess.run(["bash", "-c", script], env=dict(os.environ, R=runner),
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("alerted from parl-monitor", r.stdout)


if __name__ == "__main__":
    unittest.main()
