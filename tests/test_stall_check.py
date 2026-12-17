"""The stall watch (tools/stall_check.py, 20 October 2026): a Mini run with a
start line and no end past its JOB_TIMEOUT plus a margin, or a job holding the
runner lock that long, is named and DMed once."""
import datetime
import json
import os
import plistlib
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import health_summary as hs  # noqa: E402
import stall_check as sc  # noqa: E402

UTC = datetime.timezone.utc


def at(text):
    return datetime.datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)


# The Mini's de-weekly.log around 18 October 2026, cut down.
DE = """2026-10-11T19:00:03Z mini_run de-weekly (ref main)
store published (1819.8 MB, 446.0 MB compressed, sha e5533766fb8c)
  pushed 808c4483
2026-10-11T19:36:14Z mini_run de-weekly done
2026-10-18T19:00:05Z mini_run de-weekly (ref main)
error: The following untracked working tree files would be overwritten by checkout:
\tbriefs/fr-examen-du-texte-ruanr5l17s2027idc461417pt37880.csv
Aborting
  FAILED at update clone: rebase onto origin/main
failure alert sent.""".splitlines()

# The same run had it gone silent (a hung fetch, a power cut).
DE_SILENT = DE[:-2]

TIMEOUTS = {"de-weekly": 3600, "ca-weekly": 7200, "health": 3600, "hr-weekly": 3600}


class PlistTimeoutTests(unittest.TestCase):
    def test_timeouts_come_from_the_plists(self):
        got = sc.job_timeouts()
        self.assertEqual(got["de-weekly"], 3600)
        self.assertEqual(got["ca-weekly"], 7200)
        self.assertEqual(got["prov-weekly"], 17400)
        self.assertEqual(got["health"], sc.DEFAULT_TIMEOUT)   # sets none
        self.assertNotIn("hudoc-relay", got)                  # not a mini_run job
        self.assertNotIn("stall-watch", got)

    def test_a_plist_with_a_bad_timeout_gets_the_default(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "x.plist"), "wb") as fh:
                plistlib.dump({"ProgramArguments": ["/bin/bash", "/r/tools/mini_run.sh", "x"],
                               "EnvironmentVariables": {"JOB_TIMEOUT": "soon"}}, fh)
            self.assertEqual(sc.job_timeouts(d), {"x": sc.DEFAULT_TIMEOUT})


class LogTests(unittest.TestCase):
    def test_latest_run_and_its_outcome(self):
        self.assertEqual(sc.latest_runs([DE])["de-weekly"],
                         (at("2026-10-18T19:00:05Z"), "FAILED", False))
        self.assertEqual(sc.latest_runs([DE_SILENT])["de-weekly"][1], "running")

    def test_a_wrapper_rerun_is_one_run_and_a_queue_is_seen(self):
        log = ["2026-10-19T03:16:05Z mini_run division-watch (ref main)",
               "  queued for the lock; ahead of us: none; holder: day-sweep",
               "  the wrapper changed; re-running the new one",
               "2026-10-19T03:16:05Z mini_run division-watch (ref main)"]
        self.assertEqual(sc.latest_runs([log])["division-watch"],
                         (at("2026-10-19T03:16:05Z"), "running", True))
        log.append("2026-10-19T03:20:00Z mini_run division-watch done")
        self.assertEqual(sc.latest_runs([log])["division-watch"][1], "ok")

    def test_the_latest_run_wins_across_logs(self):
        # A one-off appends to its own log; the plist's log has an older run.
        old = ["2026-10-12T00:00:00Z mini_run de-weekly (ref main)"]
        self.assertEqual(sc.latest_runs([DE, old])["de-weekly"][1], "FAILED")
        self.assertEqual(sc.latest_runs([old, DE])["de-weekly"][1], "FAILED")

    def test_a_replay_reads_the_logs_as_they_stood(self):
        then = at("2026-10-11T19:20:00Z")
        self.assertEqual(sc.latest_runs([DE], until=then)["de-weekly"],
                         (at("2026-10-11T19:00:03Z"), "running", False))
        self.assertEqual(sc.latest_runs([DE], until=at("2026-10-11T20:00:00Z"))["de-weekly"][1], "ok")


