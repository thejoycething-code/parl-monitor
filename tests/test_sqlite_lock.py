"""The store's write lock under the parallel history backfill (24 October
2026: Chris, "fix the Ecuador lock issue now").

On 23 October ec:votes failed twice with "database is locked": another plan's
collector wrote inside a paced fetch loop and committed only after it, holding
SQLite's one write lock past everyone's busy wait. These tests:
  * reproduce it with two processes on one WAL store, one holding a write
    open while "fetching" (a fake opener that sleeps), and show the other
    gets through once the backfill's commit-before-fetch is on;
  * cover db.write_retry, history_backfill.record's retry and the pool's one
    automatic retry of a plan that failed on the lock;
  * statically check every collector a history plan runs for the
    hold-a-write-across-a-request pattern (src/write_hold_scan.py).
"""

import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import backfill_pool as bp  # noqa: E402
from src import db, history_backfill as hb, write_hold_scan  # noqa: E402


HOLDER = r'''
import os, sys, time
sys.path.insert(0, sys.argv[1])
from src import db
from src.http import HttpClient

store, flag = sys.argv[2], sys.argv[3]

class Reply:
    headers = None
    def read(self):
        return b"ok"

class Opener:
    def open(self, request, timeout=None):
        open(flag, "w").close()          # the other side may try now
        time.sleep(float(os.environ.get("FETCH_S", "3")))
        return Reply()

conn = db.connect(store)
conn.execute("INSERT INTO t VALUES ('collector, before the fetch')")
client = HttpClient(raw_dir=sys.argv[4], opener=Opener(), sleep=lambda s: None, throttle=0)
client.get_text("https://example.org/page", "test", "page", archive=False)
conn.execute("INSERT INTO t VALUES ('collector, after the fetch')")
conn.commit()
conn.close()
'''


