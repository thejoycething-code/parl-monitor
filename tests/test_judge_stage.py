"""Scoring outside the Mini's lock (14 November 2026, tools/judge_stage.py).

The score phase scores against a COPY of the store and stages each filled-in
queue; the save phase applies the staged queues to the real store, under the
writers' lock, with the tool's own --queue-in. Run for real with the
provinces' judge (tools/prov_triage.py) and a fake claude, as
tests/test_prov_session_judge.py does: nothing here calls a model.
"""

import glob
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))

import test_prov_session_judge as tpsj  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAGE_TOOL = os.path.join(ROOT, "tools", "judge_stage.py")


class StagedJudgeTests(tpsj.RunnerTests):
    def setUp(self):
        super().setUp()
        self.real = self.db                                  # the writers' store
        self.copy = os.path.join(self.tmp.name, "copy.db")   # the score phase's
        shutil.copyfile(self.real, self.copy)
        self.stage = os.path.join(self.tmp.name, "stage")

    def score(self, db=None, max_items="3", chunk="1", phase="score", workers="1"):
        env = dict(os.environ, FAKE_LOG=self.log, JUDGE_PHASE=phase, JUDGE_STAGE=self.stage,
                   JUDGE_WORKERS=workers,
                   PATH=":".join([self.bin, os.path.dirname(sys.executable), "/usr/bin", "/bin"]))
        return subprocess.run(
            ["bash", os.path.join(ROOT, "tools", "session_judge.sh"), "tools/prov_triage.py",
             max_items, chunk, "--db", db or self.copy, "--date", tpsj.tpm.TODAY],
            cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)

    def stage_cmd(self, *args):
        return subprocess.run([sys.executable, STAGE_TOOL] + list(args) + ["--stage", self.stage],
                              cwd=ROOT, capture_output=True, text=True, timeout=120)

    def scores_in(self, path):
        conn = sqlite3.connect(path)
        try:
            if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='prov_scores'").fetchone():
                return []
            return sorted(conn.execute("SELECT item, score, model FROM prov_scores").fetchall())
        finally:
            conn.close()

    def staged(self):
        return sorted(glob.glob(os.path.join(self.stage, "*.md")))

    def test_the_score_phase_stages_and_never_touches_the_real_store(self):
        self.claude()
        before = os.path.getmtime(self.real)
        p = self.score(max_items="3", chunk="1")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(len(self.scores_in(self.copy)), 3)           # the copy moves on
        self.assertEqual(os.path.getmtime(self.real), before)         # the real store does not
        self.assertEqual(len(self.staged()), 3)                       # one queue a round
        meta = json.load(open(self.staged()[0][:-3] + ".json", encoding="utf-8"))
        self.assertEqual(meta["tool"], "tools/prov_triage.py")
        self.assertNotIn("--db", meta["args"])                        # the copy's path stays behind
        self.assertIn("--date", meta["args"])

    def test_the_save_applies_what_the_copy_scored_once(self):
        self.claude()
        self.assertEqual(self.score(max_items="3", chunk="1").returncode, 0)
        p = self.stage_cmd("apply", "--db", self.real)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("3 queue(s) applied, 3 item(s) saved", p.stdout)
        self.assertEqual(self.scores_in(self.real), self.scores_in(self.copy))
        self.assertEqual(self.staged(), [])
        self.assertEqual(len(glob.glob(os.path.join(self.stage, "done", "*", "*.md"))), 3)
        again = self.stage_cmd("apply", "--db", self.real)
        self.assertEqual(again.returncode, 4)                         # nothing left: no publish

    def test_a_queue_saved_twice_is_refused_not_doubled(self):
        self.claude()
        self.assertEqual(self.score(max_items="1", chunk="1").returncode, 0)
        md = self.staged()[0]
        twin_md = os.path.join(self.stage, "zz-twin.md")
        shutil.copyfile(md, twin_md)
        shutil.copyfile(md[:-3] + ".json", twin_md[:-3] + ".json")
        p = self.stage_cmd("apply", "--db", self.real)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("already scored", p.stdout)
        self.assertIn("2 queue(s) applied, 1 item(s) saved", p.stdout)
        self.assertEqual(len(self.scores_in(self.real)), 1)

    def test_a_fresh_copy_replays_the_unsaved_queues_and_keeps_them(self):
        self.claude()
        self.assertEqual(self.score(max_items="2", chunk="1").returncode, 0)
        shutil.copyfile(self.real, self.copy)                         # the next run's fresh pull
        p = self.stage_cmd("replay", "--db", self.copy)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(len(self.scores_in(self.copy)), 2)
        self.assertEqual(len(self.staged()), 2)                       # still waiting for the save
        first = {r[0] for r in self.scores_in(self.copy)}
        self.assertEqual(self.score(max_items="1", chunk="1").returncode, 0)
        new = {r[0] for r in self.scores_in(self.copy)} - first
        self.assertEqual(len(new), 1)                                 # not one of the staged two
        self.assertEqual(len(self.staged()), 3)

    def test_parallel_sessions_stage_one_queue_each(self):
        self.claude()
        p = self.score(max_items="4", chunk="1", workers="2")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("round 1, session 2", p.stdout)
        self.assertEqual(len(self.staged()), len(self.scores_in(self.copy)))   # one per session
        self.assertEqual(self.stage_cmd("apply", "--db", self.real).returncode, 0)
        self.assertEqual(self.scores_in(self.real), self.scores_in(self.copy))

    def test_the_save_phase_never_calls_claude(self):
        self.claude()
        p = self.score(phase="save")
        self.assertEqual(p.returncode, 3)
        self.assertFalse(os.path.exists(self.log + ".args"))

    def test_a_queue_that_keeps_failing_is_set_aside(self):
        os.makedirs(self.stage)
        with open(os.path.join(self.stage, "1-bad.json"), "w", encoding="utf-8") as fh:
            json.dump({"tool": "tools/no_such_tool.py", "args": []}, fh)
        with open(os.path.join(self.stage, "1-bad.md"), "w", encoding="utf-8") as fh:
            fh.write("### item: x\nSCORE: 1\nWHY: y\n")
        for n in (1, 2):
            p = self.stage_cmd("apply", "--db", self.real)
            self.assertEqual(p.returncode, 1)
            self.assertIn("kept for the next save", p.stdout)
        p = self.stage_cmd("apply", "--db", self.real)
        self.assertIn("failed 3 times; moved to failed/", p.stdout)
        self.assertEqual(self.staged(), [])
        self.assertTrue(os.path.exists(os.path.join(self.stage, "failed", "1-bad.md")))

    def test_a_half_written_queue_is_never_applied(self):
        os.makedirs(self.stage)
        with open(os.path.join(self.stage, ".2-x.md.tmp"), "w") as fh:
            fh.write("partial")
        with open(os.path.join(self.stage, "3-y.md"), "w") as fh:   # no .json yet
            fh.write("partial")
        self.assertEqual(self.stage_cmd("apply", "--db", self.real).returncode, 4)


