"""tools/collect_stage.py: collect in a lane's copy, save into the writers' clone.

Two temporary git clones stand in for a collect lane and the writers' clone:
the lane begins capture, a "job" writes store rows, raw files and repo files,
the stage is kept, the writers' store moves on meanwhile, and the save puts
both sides' work together. Also tools/mini_run.sh step 0c's wiring.
"""

import importlib.util
import json
import os
import shutil
import sqlite3
import subprocess
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASH = "/bin/bash" if os.path.exists("/bin/bash") else shutil.which("bash")


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "collect_stage_t", os.path.join(ROOT, "tools", "collect_stage.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def git(cwd, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd,
                          check=True, capture_output=True, text=True).stdout


class Clone:
    def __init__(self, path):
        self.path = path
        self.db = os.path.join(path, "data", "parl-monitor.db")
        self.raw = os.path.join(path, "data", "raw")


class RoundTripTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        origin = os.path.join(self.tmp, "origin")
        os.makedirs(os.path.join(origin, "data", "briefs"))
        os.makedirs(os.path.join(origin, "jobs"))
        with open(os.path.join(origin, ".gitignore"), "w") as h:
            h.write("data/raw/\ndata/parl-monitor.db\ndata/.collect-began\n")
        with open(os.path.join(origin, "data", "briefs", "br.json"), "w") as h:
            h.write("{}\n")
        with open(os.path.join(origin, "jobs", "br-weekly.sh"), "w") as h:
            h.write('export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Brazil weekly}"\n')
        git(origin, "init", "-q")
        git(origin, "add", "-A")
        git(origin, "commit", "-q", "-m", "base")
        self.lane = Clone(os.path.join(self.tmp, "lane"))
        self.writers = Clone(os.path.join(self.tmp, "writers"))
        for c in (self.lane, self.writers):
            git(self.tmp, "clone", "-q", origin, c.path)
        pub = os.path.join(self.tmp, "pub.db")
        conn = sqlite3.connect(pub)
        conn.executescript("""
            CREATE TABLE br_speeches (speech_id TEXT PRIMARY KEY, text TEXT);
            CREATE TABLE source_runs (source TEXT PRIMARY KEY, last_run TEXT, run_id TEXT);
            INSERT INTO br_speeches VALUES ('old', 'x');
        """)
        conn.commit()
        conn.close()
        for c in (self.lane, self.writers):
            shutil.copy(pub, c.db)
        os.makedirs(os.path.join(self.lane.raw, "2026-11-01", "br"))
        old = os.path.join(self.lane.raw, "2026-11-01", "br", "pulled.json")
        with open(old, "w") as h:
            h.write("{}")
        os.utime(old, (time.time() - 3600, time.time() - 3600))
        self.stage_dir = os.path.join(self.tmp, "stage")
        self.out = []

    def tool(self, clone):
        mod = load_tool()
        mod.ROOT = clone.path
        mod.DB = clone.db
        mod.SIDECAR = clone.db + ".json"
        mod.RAW = clone.raw
        mod.MARK = os.path.join(clone.path, "data", ".collect-began")
        return mod

    def collect(self, rows=(("s1", "oi"),)):
        lane = self.tool(self.lane)
        self.assertEqual(lane.begin(log=self.out.append), 0)
        conn = sqlite3.connect(self.lane.db)
        conn.executemany("INSERT INTO br_speeches VALUES (?,?)", rows)
        conn.execute("INSERT OR REPLACE INTO source_runs VALUES ('Brazil weekly', '2026-11-14', NULL)")
        conn.commit()
        conn.close()
        os.makedirs(os.path.join(self.lane.raw, "2026-11-14", "br"), exist_ok=True)
        with open(os.path.join(self.lane.raw, "2026-11-14", "br", "list.xml"), "w") as h:
            h.write("<x/>")
        with open(os.path.join(self.lane.path, "data", "briefs", "br.json"), "w") as h:
            h.write('{"sent": 1}\n')
        with open(os.path.join(self.lane.path, "data", "briefs", "new.json"), "w") as h:
            h.write("{}\n")
        return lane.stage("br-weekly", 0, self.stage_dir, log=self.out.append)

    def test_a_round_trip_keeps_both_sides(self):
        self.assertEqual(self.collect(), 0)
        rec = [json.load(open(os.path.join(self.stage_dir, n)))
               for n in os.listdir(self.stage_dir) if n.endswith(".json")][0]
        self.assertEqual(rec["raw"], ["2026-11-14/br/list.xml"])  # not the pulled file
        self.assertEqual(rec["files"], ["data/briefs/br.json", "data/briefs/new.json"])
        self.assertEqual(rec["workflow"], "Brazil weekly")
        # Another writer published meanwhile.
        conn = sqlite3.connect(self.writers.db)
        conn.execute("INSERT INTO br_speeches VALUES ('w1', 'theirs')")
        conn.commit()
        conn.close()
        writers = self.tool(self.writers)
        self.assertEqual(writers.save(self.stage_dir, log=self.out.append), 0)
        conn = sqlite3.connect(self.writers.db)
        self.assertEqual(sorted(r[0] for r in conn.execute("SELECT speech_id FROM br_speeches")),
                         ["old", "s1", "w1"])
        self.assertEqual(conn.execute("SELECT source FROM source_runs").fetchall(),
                         [("Brazil weekly",)])
        self.assertFalse(conn.execute("SELECT 1 FROM sqlite_master WHERE name LIKE '\\_delta\\_%' "
                                      "ESCAPE '\\' AND name != '_delta_applied'").fetchall())
        conn.close()
        self.assertTrue(os.path.exists(os.path.join(self.writers.raw, "2026-11-14", "br", "list.xml")))
        self.assertEqual(open(os.path.join(self.writers.path, "data", "briefs", "br.json")).read(),
                         '{"sent": 1}\n')
        self.assertEqual(open(os.path.join(self.stage_dir, ".workflow")).read().strip(),
                         "Brazil weekly")
        # What the merge wrote, for the publish (only those shards export).
        names = json.load(open(os.path.join(self.stage_dir, ".tables")))
        self.assertTrue({"br_speeches", "source_runs", "_delta_applied"} <= set(names), names)
        # And the raw folders it wrote into: all the publish looks at.
        raw_folders = os.path.join(self.stage_dir, ".raw-folders")
        self.assertEqual(open(raw_folders).read(), "2026-11-14")
        # Saving twice (a publish that failed, then a retry) changes nothing.
        self.assertEqual(writers.save(self.stage_dir, log=self.out.append), 0)
        self.assertEqual(open(raw_folders).read(), "2026-11-14")
        conn = sqlite3.connect(self.writers.db)
        self.assertEqual(conn.execute("SELECT count(*) FROM br_speeches").fetchone()[0], 3)
        conn.close()
        self.assertEqual(json.load(open(os.path.join(self.stage_dir, ".tables"))), [])
        writers.done(self.stage_dir, log=self.out.append)
        self.assertEqual(writers.pending(self.stage_dir), [])
        self.assertEqual(writers.save(self.stage_dir, log=self.out.append), 4)

    def heartbeat(self, day):
        conn = sqlite3.connect(self.writers.db)
        conn.execute("INSERT OR REPLACE INTO source_runs VALUES ('Brazil weekly', ?, NULL)", (day,))
        conn.commit()
        conn.close()

    def test_bookkeeping_only_is_not_merged_or_published(self):
        """16 December 2026: no publish when a sweep finds nothing new."""
        import datetime
        self.heartbeat(datetime.date.today().isoformat())
        self.assertEqual(self.collect(rows=()), 0)          # only the heartbeat moved
        writers = self.tool(self.writers)
        before = open(self.writers.db, "rb").read()
        self.assertEqual(writers.save(self.stage_dir, log=self.out.append), 0)
        self.assertEqual(open(self.writers.db, "rb").read(), before)
        self.assertTrue(os.path.exists(os.path.join(self.stage_dir, ".noop")))
        self.assertTrue(any("nothing new since the last publish" in l for l in self.out))
        # its raw file is in place for the next publish of that folder
        self.assertTrue(os.path.exists(os.path.join(self.writers.raw, "2026-11-14", "br", "list.xml")))

    def test_new_rows_or_a_stale_heartbeat_are_merged(self):
        self.heartbeat("2026-01-01")                         # stale: publish to refresh it
        self.assertEqual(self.collect(rows=()), 0)
        writers = self.tool(self.writers)
        self.assertEqual(writers.save(self.stage_dir, log=self.out.append), 0)
        self.assertFalse(os.path.exists(os.path.join(self.stage_dir, ".noop")))
        self.assertEqual(writers.news(["source_runs", "gaps", "br_agenda_runs#br", "_delta_applied",
                                       "amendment_text_tries#br"]), [])
        self.assertEqual(writers.news(["br_speeches", "source_runs"]), ["br_speeches"])

    def test_a_raw_file_already_placed_is_not_copied_again(self):
        self.assertEqual(self.collect(), 0)
        writers = self.tool(self.writers)
        copied, real = [], writers.clone_copy
        writers.clone_copy = lambda src, dest: (copied.append(dest), real(src, dest))
        raw = os.path.join(self.writers.raw, "2026-11-14", "br", "list.xml")
        self.assertEqual(writers.save(self.stage_dir, log=self.out.append), 0)
        self.assertEqual(copied.count(raw), 1)
        self.assertEqual(writers.save(self.stage_dir, log=self.out.append), 0)
        self.assertEqual(copied.count(raw), 1)
        # A different file there is still replaced by the one collected.
        with open(raw, "w") as h:
            h.write("<other/>")
        self.assertEqual(writers.save(self.stage_dir, log=self.out.append), 0)
        self.assertEqual(open(raw).read(), "<x/>")

    def test_nothing_changed_stages_nothing(self):
        lane = self.tool(self.lane)
        lane.begin(log=self.out.append)
        self.assertEqual(lane.stage("br-weekly", 0, self.stage_dir, log=self.out.append), 4)
        self.assertEqual(lane.pending(self.stage_dir), [])

    def test_an_unfinished_stage_is_never_applied(self):
        self.assertEqual(self.collect(), 0)
        for n in os.listdir(self.stage_dir):
            if n.endswith(".json"):
                os.remove(os.path.join(self.stage_dir, n))
        self.assertEqual(self.tool(self.writers).save(self.stage_dir, log=self.out.append), 4)

    def test_the_lane_copy_is_never_published(self):
        lane = self.tool(self.lane)
        lane.begin(log=self.out.append)
        spec = importlib.util.spec_from_file_location("db_state_t", os.path.join(ROOT, "tools",
                                                                                "db_state.py"))
        db_state = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(db_state)
        self.assertTrue(db_state.has_capture(self.lane.db))
        self.assertFalse(db_state.has_capture(self.writers.db))


