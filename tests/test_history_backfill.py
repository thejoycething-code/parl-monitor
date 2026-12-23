"""The history backfill to 2010 (23 October 2026: Chris, "backfill everyone
back to 2010" ... "I mean votes and everything we record"): the pacing every
collector's requests pass through (src/http.Pacing), the resumable period
runner (src/history_backfill.py), the plans (src/history_plans.py) and the
store inventory (src/history_inventory.py). No network: scripted openers and
a scripted runner."""

import datetime
import io
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stdout
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import http, history_backfill as hb, history_inventory, history_plans  # noqa: E402


class Body:
    def __init__(self, body=b"ok"):
        self.body = body

    def read(self):
        return self.body

    def close(self):
        pass


class Opener:
    def __init__(self, answers=None):
        self.answers = answers or {}
        self.sent = []

    def open(self, request, timeout=None):
        url = request.full_url
        self.sent.append(url)
        queue = self.answers.get(url.split("/")[2], [b"ok"])
        got = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(got, int):
            raise urllib.error.HTTPError(url, got, "status", {"Retry-After": "7"}, None)
        return Body(got)


class Clock:
    def __init__(self):
        self.t = 0.0
        self.sleeps = []

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.sleeps.append(round(s, 3))
        self.t += s


def paced_client(env, opener, clock, tmp):
    with mock.patch.dict(os.environ, env, clear=False):
        for k in ("PM_HOST_BREAKER",):
            os.environ.pop(k, None)
        return http.HttpClient(raw_dir=tmp, archive_date="2026-10-23", throttle=0.0,
                               sleep=clock.sleep, clock=clock, rng=lambda: 0.0, opener=opener)


class PacingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def test_no_environment_no_pacing(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            for k in ("PM_PACE_FLOOR", "PM_PACE_HOSTS", "PM_BLOCKED_HOSTS", "PM_HOST_CAP"):
                os.environ.pop(k, None)
            self.assertFalse(http.Pacing().active)

    def test_floor_and_slow_host_are_waited_out(self):
        clock, opener = Clock(), Opener()
        c = paced_client({"PM_PACE_FLOOR": "2", "PM_PACE_HOSTS": ".bundestag.de=5"}, opener,
                         clock, self.tmp)
        for _ in range(3):
            c.get_text("https://api.sejm.gov.pl/x", "f", "s", archive=False)
        for _ in range(2):
            c.get_text("https://search.dip.bundestag.de/x", "f", "s", archive=False)
        self.assertEqual(clock.sleeps, [2.0, 2.0, 5.0])
        self.assertEqual(len(opener.sent), 5)

    def test_blocked_hosts_are_never_sent_and_suffixes_are_exact(self):
        clock, opener = Clock(), Opener()
        # a plan's own blocked hosts ride with the module's (".x" = x and under it)
        env = {"PM_PACE_FLOOR": "2",
               "PM_BLOCKED_HOSTS": ",".join(hb.BLOCKED_HOSTS + (".ourcommons.ca", ".parl.ca"))}
        c = paced_client(env, opener, clock, self.tmp)
        for url in ("https://www.ourcommons.ca/x", "https://lop.parl.ca/x",
                    "https://www.aph.gov.au/x", "https://parlinfo.aph.gov.au/x"):
            with self.assertRaises(http.HostClosed) as cm:
                c.get_text(url, "f", "s", archive=False)
            self.assertIn("blocked host", str(cm.exception))
        # a documented API under aph.gov.au is not refused
        self.assertEqual(c.get_text("https://handbookapi.aph.gov.au/api/x", "f", "s",
                                    archive=False), "ok")
        self.assertEqual(opener.sent, ["https://handbookapi.aph.gov.au/api/x"])

    def test_the_cap_is_shared_across_the_runs_processes(self):
        counts = os.path.join(self.tmp, "counts.json")
        with open(counts, "w") as fh:
            json.dump({"api.sejm.gov.pl": 2}, fh)     # an earlier period's requests
        clock, opener = Clock(), Opener()
        c = paced_client({"PM_HOST_CAP": "3", "PM_HOST_COUNTS": counts}, opener, clock, self.tmp)
        self.assertEqual(c.get_text("https://api.sejm.gov.pl/1", "f", "s", archive=False), "ok")
        with self.assertRaises(http.HostClosed) as cm:
            c.get_text("https://api.sejm.gov.pl/2", "f", "s", archive=False)
        self.assertIn("request cap 3 reached", str(cm.exception))
        self.assertEqual(json.load(open(counts))["api.sejm.gov.pl"], 3)
        self.assertEqual(len(opener.sent), 1)

    def test_a_429_is_retried_once_after_a_long_wait(self):
        clock, opener = Clock(), Opener({"dati.senato.it": [429]})
        c = paced_client({"PM_PACE_FLOOR": "2", "PM_REFUSALS_TO_CLOSE": "1"}, opener, clock,
                         self.tmp)
        with redirect_stdout(io.StringIO()):
            with self.assertRaises(http.FetchError):
                c.get_text("https://dati.senato.it/sparql", "f", "s", archive=False)
            with self.assertRaises(http.HostClosed):
                c.get_text("https://dati.senato.it/sparql", "f", "s2", archive=False)
        self.assertEqual(len(opener.sent), 2)                 # once, then retried once
        self.assertIn(hb_wait(), clock.sleeps)
        self.assertIn("HTTP 429", c.host_closed("dati.senato.it"))


def hb_wait():
    return http.PACE_429_WAIT_S


# --- the runner ---------------------------------------------------------------------

def plan(periods, **kw):
    ps = tuple(hb.Period("t{0}".format(n), s, e, ("tools/x.py", "--t", str(n),
                                                  "--budget-seconds", "{budget}"), 100)
               for n, s, e in periods)
    return hb.Plan("pl", "votes", kw.pop("status", "ready"), "test", periods=ps, **kw)


class Runner:
    def __init__(self, outcomes, clock=None, cost=600):
        self.outcomes = list(outcomes)
        self.calls = []
        self.clock, self.cost = clock, cost

    def __call__(self, argv, env, timeout, log=print):
        self.calls.append((list(argv), env, timeout))
        if self.clock:
            self.clock.t += self.cost
        return self.outcomes.pop(0) if self.outcomes else (0, "ok\n")


class RunTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.out = []
        self.log = self.out.append
        self.p = plan([(9, "2019-11-12", "2023-11-12"), (8, "2015-11-12", "2019-11-11"),
                       (7, "2011-11-08", "2015-11-11"), (6, "2007-11-05", "2011-11-07"),
                       (5, "2005-10-19", "2007-11-04")])

    def run_(self, runner, **kw):
        clock = kw.pop("clock", Clock())
        return hb.run(self.conn, self.p, runner=runner, clock=clock, log=self.log, **kw)

    def test_newest_first_since_filter_and_done_rows_skipped_next_run(self):
        r = Runner([(0, "8 sittings read\n")] * 4)
        self.assertEqual(self.run_(r), hb.EXIT_OK)
        self.assertEqual([c[0][2] for c in r.calls], ["9", "8", "7", "6"])   # term 5 ends before 2010
        rows = hb.progress(self.conn)
        self.assertEqual({k[2]: v["status"] for k, v in rows.items()},
                         {"t9": "done", "t8": "done", "t7": "done", "t6": "done"})
        r2 = Runner([])
        self.assertEqual(self.run_(r2), hb.EXIT_OK)
        self.assertEqual(r2.calls, [])
        self.assertIn("done back to its earliest period", self.out[-1])

    def test_hb_periods_runs_only_the_periods_named(self):
        # 19 November 2026: the Air takes some of a plan's periods, the Mini the rest.
        from unittest import mock
        r = Runner([(0, "ok\n")] * 4)
        with mock.patch.dict(os.environ, {hb.PERIODS_ENV: "t8, t6"}):
            self.assertEqual(self.run_(r), hb.EXIT_OK)
        self.assertEqual([c[0][2] for c in r.calls], ["8", "6"])
        self.assertEqual(sorted(k[2] for k in hb.progress(self.conn)), ["t6", "t8"])
        self.assertEqual(list(hb.only_periods(self.p.periods, env={})), list(self.p.periods))

    def test_hb_redo_reads_named_done_periods_again(self):
        # 25 November 2026: Brazil's Senate speeches of 2015 and 2016 needed a
        # second reader after their periods were done.
        from unittest import mock
        r = Runner([(0, "ok\n")] * 4)
        self.assertEqual(self.run_(r), hb.EXIT_OK)                  # all done
        r2 = Runner([(0, "ok\n")] * 2)
        with mock.patch.dict(os.environ, {hb.PERIODS_ENV: "t8"}):
            self.assertEqual(self.run_(r2), hb.EXIT_OK)
        self.assertEqual(r2.calls, [])                              # done stays done
        with mock.patch.dict(os.environ, {hb.PERIODS_ENV: "t8", hb.REDO_ENV: "1"}):
            self.assertEqual(self.run_(r2), hb.EXIT_OK)
        self.assertEqual([c[0][2] for c in r2.calls], ["8"])
        self.assertIsNone(hb.redo_periods(self.p, "2010-01-01", env={hb.REDO_ENV: "1"}))

    def test_a_period_whose_host_is_spent_is_not_started(self):
        # 20 November 2026: US speeches 2017 began after the Senate years had
        # sent the job's 6,000 requests to www.govinfo.gov and was marked failed.
        import json as _json, tempfile as _tf
        from unittest import mock
        fd, counts = _tf.mkstemp(suffix=".json")
        os.close(fd)
        self.addCleanup(os.unlink, counts)
        ps = tuple(hb.Period(p.label, p.start, p.end, p.argv, 100, hosts=("www.govinfo.gov",))
                   for p in self.p.periods)
        self.p = hb.Plan("us", "speeches", "ready", "test", periods=ps)
        r = Runner([(0, "ok\n")] * 4)

        def runner(argv, env, timeout, log=print):
            out = r(argv, env, timeout, log)
            with open(counts, "w") as fh:
                _json.dump({"www.govinfo.gov": 10}, fh)     # the first period spends it
            return out
        with mock.patch.dict(os.environ, {"HB_SHARED_COUNTS": counts}):
            self.run_(runner, cap=10)
        self.assertEqual([c[0][2] for c in r.calls], ["9"])
        self.assertEqual(sorted(k[2] for k in hb.progress(self.conn)), ["t9"])
        self.assertTrue(any("www.govinfo.gov this run are spent" in line for line in self.out))
        # A period naming no host is never held back by the count.
        self.assertIsNone(hb.spent_host((), counts, 10))
        self.assertEqual(hb.spent_host(("www.govinfo.gov",), counts, 10), "www.govinfo.gov")

    def test_a_waiting_scheduled_job_stops_the_run_between_periods(self):
        # 14 November 2026: Brazil 2019 ended and the run went on to 2015
        # while the edition publish waited. The run asks before each period.
        import tempfile as _tf
        from unittest import mock
        from src import drain
        qdir = _tf.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, qdir, True)
        flag = os.path.join(qdir, "flag")
        sleeper = __import__("subprocess").Popen(["sleep", "30"])
        self.addCleanup(sleeper.wait)
        self.addCleanup(sleeper.kill)
        env = {"MINI_YIELD_QUEUE": qdir, "MINI_YIELD_FLAG": flag, "MINI_YIELD_AFTER": "0"}

        class Arrives(Runner):
            # The edition publish queues while the first period runs.
            def __call__(self, argv, env, timeout, log=print):
                with open(os.path.join(qdir, "%017d-%d" % (1, sleeper.pid)), "w") as h:
                    h.write("edition-publish\n")
                return super().__call__(argv, env, timeout, log)

        r = Arrives([(0, "8 sittings read\n")] * 4)
        with mock.patch.dict(os.environ, env), mock.patch.dict(drain._yield, {"at": None, "who": None}), \
                mock.patch.object(drain, "YIELD_CHECK_S", 0):
            self.assertEqual(self.run_(r), hb.EXIT_OK)
        self.assertEqual(len(r.calls), 1)
        self.assertTrue(any("stopped before t8: yielded the lock" in line for line in self.out))
        self.assertEqual(open(flag).read().strip(), "edition-publish")

    def test_a_collector_stopped_by_its_budget_is_partial_and_ends_the_run(self):
        r = Runner([(0, "  time budget (900s) reached after 40 votes; the rest drains on later "
                        "runs -- disclosed, not silent\n")])
        self.assertEqual(self.run_(r), hb.EXIT_OK)
        self.assertEqual(len(r.calls), 1)
        self.assertEqual(hb.progress(self.conn)[("pl", "votes", "t9")]["status"], "partial")
        self.assertIn("4 period(s) left: t9, t8, t7, t6", self.out[-1])
        # the next run starts with the same period again
        r2 = Runner([(0, "done\n")] * 4)
        self.run_(r2)
        self.assertEqual(r2.calls[0][0][2], "9")
        self.assertEqual(hb.progress(self.conn)[("pl", "votes", "t9")]["runs"], 2)

    def test_more_to_do_is_not_a_gap(self):
        # 14 November 2026: Brazil's speeches ran out of clock with 17
        # periods left; every such run exited 3 and alerted as a failure.
        stopped = (-15, "  read 40 sessions\n" + hb.PAST_TIME + "\n")
        self.assertEqual(hb.outcome(*stopped), ("partial", False))
        self.assertEqual(self.run_(Runner([stopped]), minutes=10), hb.EXIT_OK)
        self.assertEqual(hb.progress(self.conn)[("pl", "votes", "t9")]["status"], "partial")
        budget = (3, "  stopped by the time budget, the rest next run\n")
        self.assertEqual(self.run_(Runner([budget]), minutes=10), hb.EXIT_OK)
        # A real gap beside the clock still counts.
        self.assertEqual(self.run_(Runner([(3, "  [gap] votings 8/12: HTTP 500\n")]), minutes=10),
                         hb.EXIT_GAPS)
        self.assertEqual(hb.outcome(-15, "[breaker] h\n" + hb.PAST_TIME + "\n"), ("failed", True))

    def test_gaps_exit_3_and_a_closed_host_stops_the_run(self):
        r = Runner([(3, "  [gap] votings 8/12: HTTP 500\n"),
                    (3, "  [breaker] api.sejm.gov.pl: refused 2 request(s) in a row (HTTP 429)\n")])
        self.assertEqual(self.run_(r), hb.EXIT_GAPS)
        self.assertEqual(len(r.calls), 2)
        self.assertIn("stopped: a host refused us", "\n".join(self.out))

    def test_a_drain_plan_goes_on_after_a_period_stopped_at_its_own_cap(self):
        # 30 October 2026: Belgium's 100 dossier pages a legislature a run.
        self.p = plan([(9, "2019-11-12", "2023-11-12"), (8, "2015-11-12", "2019-11-11"),
                       (7, "2011-11-08", "2015-11-11")], drain_cap=450)
        r = Runner([(0, "100 dossier page(s) read, 3734 left for later runs, 0 gap(s)\n")] * 3)
        self.assertEqual(self.run_(r), hb.EXIT_OK)
        self.assertEqual(len(r.calls), 3)
        self.assertEqual(r.calls[0][1]["PM_HOST_CAP"], "450")
        rows = hb.progress(self.conn)
        self.assertEqual({k[2]: v["status"] for k, v in rows.items()},
                         {"t9": "partial", "t8": "partial", "t7": "partial"})

    def test_a_drained_legislature_is_done(self):
        # 4 November 2026: "0 left for later runs" kept a drained legislature
        # partial for ever; be_rollcalls now says "none left".
        self.p = plan([(9, "2019-11-12", "2023-11-12"), (8, "2015-11-12", "2019-11-11")],
                      drain_cap=450)
        r = Runner([(0, "be-rollcalls: 0 dossier page(s) read, none left, 0 gap(s)\n"),
                    (0, "be-rollcalls: 95 dossier page(s) read, none left, 0 gap(s)\n")])
        self.assertEqual(self.run_(r), hb.EXIT_OK)
        rows = hb.progress(self.conn)
        self.assertEqual({k[2]: v["status"] for k, v in rows.items()},
                         {"t9": "done", "t8": "done"})

    def test_zero_left_for_later_is_finished(self):
        line = ("sk-pq-answers: 65 question(s), 64 answered, 0 could not be read, 0 left for later, "
                "0 with nothing at the source\n")
        self.assertIsNone(hb.UNFINISHED.search(line))
        self.assertIsNotNone(hb.UNFINISHED.search(line.replace("0 left", "12 left")))
        self.assertIsNotNone(hb.UNFINISHED.search("3734 left for later runs"))

    def test_a_drain_plan_stops_quietly_at_its_request_cap(self):
        self.p = plan([(9, "2019-11-12", "2023-11-12"), (8, "2015-11-12", "2019-11-11"),
                       (7, "2011-11-08", "2015-11-11")], drain_cap=450)
        r = Runner([(0, "100 dossier page(s) read, 3734 left for later runs\n"),
                    (0, "  dossier pages stop: request cap 450 reached for this run; the rest "
                        "next run\n")])
        self.assertEqual(self.run_(r), hb.EXIT_OK)
        self.assertEqual(len(r.calls), 2)
        self.assertIn("the drain's cap", "\n".join(self.out))
        self.assertNotIn("a host refused us", "\n".join(self.out))

    def test_a_refusal_still_stops_a_drain_plan_as_a_refusal(self):
        self.p = plan([(9, "2019-11-12", "2023-11-12"), (8, "2015-11-12", "2019-11-11")],
                      drain_cap=450)
        r = Runner([(3, "  [breaker] www.lachambre.be: refused 1 request(s) in a row (HTTP 503)\n"
                        "  dossier pages stop: request cap 450 reached for this run\n")])
        self.assertEqual(self.run_(r), hb.EXIT_GAPS)
        self.assertEqual(len(r.calls), 1)
        self.assertIn("a host refused us", "\n".join(self.out))

    def test_host_cap_is_the_lower_of_the_flag_and_the_drain_cap(self):
        self.p = plan([(9, "2019-11-12", "2023-11-12")], drain_cap=450)
        r = Runner([(0, "done\n")])
        self.run_(r, cap=300)
        self.assertEqual(r.calls[0][1]["PM_HOST_CAP"], "300")

    def test_a_failed_collector_stops_the_run(self):
        r = Runner([(1, "Traceback ...\n")])
        self.assertEqual(self.run_(r), hb.EXIT_GAPS)
        self.assertEqual(len(r.calls), 1)
        self.assertEqual(hb.progress(self.conn)[("pl", "votes", "t9")]["status"], "failed")

    def test_the_clock_leaves_periods_for_the_next_run_and_budgets_the_collector(self):
        clock = Clock()
        r = Runner([(0, "ok\n")] * 4, clock=clock, cost=50 * 60)
        self.run_(r, clock=clock, minutes=120)
        self.assertEqual(len(r.calls), 3)                # 0, 50, 100 min; 20 min left < 5
        self.assertEqual(r.calls[0][0][-1], str(120 * 60 - hb.SHUTDOWN_GRACE_S))
        self.assertIn("1 period(s) left: t6", self.out[-1])

    def test_the_environment_carries_the_pace(self):
        r = Runner([(0, "ok\n")] * 4)
        self.p.slow_hosts = {"api.sejm.gov.pl": 4.0}
        self.p.refusals_to_close = 1
        self.run_(r)
        env = r.calls[0][1]
        self.assertEqual(env["PM_PACE_FLOOR"], "2.0")
        self.assertIn("api.sejm.gov.pl=4.0", env["PM_PACE_HOSTS"])
        self.assertIn(".bundestag.de=5.0", env["PM_PACE_HOSTS"])
        self.assertIn("aph.gov.au", env["PM_BLOCKED_HOSTS"])
        self.assertNotIn("ourcommons", env["PM_BLOCKED_HOSTS"])   # it answers again (17 Nov 2026)
        self.assertIn(".ourcommons.ca=5.0", env["PM_PACE_HOSTS"])
        self.assertEqual(env["PM_REFUSALS_TO_CLOSE"], "1")
        self.assertEqual(env["PM_HOST_CAP"], str(hb.HOST_CAP_DEFAULT))
        # one counts file for the whole run, gone afterwards
        self.assertEqual(len({c[1]["PM_HOST_COUNTS"] for c in r.calls}), 1)
        self.assertFalse(os.path.exists(env["PM_HOST_COUNTS"]))

    def test_dry_run_and_plans_that_are_not_ready_run_nothing(self):
        r = Runner([])
        self.assertEqual(self.run_(r, dry_run=True), hb.EXIT_OK)
        self.assertEqual(r.calls, [])
        self.assertIn("would run t9", "\n".join(self.out))
        self.p.status = "needs-code"
        self.p.note = "ROMAN starts at 14"
        self.assertEqual(self.run_(r), hb.EXIT_OK)
        self.assertEqual(r.calls, [])
        self.assertIn("needs-code -- ROMAN starts at 14", self.out[-1])

    def test_quiet_hours(self):
        self.p.quiet_hours = (22, 6)
        london = datetime.datetime(2026, 10, 23, 23, 0)
        self.assertTrue(hb.in_quiet_hours(self.p, london))
        self.assertTrue(hb.in_quiet_hours(self.p, london.replace(hour=3)))
        self.assertFalse(hb.in_quiet_hours(self.p, london.replace(hour=12)))

    def test_outcome(self):
        self.assertEqual(hb.outcome(0, "pl: 412 votings stored\n"), ("done", False))
        self.assertEqual(hb.outcome(0, "x; next run\n")[0], "partial")
        self.assertEqual(hb.outcome(0, "[breaker] h: refused\n"), ("partial", True))
        self.assertEqual(hb.outcome(3, "[gap] x\n"), ("partial", False))
        self.assertEqual(hb.outcome(2, ""), ("failed", True))

    def test_permanent_gaps_only_mark_the_period_done(self):
        # 27 October 2026 (Chris approved the follow-up to #486/#487).
        perm = "[gap] x\nsk: 1 gap(s)\n" + hb.permanent_line(1, "ids no roster holds") + "\n"
        self.assertEqual(hb.outcome(3, perm), ("done", False))
        # Never when the collector also stopped early or a host refused us.
        self.assertEqual(hb.outcome(3, "stopped by the time budget, the rest next run\n" + perm),
                         ("partial", False))
        self.assertEqual(hb.outcome(3, "[breaker] h: refused\n" + perm), ("partial", True))
        self.assertNotRegex(hb.permanent_line(2, "x"), hb.UNFINISHED)

    def test_a_done_with_gaps_period_is_not_run_again(self):
        perm = (3, "[gap] x\n" + hb.permanent_line(1, "x") + "\n")
        rc = self.run_(Runner([perm, (3, "[gap] fetch failed\n")]), minutes=60)
        self.assertEqual(rc, hb.EXIT_GAPS)
        rows = hb.progress(self.conn, "pl", "votes")
        self.assertEqual(rows[("pl", "votes", "t9")]["status"], "done")
        self.assertIn(hb.PERMANENT_MARK, rows[("pl", "votes", "t9")]["note"])
        self.assertEqual(rows[("pl", "votes", "t8")]["status"], "partial")
        self.assertNotIn("t9", [p.label for p in hb.due(self.p, "2010-01-01", rows)])

    def test_our_own_request_cap_is_partial_not_failed(self):
        out = ("[gap] us-record: page x: request cap 6000 reached for this run\n"
               "us-record: 214 day(s) read, 194 gap(s)\n")
        self.assertEqual(hb.outcome(1, out), ("partial", True))
        self.assertEqual(hb.outcome(1, "[breaker] h refused\nrequest cap 6000 reached\n"),
                         ("failed", True))
        self.assertEqual(hb.outcome(1, "Traceback\n"), ("failed", True))

    def test_a_rerun_that_adds_nothing_settles_the_period(self):
        # 25 November 2026: US senate-2019 to 2023 reran ten times each, 0 new
        # votes and the same gaps, while the older years never had a turn.
        first = (3, "[gap] x\nus-senate-record: 12 new Senate vote(s), 0 on our ground, 5 gap(s)\n")
        again = (3, "[gap] x\nus-senate-record: 0 new Senate vote(s), 0 on our ground, 5 gap(s)\n")
        self.run_(Runner([first, (0, "ok\n"), (0, "ok\n"), (0, "ok\n")]), minutes=600)
        rows = hb.progress(self.conn, "pl", "votes")
        self.assertEqual(rows[("pl", "votes", "t9")]["status"], "partial")
        self.run_(Runner([again]), minutes=600)
        rows = hb.progress(self.conn, "pl", "votes")
        self.assertEqual(rows[("pl", "votes", "t9")]["status"], "done")
        self.assertTrue(rows[("pl", "votes", "t9")]["note"].startswith(hb.SETTLED_MARK))
        self.assertIn("5 gap(s)", rows[("pl", "votes", "t9")]["note"])
        self.assertNotIn("t9", [p.label for p in hb.due(self.p, "2010-01-01", rows)])

    def test_settling_needs_nothing_new_no_more_gaps_and_no_cut_short_run(self):
        prev = {"status": "partial", "exit_code": 3,
                "note": "us-senate-record: 0 new Senate vote(s), 0 on our ground, 4 gap(s)"}
        line = "us-senate-record: {0} new Senate vote(s), 0 on our ground, {1} gap(s)\n"
        self.assertTrue(hb.settled(prev, "partial", 3, line.format(0, 4)))
        self.assertTrue(hb.settled(prev, "partial", 3, line.format(0, 2)))
        self.assertFalse(hb.settled(prev, "partial", 3, line.format(3, 4)))    # it found more
        self.assertFalse(hb.settled(prev, "partial", 3, line.format(0, 6)))    # more gaps
        self.assertFalse(hb.settled(None, "partial", 3, line.format(0, 4)))    # first run
        self.assertFalse(hb.settled(prev, "partial", 0, line.format(0, 4)))
        self.assertFalse(hb.settled(dict(prev, status="failed"), "partial", 3, line.format(0, 4)))
        self.assertFalse(hb.settled(prev, "partial", 3, "request cap 6000 reached\n" + line.format(0, 4)))
        self.assertFalse(hb.settled(prev, "partial", 3, line.format(0, 4) + "stopped by the time budget, the rest next run\n"))
        # No counts in the line: only the very same line settles it.
        same = {"status": "partial", "exit_code": 3, "note": "x: some gaps remain"}
        self.assertTrue(hb.settled(same, "partial", 3, "x: some gaps remain\n"))
        self.assertFalse(hb.settled(same, "partial", 3, "x: other\n"))

    def test_estimate(self):
        p = plan([(9, "2019-11-12", "2023-11-12")])
        p.periods[0].est_requests = 7200
        reqs, hours, runs, days = hb.estimate(p, minutes=240)
        self.assertEqual((reqs, round(hours, 1), runs, days), (7200, 4.0, 1, 1))
        p.hosts = ("dati.senato.it",)
        self.assertEqual(hb.estimate(p, minutes=240)[2], 3)        # 5 s a request: 10 hours