class WiringTests(unittest.TestCase):
    """The wrapper and the judge jobs hold together (static checks)."""

    MARK = "# mini_run: score-outside-lock"

    def read(self, *parts):
        with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
            return fh.read()

    def split_jobs(self):
        return sorted(f for f in glob.glob(os.path.join(ROOT, "jobs", "*.sh"))
                      if re.search("^" + re.escape(self.MARK) + "$", open(f, encoding="utf-8").read(), re.M))

    def test_the_backlog_judges_score_outside_the_lock(self):
        names = {os.path.basename(f)[:-3] for f in self.split_jobs()}
        for job in ("ca-stance-backfill", "vote-verdicts-judge", "au-session-judge",
                    "ie-session-judge", "us-session-judge", "prov-session-judge",
                    "europe-session-judge", "uk-session-judge", "editions-session-judge"):
            self.assertIn(job, names)

    def test_each_split_job_saves_and_stops_its_score_phase_before_publishing(self):
        for f in self.split_jobs():
            job = open(f, encoding="utf-8").read()
            name = os.path.basename(f)
            self.assertIn("python3 tools/judge_stage.py apply", job, name)
            stop = job.index('[ "${JUDGE_PHASE:-}" = score ] && exit')
            push = job.index("tools/db_state.py --push")
            self.assertLess(stop, push, name)
            self.assertLess(job.index("judge_stage.py apply"), push, name)
            # every scoring call is reached only outside the save phase
            save = job.index('if [ "${JUDGE_PHASE:-}" = save ]')
            for m in re.finditer(r"bash tools/session_judge\.sh", job):
                self.assertTrue(save < m.start() < stop, name)

    def test_the_wrapper_never_publishes_or_records_a_score_phase(self):
        src = self.read("tools", "mini_run.sh")
        stop = src.index("# 3b. The score phase")
        self.assertLess(stop, src.index("# 4. Commit data/"))
        self.assertLess(src.index("# 0b. A JUDGE SCORES OUTSIDE THE LOCK"), src.index("# 1. The lock"))
        self.assertIn('[ "$REF" = main ] && [ "${JUDGE_PHASE:-}" != score ]', src)
        self.assertIn('CLONE="$RUNNER/judge"', src)
        self.assertIn("python3 tools/judge_stage.py replay", src)
        # a split backfill never yields: its score phase holds no writers' lock
        self.assertIn('[ "${MINI_YIELD:-1}" != 0 ] && [ -z "${JUDGE_PHASE:-}" ]', src)

    def test_the_session_judge_stages_only_in_the_score_phase(self):
        src = self.read("tools", "session_judge.sh")
        self.assertIn('if [ "${JUDGE_PHASE:-}" = score ]; then', src)
        self.assertIn("judge_stage.py\" stage --stage \"$STAGE_DIR\"", src)


