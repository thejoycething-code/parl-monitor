"""Every Mac Mini job that publishes the store names the pipeline its heartbeat
stamps (9 October 2026: Day sweep, EU day sweep and US weekly stamped "local",
so tools/coverage.py would have called them dead once GitHub's backup skipped)."""
import glob
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import coverage  # noqa: E402


class HeartbeatNameTests(unittest.TestCase):
    def test_every_store_publishing_job_names_a_watched_pipeline(self):
        jobs = glob.glob(os.path.join(ROOT, "jobs", "*.sh"))
        self.assertTrue(jobs)
        for path in jobs:
            src = open(path, encoding="utf-8").read()
            push = re.search(r"^[^#\n]*python3 tools/db_state\.py --push", src, re.M)
            if not push:
                continue
            m = re.search(r'GITHUB_WORKFLOW="\$\{GITHUB_WORKFLOW:-([^}]+)\}"', src)
            self.assertIsNotNone(m, os.path.basename(path) + " publishes the store but names no pipeline")
            # A scheduled pipeline, or a hand-run backfill with its own name
            # (never the weekly's: a backfill must not mask a dead weekly).
            self.assertTrue(m.group(1) in coverage.PIPELINES or m.group(1) in coverage.ON_DEMAND,
                            os.path.basename(path) + ": " + m.group(1))
            self.assertLess(m.start(), push.start(), path)


def _commands(text):
    """The python3 tools/run_* invocations, in order, ignoring the fetches
    (each caller fetches the store its own way) and comments."""
    out = []
    skipping = False
    for line in text.splitlines():
        # A hand-only switch (`if [ "${XX_RECLASSIFY:-}" = "true" ]; then ... fi`)
        # is the job's counterpart of a workflow's dispatch-only step.
        if re.match(r'\s*if \[ "\$\{[A-Z]+_RECLASSIFY:-\}" = "true" \]; then', line):
            skipping = True
            continue
        if skipping:
            skipping = line.strip() != "fi"
            continue
        line = line.split("#", 1)[0]
        for m in re.finditer(r"python3 ((?:tools/)?[\w]+\.py(?: -{0,2}[\w-]+)?)", line):
            cmd = m.group(1)
            if cmd in ("tools/db_state.py --pull", "tools/raw_state.py --pull"):
                continue
            out.append(cmd)
    return out


def _scheduled_commands(workflow_text):
    """The commands a SCHEDULED run of the workflow executes, in order. A step
    whose condition depends on dispatch inputs runs on a schedule only when it
    says so (`github.event_name == 'schedule' || ...`); the rest are hand-only
    backfills and repairs, which stay on GitHub or are run by hand."""
    import yaml
    doc = yaml.safe_load(workflow_text)
    out = []
    for job in (doc.get("jobs") or {}).values():
        for step in job.get("steps") or []:
            cond = " ".join(str(step.get("if") or "").split())
            if "inputs." in cond and "github.event_name == 'schedule' ||" not in cond:
                continue
            out += _commands(str(step.get("run") or ""))
    return out


