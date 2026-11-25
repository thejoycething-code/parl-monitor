"""Running concurrently on the Mini, inside the one-writer rule (23 October
2026: Chris, "expedite ... running concurrently on the Mini").

  * the parallel history backfill (src/backfill_pool.py): plan lists,
    site-disjoint scheduling, the live pool with fake plans, WAL and the
    store put back for publishing;
  * SQLite under concurrent writers (src/db.connect busy wait);
  * the job-wide request counts under a file lock (src/http.Pacing);
  * the judge's queue cut into disjoint sessions (src/session_queue.split_queue)
    and tools/session_judge.sh with JUDGE_WORKERS=2 and a fake claude.
"""

import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src import backfill_pool as bp  # noqa: E402
from src import db, history_backfill as hb, history_plans, http  # noqa: E402
from src import session_queue as sq  # noqa: E402


def plan(cc, kind, hosts=(), status="ready"):
    return hb.Plan(cc=cc, kind=kind, status=status, source="test", hosts=tuple(hosts))


class PlanListTests(unittest.TestCase):
    def setUp(self):
        self.plans = {("nl", "votes"): plan("nl", "votes", ["gegevensmagazijn.tweedekamer.nl"]),
                      ("pl", "votes"): plan("pl", "votes", ["api.sejm.gov.pl"]),
                      ("uk", "questions"): plan("uk", "questions", ["x.parliament.uk"]),
                      ("ca", "votes"): plan("ca", "votes", status="blocked")}

    def test_spaces_commas_order_and_duplicates(self):
        got = bp.parse_plans(" nl:votes, PL:votes  uk:questions nl:votes ", self.plans)
        self.assertEqual(got, [("nl", "votes"), ("pl", "votes"), ("uk", "questions")])

    def test_bad_entries_are_all_named(self):
        with self.assertRaises(bp.PlanListError) as cm:
            bp.parse_plans("nl:votes xx:votes nl ca:votes", self.plans)
        msg = str(cm.exception)
        self.assertIn("xx:votes: no such plan", msg)
        self.assertIn("nl: not cc:kind", msg)
        self.assertIn("ca:votes: blocked, not ready", msg)

    def test_empty_is_refused(self):
        with self.assertRaises(bp.PlanListError):
            bp.parse_plans("  ", self.plans)

    def test_every_ready_plan_parses(self):
        plans = history_plans.all_plans()
        ready = [k for k, v in plans.items() if v.status == "ready"]
        text = " ".join("{0}:{1}".format(*k) for k in ready)
        self.assertEqual(sorted(bp.parse_plans(text, plans)), sorted(ready))


class SiteTests(unittest.TestCase):
    def test_sites(self):
        self.assertEqual(bp.site("dati.camera.it"), "camera.it")
        self.assertEqual(bp.site("www.camera.it"), "camera.it")
        self.assertEqual(bp.site("bills-api.parliament.uk"), "parliament.uk")
        self.assertEqual(bp.site("data.niassembly.gov.uk"), "niassembly.gov.uk")
        self.assertEqual(bp.site("dadosabertos.camara.leg.br"), "camara.leg.br")
        self.assertEqual(bp.site("legis.senado.leg.br"), "senado.leg.br")
        self.assertEqual(bp.site("www.parlament.gv.at"), "parlament.gv.at")

    def test_a_plan_without_hosts_is_its_country(self):
        self.assertEqual(bp.plan_sites(plan("es", "secondary")), frozenset(["cc:es"]))

    def test_one_institution_one_site(self):
        p = plan("it", "questions", ["dati.camera.it", "www.camera.it"])
        self.assertEqual(bp.plan_sites(p), frozenset(["camera.it"]))


class ScheduleTests(unittest.TestCase):
    def test_never_two_plans_on_one_site_at_once(self):
        plans = history_plans.all_plans()
        keys = sorted(k for k, v in plans.items() if v.status == "ready")
        items = [(k, bp.plan_sites(plans[k]), 1 + (i % 3)) for i, k in enumerate(keys)]
        cost = {k: c for k, _, c in items}
        sites = {k: s for k, s, _ in items}
        got = bp.schedule(items, 4)
        self.assertEqual(sorted(k for _, k in got), keys)          # every plan, once
        spans = [(t, t + cost[k], k) for t, k in got]
        for a in spans:
            at_once = [b for b in spans if b[0] <= a[0] < b[1]]
            self.assertLessEqual(len(at_once), 4)
            for b in at_once:
                if b[2] != a[2]:
                    self.assertFalse(sites[a[2]] & sites[b[2]], (a, b))

    def test_a_later_plan_overtakes_a_blocked_one(self):
        items = [(("uk", "votes"), frozenset(["parliament.uk"]), 2),
                 (("uk", "bills"), frozenset(["parliament.uk"]), 1),
                 (("nl", "votes"), frozenset(["tweedekamer.nl"]), 1)]
        got = bp.schedule(items, 4)
        self.assertEqual(got, [(0, ("uk", "votes")), (0, ("nl", "votes")), (2, ("uk", "bills"))])

    def test_workers_cap(self):
        items = [((str(i), "votes"), frozenset([str(i)]), 1) for i in range(6)]
        starts = [t for t, _ in bp.schedule(items, 2)]
        self.assertEqual(starts, [0, 0, 1, 1, 2, 2])


