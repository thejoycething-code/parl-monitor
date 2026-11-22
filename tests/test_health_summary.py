"""The daily health summary reads the Mini's logs right and says what failed."""
import datetime
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import health_summary as hs  # noqa: E402

UTC = datetime.timezone.utc
SINCE = datetime.datetime(2026, 10, 9, 0, 0, tzinfo=UTC)
NOW = datetime.datetime(2026, 10, 10, 6, 30, tzinfo=UTC)

LOG = """2026-10-08T20:00:01Z mini_run division-watch (ref main)
2026-10-08T20:02:00Z mini_run division-watch done
2026-10-09T03:16:05Z mini_run division-watch (ref main)
  the wrapper changed; re-running the new one
2026-10-09T03:16:05Z mini_run division-watch (ref main)
  no store needed
2026-10-09T03:18:57Z mini_run division-watch done
2026-10-09T03:42:28Z mini_run day-sweep (ref main)
THE STORE MOVED UNDER YOU. Refusing to publish.
  FAILED at jobs/day-sweep.sh: exit 1
failure alert sent.
2026-10-09T23:00:01Z mini_run eu-day-sweep (ref main)
store pulled and verified
""".splitlines()


PHASED = """2026-11-21T20:45:07Z mini_run co-gaceta-backfill (ref main)
  collecting outside the writers' lock first, then saving under it
2026-11-21T20:45:07Z mini_run co-gaceta-backfill (ref main)
  collect phase: lane backfill-1, its own lock
2026-11-21T20:48:00Z mini_run co-gaceta-backfill collect phase done
2026-11-21T20:48:01Z mini_run co-gaceta-backfill: save phase (JOB_TIMEOUT 2700s)
2026-11-21T20:50:08Z mini_run co-gaceta-backfill done
2026-11-22T05:05:03Z mini_run vote-verdicts-judge (ref main)
  scoring outside the writers' lock first, then saving under it
2026-11-22T05:05:03Z mini_run vote-verdicts-judge (ref main)
  score phase: own clone and lock
  [gap] queue item refused: be:agenda:1: over 35 words
2026-11-22T05:30:00Z mini_run vote-verdicts-judge score phase done
  the wrapper changed; re-running the new one
2026-11-22T05:30:00Z mini_run vote-verdicts-judge (ref main)
  [gap] queue item refused: be:agenda:1: over 35 words
2026-11-22T05:34:34Z mini_run vote-verdicts-judge done
2026-11-22T00:20:02Z mini_run history-backfill (ref main)
  collecting outside the writers' lock first, then saving under it
2026-11-22T00:20:02Z mini_run history-backfill (ref main)
  collect phase: the job itself: timed out after 15600s (what it did is staged)
  FAILED at jobs/history-backfill.sh: collect phase: exit 3
""".splitlines()


class PhasedRunTests(unittest.TestCase):
    """A run split into phases is ONE run (22 November 2026: every collect
    and judge run read as one "never finished" plus one done)."""

    def test_one_run_per_phased_run(self):
        runs = hs.mini_runs_full(PHASED)
        self.assertEqual([(j, o) for j, _s, o, _g in runs], [
            ("co-gaceta-backfill", "ok"),
            ("vote-verdicts-judge", "ok"),
            ("history-backfill", "FAILED at jobs/history-backfill.sh: collect phase: exit 3"),
        ])

    def test_a_gap_printed_twice_in_a_run_counts_once(self):
        runs = hs.mini_runs_full(PHASED)
        self.assertEqual(runs[1][3], ["[gap] queue item refused: be:agenda:1: over 35 words"])

    def test_a_new_start_of_another_job_is_still_a_new_run(self):
        lines = PHASED[:2] + ["2026-11-21T20:45:09Z mini_run other-job (ref main)",
                              "2026-11-21T20:46:00Z mini_run other-job done"]
        runs = hs.mini_runs_full(lines)
        self.assertEqual([(j, o) for j, _s, o, _g in runs],
                         [("co-gaceta-backfill", "running"), ("other-job", "ok")])


class MiniLogTests(unittest.TestCase):
    def test_runs_and_outcomes(self):
        runs = hs.mini_runs(LOG, SINCE)
        self.assertEqual([(j, o) for j, _s, o in runs], [
            ("division-watch", "ok"),
            ("day-sweep", "FAILED at jobs/day-sweep.sh: exit 1"),
            ("eu-day-sweep", "running"),
        ])

    def test_a_wrapper_rerun_is_one_run(self):
        runs = hs.mini_runs(LOG, SINCE)
        self.assertEqual(sum(1 for j, _s, _o in runs if j == "division-watch"), 1)

    def test_runs_before_the_window_are_left_out(self):
        later = datetime.datetime(2026, 10, 9, 4, 0, tzinfo=UTC)
        self.assertEqual([j for j, _s, _o in hs.mini_runs(LOG, later)], ["eu-day-sweep"])