if __name__ == "__main__":
    unittest.main()


def phase_block():
    with open(os.path.join(ROOT, "tools", "mini_run.sh"), encoding="utf-8") as h:
        src = h.read()
    return src[src.index("# 0b. A JUDGE SCORES OUTSIDE THE LOCK"):src.index("# 1. The lock")]


class WrapperPhaseTests(unittest.TestCase):
    """Step 0b of tools/mini_run.sh, cut out and run with a stand-in for the
    wrapper's own score-phase run ($0)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.runner = os.path.join(self.tmp, "runner")
        self.clone = os.path.join(self.runner, "parl-monitor")
        os.makedirs(os.path.join(self.clone, "jobs"))
        with open(os.path.join(self.clone, "jobs", "judge.sh"), "w") as h:
            h.write("#!/bin/bash\n" + WiringTests.MARK + "\n")
        with open(os.path.join(self.clone, "jobs", "weekly.sh"), "w") as h:
            h.write("#!/bin/bash\n")
        self.child = os.path.join(self.tmp, "child.sh")
        with open(self.child, "w") as h:
            h.write('echo "CHILD $1 phase=$JUDGE_PHASE timeout=$JOB_TIMEOUT stage=$JUDGE_STAGE"\n'
                    'exit "${CHILD_RC:-0}"\n')

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_block(self, job, **env):
        script = ('set -u\nset -- {job}\nRUNNER={runner}\nCLONE="$RUNNER/parl-monitor"\n'
                  'LOCK="$RUNNER/locks/state"\nJOB={job}\nJOB_TIMEOUT=5400\nLOCK_SUFFIX=\n'
                  '[ -n "${{HOLD_LOCK:-}}" ] && echo $$ > "$LOCK/pid"\n{block}\n'
                  'echo "AFTER phase=${{JUDGE_PHASE:-}} timeout=$JOB_TIMEOUT clone=$CLONE lock=$LOCK"\n'
                  ).format(job=job, runner=self.runner, block=phase_block())
        path = os.path.join(self.tmp, "run.sh")
        with open(path, "w") as h:
            h.write(script)
        e = {k: v for k, v in os.environ.items() if k not in ("JUDGE_PHASE", "JUDGE_STAGE")}
        e.update(env)
        # The block's own "$0" is the wrapper's path (WRAPPER, else a file
        # outside any clone); its score-phase run goes to the stand-in.
        src = open(path).read().replace('bash "$0"', 'bash ' + self.child)
        return subprocess.run(["bash", "-c", src, env.get("WRAPPER", path)],
                              capture_output=True, text=True, env=e, timeout=30).stdout

    def test_a_marked_job_scores_first_then_saves_under_a_short_clock(self):
        out = self.run_block("judge")
        stage = os.path.join(self.runner, "judge-stage", "judge")
        self.assertIn("CHILD judge phase=score timeout=5400 stage=" + stage, out)
        self.assertIn("AFTER phase=save timeout=2700 clone={0}".format(self.clone), out)
        self.assertLess(out.index("CHILD"), out.index("AFTER"))

    def test_a_failed_score_phase_still_saves(self):
        out = self.run_block("judge", CHILD_RC="1")
        self.assertIn("score phase ended with exit 1", out)
        self.assertIn("AFTER phase=save", out)

    def test_the_score_phase_takes_the_judges_clone_and_lock(self):
        out = self.run_block("judge", JUDGE_PHASE="score")
        self.assertNotIn("CHILD", out)
        self.assertIn("clone={0}/judge lock={0}/locks/state-judge".format(self.runner), out)

    def test_a_run_already_holding_the_writers_lock_does_not_split(self):
        lock = os.path.join(self.runner, "locks", "state")
        os.makedirs(lock)
        out = self.run_block("judge", HOLD_LOCK="1")
        self.assertNotIn("CHILD", out)
        self.assertIn("AFTER phase= timeout=5400", out)

    def test_the_mark_is_read_from_the_wrappers_own_clone_too(self):
        # the writers' clone is stale (no mark); the wrapper runs from a newer clone
        with open(os.path.join(self.clone, "jobs", "judge.sh"), "w") as h:
            h.write("#!/bin/bash\n")
        newer = os.path.join(self.runner, "judge")
        os.makedirs(os.path.join(newer, "jobs"))
        os.makedirs(os.path.join(newer, "tools"))
        with open(os.path.join(newer, "jobs", "judge.sh"), "w") as h:
            h.write("#!/bin/bash\n" + WiringTests.MARK + "\n")
        out = self.run_block("judge")
        self.assertNotIn("CHILD", out)                       # $0 is not in the newer clone
        out = self.run_block("judge", WRAPPER=os.path.join(newer, "tools", "mini_run.sh"))
        self.assertIn("CHILD judge phase=score", out)

    def test_an_unmarked_job_or_the_switch_off_runs_as_before(self):
        for job, env in (("weekly", {}), ("judge", {"MINI_JUDGE_SPLIT": "0"})):
            out = self.run_block(job, **env)
            self.assertNotIn("CHILD", out)
            self.assertIn("AFTER phase= timeout=5400 clone={0}".format(self.clone), out)


def lane_block():
    with open(os.path.join(ROOT, "tools", "mini_run.sh"), encoding="utf-8") as h:
        src = h.read()
    return src[src.index("# 0a. A LANE OF ITS OWN"):src.index("# 0b. A JUDGE SCORES OUTSIDE THE LOCK")]


class OwnLaneTests(unittest.TestCase):
    """Step 0a of tools/mini_run.sh: the deploy's lane of its own."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.runner = os.path.join(self.tmp, "runner")
        self.clone = os.path.join(self.runner, "parl-monitor")
        os.makedirs(os.path.join(self.clone, "jobs"))
        with open(os.path.join(self.clone, "jobs", "deploy.sh"), "w") as h:
            h.write("#!/bin/bash\n# mini_run: build-only\n# mini_run: own-lane deploy\n")
        with open(os.path.join(self.clone, "jobs", "weekly.sh"), "w") as h:
            h.write("#!/bin/bash\n")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_block(self, job, **env):
        script = ('set -u\nRUNNER={runner}\nCLONE="$RUNNER/parl-monitor"\nLOCK="$RUNNER/locks/state"\n'
                  'JOB={job}\nLOCK_SUFFIX=\n{block}\n'
                  'echo "AFTER clone=$CLONE lock=$LOCK x=${{PULL_X[*]:-}}"\n'
                  ).format(job=job, runner=self.runner, block=lane_block())
        e = dict(os.environ)
        e.update(env)
        return subprocess.run(["bash", "-c", script], capture_output=True, text=True, env=e,
                              timeout=30).stdout

    def test_the_deploy_takes_its_own_clone_and_lock(self):
        out = self.run_block("deploy")
        self.assertIn("AFTER clone={0}/lane-deploy lock={0}/locks/state-deploy x=-X ours".format(
            self.runner), out)

    def test_other_jobs_and_the_switch_off_stay_with_the_writers(self):
        for job, env in (("weekly", {}), ("deploy", {"MINI_OWN_LANE": "0"})):
            out = self.run_block(job, **env)
            self.assertIn("AFTER clone={0} lock={1}/locks/state x=".format(self.clone, self.runner), out)

    def test_the_real_deploy_job_is_in_its_own_lane(self):
        job = open(os.path.join(ROOT, "jobs", "deploy-tracker.sh"), encoding="utf-8").read()
        self.assertRegex(job, r"(?m)^# mini_run: own-lane deploy$")
        self.assertNotIn("db_state.py --push", job)        # a lane job never publishes the store

    def test_a_conflicting_page_goes_to_the_writers_copy(self):
        # `git pull --rebase -X ours` in the lane: upstream (the writer) wins
        # a conflict; the lane's other changes still go up.
        def git(cwd, *a):
            subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t"] + list(a),
                           cwd=cwd, check=True, capture_output=True)
        origin = os.path.join(self.tmp, "origin.git")
        git(self.tmp, "init", "-q", "--bare", "-b", "main", origin)
        a, b = os.path.join(self.tmp, "a"), os.path.join(self.tmp, "b")
        git(self.tmp, "clone", "-q", origin, a)
        with open(os.path.join(a, "page.html"), "w") as h:
            h.write("v0\n")
        git(a, "add", "."); git(a, "commit", "-qm", "0"); git(a, "push", "-q", "origin", "HEAD:main")
        git(self.tmp, "clone", "-q", origin, b)
        with open(os.path.join(a, "page.html"), "w") as h:
            h.write("writer\n")
        git(a, "commit", "-qam", "w"); git(a, "push", "-q", "origin", "HEAD:main")
        with open(os.path.join(b, "page.html"), "w") as h:
            h.write("deploy\n")
        with open(os.path.join(b, "other.html"), "w") as h:
            h.write("deploy only\n")
        git(b, "add", "."); git(b, "commit", "-qm", "d")
        git(b, "pull", "-q", "--rebase", "--autostash", "-X", "ours", "origin", "main")
        self.assertEqual(open(os.path.join(b, "page.html")).read(), "writer\n")
        self.assertEqual(open(os.path.join(b, "other.html")).read(), "deploy only\n")