class PlansTests(unittest.TestCase):
    plans = history_plans.all_plans()

    def test_every_plan_is_well_formed(self):
        for (cc, kind), p in self.plans.items():
            self.assertIn(kind, hb.KINDS, cc)
            self.assertIn(p.status, hb.STATUSES, (cc, kind))
            if p.status == "ready":
                self.assertTrue(p.periods, (cc, kind))
                labels = [x.label for x in p.periods]
                self.assertEqual(len(labels), len(set(labels)), (cc, kind))
            elif p.status in ("needs-code", "blocked", "excluded", "na"):
                self.assertTrue(p.note, (cc, kind))

    def test_every_ready_plan_runs_an_existing_tool_with_flags_it_has(self):
        for (cc, kind), p in self.plans.items():
            for period in p.periods:
                tool = os.path.join(ROOT, period.argv[0])
                self.assertTrue(os.path.exists(tool), (cc, kind, tool))
                src = open(tool, encoding="utf-8").read()
                if "cs.main(" in src:       # a chamber tool: src/chamber_store.main's arguments
                    src += open(os.path.join(ROOT, "src", "chamber_store.py"), encoding="utf-8").read()
                for arg in period.argv[1:]:
                    if arg.startswith("--"):
                        self.assertIn('"{0}"'.format(arg), src, (cc, kind, period.label, arg))

    def test_periods_reach_2010_and_run_newest_first(self):
        for (cc, kind), p in self.plans.items():
            if p.status != "ready":
                continue
            dated = [x for x in p.periods if re.match(r"\d{4}-\d{2}-\d{2}$", x.start)]
            self.assertTrue(any(x.start <= "2010-01-01" for x in dated)
                            or p.history_from > "2010", (cc, kind, p.history_from))

    def test_no_plan_asks_a_blocked_host(self):
        for (cc, kind), p in self.plans.items():
            for h in p.hosts:
                self.assertFalse(http._host_matches(h, hb.BLOCKED_HOSTS + p.blocked), (cc, h))

    def test_argentina_stays_out_under_ar4(self):
        self.assertEqual(self.plans[("ar", "votes")].status, "excluded")

    def test_the_hosts_that_refused_us_close_at_the_first_refusal(self):
        self.assertEqual(self.plans[("it", "votes")].refusals_to_close, 1)
        self.assertGreaterEqual(self.plans[("it", "votes")].interval(), 5.0)
        self.assertEqual(self.plans[("de", "votes")].quiet_hours, (22, 6))


