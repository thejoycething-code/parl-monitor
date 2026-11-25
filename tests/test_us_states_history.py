"""The US states' past sessions (tools/us_states_history.py, 25 November
2026): which sessions are due, a whole read through the weekly's reader, the
resume, the stop at a login page, and the history plan."""

import io
import os
import sys
import unittest
from contextlib import redirect_stdout
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import us_states as S  # noqa: E402
import us_states_history as H  # noqa: E402
from src import db, history_backfill as hb, history_plans  # noqa: E402
from tests.test_us_states import FakeClient, fixture  # noqa: E402

TODAY = "2026-11-25"


def session(st, sess, start, url="https://data.openstates.org/csv/latest/{0}_{1}.zip", end=None):
    return {"state": st, "session": sess, "name": sess, "classification": "primary",
            "start_date": start, "end_date": end,
            "zip_url": url.format(st.upper(), sess) if url else None, "zip_updated": "2025-01-02T00:00:00"}


BY_STATE = {
    "wy": [session("wy", "2026", "2026-02-09"), session("wy", "2019", "2019-01-08"),
           session("wy", "2018", "2018-02-12")],
    "tx": [session("tx", "86R", "2019-01-08"), session("tx", "84R", "2015-01-13", url=None),
           session("tx", "89R", "2025-01-14")],
}


def store():
    return db.init_db(db.connect(":memory:"))


class DueTests(unittest.TestCase):
    def test_past_sessions_in_the_years_newest_first_current_left_to_the_weekly(self):
        conn = store()
        todo, no_file, held = H.due(conn, BY_STATE, ["tx", "wy"], 2015, 2026, TODAY)
        got = [(s["state"], s["session"]) for s in todo]
        self.assertNotIn(("wy", "2026"), got)          # current: the weekly's
        self.assertEqual(got, [("wy", "2019"), ("tx", "86R"), ("wy", "2018")])   # TX 89R: current
        self.assertEqual(no_file, 1)                    # TX 84R has no bulk file
        self.assertEqual(held, 0)
        dates = [s["start_date"] for s in todo]
        self.assertEqual(dates, sorted(dates, reverse=True))

    def test_a_year_only_and_a_read_session_is_held(self):
        conn = store()
        for s in BY_STATE["wy"]:
            S.store_session_meta(conn, s, TODAY)
        conn.execute("UPDATE uss_sessions SET read_at=? WHERE state='wy' AND session='2019'", (TODAY,))
        todo, _no, held = H.due(conn, BY_STATE, ["wy", "tx"], 2019, 2019, TODAY)
        self.assertEqual([(s["state"], s["session"]) for s in todo], [("tx", "86R")])
        self.assertEqual(held, 1)


class RunTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "s.db")
        conn = db.init_db(db.connect(self.path))
        for st in BY_STATE:
            for s in BY_STATE[st]:
                S.store_session_meta(conn, s, TODAY)
        conn.commit()
        conn.close()

    def tearDown(self):
        self.tmp.cleanup()

    def conn(self):
        return db.connect(self.path)

    def run_main(self, client, argv=("--from-year", "2018", "--to-year", "2019")):
        out = io.StringIO()
        with mock.patch.object(H.S, "openstates_key", return_value=None), \
                mock.patch.object(H, "HttpClient", return_value=client), redirect_stdout(out):
            rc = H.main(list(argv) + ["--states", "wy", "--db", self.path,
                                      "--raw-dir", self.tmp.name])
        return rc, out.getvalue()

    def test_reads_each_past_file_whole_then_resumes_past_it(self):
        wy = fixture("WY_2026_csv_trimmed.zip")
        client = FakeClient({"WY_2019": wy, "WY_2018": wy})
        rc, out = self.run_main(client)
        self.assertEqual(rc, 0, out)
        self.assertIn("2 session(s) read", out)
        conn = self.conn()
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM uss_sessions WHERE read_at IS NOT NULL "
                                      "AND state='wy'").fetchone()[0], 2)
        self.assertGreater(conn.execute("SELECT COUNT(*) FROM uss_bills").fetchone()[0], 0)
        conn.close()
        again = FakeClient({"WY_2019": wy, "WY_2018": wy})
        rc, out = self.run_main(again)
        self.assertEqual(rc, 0)
        self.assertFalse(again.asked)                   # nothing left to read
        self.assertIn("0 to read, 2 already read", out)

    def test_a_login_page_stops_the_run_and_is_never_worked_around(self):
        page = b"<!DOCTYPE html><html><body>Please log in to download</body></html>"
        client = FakeClient({"WY_2019": page, "WY_2018": fixture("WY_2026_csv_trimmed.zip")})
        rc, out = self.run_main(client)
        self.assertEqual(rc, 3)
        self.assertIn(H.LOGIN_STOP, out)
        self.assertEqual(len(client.asked), 1)          # stopped at the first
        self.assertRegex(out, hb.HOST_CLOSED)           # the history run stops too
        self.assertEqual(hb.outcome(3, out), ("partial", True))

    def test_the_last_line_says_more_is_left_when_files_failed(self):
        rc, out = self.run_main(FakeClient({}))
        self.assertEqual(rc, 3)
        self.assertIn("2 session(s) left; the rest next run", out.strip().splitlines()[-1])


class PlanTests(unittest.TestCase):
    def test_the_plan_reads_a_year_a_period_back_to_2010_and_not_in_the_drain(self):
        p = history_plans.all_plans()[("us", "states")]
        self.assertEqual(p.status, "ready")
        self.assertFalse(p.auto)
        labels = [x.label for x in p.periods]
        self.assertEqual(labels[-1], "2010")
        self.assertEqual(labels, sorted(labels, reverse=True))
        self.assertEqual(p.periods[-1].argv[:5], ("tools/us_states_history.py", "--from-year", "2010",
                                                  "--to-year", "2010"))
        import history_backfill as tool
        self.assertNotIn(("us", "states"), tool.auto_keys(store(), {("us", "states"): p}, "2010-01-01"))

    def test_the_job_names_its_own_heartbeat_and_collects_outside_the_lock(self):
        from tools import coverage
        src = open(os.path.join(ROOT, "jobs", "us-states-history-backfill.sh")).read()
        self.assertIn('GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-US states history}"', src)
        self.assertIn("US states history", coverage.ON_DEMAND)
        self.assertIn("\n# mini_run: collect-outside-lock\n", src)
        self.assertIn("HB_COUNTRY=us HB_KIND=states", src)


if __name__ == "__main__":
    unittest.main()