class SourceWarningTests(unittest.TestCase):
    """22 November 2026: Open States' bulk files answering with a sign-in page."""

    WEEKLY = """2026-11-20T10:00:01Z mini_run us-weekly (ref main)
  [gap] Open States bulk files now need a login: AK 34 answered with a web page, not a zip
  [gap] Open States bulk files now need a login: AL 2026rs answered with a web page, not a zip
2026-11-20T11:00:00Z mini_run us-weekly done
""".splitlines()

    def test_the_latest_weekly_says_it_every_morning(self):
        lines = hs.source_warnings(hs.mini_runs_full(self.WEEKLY))
        self.assertEqual(len(lines), 1)
        self.assertIn("Open States bulk files now need a login", lines[0])
        self.assertIn("2 session file(s)", lines[0])
        text = hs.render(NOW, [], [], [], None, warnings=lines)
        self.assertIn("*Sources that changed*", text)

    def test_a_later_clean_weekly_clears_it(self):
        clean = """2026-11-27T10:00:01Z mini_run us-weekly (ref main)
2026-11-27T11:00:00Z mini_run us-weekly done
""".splitlines()
        self.assertEqual(hs.source_warnings(hs.mini_runs_full(self.WEEKLY + clean)), [])
        self.assertNotIn("Sources that changed", hs.render(NOW, [], [], [], None, warnings=[]))

    def test_the_words_match_the_collectors(self):
        sys.path.insert(0, ROOT)
        from tools import us_states
        self.assertEqual(hs.BULK_LOGIN, us_states.BULK_LOGIN)


class MetaTokenTests(unittest.TestCase):
    """22 November 2026 (Chris: "Build ... 6"): the Ad Library token's expiry."""

    def setUp(self):
        import tempfile
        self.tmp = tempfile.mkdtemp()
        self.now = datetime.datetime(2026, 11, 22, 7, 30, tzinfo=UTC)

    def settings(self, text):
        with open(os.path.join(self.tmp, "settings"), "w") as fh:
            fh.write(text)

    def test_silent_without_the_date_or_far_from_it(self):
        self.assertEqual(hs.meta_token_lines(self.tmp, self.now), [])
        self.settings("META_AD_TOKEN_EXPIRES=2027-01-20\n")
        self.assertEqual(hs.meta_token_lines(self.tmp, self.now), [])

    def test_warns_ten_days_before_and_after(self):
        self.settings("X=1\nMETA_AD_TOKEN_EXPIRES='2026-11-30'\n")
        line = hs.meta_token_lines(self.tmp, self.now)[0]
        self.assertIn("expires 2026-11-30 (8 days)", line)
        self.settings("META_AD_TOKEN_EXPIRES=2026-11-01\n")
        self.assertIn("expired 2026-11-01", hs.meta_token_lines(self.tmp, self.now)[0])

    def test_a_refused_token_is_said_every_morning(self):
        log = """2026-11-17T15:20:01Z mini_run social-posts (ref main)
  [gap] mp-ads: three failures and nothing read: Meta Ad Library token refused (HTTP 400): renew it; stopping
2026-11-17T16:00:00Z mini_run social-posts done
""".splitlines()
        lines = hs.source_warnings(hs.mini_runs_full(log))
        self.assertEqual(len(lines), 1)
        self.assertIn("paid ads are not being read", lines[0])
        sys.path.insert(0, ROOT)
        from tools import mp_ads
        self.assertEqual(hs.META_REFUSED, mp_ads.TOKEN_REFUSED)


class BackfillLineTests(unittest.TestCase):
    """22 November 2026 (Chris: "Build ... 4"): the post backfill's progress."""

    def store(self, rows, scanned=()):
        import sqlite3
        import tempfile
        sys.path.insert(0, ROOT)
        from src import db
        path = os.path.join(tempfile.mkdtemp(), "s.db")
        conn = sqlite3.connect(path)
        conn.execute("CREATE TABLE member_contact (member_id INTEGER, kind TEXT, value TEXT)")
        conn.execute(db.SOCIAL_SEEN_SQL)
        conn.execute(db.SOCIAL_SCAN_SQL)
        conn.execute("INSERT INTO member_contact (member_id, kind, value) VALUES (1, 'x', 'https://x.com/someone')")
        for i, fetched in enumerate(rows):
            conn.execute("INSERT INTO social_seen (url, member_id, platform, found_via, found_on, fetched_on) "
                         "VALUES (?, 1, 'X', 'cdx', '2026-11-20', ?)", ("u{0}".format(i), fetched))
        for acct in scanned:
            conn.execute("INSERT INTO social_scan (platform, account, member_id, back_to, scanned_on) "
                         "VALUES ('X', ?, 1, '2024-01-01', '2026-11-20')", (acct,))
        conn.commit()
        conn.close()
        return path

    NOW = datetime.datetime(2026, 11, 22, 7, 30, tzinfo=UTC)

    def test_progress_and_a_finish_date(self):
        path = self.store(["2026-11-21"] * 7 + [None] * 70)
        line = hs.backfill_lines(path, self.NOW)[0]
        self.assertIn("70 post(s) still to read", line)
        self.assertIn("7 read in the last 7 days", line)
        self.assertIn("about 10 weeks", line)

    def test_nothing_read_lately(self):
        self.assertIn("none read in the last 7 days", hs.backfill_lines(self.store([None]), self.NOW)[0])

    def test_silent_when_done_or_absent(self):
        self.assertEqual(hs.backfill_lines(self.store(["2026-11-21"], scanned=("someone",)), self.NOW), [])
        self.assertEqual(hs.backfill_lines("/nonexistent/s.db", self.NOW), [])