class SameStepsAsTheWorkflowTests(unittest.TestCase):
    """Sunday pull and Monday publish run on the Mac Mini from jobs/*.sh while
    GitHub keeps its own steps as the backup (9 October 2026). Two copies are
    safe only while they agree: same commands, same order, same commit."""

    PAIRS = (("sunday-pull.yml", "sunday-pull.sh"), ("monday-publish.yml", "monday-publish.sh"),
             ("sp-weekly.yml", "sp-weekly.sh"), ("sd-weekly.yml", "sd-weekly.sh"),
             ("ni-weekly.yml", "ni-weekly.sh"), ("eu-weekly.yml", "eu-weekly.sh"),
             ("de-weekly.yml", "de-weekly.sh"), ("ca-weekly.yml", "ca-weekly.sh"),
             ("prov-weekly.yml", "prov-weekly.sh"), ("upr-monthly.yml", "upr-monthly.sh"),
             ("member-profiles.yml", "member-profiles.sh"),
             ("un-calls-weekly.yml", "un-weekday.sh"))

    # Backups that run WITHOUT the store (13 October 2026): the Mini job holds
    # the store and passes it to the same tool (--db), publishing it after;
    # GitHub's copy runs the same tools in the same order without it, and so
    # commits nothing. Compared with the store arguments and pushes taken out.
    STATELESS_BACKUPS = ("un-calls-weekly.yml",)
    STATE = ("tools/db_state.py --push", "tools/raw_state.py --push")

    def _job_commands(self, wf, script):
        cmds = _commands(script)
        if wf in self.STATELESS_BACKUPS:
            cmds = [re.sub(r" --db$", "", c) for c in cmds if c not in self.STATE]
        return cmds

    def _read(self, wf, job):
        return (open(os.path.join(ROOT, ".github", "workflows", wf), encoding="utf-8").read(),
                open(os.path.join(ROOT, "jobs", job), encoding="utf-8").read())

    def test_same_commands_in_the_same_order(self):
        for wf, job in self.PAIRS:
            flow, script = self._read(wf, job)
            self.assertTrue(_scheduled_commands(flow), wf)
            self.assertEqual(_scheduled_commands(flow), self._job_commands(wf, script),
                             "{0} and {1} disagree".format(wf, job))

    def test_same_things_committed(self):
        for wf, job in self.PAIRS:
            flow, script = self._read(wf, job)
            add = next((ln for ln in flow.splitlines() if ln.strip().startswith("git add ")), None)
            if add is None:
                self.assertIn(wf, self.STATELESS_BACKUPS, wf + " commits nothing")
                want = set()
            else:
                want = {p.rstrip("/") for p in add.split()[2:]
                        if p.rstrip("/") != "data" and not p.startswith("data/")}
            m = re.search(r"^# mini_run: commit (.+)$", script, re.M)
            got = set(m.group(1).split()) if m else set()
            self.assertEqual(want, got, "{0} commits {1}, {2} commits {3}".format(wf, sorted(want), job, sorted(got)))

    def test_triage_spends_on_both(self):
        flow, script = self._read("sunday-pull.yml", "sunday-pull.sh")
        for text in (flow, script):
            self.assertIn("TRIAGE=auto python3 run_weekly.py --pull", text)

    def test_monday_on_the_mini_queues_the_deploy_on_the_mini(self):
        """22 October 2026 (Actions minutes): the deploy runs on the Mini. The
        after-step runs while the Monday publish holds the lock, so it must
        QUEUE a separate mini_run in the background (its own session, so
        launchd does not reap it), never call it and wait (a deadlock)."""
        after = open(os.path.join(ROOT, "jobs", "monday-publish.after.sh"), encoding="utf-8").read()
        code = "\n".join(ln for ln in after.splitlines() if not ln.lstrip().startswith("#"))
        self.assertNotIn("gh workflow run", code)
        self.assertIn('tools/mini_run.sh" deploy-tracker', code)
        self.assertIn("POSIX::setsid()", code)
        self.assertIn("nohup", code)
        self.assertRegex(code, r"< /dev/null &\s*$|< /dev/null &\n")
        self.assertTrue(os.path.exists(os.path.join(ROOT, "jobs", "deploy-tracker.sh")))

    def test_a_stateless_backup_never_touches_the_store(self):
        for wf in self.STATELESS_BACKUPS:
            flow = open(os.path.join(ROOT, ".github", "workflows", wf), encoding="utf-8").read()
            self.assertNotIn("db_state.py", flow, wf)
            self.assertNotIn("group: parl-monitor-state", flow, wf)

    def test_both_workflows_are_gated_with_cover_hours(self):
        for wf, _job in self.PAIRS:
            flow, _ = self._read(wf, _job)
            self.assertIn("uses: ./.github/workflows/mini-check.yml", flow, wf)
            self.assertIn("needs.mini-check.outputs.run == 'true'", flow, wf)
            self.assertRegex(flow, r"cover-hours: [1-9]\d*", wf)