class InventoryTests(unittest.TestCase):
    def test_earliest_dates_per_country_and_kind(self):
        conn = sqlite3.connect(":memory:")
        conn.executescript("""
            CREATE TABLE pl_divisions (division_key TEXT, sitting_day INT, voted_at TEXT);
            INSERT INTO pl_divisions VALUES ('a', 1, '2023-11-28T10:00:00'), ('b', 2, '2026-10-06T11:13:27');
            CREATE TABLE bo_questions (id TEXT, date TEXT);
            INSERT INTO bo_questions VALUES ('x', '0202-11-04'), ('y', '2015-03-02');
            CREATE TABLE pl_members (id TEXT);
            INSERT INTO pl_members VALUES ('m');
            CREATE TABLE sec_leg (cc TEXT, stage_date TEXT);
            INSERT INTO sec_leg VALUES ('pl', '2026-08-03');
            CREATE TABLE mp_events (date TEXT, kind TEXT);
            INSERT INTO mp_events VALUES ('2014-06-11', 'pq'), ('2006-05-12', 'vote');
        """)
        have = history_inventory.held(conn)
        self.assertEqual(have[("pl", "votes")]["from"], "2023-11-28")
        self.assertEqual(have[("bo", "questions")]["from"], "2015-03-02")   # a mistyped year
        self.assertEqual(have[("pl", "members")]["rows"], 1)
        self.assertEqual(have[("pl", "secondary")]["from"], "2026-08-03")
        self.assertEqual(have[("uk", "questions")]["from"], "2014-06-11")
        self.assertEqual(have[("uk", "votes")]["from"], "2006-05-12")
        lines = history_inventory.report(conn, history_plans.all_plans())
        self.assertTrue(any(l.startswith("| pl | votes | 2023-11-28 | 2 | 2007-11-05 | ready")
                            for l in lines), lines[:5])