class FindTests(unittest.TestCase):
    def find(self, now, logs, lock=None, **kw):
        kw.setdefault("live", set())
        return sc.find(at(now), sc.latest_runs(logs), lock, TIMEOUTS, **kw)

    def test_the_18_october_run_failed_loudly_so_it_is_not_a_stall(self):
        self.assertEqual(self.find("2026-10-19T06:00:00Z", [DE]), [])

    def test_a_silent_run_is_a_stall_after_its_timeout_plus_the_margin(self):
        self.assertEqual(self.find("2026-10-18T20:30:00Z", [DE_SILENT]), [])
        got = self.find("2026-10-18T20:31:00Z", [DE_SILENT])
        self.assertEqual([s["job"] for s in got], ["de-weekly"])
        self.assertEqual(got[0]["state"], "gone")
        self.assertFalse(got[0]["holder"])

    def test_a_longer_plist_timeout_waits_longer(self):
        log = ["2026-10-20T10:00:00Z mini_run ca-weekly (ref main)"]
        self.assertEqual(self.find("2026-10-20T12:29:00Z", [log]), [])
        self.assertEqual(len(self.find("2026-10-20T12:31:00Z", [log])), 1)

    def test_a_queued_run_may_wait_for_the_lock_first(self):
        log = ["2026-10-17T00:30:04Z mini_run hr-weekly (ref main)",
               "  queued for the lock; ahead of us: none; holder: it-weekly"]
        # 00:30 + two hours' lock wait + an hour + the half-hour margin
        self.assertEqual(self.find("2026-10-17T03:59:00Z", [log]), [])
        self.assertEqual(len(self.find("2026-10-17T04:01:00Z", [log])), 1)

    def test_the_lock_holder_is_timed_from_when_it_took_the_lock(self):
        log = ["2026-10-17T00:30:04Z mini_run hr-weekly (ref main)",
               "  queued for the lock; ahead of us: none; holder: it-weekly"]
        lock = ("hr-weekly", 4242, at("2026-10-17T01:40:00Z"))
        self.assertEqual(self.find("2026-10-17T03:05:00Z", [log], lock, alive=lambda p: True), [])
        got = self.find("2026-10-17T03:11:00Z", [log], lock, alive=lambda p: True)
        self.assertEqual(len(got), 1)
        self.assertTrue(got[0]["holder"])
        self.assertEqual(got[0]["state"], "alive")
        self.assertIn("HOLDS THE RUNNER LOCK", sc.line(got[0], at("2026-10-17T03:11:00Z")))
        self.assertIn("still alive (hung)", sc.line(got[0], at("2026-10-17T03:11:00Z")))

    def test_a_holder_with_no_run_in_the_logs_is_still_caught(self):
        lock = ("sk-positions-backfill", 4242, at("2026-10-19T00:00:00Z"))
        self.assertEqual(self.find("2026-10-19T04:20:00Z", [], lock, alive=lambda p: False), [])
        got = self.find("2026-10-19T04:31:00Z", [], lock, alive=lambda p: False)
        self.assertEqual([(s["job"], s["state"]) for s in got], [("sk-positions-backfill", "gone")])
        self.assertIn("took the runner lock", sc.line(got[0], at("2026-10-19T04:31:00Z")))

    def test_a_hand_run_with_no_plist_gets_four_hours(self):
        log = ["2026-10-19T00:40:05Z mini_run sk-positions-backfill (ref main)"]
        self.assertEqual(self.find("2026-10-19T03:30:00Z", [log]), [])
        self.assertEqual(len(self.find("2026-10-19T05:11:00Z", [log])), 1)

    def test_an_unknown_process_list_says_so(self):
        got = self.find("2026-10-18T22:00:00Z", [DE_SILENT], live=None)
        self.assertEqual(got[0]["state"], "unknown")
        got = self.find("2026-10-18T22:00:00Z", [DE_SILENT], live={"de-weekly"})
        self.assertEqual(got[0]["state"], "alive")