class ArgentinaHcdnActasStepTests(unittest.TestCase):
    """The Diputados actas probe (tools/ar_hcdn_actas.py, 21 October 2026) is
    a step of jobs/ar-weekly.sh, which GitHub's backup runs as it is (one
    script, two callers), so the two cannot drift apart. AR4: www.hcdn.gob.ar
    is read by the Mac Mini's scheduled monitor only, so the step skips
    itself under GITHUB_ACTIONS, and its failure never costs the run."""

    def test_one_script_two_callers_mini_only(self):
        job = open(os.path.join(ROOT, "jobs", "ar-weekly.sh"), encoding="utf-8").read()
        flow = open(os.path.join(ROOT, ".github", "workflows", "ar-weekly.yml"),
                    encoding="utf-8").read()
        self.assertIn("run: bash jobs/ar-weekly.sh", flow)
        self.assertNotIn("ar_hcdn_actas", flow)
        m = re.search(r'if \[ "\$\{GITHUB_ACTIONS:-\}" != "true" \]; then\n'
                      r'\s+python3 tools/ar_hcdn_actas\.py --budget-seconds [^\n]+\\\n'
                      r'\s+\|\| echo "  \[gap\] ar-hcdn-actas', job)
        self.assertIsNotNone(m, "the probe must be Mini-only and never fatal")
        # After the collector, before the publish.
        self.assertLess(job.index("tools/ar_rollcalls.py --budget"), m.start())
        self.assertLess(m.start(), job.index("python3 tools/db_state.py --push"))


class HardenedPushLoopTests(unittest.TestCase):
    """docs/mac-mini-runner.md, step 4 (9 October 2026). The old loop was
    `pull --rebase || true` then three pushes 5-15 s apart: a rebase conflict
    left the tree mid-rebase, every retry then failed, and 372 human commits
    in three weeks kept winning the race. Every workflow that pushes now
    aborts a failed rebase, waits longer, and fails the step loudly."""

    def test_no_workflow_keeps_the_old_loop(self):
        for path in glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml")):
            text = open(path, encoding="utf-8").read()
            if "git push" not in text or "for attempt in" not in text:
                continue
            name = os.path.basename(path)
            self.assertNotRegex(text, r"git pull --rebase[^\n]*\|\| true", name + ": retries while mid-rebase")
            self.assertIn("git rebase --abort", text, name)
            self.assertIn("for attempt in 1 2 3 4 5 6", text, name)
            self.assertTrue("never reached origin" in text or 'echo "push failed six times"; exit 1' in text,
                            name + ": a loop that falls out must fail the step")


class OntarioReReadDaysTests(unittest.TestCase):
    """jobs/prov-backfill.sh lists the days ONE_OFF=on-closure and
    on-untrusted re-read from the store (10 November 2026). on-untrusted
    takes Ontario days since 2025 with a division whose positions failed the
    tally check, never a "totals only" one: no re-read can name a dilatory
    motion's voters."""

    def days(self, mode, provinces="on"):
        import sqlite3
        import subprocess
        import tempfile
        src = open(os.path.join(ROOT, "jobs", "prov-backfill.sh"), encoding="utf-8").read()
        script = src.split("python3 - <<'PY'\n", 1)[1].split("\nPY\n", 1)[0]
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "data"))
            db = sqlite3.connect(os.path.join(tmp, "data", "parl-monitor.db"))
            db.execute("CREATE TABLE prov_divisions (prov, legislature, session, date, kind, "
                       "question, positions_ok, tally_note)")
            db.executemany("INSERT INTO prov_divisions VALUES (?,?,?,?,?,?,?,?)", [
                ("on", "44", "1", "2026-10-28", "recorded", "x", 0, "Yea: 0 name(s) read, 116 printed"),
                ("on", "44", "1", "2026-10-28", "recorded", "y", 0, "Nay: 0 name(s) read"),
                ("on", "44", "1", "2025-06-04", "recorded", "x", 0, "totals only: a dilatory motion"),
                ("on", "43", "1", "2024-01-10", "recorded", "x", 0, "Yea: 0 name(s) read"),
                ("on", "44", "1", "2026-03-03", "recorded", "Motion for closure on Bill 1", 1, None),
                ("qc", "43", "3", "2026-06-11", "recorded", "x", 0, "Yea: unresolved"),
            ])
            db.execute("CREATE TABLE prov_sittings (sitting_key, prov, date, status)")
            db.executemany("INSERT INTO prov_sittings VALUES (?,?,?,?)", [
                ("nt-19-2-2022-06-03", "nt", "2022-06-03", "gap"),
                ("nt-19-2-2022-06-02", "nt", "2022-06-02", "ok"),
                ("qc-43-3-2026-06-11", "qc", "2026-06-11", "gap"),
            ])
            db.commit()
            db.close()
            out = subprocess.run([sys.executable, "-c", script], cwd=tmp, check=True,
                                 env=dict(os.environ, ONE_OFF=mode, PROVINCES=provinces),
                                 capture_output=True, text=True)
        return out.stdout.split("\n")[:-1]

    def test_untrusted_days_skip_totals_only_and_before_2025(self):
        self.assertEqual(self.days("on-untrusted"), ["on 44-1 2026-10-28"])

    def test_closure_days_unchanged(self):
        self.assertEqual(self.days("on-closure"), ["on 44-1 2026-03-03"])

    def test_untrusted_in_any_named_province_at_any_date(self):
        self.assertEqual(self.days("untrusted", "qc on"),
                         ["on 43-1 2024-01-10", "on 44-1 2026-10-28", "qc 43-3 2026-06-11"])

    def test_untrusted_takes_a_sitting_that_lost_a_vote(self):
        """3 June 2022, NWT: a vote called and never read leaves the sitting a
        gap with no untrusted division to list it by."""
        self.assertEqual(self.days("untrusted", "nt"), ["nt 19-2 2022-06-03"])

    def test_the_mode_is_accepted(self):
        src = open(os.path.join(ROOT, "jobs", "prov-backfill.sh"), encoding="utf-8").read()
        self.assertIn("|on-untrusted|untrusted|", src)

    def test_refresh_reaches_both_readers(self):
        """REFRESH=1 (11 November 2026) passes --refresh to the votes and the
        speeches backfill, so days read before a reader fix are read again."""
        src = open(os.path.join(ROOT, "jobs", "prov-backfill.sh"), encoding="utf-8").read()
        self.assertIn('--since "$SINCE" $refresh_flag', src)
        self.assertIn('--since "$SPEECHES_SINCE" $refresh_flag', src)
        self.assertIn("refresh_flag=--refresh", src)