class CommitDirsTests(unittest.TestCase):
    """22 November 2026: "# mini_run: commit editions profiles briefs reviews"
    was read as ONE folder, so no lane job's editions, profiles, briefs or
    reviews were saved from 14 November. Split as tools/mini_run.sh does."""

    def setUp(self):
        self.mod = load_tool()
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, True)
        os.makedirs(os.path.join(self.root, "jobs"))
        self.old_root, self.mod.ROOT = self.mod.ROOT, self.root

    def tearDown(self):
        self.mod.ROOT = self.old_root

    def dirs(self, text):
        with open(os.path.join(self.root, "jobs", "x.sh"), "w", encoding="utf-8") as h:
            h.write(text)
        return self.mod._commit_dirs("x")

    def test_several_folders_on_one_line(self):
        self.assertEqual(self.dirs("# mini_run: commit editions profiles briefs reviews\n"),
                         ["editions", "profiles", "briefs", "reviews"])

    def test_a_file_path_and_unsafe_names(self):
        self.assertEqual(self.dirs("# mini_run: commit editions reviews docs/judge-eval.md\n"
                                   "# mini_run: commit data/x ../up /abs partner_site/ni-votes.html\n"),
                         ["editions", "reviews", "docs/judge-eval.md", "partner_site/ni-votes.html"])

    def test_every_real_job_line_names_existing_folders(self):
        jobs = os.path.join(ROOT, "jobs")
        self.mod.ROOT = ROOT
        for name in sorted(os.listdir(jobs)):
            if name.endswith(".sh"):
                for d in self.mod._commit_dirs(name[:-3]):
                    self.assertNotIn(" ", d, name)