class StateTests(unittest.TestCase):
    STALL = {"key": "de-weekly 2026-10-18T19:00:05+00:00"}

    def test_said_once_then_every_six_hours(self):
        now = at("2026-10-18T20:50:00Z")
        say, state = sc.due([self.STALL], {}, now)
        self.assertEqual(len(say), 1)
        say, state = sc.due([self.STALL], state, now + datetime.timedelta(hours=5))
        self.assertEqual(say, [])
        say, state = sc.due([self.STALL], state, now + datetime.timedelta(hours=6))
        self.assertEqual(len(say), 1)

    def test_old_entries_are_dropped(self):
        _say, state = sc.due([], {"x": "2026-09-01T00:00:00Z"}, at("2026-10-18T20:50:00Z"))
        self.assertEqual(state, {})


class RunnerTests(unittest.TestCase):
    """End to end over a fake ~/runner: logs, a lock, a DM, a state file."""

    def test_dm_once_with_state(self):
        with tempfile.TemporaryDirectory() as d:
            logs, lock = os.path.join(d, "logs"), os.path.join(d, "locks", "state")
            os.makedirs(logs)
            os.makedirs(lock)
            with open(os.path.join(logs, "de-weekly.log"), "w") as fh:
                fh.write("\n".join(DE_SILENT) + "\n")
            with open(os.path.join(lock, "pid"), "w") as fh:
                fh.write("999999\n")
            with open(os.path.join(lock, "job"), "w") as fh:
                fh.write("de-weekly\n")
            took = at("2026-10-18T19:00:20Z").timestamp()
            os.utime(os.path.join(lock, "pid"), (took, took))
            self.assertEqual(sc.read_lock(lock), ("de-weekly", 999999, at("2026-10-18T19:00:20Z")))
            state = os.path.join(d, "stall-watch.json")
            sent = []
            import alert_failure
            now = at("2026-10-18T21:00:00Z")
            with mock.patch.object(alert_failure, "send", side_effect=sent.append), \
                    mock.patch.object(sc.datetime, "datetime", wraps=datetime.datetime) as dt:
                dt.now.return_value = now
                args = ["--logs", logs, "--lock", lock, "--dm", "--state", state]
                self.assertEqual(sc.main(args), 0)
                self.assertEqual(sc.main(args), 0)
            self.assertEqual(len(sent), 1)
            self.assertIn("de-weekly", sent[0])
            self.assertIn("HOLDS THE RUNNER LOCK", sent[0])
            self.assertIn("died without a word", sent[0])        # pid 999999 is not alive
            with open(state) as fh:
                self.assertEqual(list(json.load(fh)), ["de-weekly 2026-10-18T19:00:05+00:00"])

    def test_a_clean_runner_sends_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "logs"))
            with open(os.path.join(d, "logs", "de-weekly.log"), "w") as fh:
                fh.write("\n".join(DE) + "\n")
            import alert_failure
            with mock.patch.object(alert_failure, "send") as send:
                sc.main(["--logs", os.path.join(d, "logs"), "--lock", os.path.join(d, "none"), "--dm"])
            send.assert_not_called()


class HealthSummaryTests(unittest.TestCase):
    def test_stalls_lead_the_summary_and_are_not_named_twice(self):
        now = at("2026-10-19T06:30:00Z")
        stalls = sc.find(now, sc.latest_runs([DE_SILENT]), None, TIMEOUTS, live=set())
        mini = hs.mini_runs(DE_SILENT, now - datetime.timedelta(hours=24))
        text = hs.render(now, mini, [], [], None, stalls=stalls)
        self.assertIn("*Stalled Mini runs*", text)
        self.assertIn(":rotating_light: de-weekly", text)
        self.assertNotIn("never finished", text)
        self.assertLess(text.index("Stalled"), text.index("Mac Mini, last 24h"))
        plain = hs.render(now, mini, [], [], None)
        self.assertNotIn("Stalled", plain)
        self.assertIn("de-weekly at Sun 20:00 never finished", plain)