if __name__ == "__main__":
    unittest.main()


class SundayPullDeadlineTests(unittest.TestCase):
    """12 November 2026: the Sunday pull hit JOB_TIMEOUT before publishing on
    1 and 8 November. Every collection step runs through step(), which stops
    it before the deadline, so the publish at the end always runs."""

    def test_every_step_is_bounded_and_the_publish_is_not(self):
        src = open(os.path.join(ROOT, "jobs", "sunday-pull.sh"), encoding="utf-8").read()
        body = src[src.index('echo "Pulling for week'):src.index("python3 tools/raw_state.py --push")]
        for line in body.splitlines():
            code = line.split("#", 1)[0].strip()
            if "python3 " in code:
                self.assertTrue(code.startswith("step "), line)
        self.assertIn('DEADLINE=$(( ${JOB_TIMEOUT:-5400} - PUBLISH_SECONDS ))', src)
        self.assertIn('perl tools/timelimit.pl "$left" "$@"', src)
        tail = src[src.index("python3 tools/raw_state.py --push"):]
        self.assertIn("python3 tools/db_state.py --push || rc=1", tail)
        self.assertNotIn("step ", tail)

    def test_step_stops_a_slow_command_and_skips_the_rest(self):
        import subprocess
        src = open(os.path.join(ROOT, "jobs", "sunday-pull.sh"), encoding="utf-8").read()
        fn = src[src.index("step() {"):src.index("\n}\n", src.index("step() {")) + 3]
        script = ("cd {0}\nrc=0\nPUBLISH_SECONDS=0\nDEADLINE=61\n".format(ROOT) + fn +
                  "step sleep 2\necho first=$rc\nstep true\necho after=$rc\n")
        out = subprocess.run(["bash", "-c", script], capture_output=True, text=True, timeout=60).stdout
        self.assertIn("first=0", out)                       # ran inside the time
        self.assertIn("out of time, left for next Sunday: true", out)
        self.assertIn("after=1", out)