class TwoProcessLockTests(unittest.TestCase):
    """A collector process writes, then 'fetches' for 3 s; meanwhile another
    process (here, the test) writes with a 0.5 s busy wait."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "store.db")
        conn = sqlite3.connect(self.db)
        conn.execute("CREATE TABLE t (x)")
        conn.commit()
        conn.close()
        bp.store_to_wal(self.db)
        self.script = os.path.join(self.tmp.name, "holder.py")
        with open(self.script, "w") as fh:
            fh.write(HOLDER)
        self.flag = os.path.join(self.tmp.name, "fetching")

    def tearDown(self):
        self.tmp.cleanup()

    def other_writer(self, commit_before_fetch):
        env = dict(os.environ, PM_SQLITE_BUSY_MS="5000", FETCH_S="3")
        env.pop("PM_COMMIT_BEFORE_FETCH", None)
        if commit_before_fetch:
            env["PM_COMMIT_BEFORE_FETCH"] = "1"
        proc = subprocess.Popen([sys.executable, self.script, ROOT, self.db, self.flag,
                                 self.tmp.name], env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True)
        try:
            for _ in range(200):
                if os.path.exists(self.flag) or proc.poll() is not None:
                    break
                time.sleep(0.05)
            self.assertTrue(os.path.exists(self.flag), proc.communicate()[0] if proc.poll() else "")
            other = sqlite3.connect(self.db, timeout=0.5)       # a short busy wait
            try:
                other.execute("INSERT INTO t VALUES ('another plan')")
                other.commit()
                outcome = "written"
            except sqlite3.OperationalError as exc:
                outcome = str(exc)
            finally:
                other.close()
        finally:
            out = proc.communicate(timeout=30)[0]
        self.assertEqual(proc.returncode, 0, out)
        return outcome

    def test_the_bug_a_write_held_across_a_fetch_locks_out_the_other_plan(self):
        self.assertEqual(self.other_writer(commit_before_fetch=False), "database is locked")

    def test_the_fix_the_write_is_committed_before_the_request_goes_out(self):
        self.assertEqual(self.other_writer(commit_before_fetch=True), "written")
        conn = sqlite3.connect(self.db)
        rows = [r[0] for r in conn.execute("SELECT x FROM t ORDER BY rowid")]
        conn.close()
        self.assertEqual(rows, ["collector, before the fetch", "another plan",
                                "collector, after the fetch"])


class ReleaseWriteLockTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "store.db")
        self.saved = os.environ.get("PM_COMMIT_BEFORE_FETCH")

    def tearDown(self):
        if self.saved is None:
            os.environ.pop("PM_COMMIT_BEFORE_FETCH", None)
        else:
            os.environ["PM_COMMIT_BEFORE_FETCH"] = self.saved
        self.tmp.cleanup()

    def test_only_this_threads_open_transactions_are_committed(self):
        os.environ["PM_COMMIT_BEFORE_FETCH"] = "1"
        conn = db.connect(self.db)
        conn.execute("CREATE TABLE IF NOT EXISTS t (x)")
        conn.commit()
        conn.execute("INSERT INTO t VALUES (1)")
        self.assertTrue(conn.in_transaction)
        seen = []
        th = threading.Thread(target=lambda: seen.append(db.release_write_lock()))
        th.start()
        th.join()
        self.assertEqual(seen, [0])                       # another thread's: left alone
        self.assertTrue(conn.in_transaction)
        self.assertGreaterEqual(db.release_write_lock(), 1)
        self.assertFalse(conn.in_transaction)
        self.assertEqual(db.release_write_lock(), 0)      # nothing open: nothing done
        conn.close()

    def test_off_by_default(self):
        os.environ.pop("PM_COMMIT_BEFORE_FETCH", None)
        conn = db.connect(self.db)
        self.assertIs(type(conn), sqlite3.Connection)
        conn.close()

    def test_the_backfill_turns_it_on_for_its_collectors(self):
        plan = hb.Plan("zz", "votes", "ready", "test", "2010", "", periods=())
        env = hb.pacing_env(plan, os.path.join(self.tmp.name, "counts.json"), base={})
        self.assertEqual(env["PM_COMMIT_BEFORE_FETCH"], "1")


class WriteRetryTests(unittest.TestCase):
    def test_retries_on_locked_then_succeeds(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE t (x)")
        calls, waits = [], []

        def fn():
            calls.append(1)
            if len(calls) < 3:
                raise sqlite3.OperationalError("database is locked")
            conn.execute("INSERT INTO t VALUES (1)")
            return "ok"

        self.assertEqual(db.write_retry(conn, fn, attempts=4, base_s=1, sleep=waits.append), "ok")
        self.assertEqual(waits, [1, 2])
        self.assertFalse(conn.in_transaction)              # committed

    def test_gives_up_after_the_attempts_and_other_errors_at_once(self):
        conn = sqlite3.connect(":memory:")

        def locked():
            raise sqlite3.OperationalError("database is locked")

        with self.assertRaises(sqlite3.OperationalError):
            db.write_retry(conn, locked, attempts=3, base_s=0, sleep=lambda s: None)
        n = []

        def broken():
            n.append(1)
            raise sqlite3.OperationalError("no such table: nope")

        with self.assertRaises(sqlite3.OperationalError):
            db.write_retry(conn, broken, attempts=5, sleep=lambda s: None)
        self.assertEqual(n, [1])

    def test_progress_record_survives_a_locked_store(self):
        conn = sqlite3.connect(":memory:")
        hb.ensure_schema(conn)

        class Flaky:
            def __init__(self, real):
                self.real, self.fails = real, 2

            def execute(self, *a):
                if self.fails:
                    self.fails -= 1
                    raise sqlite3.OperationalError("database is locked")
                return self.real.execute(*a)

            def commit(self):
                self.real.commit()

            def rollback(self):
                self.real.rollback()

        saved = hb.RECORD_BACKOFF_S
        hb.RECORD_BACKOFF_S = 0
        try:
            plan = hb.Plan("ec", "votes", "ready", "test", "2010", "", periods=())
            period = hb.Period("period-1", "2021-05-14", "", (), 0)
            hb.record(Flaky(conn), plan, period, "done", 0, 1.0, "fine")
        finally:
            hb.RECORD_BACKOFF_S = saved
        row = conn.execute("SELECT status FROM history_backfill_progress").fetchone()
        self.assertEqual(row[0], "done")


FLAKY_PLAN = r'''
import os, sys
argv = sys.argv[1:]
cc = argv[argv.index("--country") + 1]
mark = os.path.join(os.environ["FLAKY_DIR"], cc + ".tried")
if cc == "ec" and not os.path.exists(mark):
    open(mark, "w").close()
    print("sqlite3.OperationalError: database is locked")
    sys.exit(1)
if cc == "bad":
    print("sqlite3.OperationalError: database is locked")
    sys.exit(1)
print(cc, ": done back to its earliest period")
'''


class PoolLockRetryTests(unittest.TestCase):
    def test_failed_on_lock(self):
        self.assertTrue(bp.failed_on_lock(1, ["x", "sqlite3.OperationalError: database is locked"]))
        self.assertFalse(bp.failed_on_lock(0, ["database is locked"]))
        self.assertFalse(bp.failed_on_lock(1, ["HTTP 500"]))

    def test_a_plan_that_failed_on_the_lock_is_retried_once_later_in_the_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = os.path.join(tmp, "store.db")
            sqlite3.connect(store).close()
            fake = os.path.join(tmp, "flaky.py")
            with open(fake, "w") as fh:
                fh.write(FLAKY_PLAN)
            os.environ["FLAKY_DIR"] = tmp
            try:
                plans = {(cc, "votes"): hb.Plan(cc, "votes", "ready", "t", "2010", "",
                                                periods=(), hosts=(cc + ".example.org",))
                         for cc in ("ec", "bad")}
                starts, out = [], []

                def popen(argv, **kw):
                    starts.append(argv[argv.index("--country") + 1])
                    return subprocess.Popen([sys.executable, fake] + argv[2:], **kw)

                rc = bp.run_pool([("ec", "votes"), ("bad", "votes")], plans, store,
                                 "2010-01-01", 5, workers=2, log=out.append, popen=popen,
                                 min_left_s=0)
            finally:
                os.environ.pop("FLAKY_DIR", None)
        text = "\n".join(out)
        self.assertEqual(sorted(starts), ["bad", "bad", "ec", "ec"], text)   # one retry each
        self.assertIn("ec:votes  exit 0", text)                             # the retry won
        self.assertIn("bad:votes  exit 1", text)                            # only one retry
        self.assertEqual(rc, 2)          # a plan that still failed after its retry (#816: 2, not 3)
        self.assertIn("queued again for one retry", text)


def plan_collectors():
    src = open(os.path.join(ROOT, "src", "history_plans.py"), encoding="utf-8").read()
    names = set(re.findall(r"tools/([a-z_0-9]+\.py)", src))
    names |= set(re.findall(r'(?:terms|years)\(\s*"([a-z_0-9]+\.py)"', src))
    return sorted(n for n in names if os.path.exists(os.path.join(ROOT, "tools", n)))


class StaticHoldTests(unittest.TestCase):
    BAD = '''
def pull(conn, client, ids):
    for i in ids:
        reply = client.get_json(URL.format(i), "f", i)
        conn.execute("INSERT INTO t VALUES (?)", (reply,))
    conn.commit()
'''
    GOOD = '''
def pull(conn, client, ids):
    for i in ids:
        reply = client.get_json(URL.format(i), "f", i)
        conn.execute("INSERT INTO t VALUES (?)", (reply,))
        conn.commit()
'''

    def test_the_scanner_sees_the_pattern(self):
        self.assertEqual(write_hold_scan.scan_source(self.BAD), [("pull", 3)])
        self.assertEqual(write_hold_scan.scan_source(self.GOOD), [])

    def test_the_lock_holders_of_23_october_are_fixed(self):
        for name in ("eu_pqs.py", "eu_committees.py", "es_history.py", "ec_rollcalls.py",
                     "de_speeches.py", "fr_chamber.py"):
            self.assertEqual(write_hold_scan.scan_file(os.path.join(ROOT, "tools", name)), [],
                             name)

    def test_no_history_plan_collector_holds_a_write_across_a_request(self):
        names = plan_collectors()
        self.assertGreater(len(names), 40)
        flagged = {n: write_hold_scan.scan_file(os.path.join(ROOT, "tools", n)) for n in names}
        flagged = {n: f for n, f in flagged.items() if f}
        self.assertEqual(flagged, {}, "commit per item before the next request")


if __name__ == "__main__":
    unittest.main()