class JobTests(unittest.TestCase):
    def test_the_job_requires_a_country_and_a_kind_and_publishes(self):
        src = open(os.path.join(ROOT, "jobs", "history-backfill.sh"), encoding="utf-8").read()
        self.assertIn('${HB_COUNTRY:?', src)
        self.assertIn('${HB_KIND:?', src)
        self.assertIn("tools/history_backfill.py --country", src)
        self.assertLess(src.index("raw_state.py --push"), src.index("db_state.py --push"))
        self.assertFalse(os.path.exists(os.path.join(ROOT, "ops", "launchd",
                                                     "history-backfill.plist")))


class ClockTests(unittest.TestCase):
    """The pool's clock fits inside the job's limit (22 November 2026: killed
    at JOB_TIMEOUT three nights running, before the pool's own stop)."""

    def test_the_clock_comes_from_what_the_job_has_left(self):
        src = open(os.path.join(ROOT, "jobs", "history-backfill.sh"), encoding="utf-8").read()
        self.assertIn("tools/collector_budget.sh", src)
        self.assertLess(src.index("raw_state.py --pull"), src.index("HB_CLOCK=$(("))
        self.assertEqual(src.count('--minutes "$HB_CLOCK"'), 2)
        self.assertNotIn('--minutes "${HB_MINUTES', src)

    def _clock(self, minutes, spent, timeout):
        env = dict(os.environ, JOB_TIMEOUT=str(timeout))
        env.pop("GITHUB_ACTIONS", None)
        out = subprocess.run(["bash", os.path.join(ROOT, "tools", "collector_budget.sh"),
                              str(minutes * 60), str(spent)], capture_output=True, text=True,
                             env=env).stdout
        return int(out) // 60

    def test_the_nightly_slot_leaves_room_after_a_long_pull(self):
        # 15600 s limit, 20 minutes on the pull: 215 minutes, not 240.
        self.assertEqual(self._clock(240, 1200, 15600), 215)
        # A quick pull: the 25-minute reserve only.
        self.assertEqual(self._clock(240, 30, 15600), 234)
        self.assertEqual(self._clock(120, 30, 15600), 120)