class WrapperTests(unittest.TestCase):
    def src(self):
        with open(os.path.join(ROOT, "tools", "mini_run.sh"), encoding="utf-8") as h:
            return h.read()

    def test_the_wrapper_parses(self):
        out = subprocess.run([BASH, "-n", os.path.join(ROOT, "tools", "mini_run.sh")],
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        out = subprocess.run([BASH, "-n", os.path.join(ROOT, "tools", "collect_save.sh")],
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)

    def test_collect_phase_never_publishes_or_marks_running(self):
        src = self.src()
        self.assertIn('[ "${COLLECT_PHASE:-}" != collect ]; then\n  STAGE="mark running"', src)
        block = src[src.index("# 3c. The collect phase"):src.index("# 4. Commit data/")]
        self.assertIn("python3 tools/collect_stage.py stage", block)
        self.assertIn("exit 0", block)
        self.assertIn('RUN_SCRIPT=tools/collect_save.sh', src)

    def test_a_backfill_in_its_lane_does_not_yield(self):
        src = self.src()
        block = src[src.index("# 2b. A backfill"):src.index("# 3. The job")]
        self.assertIn('[ -z "${COLLECT_PHASE:-}" ]', block)

    def test_lane_choice(self):
        """The 0c lane picker: a backfill gets a backfill lane, others the
        least busy collect lane."""
        src = self.src()
        start = src.index("        # Backfills have lanes of their own")
        end = src.index('        COLLECT_LANE="$pool-$best"')
        pick = src[start:end] + '        echo "$pool-$best"\n'
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        # Lane 1 busy (a live pid), lane 2 free.
        os.makedirs(os.path.join(tmp, "locks", "state-collect-1"))
        with open(os.path.join(tmp, "locks", "state-collect-1", "pid"), "w") as h:
            h.write(str(os.getpid()))

        def run(job, pool=""):
            script = 'RUNNER="{0}"; JOB="{1}"; MINI_LANE_POOL="{3}"\n{2}'.format(tmp, job, pick, pool)
            return subprocess.run([BASH, "-c", script], capture_output=True, text=True).stdout.strip()

        # MINI_LANE_POOL moves one run into a pool of its own (22 December 2026).
        self.assertEqual(run("uk-tribunals-backfill", "courtsgovuk"), "courtsgovuk-1")
        self.assertEqual(run("ni-weekly", "bad pool!"), "collect-2")

        self.assertEqual(run("ni-weekly"), "collect-2")
        self.assertEqual(run("history-backfill"), "backfill-1")

        # Two long drains in backfill lanes 1 and 2 (19 November 2026): a
        # third backfill takes a free lane, not a queue behind one of them.
        for i in (1, 2):
            os.makedirs(os.path.join(tmp, "locks", "state-backfill-%d" % i))
            with open(os.path.join(tmp, "locks", "state-backfill-%d" % i, "pid"), "w") as h:
                h.write(str(os.getpid()))
        self.assertEqual(run("gt-diario-backfill"), "backfill-3")

    def test_a_lane_wait_names_the_lane_and_since_when(self):
        src = self.src()
        self.assertIn('lanes="${MINI_BACKFILL_LANES:-16}"', src)
        self.assertIn('holder="$holder (lane $COLLECT_LANE${since:+, since $since})"', src)
        pause = open(os.path.join(ROOT, "tools", "mini_pause.sh")).read()
        self.assertIn('LANES_BACKFILL="${MINI_BACKFILL_LANES:-16}"', pause)

    def test_a_job_started_inside_a_phase_starts_afresh(self):
        src = self.src()
        self.assertIn('if [ "${COLLECT_FOR:-}" != "$JOB" ] || [ -n "${COLLECT_FRESH:-}" ]; then', src)


class MarkedJobsTests(unittest.TestCase):
    def test_every_marked_job_publishes_through_the_deferred_pushes(self):
        """A job collecting outside the lock must publish only through
        db_state.py / raw_state.py --push (deferred in the lane), never by
        another route the lane would run for real."""
        jobs = os.path.join(ROOT, "jobs")
        marked = [n for n in os.listdir(jobs) if n.endswith(".sh") and
                  "# mini_run: collect-outside-lock" in open(os.path.join(jobs, n)).read()]
        for name in marked:
            text = open(os.path.join(jobs, name)).read()
            self.assertNotIn("mini_run: read-only", text, name)
            self.assertNotIn("mini_run: score-outside-lock", text, name)
            self.assertNotIn("mini_run: own-lane", text, name)
            # A DM (the country edition, vote briefs) may go from a lane: its
            # once-a-day record (editions/, data/vote-briefs/) is a repo file
            # the save puts in place even when the merge refuses the store
            # change, so a re-run does not send it again (14 November 2026,
            # every weekly marked). tests/test_collect_marks.py has the rest.


if __name__ == "__main__":
    unittest.main()