FAKE_PLAN = r'''
import json, os, sys, time
argv = sys.argv[1:]
cc, kind = argv[argv.index("--country") + 1], argv[argv.index("--kind") + 1]
log = os.environ["FAKE_POOL_LOG"]
with open(log, "a") as fh:
    fh.write(json.dumps(["start", cc, kind, time.time()]) + "\n")
print("working on", cc, kind)
time.sleep(float(os.environ.get("FAKE_SLEEP", "0.4")))
with open(log, "a") as fh:
    fh.write(json.dumps(["end", cc, kind, time.time()]) + "\n")
print(cc, kind, ": done back to its earliest period")
sys.exit(3 if cc == "gap" else 0)
'''


class PoolTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "store.db")
        conn = sqlite3.connect(self.db)
        conn.execute("CREATE TABLE t (x)")
        conn.commit()
        conn.close()
        self.fake = os.path.join(self.tmp.name, "fake_plan.py")
        with open(self.fake, "w") as fh:
            fh.write(FAKE_PLAN)
        self.log = os.path.join(self.tmp.name, "pool.log")
        os.environ["FAKE_POOL_LOG"] = self.log
        self.plans = {("a", "votes"): plan("a", "votes", ["x.site-a.org"]),
                      ("a", "bills"): plan("a", "bills", ["y.site-a.org"]),
                      ("b", "votes"): plan("b", "votes", ["site-b.org"]),
                      ("gap", "votes"): plan("gap", "votes", ["site-c.org"])}

    def tearDown(self):
        os.environ.pop("FAKE_POOL_LOG", None)
        self.tmp.cleanup()

    def popen(self, argv, **kw):
        self.envs.append(kw.get("env") or {})
        return subprocess.Popen([sys.executable, self.fake] + argv[2:], **kw)

    def run_pool(self, keys, workers=4, minutes=5):
        self.envs, out = [], []
        rc = bp.run_pool(keys, self.plans, self.db, "2010-01-01", minutes, workers=workers,
                         log=out.append, popen=self.popen, min_left_s=0)
        return rc, out

    def test_side_by_side_but_never_on_one_site(self):
        keys = [("a", "votes"), ("a", "bills"), ("b", "votes")]
        rc, out = self.run_pool(keys)
        self.assertEqual(rc, 0, "\n".join(out))
        ev = [json.loads(l) for l in open(self.log)]
        span = {}
        for what, cc, kind, t in ev:
            span.setdefault((cc, kind), {})[what] = t
        a, a2, b = span[("a", "votes")], span[("a", "bills")], span[("b", "votes")]
        self.assertGreaterEqual(a2["start"], a["end"])            # one site: one after another
        self.assertLess(b["start"], a["end"])                     # another site: at once
        self.assertTrue(any(l.startswith("[a:votes] working on a votes") for l in out))
        self.assertIn("history backfill pool summary:", out)
        # the job-wide counts and the long busy wait reach every plan
        self.assertTrue(all(e.get("HB_SHARED_COUNTS") and e.get("PM_SQLITE_BUSY_MS") == str(bp.BUSY_MS)
                            for e in self.envs))
        self.assertEqual(len({e["HB_SHARED_COUNTS"] for e in self.envs}), 1)

    def test_a_plan_with_gaps_makes_the_job_exit_3_and_the_store_is_one_file_again(self):
        rc, out = self.run_pool([("b", "votes"), ("gap", "votes")], workers=2)
        self.assertEqual(rc, 3)
        self.assertTrue(any("gap:votes  exit 3" in l for l in out))
        self.assertIn("history backfill pool: store journal back to delete", out)
        conn = sqlite3.connect(self.db)
        self.assertEqual(conn.execute("PRAGMA journal_mode").fetchone()[0], "delete")
        conn.close()
        self.assertFalse(os.path.exists(self.db + "-wal"))

    def test_partial_failed_and_clean_are_told_apart(self):
        # 22 November 2026: a partial night counts as ok; a failed plan does not.
        def results(*rcs):
            return {("p{0}".format(i), "votes"): (rc, "", 60) for i, rc in enumerate(rcs)}
        keys = lambda r: sorted(r)                                  # noqa: E731
        quiet = lambda *a: None                                     # noqa: E731
        r = results(0, 0)
        self.assertEqual(bp.summarise(keys(r), r, [], quiet), 0)
        r = results(0, 3)
        self.assertEqual(bp.summarise(keys(r), r, [], quiet), 3)
        r = results(3, 1)
        self.assertEqual(bp.summarise(keys(r), r, [], quiet), 2)
        r = results(0, -15)                                        # stopped at the clock
        self.assertEqual(bp.summarise(keys(r), r, [], quiet, stopped={("p1", "votes")}), 3)
        self.assertEqual(bp.summarise(keys(r), r, [], quiet), 2)   # killed by anything else
        r = results(1, 1)
        self.assertEqual(bp.summarise(keys(r), r, [], quiet), 1)

    def test_the_job_counts_a_partial_night_as_ok(self):
        job = open(os.path.join(ROOT, "jobs", "history-backfill.sh"), encoding="utf-8").read()
        mapping = job.index('if [ "$rc" = "3" ]; then')
        self.assertIn("rc=0", job[mapping:mapping + 300])
        self.assertLess(mapping, job.index("raw_state.py --push"))   # a failed publish still fails

    def test_the_clock_is_the_whole_jobs(self):
        self.envs, out = [], []
        rc = bp.run_pool([("a", "votes"), ("a", "bills")], self.plans, self.db, "2010-01-01",
                         0.5 / 60, workers=4, log=out.append, popen=self.popen, min_left_s=0.3)
        self.assertEqual(rc, 0)
        self.assertTrue(any("a:bills  not started" in l for l in out), "\n".join(out))


class SqliteBusyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "store.db")
        conn = sqlite3.connect(self.db)
        conn.execute("CREATE TABLE t (x)")
        conn.commit()
        conn.close()

    def tearDown(self):
        os.environ.pop("PM_SQLITE_BUSY_MS", None)
        self.tmp.cleanup()

    def test_busy_wait_from_the_environment(self):
        os.environ["PM_SQLITE_BUSY_MS"] = "4321"
        conn = db.connect(self.db)
        self.assertEqual(conn.execute("PRAGMA busy_timeout").fetchone()[0], 4321)
        conn.close()
        os.environ["PM_SQLITE_BUSY_MS"] = "nonsense"
        conn = db.connect(self.db)
        self.assertEqual(conn.execute("PRAGMA busy_timeout").fetchone()[0], 120000)
        conn.close()

    def test_a_second_writer_waits_for_the_first_in_wal(self):
        self.assertEqual(bp.store_to_wal(self.db), "wal")
        holder = db.connect(self.db)
        holder.execute("BEGIN IMMEDIATE")
        holder.execute("INSERT INTO t VALUES (1)")
        reader = db.connect(self.db)
        self.assertEqual(reader.execute("SELECT COUNT(*) FROM t").fetchone()[0], 0)  # never blocked
        done = []

        def write():
            c = db.connect(self.db)
            c.execute("INSERT INTO t VALUES (2)")
            c.commit()
            c.close()
            done.append(time.time())

        th = threading.Thread(target=write)
        t0 = time.time()
        th.start()
        time.sleep(0.5)
        self.assertEqual(done, [])                                # waiting, not failed
        holder.commit()
        th.join(10)
        self.assertEqual(len(done), 1)
        self.assertGreaterEqual(done[0] - t0, 0.4)
        holder.close()
        reader.close()
        self.assertEqual(bp.store_back(self.db), "delete")
        conn = sqlite3.connect(self.db)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM t").fetchone()[0], 2)
        conn.close()

    def test_a_short_wait_fails_loudly(self):
        bp.store_to_wal(self.db)
        holder = db.connect(self.db)
        holder.execute("BEGIN IMMEDIATE")
        os.environ["PM_SQLITE_BUSY_MS"] = "1000"
        c = db.connect(self.db)
        with self.assertRaises(sqlite3.OperationalError):
            c.execute("INSERT INTO t VALUES (3)")
        c.close()
        holder.rollback()
        holder.close()


COUNTER = r'''
import sys
sys.path.insert(0, sys.argv[1])
from src import http
p = http.Pacing({"PM_HOST_COUNTS": sys.argv[2], "PM_PACE_FLOOR": "0"})
for _ in range(int(sys.argv[3])):
    p.add(sys.argv[4])
'''


class SharedCountTests(unittest.TestCase):
    def test_concurrent_processes_lose_no_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            counts = os.path.join(tmp, "counts.json")
            with open(counts, "w") as fh:
                fh.write("{}")
            procs = [subprocess.Popen([sys.executable, "-c", COUNTER, ROOT, counts, "60", h])
                     for h in ("a.org", "b.org", "a.org", "c.org")]
            for p in procs:
                self.assertEqual(p.wait(60), 0)
            with open(counts) as fh:
                self.assertEqual(json.load(fh), {"a.org": 120, "b.org": 60, "c.org": 60})