class RenderTests(unittest.TestCase):
    def test_failures_unfinished_runs_and_new_sources_are_named(self):
        mini = hs.mini_runs(LOG, SINCE)
        github = [("Sunday pull", NOW, "completed", "failure"),
                  ("Provinces weekly", NOW, "completed", "failure"),
                  ("Provinces weekly", NOW - datetime.timedelta(hours=2), "completed", "failure"),
                  ("Holyrood weekly", NOW, "queued", ""),
                  ("Coverage watch", NOW, "completed", "success")]
        overdue = [("NI Assembly weekly last published 12 days ago", False),
                   ("eu_divisions holds NO ROWS AT ALL", True)]
        text = hs.render(NOW, mini, github, overdue, running_job=None)
        self.assertIn(":x: day-sweep", text)
        self.assertIn("eu-day-sweep", text)
        self.assertIn("never finished", text)
        self.assertIn(":x: Sunday pull", text)
        self.assertEqual(text.count("Provinces weekly"), 1)
        self.assertIn("Provinces weekly: failure x2", text)
        self.assertIn("Holyrood weekly: queued", text)
        self.assertIn("2 overdue, 1 new", text)
        self.assertLess(text.index("*NEW* eu_divisions"), text.index("NI Assembly"))

    def test_the_job_holding_the_lock_is_running_not_unfinished(self):
        mini = hs.mini_runs(LOG, SINCE)
        text = hs.render(NOW, mini, [], [], running_job="eu-day-sweep")
        self.assertNotIn("never finished", text)
        self.assertIn("running now: eu-day-sweep", text)

    def test_what_it_cannot_read_it_says(self):
        text = hs.render(NOW, None, None, None, None)
        self.assertIn("no Mini logs found", text)
        self.assertIn("could not read GitHub", text)
        self.assertIn("coverage is unknown", text)


class GitHubMinutesTests(unittest.TestCase):
    """The minutes line counts as billing does and tracks the going-private bar."""

    def test_each_job_rounds_up_and_skipped_jobs_are_free(self):
        jobs = [{"conclusion": "success", "started_at": "2026-10-09T10:00:00Z", "completed_at": "2026-10-09T10:00:05Z"},
                {"conclusion": "success", "started_at": "2026-10-09T10:00:00Z", "completed_at": "2026-10-09T10:02:01Z"},
                {"conclusion": "skipped", "started_at": "2026-10-09T10:00:00Z", "completed_at": "2026-10-09T10:09:00Z"},
                {"conclusion": None, "started_at": "2026-10-09T10:00:00Z", "completed_at": None}]
        self.assertEqual(hs.job_minutes(jobs), 1 + 3)

    def _rows(self, per_day, today_minutes=0):
        now = datetime.datetime(2026, 10, 20, 6, 30, tzinfo=UTC)
        rows = [(now - datetime.timedelta(hours=1), "workflow_dispatch", today_minutes)]
        for back, mins in enumerate(per_day, 1):      # back=1 is yesterday
            rows.append((now - datetime.timedelta(days=back, hours=1), "schedule", mins))
        return now, rows

    def test_streak_counts_whole_days_back_from_yesterday(self):
        now, rows = self._rows([20, 30, 59, 61, 10, 10, 10, 10], today_minutes=500)
        m = hs.minutes_summary(rows, now)
        self.assertEqual(m["streak"], 3)           # 20, 30, 59 -- then 61 breaks it
        self.assertEqual(m["week"], 20 + 30 + 59 + 61 + 10 + 10 + 10)

    def test_seven_quiet_days_say_ready(self):
        now, rows = self._rows([25] * 8)
        m = hs.minutes_summary(rows, now)
        self.assertEqual(m["streak"], 7)
        self.assertIn("ready to make the repo private", hs.render(now, [], [], [], None, m))

    def test_last_24h_is_split_by_trigger(self):
        now, rows = self._rows([25] * 8, today_minutes=40)
        text = hs.render(now, [], [], [], None, hs.minutes_summary(rows, now))
        self.assertIn("last 24h: 40 (hand-started 40)", text)
        self.assertIn("7 needed before going private", hs.render(now, [], [], [], None,
                      hs.minutes_summary(self._rows([25, 80] + [25] * 6)[1], now)))

    def test_unreadable_minutes_say_so(self):
        self.assertIn("could not count GitHub's minutes", hs.render(NOW, [], [], [], None, None))


if __name__ == "__main__":
    unittest.main()
