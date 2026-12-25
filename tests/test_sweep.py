"""Daily sweeps of every parliament (16 December 2026): src/sweep.py,
tools/sweep_env.sh, tools/sweep_plan.py, tools/sweep_region.py and the
regional jobs/sweep-*.sh."""

import io
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from src import sweep

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sweep_plan  # noqa: E402
import sweep_region  # noqa: E402

DAILY = {"SWEEP_MODE": "daily", "GITHUB_WORKFLOW": "Netherlands weekly"}


def store(last=None):
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE source_runs (source TEXT PRIMARY KEY, last_run TEXT NOT NULL, "
                 "run_id TEXT, note TEXT)")
    if last:
        conn.execute("INSERT INTO source_runs VALUES ('Netherlands weekly', ?, NULL, NULL)", (last,))
    return conn


class DaysTests(unittest.TestCase):
    def test_the_weekly_keeps_its_window(self):
        self.assertEqual(sweep.days(42, store("2026-12-15"), today="2026-12-16", env={}), 42)

    def test_a_daily_run_reads_back_to_the_last_run_plus_overlap(self):
        self.assertEqual(sweep.days(42, store("2026-12-15"), today="2026-12-16", env=DAILY),
                         sweep.MIN_DAYS)
        self.assertEqual(sweep.days(42, store("2026-12-10"), today="2026-12-16", env=DAILY),
                         6 + sweep.OVERLAP_DAYS)

    def test_never_more_than_the_full_window(self):
        self.assertEqual(sweep.days(14, store("2026-10-01"), today="2026-12-16", env=DAILY), 14)

    def test_unknown_last_run_reads_the_full_window(self):
        self.assertEqual(sweep.days(42, store(), today="2026-12-16", env=DAILY), 42)
        self.assertEqual(sweep.days(42, store("2026-12-15"), today="2026-12-16",
                                    env={"SWEEP_MODE": "daily"}), 42)   # no pipeline named

    def test_a_store_without_the_table_reads_the_full_window(self):
        self.assertEqual(sweep.days(30, sqlite3.connect(":memory:"), today="2026-12-16",
                                    env=DAILY), 30)


class WeeklyOnlyTests(unittest.TestCase):
    def test_slow_and_speaking_steps_are_weekly_only(self):
        for tool in ("tools/member_intel.py", "tools/member_profiles.py", "pull_intl_ministers",
                     "tools/nl_monitor.py", "country_briefs", "country_vote_briefs",
                     "country_courts", "tools/pull_ca_seat_results.py", "latam_alerts"):
            self.assertTrue(sweep.weekly_only(tool), tool)

    def test_the_collectors_run_daily(self):
        for tool in ("tools/nl_rollcalls.py", "tools/nl_chamber.py", "country_agenda",
                     "amendment_text", "it_stenografici", "db_state", "raw_state",
                     "nl_eerstekamer", "pq_answers"):
            self.assertFalse(sweep.weekly_only(tool), tool)


@unittest.skipUnless(shutil.which("bash"), "bash")
class EnvShimTests(unittest.TestCase):
    def run_script(self, body, mode):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        script = os.path.join(tmp, "job.sh")
        with open(script, "w") as fh:
            fh.write("set -e\n" + body)
        env = dict(os.environ, BASH_ENV=os.path.join(ROOT, "tools", "sweep_env.sh"))
        env.pop("SWEEP_MODE", None)
        if mode:
            env["SWEEP_MODE"] = mode
        return subprocess.run(["bash", script], cwd=ROOT, env=env, capture_output=True,
                              text=True, timeout=60)

    def test_daily_skips_weekly_only_tools_and_runs_the_rest(self):
        out = self.run_script(
            'python3 tools/member_intel.py --nope\n'
            'python3 -c "print(\'ran\')"\n'
            'python3 tools/sweep_plan.py au --weekday 1 2>/dev/null || echo plan-ran\n', "daily")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("[sweep] daily run: member_intel runs in the weekly only", out.stdout)
        self.assertIn("ran", out.stdout)
        self.assertIn("plan-ran", out.stdout)

    def test_without_daily_nothing_is_skipped(self):
        out = self.run_script('python3 tools/member_intel.py --definitely-not-an-option\n', None)
        self.assertNotEqual(out.returncode, 0)
        self.assertNotIn("[sweep]", out.stdout)


class PlanTests(unittest.TestCase):
    def test_a_country_is_left_out_on_its_weekly_day(self):
        days = sweep_plan.weekly_days("nl-weekly")
        self.assertTrue(days)
        for wd in range(1, 8):
            self.assertEqual("nl-weekly" in sweep_plan.plan("europe", wd), wd not in days)

    def test_a_paused_member_is_left_out_until_its_date(self):
        table = {"ch-weekly": ("2027-01-01", "closed")}
        self.assertEqual(sweep_plan.paused("ch-weekly", "2026-12-25", table), "closed")
        self.assertIsNone(sweep_plan.paused("ch-weekly", "2027-01-01", table))
        self.assertIsNone(sweep_plan.paused("nl-weekly", "2026-12-25", table))
        days = sweep_plan.weekly_days("ch-weekly")
        wd = next(d for d in range(1, 8) if d not in days)
        self.assertIn("ch-weekly", sweep_plan.plan("europe", wd))            # no date: no pause
        self.assertIn("ch-weekly", sweep_plan.plan("europe", wd, today="2027-01-02"))
        for j, (until, why) in sweep_plan.PAUSED.items():
            self.assertRegex(until, r"^\d{4}-\d\d-\d\d$")
            self.assertTrue(why)
            if "2026-12-25" < until:
                self.assertNotIn(j, sweep_plan.plan("europe", wd, today="2026-12-25"))

    def test_members_are_real_jobs_with_plists_and_no_github_halves(self):
        seen = set()
        for region, jobs in sweep_plan.REGIONS.items():
            for job in jobs:
                self.assertNotIn(job, seen)
                seen.add(job)
                path = os.path.join(ROOT, "jobs", job + ".sh")
                self.assertTrue(os.path.exists(path), job)
                self.assertTrue(sweep_plan.weekly_days(job), job)
        for job in ("us-weekly", "mx-weekly", "gt-weekly"):      # GitHub dispatches
            self.assertNotIn(job, seen)


class RegionRunTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        os.makedirs(os.path.join(self.tmp, "jobs"))

    def job(self, name, body):
        with open(os.path.join(self.tmp, "jobs", name + ".sh"), "w") as fh:
            fh.write(body)

    def test_members_run_daily_deferred_each_under_its_own_name(self):
        self.job("a-weekly", 'echo "a mode=$SWEEP_MODE defer=$MINI_CHAIN_DEFER '
                             'wf=${GITHUB_WORKFLOW:-none} commit=$PM_COMMIT_BEFORE_FETCH"\n')
        self.job("b-weekly", "echo b; exit 3\n")
        self.job("c-weekly", "echo c; exit 2\n")
        out = io.StringIO()
        codes = sweep_region.sweep(["a-weekly", "b-weekly", "c-weekly"], parallel=2,
                                   env=dict(os.environ, GITHUB_WORKFLOW="Daily sweep Europe"),
                                   out=out, root=self.tmp)
        self.assertEqual(codes, {"a-weekly": 0, "b-weekly": 3, "c-weekly": 2})
        text = out.getvalue()
        self.assertIn("a mode=daily defer=1 wf=none commit=1", text)
        # each member's output is whole, between its own two lines
        self.assertRegex(text, r"== b-weekly\nb\n== b-weekly: exit 3 in \d+s")

    def test_a_member_budgets_from_its_own_limit_not_the_sweeps(self):
        # 20 Dec 2026: fr-weekly inherited the sweep's JOB_TIMEOUT of 10800 s,
        # so collector_budget.sh gave every collector its full cap.
        shutil.copytree(os.path.join(ROOT, "tools"), os.path.join(self.tmp, "tools"))
        self.job("a-weekly", 'echo "t=$JOB_TIMEOUT b=$(bash tools/collector_budget.sh 2700 0 600)"\n')
        out = io.StringIO()
        sweep_region.sweep(["a-weekly"], env=dict(os.environ, JOB_TIMEOUT="10800",
                                                  COLLECT_PHASE="collect"),
                           timeout=3600, out=out, root=self.tmp)
        self.assertIn("t=3600 b=2700", out.getvalue())
        out = io.StringIO()
        sweep_region.sweep(["a-weekly"], env=dict(os.environ, JOB_TIMEOUT="10800",
                                                  COLLECT_PHASE="collect"),
                           timeout=1800, out=out, root=self.tmp)
        self.assertIn("t=1800 b=900", out.getvalue())

    def test_a_member_past_its_limit_is_stopped(self):
        self.job("slow-weekly", "sleep 30\n")
        out = io.StringIO()
        codes = sweep_region.sweep(["slow-weekly"], timeout=1, out=out, root=self.tmp)
        self.assertEqual(codes, {"slow-weekly": 124})
        self.assertIn("stopped at the daily sweep's 1s limit", out.getvalue())


class StopTests(unittest.TestCase):
    def test_stopping_the_sweep_stops_its_members(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        os.makedirs(os.path.join(tmp, "jobs"))
        mark = os.path.join(tmp, "alive")
        with open(os.path.join(tmp, "jobs", "slow-weekly.sh"), "w") as fh:
            fh.write('for i in $(seq 1 60); do echo x >> "{0}"; sleep 0.5; done\n'.format(mark))
        code = ("import sys, os; sys.path.insert(0, {0!r}); import sweep_region as s, signal; "
                "s.ROOT = {1!r}; [signal.signal(x, s._on_signal) for x in (signal.SIGTERM,)]; "
                "s.sweep(['slow-weekly'], root={1!r})").format(os.path.join(ROOT, "tools"), tmp)
        proc = subprocess.Popen([sys.executable, "-c", code], cwd=ROOT)
        import time
        for _ in range(50):
            if os.path.exists(mark):
                break
            time.sleep(0.2)
        proc.terminate()
        proc.wait(timeout=60)
        size = os.path.getsize(mark)
        time.sleep(1.5)
        self.assertEqual(os.path.getsize(mark), size)     # the member stopped too


class JobTests(unittest.TestCase):
    def test_each_region_has_a_job_a_slot_and_publishes_once_raw_then_store(self):
        for region in sweep_plan.REGIONS:
            path = os.path.join(ROOT, "jobs", "sweep-{0}.sh".format(region))
            src = open(path, encoding="utf-8").read()
            self.assertIn("# mini_run: collect-outside-lock", src)
            self.assertIn("python3 tools/sweep_region.py {0}".format(region), src)
            self.assertLess(src.index("tools/raw_state.py --push"),
                            src.index("tools/db_state.py --push"))
            self.assertTrue(os.path.exists(os.path.join(
                ROOT, "ops", "launchd", "net.citizengo.parlmonitor.sweep-{0}.plist".format(region))))
            self.assertRegex(src, r'GITHUB_WORKFLOW="\$\{GITHUB_WORKFLOW:-Daily sweep ')
            self.assertIsNone(re.search(r"^[^#]*\bgh (run|workflow)\b", src, re.M))


if __name__ == "__main__":
    unittest.main()