class AutoDrainTests(unittest.TestCase):
    """HB_PLANS=auto, the nightly drain (13 November 2026): what is owed,
    votes first; a plan stuck on its owed periods is left out."""

    def _load_tool(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "history_backfill_tool", os.path.join(ROOT, "tools", "history_backfill.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def _plans(self):
        def mk(cc, kind, labels, status="ready"):
            ps = tuple(hb.Period(l, "2015-01-01", "2016-01-01", ("tools/x.py",), 10)
                       for l in labels)
            return hb.Plan(cc, kind, status, "test", periods=ps)
        return {("pl", "speeches"): mk("pl", "speeches", ["a"]),
                ("pl", "votes"): mk("pl", "votes", ["a", "b"]),
                ("fr", "votes"): mk("fr", "votes", ["a"]),
                ("it", "votes"): mk("it", "votes", ["a"]),
                ("de", "votes"): mk("de", "votes", ["a"]),
                ("hn", "votes"): mk("hn", "votes", [], status="na")}

    def test_votes_first_done_and_stuck_left_out(self):
        tool = self._load_tool()
        conn = sqlite3.connect(":memory:")
        hb.ensure_schema(conn)
        plans = self._plans()
        hb.record(conn, plans[("de", "votes")], plans[("de", "votes")].periods[0], "done", 0, 1, "")
        for _ in range(3):
            hb.record(conn, plans[("it", "votes")], plans[("it", "votes")].periods[0],
                      "failed", 3, 1, "refused")
        hb.record(conn, plans[("pl", "votes")], plans[("pl", "votes")].periods[0], "done", 0, 1, "")
        lines = []
        keys = tool.auto_keys(conn, plans, "2010-01-01", log=lines.append)
        # Plans never run go first (15 December 2026: starved plans first),
        # in the usual order, votes first; pl:votes ran just now.
        self.assertEqual(keys, [("fr", "votes"), ("pl", "speeches"), ("pl", "votes")])
        self.assertIn("it:votes", lines[0])
        self.assertEqual(tool.auto_keys(conn, plans, "2010-01-01", limit=1), [("fr", "votes")])
        self.assertEqual(tool.auto_keys(conn, plans, "2010-01-01", skip=("fr", "pl")), [])

    def test_a_plan_marked_auto_first_goes_before_every_other(self):
        # 20 December 2026: Peru's bill pages (pe:bills) never got one of the
        # twelve places the votes, speeches and questions plans fill each night.
        tool = self._load_tool()
        conn = sqlite3.connect(":memory:")
        hb.ensure_schema(conn)
        plans = self._plans()
        ps = (hb.Period("a", "2015-01-01", "2016-01-01", ("tools/x.py",), 10),)
        plans[("pe", "bills")] = hb.Plan("pe", "bills", "ready", "test", periods=ps, auto_first=True)
        hb.record(conn, plans[("pe", "bills")], ps[0], "partial", 0, 1, "time budget reached")
        lines = []
        keys = tool.auto_keys(conn, plans, "2010-01-01", log=lines.append)
        self.assertEqual(keys[0], ("pe", "bills"))
        self.assertEqual(tool.auto_keys(conn, plans, "2010-01-01", limit=1), [("pe", "bills")])
        self.assertTrue(any("pe:bills" in line and "first of all" in line for line in lines))

    def test_a_plan_left_waiting_for_two_days_goes_first(self):
        # 15 December 2026: twelve plans a night, votes first then the alphabet,
        # left later plans (uy speeches, every questions plan) waiting for days.
        tool = self._load_tool()
        conn = sqlite3.connect(":memory:")
        hb.ensure_schema(conn)
        plans = self._plans()
        now = datetime.datetime(2026, 12, 15, 6, 0)
        for key, when in ((("fr", "votes"), "2026-12-15T01:00:00Z"),
                          (("it", "votes"), "2026-12-15T02:00:00Z"),
                          (("pl", "votes"), "2026-12-15T03:00:00Z"),
                          (("de", "votes"), "2026-12-14T23:00:00Z"),
                          (("pl", "speeches"), "2026-12-12T10:00:00Z")):
            for period in plans[key].periods:
                hb.record(conn, plans[key], period, "partial", 3, 1, "", now=when)
        lines = []
        keys = tool.auto_keys(conn, plans, "2010-01-01", now=now, log=lines.append)
        self.assertEqual(keys[0], ("pl", "speeches"))
        self.assertEqual(keys[1:], [("de", "votes"), ("fr", "votes"), ("it", "votes"), ("pl", "votes")])
        self.assertIn("pl:speeches", lines[-1])

    def test_a_country_whose_site_showed_a_captcha_is_left_out(self):
        # 13 December 2026: parlament.hu answered a CAPTCHA to the history
        # runs and then to the daily reads; the drain stops asking for 3 days.
        tool = self._load_tool()
        conn = sqlite3.connect(":memory:")
        hb.ensure_schema(conn)
        conn.execute("CREATE TABLE gaps (edition TEXT, feed TEXT, detail TEXT)")
        conn.execute("INSERT INTO gaps VALUES ('2026-12-12', 'pl-chamber', "
                     "'W-API blocked: answered a CAPTCHA page')")
        conn.execute("INSERT INTO gaps VALUES ('2026-12-12', 'fr-chamber', 'HTTP 503')")
        plans = self._plans()
        lines = []
        keys = tool.auto_keys(conn, plans, "2010-01-01", log=lines.append, today="2026-12-13")
        self.assertNotIn(("pl", "votes"), keys)
        self.assertNotIn(("pl", "speeches"), keys)
        self.assertIn(("fr", "votes"), keys)
        self.assertIn("CAPTCHA", lines[0])
        # Three clean days later it is drained again.
        keys = tool.auto_keys(conn, plans, "2010-01-01", today="2026-12-16")
        self.assertIn(("pl", "votes"), keys)

    def test_yields_and_time_outs_never_make_a_plan_stuck(self):
        # 14 November 2026: the first night's runs yielded the lock at once,
        # again and again, and auto then left out br, cl, do, ec and it votes.
        tool = self._load_tool()
        conn = sqlite3.connect(":memory:")
        hb.ensure_schema(conn)
        plans = self._plans()
        fr, it = plans[("fr", "votes")], plans[("it", "votes")]
        for _ in range(5):
            hb.record(conn, fr, fr.periods[0], "partial", 3, 1,
                      "  yielding the lock: it-weekly is waiting", counts=False)
            hb.record(conn, it, it.periods[0], "partial", 3, 1,
                      "time budget reached after 0 sitting(s); the rest next run")
        rows = hb.progress(conn)
        self.assertEqual(rows[("fr", "votes", "a")]["runs"], 0)
        self.assertEqual(rows[("it", "votes", "a")]["runs"], 5)
        keys = tool.auto_keys(conn, plans, "2010-01-01")
        self.assertIn(("fr", "votes"), keys)
        self.assertIn(("it", "votes"), keys)
        # A partial run with any other last line is not evidence either.
        for _ in range(3):
            hb.record(conn, it, it.periods[0], "partial", 3, 1, "it-rollcalls: 0 division(s) [gap]")
        self.assertIn(("it", "votes"), tool.auto_keys(conn, plans, "2010-01-01"))
        # A refusal still counts.
        hb.record(conn, it, it.periods[0], "partial", 3, 1, "[breaker] host closed for this run")
        self.assertNotIn(("it", "votes"), tool.auto_keys(conn, plans, "2010-01-01"))

    def test_a_source_that_is_down_never_makes_a_period_stuck(self):
        # 13 December 2026: Italy's questions of 2022, three runs against an
        # endpoint closed for maintenance.
        conn = sqlite3.connect(":memory:")
        hb.ensure_schema(conn)
        plan = self._plans()[("pl", "votes")]
        out = "  [source down] the endpoint answers 503\nx-chamber: 0 document(s) read; 2 gap(s)."
        for _ in range(4):
            hb.run(conn, plan, since="2010-01-01", runner=lambda *a: (1, out), log=lambda *_a: None)
        row = hb.progress(conn)[("pl", "votes", plan.periods[0].label)]
        self.assertEqual((row["status"], row["runs"]), ("failed", 0))
        self.assertTrue(row["note"].startswith(hb.DOWN_NOTE))
        self.assertFalse(hb.stuck(dict(row, runs=9), 3))
        self.assertTrue(hb.stuck({"status": "failed", "runs": 9, "note": "0 read"}, 3))

    def test_a_stuck_period_no_longer_holds_back_its_plan(self):
        # 11 December 2026: Belgium's leg-55-od2 waited from 14 November
        # behind leg-55, refused every night, which closed the host first.
        tool = self._load_tool()
        conn = sqlite3.connect(":memory:")
        hb.ensure_schema(conn)
        plans = self._plans()
        pl = plans[("pl", "votes")]
        for _ in range(3):
            hb.record(conn, pl, pl.periods[0], "failed", 1, 1, "[gap] host x closed for this run")
        hb.record(conn, pl, pl.periods[1], "partial", 0, 1, "stopped by the time budget")
        for _ in range(2):
            hb.record(conn, pl, pl.periods[1], "partial", 0, 1, "stopped by the time budget")
        self.assertIn(("pl", "votes"), tool.auto_keys(conn, plans, "2010-01-01"))
        rows = hb.progress(conn)
        left = hb.due(pl, "2010-01-01", rows)
        self.assertEqual([p.label for p in left], ["a", "b"])
        self.assertEqual([p.label for p in hb.without_stuck(left, pl, rows, env={"HB_SKIP_STUCK": "3"})], ["b"])
        self.assertEqual([p.label for p in hb.without_stuck(left, pl, rows, env={})], ["a", "b"])
        # Every owed period stuck: the plan is left out.
        for _ in range(3):
            hb.record(conn, pl, pl.periods[1], "failed", 1, 1, "[breaker] host closed")
        self.assertNotIn(("pl", "votes"), tool.auto_keys(conn, plans, "2010-01-01"))

    def test_a_yield_stops_the_plan_and_is_not_counted(self):
        conn = sqlite3.connect(":memory:")
        hb.ensure_schema(conn)
        plan = self._plans()[("pl", "votes")]
        calls = []

        def runner(argv, env, left, log):
            calls.append(argv)
            return 3, "read 0\n  yielding the lock: it-weekly is waiting; ...\n"
        hb.run(conn, plan, "2010-01-01", 60, runner=runner, log=lambda *a: None, force_hours=True)
        self.assertEqual(len(calls), 1)
        self.assertEqual(hb.progress(conn)[("pl", "votes", "a")]["runs"], 0)

    def test_the_job_and_its_nightly_slot(self):
        src = open(os.path.join(ROOT, "jobs", "history-backfill.sh"), encoding="utf-8").read()
        self.assertIn('"${HB_PLANS:-}" = "auto"', src)
        self.assertLess(src.index("--plans auto --left"), src.index("raw_state.py --pull"))
        plist = open(os.path.join(ROOT, "ops", "launchd",
                                  "net.citizengo.parlmonitor.history-backfill.plist"),
                     encoding="utf-8").read()
        self.assertIn("<string>auto</string>", plist)
        self.assertIn("<string>history-backfill</string>", plist)


class HeartbeatTests(unittest.TestCase):
    """A backfill run never stamps the weekly's step heartbeat."""

    def test_step_heartbeat_is_skipped_under_the_backfill(self):
        from src import db
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE source_runs (source TEXT PRIMARY KEY, last_run TEXT, "
                     "run_id TEXT, note TEXT)")
        with mock.patch.dict(os.environ, {"PM_BACKFILL": "1"}):
            self.assertFalse(db.step_heartbeat(conn, "PL chamber", "2026-10-23", "n"))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM source_runs").fetchone()[0], 0)
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("PM_BACKFILL", None)
            self.assertTrue(db.step_heartbeat(conn, "PL chamber", "2026-10-23", "n"))
        self.assertEqual(conn.execute("SELECT source FROM source_runs").fetchone()[0], "PL chamber")

    def test_the_runner_sets_it_and_no_collector_writes_source_runs_itself(self):
        self.assertEqual(hb.pacing_env(plan([]), "/tmp/x", base={})["PM_BACKFILL"], "1")
        import glob
        for path in glob.glob(os.path.join(ROOT, "src", "*.py")) + \
                glob.glob(os.path.join(ROOT, "tools", "*.py")):
            name = os.path.relpath(path, ROOT)
            if name in ("src/db.py", "tools/db_state.py"):
                continue
            src = open(path, encoding="utf-8").read()
            self.assertNotIn("INTO source_runs", src, name)


if __name__ == "__main__":
    unittest.main()


class SupersededTests(unittest.TestCase):
    """15 December 2026: a period no plan names any more stops reading as a gap."""

    def test_an_unfinished_period_left_out_of_the_plan_is_retired_not_deleted(self):
        conn = sqlite3.connect(":memory:")
        hb.ensure_schema(conn)
        p = plan([(1, "2020-01-01", "2021-01-01"), (2, "2019-01-01", "2020-01-01")])
        hb.record(conn, p, p.periods[0], "partial", 3, 10, "half read")
        old = hb.Period("old-label", "2010-01-01", "2011-01-01", ("tools/x.py",), 10)
        hb.record(conn, p, old, "failed", 1, 5, "host closed")
        gone = hb.Period("gone-done", "2009-01-01", "2010-01-01", ("tools/x.py",), 10)
        hb.record(conn, p, gone, "done", 0, 5, "fine")
        n = hb.retire_orphans(conn, {(p.cc, p.kind): p}, log=lambda *_: None)
        self.assertEqual(n, 1)
        rows = hb.progress(conn)
        self.assertEqual(rows[("pl", "votes", "old-label")]["status"], hb.SUPERSEDED)
        self.assertIn("was failed", rows[("pl", "votes", "old-label")]["note"])
        self.assertIn("host closed", rows[("pl", "votes", "old-label")]["note"])
        self.assertEqual(rows[("pl", "votes", p.periods[0].label)]["status"], "partial")
        self.assertEqual(rows[("pl", "votes", "gone-done")]["status"], "done")
        self.assertEqual(hb.retire_orphans(conn, {(p.cc, p.kind): p}, log=lambda *_: None), 0)