QUEUE = """# vote-verdicts session queue
rubric line
another

### item: fr:1
WITH_US:
WHY:

### item: fr:2+1@abc
- members: fr:2, fr:3
WITH_US:

### item: pl:7
WITH_US:
### item: de:9
WITH_US:
"""


class SplitTests(unittest.TestCase):
    def items(self, text):
        return [l for l in text.splitlines() if l.startswith("### item: ")]

    def test_disjoint_cover_with_the_header_on_each(self):
        header = QUEUE.split("### item:")[0]
        for n in (2, 3, 4, 9):
            parts = sq.split_queue(QUEUE, n)
            self.assertEqual(len(parts), min(n, 4))
            got = [i for p in parts for i in self.items(p)]
            self.assertEqual(got, self.items(QUEUE))                  # each once, in order
            for p in parts:
                self.assertTrue(p.startswith(header))
        two = sq.split_queue(QUEUE, 2)
        self.assertIn("- members: fr:2, fr:3", two[0])                # a block stays whole
        self.assertEqual(self.items(two[1]), ["### item: pl:7", "### item: de:9"])

    def test_one_worker_is_the_file_unchanged(self):
        self.assertEqual(sq.split_queue(QUEUE, 1), [QUEUE])
        self.assertEqual(sq.split_queue("# header only\n", 3), ["# header only\n"])

    def test_files_one_folder_each(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "all.md")
            with open(src, "w") as fh:
                fh.write(QUEUE)
            out = subprocess.run([sys.executable, os.path.join(ROOT, "src", "session_queue.py"),
                                  "split", src, "3", os.path.join(tmp, "w")],
                                 capture_output=True, text=True, check=True).stdout.split()
            self.assertEqual(out, [os.path.join(tmp, "w", str(k)) for k in (1, 2, 3)])
            self.assertEqual(sorted(os.listdir(out[0])), ["queue.md"])


import test_prov_session_judge as tpsj  # noqa: E402


class ParallelJudgeTests(tpsj.RunnerTests):
    """tools/session_judge.sh with JUDGE_WORKERS=2: the same scores as one
    session at a time, never the API key, each session alone in its folder."""

    def run_judge(self, path_dirs=None, max_items="100", chunk="1", workers="2"):
        env = dict(os.environ, FAKE_LOG=self.log, ANTHROPIC_API_KEY="sk-must-not-leak",
                   JUDGE_WORKERS=workers,
                   PATH=":".join(path_dirs or [self.bin, os.path.dirname(sys.executable),
                                               "/usr/bin", "/bin"]))
        return subprocess.run(
            ["bash", os.path.join(ROOT, "tools", "session_judge.sh"), "tools/prov_triage.py",
             max_items, chunk, "--db", self.db, "--date", tpsj.tpm.TODAY],
            cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)

    def test_scores_round_by_round_within_the_cap(self):
        self.claude()
        p = self.run_judge(max_items="2", chunk="1")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(len(self.scores()), 2)
        self.assertIn("round 1, session 2: 1 item(s) to claude", p.stdout)
        self.assertNotIn("round 2:", p.stdout)                     # two sessions, one round
        self.assertIn("session judge: 2 item(s) scored this run", p.stdout)
        self.assertNotIn("ANTHROPIC_API_KEY", open(self.log + ".env", encoding="utf-8").read())
        self.assertEqual(open(self.log + ".ls", encoding="utf-8").read().split(), ["queue.md"])

    def test_the_whole_queue_matches_one_at_a_time(self):
        self.claude()
        p = self.run_judge(max_items="100", chunk="2", workers="3")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        par = sorted(self.scores())
        self.assertTrue(par)
        conn = sqlite3.connect(self.db)
        conn.execute("DELETE FROM prov_scores")
        conn.commit()
        conn.close()
        p = self.run_judge(max_items="100", chunk="2", workers="1")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(sorted(self.scores()), par)

    def test_bad_workers_is_refused(self):
        self.claude()
        p = self.run_judge(workers="0")
        self.assertEqual(p.returncode, 2)


class JobScriptTests(unittest.TestCase):
    def test_the_job_takes_hb_plans_and_publishes_once(self):
        job = open(os.path.join(ROOT, "jobs", "history-backfill.sh"), encoding="utf-8").read()
        self.assertIn('--plans "$HB_PLANS" --workers "${HB_WORKERS:-4}"', job)
        self.assertEqual(job.count("db_state.py --push"), 1)

    def test_dry_run_lists_waves(self):
        p = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "history_backfill.py"),
                            "--plans", "nl:votes nl:questions pl:votes", "--workers", "4",
                            "--dry-run"], capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("wave 1: nl:votes", p.stdout)
        self.assertIn("wave 1: pl:votes", p.stdout)
        self.assertIn("wave 2: nl:questions", p.stdout)


if __name__ == "__main__":
    unittest.main()