class GapExitTests(unittest.TestCase):
    """A province reader that stored what it could and recorded gaps exits 3,
    and prov-backfill lists it as [gap] rather than failing (12 November 2026)."""

    def test_backfill_counts_exit_3_as_gaps(self):
        import subprocess
        import tempfile
        src = open(os.path.join(ROOT, "jobs", "prov-backfill.sh"), encoding="utf-8").read()
        self.assertEqual(re.findall(r"python3 tools/prov_(?:collect|speeches)\.py[^\n]*\|\| rc=1", src), [])
        func = src[src.index("gaps=0"):src.index("\n}\n", src.index("step() {")) + 3]
        with tempfile.TemporaryDirectory() as d:
            script = os.path.join(d, "s.sh")
            with open(script, "w", encoding="utf-8") as h:
                h.write("rc=0\n" + func + 'step bash -c "exit 3"\necho "rc=$rc gaps=$gaps"\n'
                        'step bash -c "exit 1"\necho "rc=$rc gaps=$gaps"\n')
            out = subprocess.run(["bash", script], capture_output=True, text=True).stdout
        self.assertIn("rc=0 gaps=1", out)
        self.assertIn("rc=1 gaps=1", out)

    def test_no_5ca_for_consensus_legislatures(self):
        """prov_5ca.py exits 1 for nt and nu (no 5CA there): the backfill must
        not ask, or every run reading them fails after a good publish."""
        src = open(os.path.join(ROOT, "jobs", "prov-backfill.sh"), encoding="utf-8").read()
        at = src.index('python3 tools/prov_5ca.py --prov "$p"')
        loop = src[src.rindex('for p in "$@"; do', 0, at):at]
        case = re.search(r'case "\$p" in ([a-z|]+)\)', loop).group(1).split("|")
        self.assertNotIn("nt", case)
        self.assertNotIn("nu", case)
        self.assertIn("yt", case)
        tool = open(os.path.join(ROOT, "tools", "prov_5ca.py"), encoding="utf-8").read()
        self.assertIn('CONSENSUS = ("nt", "nu")', tool)

    def test_readers_exit_3_on_unreviewed_gaps(self):
        for name in ("prov_collect.py", "prov_speeches.py"):
            src = open(os.path.join(ROOT, "tools", name), encoding="utf-8").read()
            self.assertNotIn("return 1 if unknown else 0", src)
            self.assertIn("return 3", src)


class ReadOnlyJobTests(unittest.TestCase):
    """Read-only jobs run in their own clone under their own lock
    (tools/mini_run.sh step 0, 12 November 2026): only a job that never
    publishes may say so."""

    MARK = "# mini_run: read-only"

    def test_the_read_only_jobs(self):
        marked = sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(ROOT, "jobs", "*.sh"))
                        if self.MARK in open(p, encoding="utf-8").read().splitlines())
        self.assertEqual(marked, ["coverage", "health", "mcp-sync"])
        for job in marked:
            text = open(os.path.join(ROOT, "jobs", job + ".sh"), encoding="utf-8").read()
            for writer in ("--push", "db_state.py --pull", "raw_state.py", "store_compact",
                           "votes_intern"):
                self.assertNotIn(writer, text, "{0} must not publish or convert".format(job))

    def test_wrapper_gives_them_their_own_clone_and_queue(self):
        src = open(os.path.join(ROOT, "tools", "mini_run.sh"), encoding="utf-8").read()
        zero = src[src.index("# 0. READ-ONLY jobs"):src.index("# 1. The lock")]
        self.assertIn('CLONE="$RUNNER/readonly"', zero)
        self.assertIn('LOCK="$RUNNER/locks/state$LOCK_SUFFIX"', zero)
        self.assertIn('QUEUE="$RUNNER/locks/queue${LOCK_SUFFIX:-}"', src)
        # Step 0 decides before the lock is taken.
        self.assertLess(src.index("# 0. READ-ONLY jobs"), src.index('STAGE=lock'))