class WatchJobTests(unittest.TestCase):
    def test_the_watch_never_queues_for_the_lock_it_watches(self):
        path = os.path.join(ROOT, "ops", "launchd", "net.citizengo.parlmonitor.stall-watch.plist")
        with open(path, "rb") as fh:
            doc = plistlib.load(fh)
        self.assertEqual(doc["ProgramArguments"][-1],
                         "/Users/christopherjoyce/runner/parl-monitor/tools/stall_watch.sh")
        self.assertFalse(any(a.endswith("mini_run.sh") for a in doc["ProgramArguments"]))
        self.assertEqual(sorted(s["Minute"] for s in doc["StartCalendarInterval"]), [20, 50])

    def test_its_state_lives_outside_the_runner_clone(self):
        src = open(os.path.join(ROOT, "tools", "stall_watch.sh"), encoding="utf-8").read()
        self.assertIn('--state "$RUNNER/stall-watch.json"', src)
        self.assertNotIn("mini_run.sh stall", src)
        self.assertIn("--dm", src)


if __name__ == "__main__":
    unittest.main()


# uk-courts-backfill, hand-run on 14 December 2026 with JOB_TIMEOUT=21600 and a
# five-hour reader clock: DMed as hung at 14:50 (4h36 in), published at 15:18.
COURTS_OLD = ["2026-12-14T10:14:02Z mini_run uk-courts-backfill (ref main)",
              "  ...scotland 25 read, 0 on our ground (at 2026-11-30)"]
COURTS = ["2026-12-14T10:14:02Z mini_run uk-courts-backfill (ref main, timeout 21600s)",
          "  ...scotland 25 read, 0 on our ground (at 2026-11-30)"]


class LoggedTimeoutTests(unittest.TestCase):
    def test_the_start_line_limit_is_read(self):
        self.assertEqual(sc.logged_timeouts([COURTS]), {"uk-courts-backfill": 21600})
        self.assertEqual(sc.logged_timeouts([COURTS_OLD]), {})

    def test_the_latest_start_line_wins(self):
        later = ["2026-12-15T21:07:00Z mini_run uk-courts-backfill (ref main, timeout 5400s)"]
        self.assertEqual(sc.logged_timeouts([COURTS, later]), {"uk-courts-backfill": 5400})
        self.assertEqual(sc.logged_timeouts([later, COURTS]), {"uk-courts-backfill": 5400})
        self.assertEqual(sc.logged_timeouts([COURTS, later], until=at("2026-12-15T00:00:00Z")),
                         {"uk-courts-backfill": 21600})

    def test_a_six_hour_hand_run_is_not_called_hung_at_four(self):
        now = at("2026-12-14T14:50:00Z")
        with tempfile.TemporaryDirectory() as d:
            for name, lines in (("old", COURTS_OLD), ("new", COURTS)):
                path = os.path.join(d, "uk-courts-backfill.log")
                with open(path, "w") as fh:
                    fh.write("\n".join(lines) + "\n")
                got = sc.check(now=now, logs=d, plists=d)
                if name == "old":
                    self.assertEqual([s["job"] for s in got], ["uk-courts-backfill"])
                    self.assertEqual(got[0]["limit"], sc.HAND_RUN_TIMEOUT)
                else:
                    self.assertEqual(got, [])
            self.assertEqual([s["limit"] for s in sc.check(now=at("2026-12-14T17:00:00Z"),
                                                            logs=d, plists=d)], [21600])

    def test_mini_run_logs_its_limit(self):
        with open(os.path.join(ROOT, "tools", "mini_run.sh")) as fh:
            script = fh.read()
        self.assertIn('mini_run $JOB (ref $REF, timeout ${JOB_TIMEOUT}s)', script)
        self.assertTrue(hs.START.match("2026-12-14T10:14:02Z mini_run x (ref main, timeout 60s)"))
