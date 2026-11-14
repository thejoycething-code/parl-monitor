"""A backfill yields the Mini's lock (12 November 2026): src/drain.py's
Budget counts as spent once a job that is not a backfill waits in the
writers' queue, and tools/mini_run.sh queues the backfill again behind it.

On 12 November a hand-run Nova Scotia backfill with a four-hour clock held
the lock from 10:37 to 13:05; the deploy and the Sunday pull behind it gave
up after the two-hour wait.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import drain  # noqa: E402

BASH = "/bin/bash" if os.path.exists("/bin/bash") else shutil.which("bash")


class WaitingJobTests(unittest.TestCase):
    def setUp(self):
        self.queue = tempfile.mkdtemp()
        self.sleeper = subprocess.Popen(["sleep", "30"])
        self.addCleanup(self.sleeper.kill)
        self.addCleanup(shutil.rmtree, self.queue, True)
        drain._yield.update(at=None, who=None)
        self.addCleanup(drain._yield.update, at=None, who=None)

    def ticket(self, job, pid, when="00000000000000001"):
        with open(os.path.join(self.queue, "{0}-{1}".format(when, pid)), "w") as h:
            h.write(job + "\n")

    def test_a_live_scheduled_job_is_waiting(self):
        self.ticket("deploy-tracker", self.sleeper.pid)
        self.assertEqual(drain.waiting_job(self.queue), "deploy-tracker")

    def test_backfills_dead_tickets_and_our_own_do_not_count(self):
        self.ticket("prov-backfill", self.sleeper.pid, "1")
        self.ticket("deploy-tracker", 999999, "2")       # no such process
        self.ticket("sunday-pull", os.getpid(), "3")     # ourselves
        self.assertIsNone(drain.waiting_job(self.queue))

    def test_budget_is_spent_once_someone_waits(self):
        env = {"MINI_YIELD_QUEUE": self.queue, "MINI_YIELD_FLAG": os.path.join(self.queue, "..flag"),
               "MINI_YIELD_AFTER": "0"}
        old = {k: os.environ.get(k) for k in env}
        os.environ.update(env)
        try:
            budget = drain.Budget(10000)
            self.assertFalse(budget.exhausted())
            drain._yield["at"] = None                    # skip the 30 s spacing
            self.ticket("deploy-tracker", self.sleeper.pid)
            self.assertTrue(budget.exhausted())
            self.assertTrue(drain.Budget(10000).exhausted())   # stays yielded
            with open(env["MINI_YIELD_FLAG"]) as h:
                self.assertEqual(h.read().strip(), "deploy-tracker")
        finally:
            for k, v in old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    def test_no_yield_in_the_first_ten_minutes(self):
        # 14 November 2026: Brazil's backfill yielded at its first check on
        # every one of its nine turns and read nothing.
        old = {k: os.environ.get(k) for k in ("MINI_YIELD_QUEUE", "MINI_YIELD_AFTER", "MINI_JOB_STARTED")}
        os.environ["MINI_YIELD_QUEUE"] = self.queue
        os.environ.pop("MINI_YIELD_AFTER", None)
        os.environ.pop("MINI_JOB_STARTED", None)
        try:
            self.ticket("br-weekly", self.sleeper.pid)
            self.assertFalse(drain.yield_now(clock=lambda: drain._STARTED + 599))
            drain._yield["at"] = None
            self.assertTrue(drain.yield_now(clock=lambda: drain._STARTED + 601))
        finally:
            for k, v in old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    def test_ten_minutes_count_from_the_job_not_the_process(self):
        # 14 November 2026: a shell loop asks tools/mini_yield.py, a fresh
        # process at every check, so the job's start (MINI_JOB_STARTED, set
        # by mini_run.sh) is what counts; else ca-stance-backfill never yields.
        import time as _t
        keys = ("MINI_YIELD_QUEUE", "MINI_YIELD_AFTER", "MINI_JOB_STARTED")
        old = {k: os.environ.get(k) for k in keys}
        os.environ["MINI_YIELD_QUEUE"] = self.queue
        os.environ.pop("MINI_YIELD_AFTER", None)
        try:
            self.ticket("br-weekly", self.sleeper.pid)
            os.environ["MINI_JOB_STARTED"] = str(_t.time() - 700)
            drain._yield.update(at=None, who=None)
            self.assertTrue(drain.yield_now(clock=lambda: drain._STARTED + 1))
            os.environ["MINI_JOB_STARTED"] = str(_t.time() - 60)
            drain._yield.update(at=None, who=None)
            self.assertFalse(drain.yield_now(clock=lambda: drain._STARTED + 9999))
        finally:
            drain._yield.update(at=None, who=None)
            for k, v in old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    def test_no_queue_never_yields(self):
        os.environ.pop("MINI_YIELD_QUEUE", None)
        self.assertFalse(drain.yield_now())
        self.assertFalse(drain.Budget(10000).exhausted())


class RequeueTests(unittest.TestCase):
    """Step 5c (from cleanup): a backfill that yielded starts mini_run again, same env."""

    def block(self):
        src = open(os.path.join(ROOT, "tools", "mini_run.sh"), encoding="utf-8").read()
        start = src.index("requeue_yielded() {")
        return src[start:src.index("\n}\n", start) + 3] + "requeue_yielded\n"

    def run_block(self, flag, count=0):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        os.makedirs(os.path.join(tmp, "parl-monitor", "tools"))
        os.makedirs(os.path.join(tmp, "logs"))
        stub = os.path.join(tmp, "parl-monitor", "tools", "mini_run.sh")
        with open(stub, "w") as h:
            h.write('echo "$1 PROVINCES=$PROVINCES COUNT=$MINI_YIELD_COUNT" > "$RUNNER_OUT"\n')
        flagf = os.path.join(tmp, "flag")
        if flag:
            with open(flagf, "w") as h:
                h.write("deploy-tracker\n")
        out_file = os.path.join(tmp, "requeued")
        script = 'RUNNER="{0}"; JOB=prov-backfill; YIELD_FLAG="{1}"\n{2}'.format(tmp, flagf, self.block())
        env = {**os.environ, "RUNNER_OUT": out_file, "PROVINCES": "ns", "MINI_YIELD_COUNT": str(count)}
        out = subprocess.run([BASH, "-c", script], env=env, capture_output=True, text=True).stdout
        for _ in range(100):
            if os.path.exists(out_file) and open(out_file).read():
                break
            time.sleep(0.05)
        got = open(out_file).read().strip() if os.path.exists(out_file) else ""
        return out, got, os.path.exists(flagf)

    def test_yielded_backfill_is_queued_again_with_its_settings(self):
        out, got, flag_left = self.run_block(True)
        self.assertIn("yielded to deploy-tracker; queued again", out)
        self.assertEqual(got, "prov-backfill PROVINCES=ns COUNT=1")
        self.assertFalse(flag_left)

    def test_no_yield_no_requeue(self):
        out, got, _ = self.run_block(False)
        self.assertEqual(out, "")
        self.assertEqual(got, "")

    def test_the_chain_is_capped(self):
        out, got, _ = self.run_block(True, count=8)
        self.assertIn("[gap] yielded 8 times", out)
        self.assertEqual(got, "")


class WiringTests(unittest.TestCase):
    def test_requeue_runs_on_every_exit_even_a_failure(self):
        src = open(os.path.join(ROOT, "tools", "mini_run.sh"), encoding="utf-8").read()
        cleanup = src[src.index("cleanup() {"):src.index("trap cleanup EXIT")]
        self.assertIn("requeue_yielded", cleanup)

    def test_only_backfills_get_the_queue(self):
        src = open(os.path.join(ROOT, "tools", "mini_run.sh"), encoding="utf-8").read()
        block = src[src.index("# 2b. A backfill"):src.index("# 3. The job")]
        self.assertIn("*-backfill)", block)
        self.assertIn('export MINI_YIELD_QUEUE="$QUEUE"', block)
        self.assertIn('MINI_YIELD:-1', block)

    def test_prov_backfill_checks_between_steps(self):
        src = open(os.path.join(ROOT, "jobs", "prov-backfill.sh"), encoding="utf-8").read()
        self.assertEqual(src.count("python3 tools/mini_yield.py"), 3)


class DeployUkPullTests(unittest.TestCase):
    """The deploy no longer fetches the UK feeds' tables (12 November 2026):
    27 of its 42 minutes, thrown away each time. The Sunday pull and
    jobs/uk-fill-backfill.sh fill them."""

    UK = ("pull_calls_for_evidence", "pull_edms", "pull_ministers", "pull_bill_stages",
          "pull_sis", "pull_statements", "pull_judgments", "pull_committees",
          "pull_seat_results", "pull_councils", "pull_elections")

    def test_uk_pulls_are_off_by_default(self):
        src = open(os.path.join(ROOT, "jobs", "deploy-tracker.sh"), encoding="utf-8").read()
        for tool in self.UK:
            self.assertNotIn("t python3 tools/{0}.py".format(tool), src)
            self.assertIn("uk_pull python3 tools/{0}.py --if-empty".format(tool), src)
        func = src[src.index("uk_pull() {"):src.index("\n}\n", src.index("uk_pull() {")) + 3]
        out = subprocess.run([BASH, "-c", "t() { echo RAN; }\n" + func +
                              "uk_pull python3 tools/pull_edms.py --if-empty\n"
                              "DEPLOY_UK_PULLS=1 uk_pull python3 tools/pull_edms.py\n"],
                             capture_output=True, text=True).stdout
        self.assertIn("skipped (the Sunday pull fills it): tools/pull_edms.py", out)
        self.assertIn("RAN", out)

    def test_fill_backfill_yields_and_covers_the_empty_tables(self):
        src = open(os.path.join(ROOT, "jobs", "uk-fill-backfill.sh"), encoding="utf-8").read()
        self.assertIn("python3 tools/mini_yield.py", src)
        for tool in ("pull_judgments", "pull_committees", "pull_councils"):
            self.assertIn("tools/{0}.py --if-empty".format(tool), src)
        # SIs every run: while the SI API is down the run adds what legislation.gov.uk has registered since
        self.assertIn('"python3 tools/pull_sis.py" \\', src)
        self.assertIn('GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-UK fill backfill}"', src)
        self.assertIn("tools/pull_statements.py --since 2024-07-01", src)


if __name__ == "__main__":
    unittest.main()