class DeployStepTimesTests(unittest.TestCase):
    """jobs/deploy-tracker.sh times every step (12 November 2026); the timer
    keeps each step's exit code, so `|| exit 1` still stops the deploy."""

    def test_timer_keeps_exit_codes_and_lists_steps(self):
        import subprocess
        import tempfile
        src = open(os.path.join(ROOT, "jobs", "deploy-tracker.sh"), encoding="utf-8").read()
        funcs = src[src.index("STEP_TIMES="):src.index("\n}\n", src.index("slowest() {")) + 3]
        with tempfile.TemporaryDirectory() as d:
            script = os.path.join(d, "s.sh")
            with open(script, "w", encoding="utf-8") as h:
                h.write(funcs + '\nt true\nt bash -c "exit 3"\necho "rc=$?"\n'
                        't false || echo stopped\nslowest\n')
            out = subprocess.run(["bash", script], capture_output=True, text=True).stdout
        self.assertIn("rc=3", out)
        self.assertIn("stopped", out)
        self.assertIn("[time]", out)
        self.assertIn("slowest steps so far (of 3", out)

    def test_timer_never_logs_the_token(self):
        import subprocess
        import tempfile
        src = open(os.path.join(ROOT, "jobs", "deploy-tracker.sh"), encoding="utf-8").read()
        start = src.index("STEP_TIMES=")
        funcs = src[start:src.index("\n}\n", src.index("slowest() {")) + 3]
        with tempfile.TemporaryDirectory() as d:
            script = os.path.join(d, "s.sh")
            with open(script, "w", encoding="utf-8") as h:
                h.write(funcs + '\nVERCEL_TOKEN=s3cr3tvalue\n'
                        't true deploy --token "$VERCEL_TOKEN" --yes\n'
                        't true --token=s3cr3tvalue\n'
                        't true "x$VERCEL_TOKEN"\nslowest\n')
            out = subprocess.run(["bash", script], capture_output=True, text=True).stdout
        self.assertNotIn("s3cr3t", out)
        self.assertIn("--token *** --yes", out)
        self.assertIn("true ***", out)

    def test_every_step_is_timed(self):
        src = open(os.path.join(ROOT, "jobs", "deploy-tracker.sh"), encoding="utf-8").read()
        bare = [ln for ln in src.splitlines()
                if re.match(r"^(python3 (tools/|-c |-m )|npx --yes \S+ deploy )", ln)]
        self.assertEqual(bare, [])


class RawPushNeverSkipsStoreTests(unittest.TestCase):
    """11 November 2026: hu-weekly's raw push failed (a folder over the release
    ceiling) and, under set -e, its store push never ran, so its whole run was
    left unpublished. A failed raw push must not stop the store push."""

    def test_no_bare_raw_push_before_the_store_push_under_set_e(self):
        bad = []
        for path in glob.glob(os.path.join(ROOT, "jobs", "*.sh")):
            lines = open(path, encoding="utf-8").read().splitlines()
            if not any(re.match(r"\s*set -e", ln) for ln in lines):
                continue
            for i, ln in enumerate(lines[:-1]):
                if (re.match(r"^\s*python3 tools/raw_state\.py --push\s*$", ln)
                        and "tools/db_state.py --push" in lines[i + 1]):
                    bad.append("{0}:{1}".format(os.path.basename(path), i + 1))
        self.assertEqual(bad, [])


class DeployRawPushTests(unittest.TestCase):
    """The deploy publishes the raw archive only when its build wrote raw files
    (19 November 2026: it re-sent four unchanged day folders, about 1 GB, every run)."""

    def _run(self, write):
        import subprocess
        import tempfile
        src = open(os.path.join(ROOT, "jobs", "deploy-tracker.sh"), encoding="utf-8").read()
        mark = src[src.index('RAW_MARK="$WORK/raw-pulled"'):src.index("\n", src.index('touch "$RAW_MARK"')) + 1]
        start = src.index('RAW_NEW="$(find data/raw')
        push = src[start:src.index("\nfi\n", start) + 4]
        push = push.replace('t python3 tools/raw_state.py --push --only "$RAW_NEW" || exit 1',
                            'echo PUSHED "$RAW_NEW"')
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "data", "raw", "2099-01-01"))
            old = os.path.join(d, "data", "raw", "2099-01-01", "old.json.gz")
            open(old, "w").close()
            os.utime(old, (1, 1))
            script = os.path.join(d, "s.sh")
            body = 'WORK="{0}"\ncd "{0}"\n{1}sleep 1\n{2}{3}'.format(
                d, mark, "touch data/raw/2099-01-01/new.json.gz\n" if write else "", push)
            with open(script, "w", encoding="utf-8") as h:
                h.write(body)
            return subprocess.run(["bash", script], capture_output=True, text=True).stdout

    def test_no_raw_files_written_no_push(self):
        out = self._run(False)
        self.assertNotIn("PUSHED", out)
        self.assertIn("nothing to publish", out)

    def test_a_raw_file_written_is_pushed(self):
        self.assertIn("PUSHED", self._run(True))

    def test_only_the_written_folder_is_named(self):
        # 20 November 2026: one new file sent five day folders whole.
        self.assertIn("PUSHED 2099-01-01\n", self._run(True))
