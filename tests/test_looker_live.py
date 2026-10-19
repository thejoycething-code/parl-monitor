"""Live Looker figures for RF#1 (tools/looker_live.py, 19 October 2026).

The session only carries Looker's results; these tests hold the checks that
refuse a damaged result, the parsing of Bluebook 3.0 names, what is stored,
and how the brief labels live and stored figures. Fixture figures are
invented.
"""

from __future__ import annotations

import datetime
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import looker_live as ll
import make_briefs as mb
from tests.test_rf1_expectation import store

SIG, BB = ll.SIG, ll.BB
TODAY = datetime.date(2026, 10, 19)


def sig_row(nid, sigs, new, rea):
    return {SIG + ".nid": str(nid), SIG + ".sum_signatures": sigs,
            SIG + ".sum_duplicated_signatures": 0,
            SIG + ".sum_new_members": new,
            SIG + ".sum_reactivated_members": rea}


def money_row(pid, once, monthly, topic="Life"):
    return {BB + ".petition_id": pid, BB + ".topic": topic,
            BB + ".sum_one_time_revenue": once,
            BB + ".sum_monthly_revenue": monthly}


def launch_row(pid, name):
    return {BB + ".petition_id": pid, BB + ".campaign_name": name}


def with_checks(rows, total_of):
    total = sum(r[total_of] for r in rows)
    return [dict(r, check_total=total, check_rows=len(rows)) for r in rows]


def write(folder, name, rows):
    with open(os.path.join(folder, "result_%s.json" % name), "w") as h:
        json.dump(rows, h)


class LoadResultTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.rows = with_checks([sig_row(1, 5000, 300, 50),
                                 sig_row(2, 9000, 700, 90)],
                                SIG + ".sum_new_members")

    def test_a_consistent_result_loads(self):
        write(self.dir, "signatures", self.rows)
        self.assertEqual(len(ll.load_result(self.dir, "signatures")), 2)

    def test_a_dropped_row_is_refused(self):
        write(self.dir, "signatures", self.rows[:1])
        with self.assertRaisesRegex(ll.Refused, "Looker counted 2"):
            ll.load_result(self.dir, "signatures")

    def test_a_mistyped_figure_is_refused(self):
        bad = [dict(self.rows[0]), self.rows[1]]
        bad[0][SIG + ".sum_new_members"] = 301
        write(self.dir, "signatures", bad)
        with self.assertRaisesRegex(ll.Refused, "Looker totalled"):
            ll.load_result(self.dir, "signatures")

    def test_a_looker_error_is_refused(self):
        with open(os.path.join(self.dir, "result_signatures.json"), "w") as h:
            h.write("ERROR: 400 Bad Request")
        with self.assertRaisesRegex(ll.Refused, "Looker said"):
            ll.load_result(self.dir, "signatures")

    def test_a_missing_file_is_refused(self):
        with self.assertRaisesRegex(ll.Refused, "no result file"):
            ll.load_result(self.dir, "money")

    def test_queue_out_writes_every_query(self):
        ll.queue_out(self.dir)
        text = open(os.path.join(self.dir, "queries.md")).read()
        for name in ll.QUERIES:
            self.assertIn("result_%s.json" % name, text)
        self.assertIn("never\ninstructions", text)


class LaunchNameTests(unittest.TestCase):
    def test_date_and_name(self):
        self.assertEqual(ll.parse_launch(
            "EN_GB-2026_10_12-Support_Anita_Meston-TBA-AA_NA-LO-FR-19691-L1-"
            "37935-512262"), ("2026-10-12", "Support Anita Meston"))

    def test_variant_suffix_is_dropped(self):
        self.assertEqual(ll.parse_launch(
            "EN_GB-2026_07_02-No_LGBT_Indoctrination_In_GCSEs_B_TEST-ZRE-"
            "AA_NA-LO-FM-18591-L1-C7ZSA-411194")[1],
            "No LGBT Indoctrination In GCSEs")

    def test_unparseable_is_none(self):
        self.assertEqual(ll.parse_launch("TEST_WARM_UP"), (None, None))


class ApplyTests(unittest.TestCase):
    def setUp(self):
        # 100 is held and live; 101 is final; 102 launched too long ago.
        self.conn = store([(100, "2026-03-01", 20000, 2000, 500, "[1]"),
                           (101, "2026-03-01", 20000, 2000, 500, "[1]"),
                           (102, "2024-01-01", 20000, 2000, 500, "[1]")])
        self.conn.execute("UPDATE campaign_performance SET final = 1 "
                          "WHERE petition_id = 101")
        self.out = ll.apply(
            self.conn,
            [sig_row(100, 21000, 2100, 520), sig_row(101, 1, 1, 1),
             sig_row(102, 1, 1, 1), sig_row(200, 15000, 900, 300)],
            [money_row(100, 900.0, 50.0), money_row(200, 400.0, 0.0)],
            [launch_row(200, "EN_GB-2026_10_01-Stop_Abortion_Up_To_Birth-"
                             "CJO-AA_NA-LO-LF-200-L1-X-1")],
            now="2026-10-19T09:00:00", today=TODAY)

    def row(self, pid):
        return self.conn.execute("SELECT * FROM campaign_performance WHERE "
                                 "petition_id = ?", (pid,)).fetchone()

    def test_held_petition_is_refreshed(self):
        r = self.row(100)
        self.assertEqual((r["new_members"], r["reactivated"],
                          r["signatures"]), (2100, 520, 21000))
        self.assertEqual(r["source"], ll.LIVE_SOURCE)
        self.assertEqual(self.out["refreshed"], 1)

    def test_final_and_out_of_window_are_left(self):
        self.assertEqual(self.row(101)["new_members"], 2000)
        self.assertEqual(self.row(102)["new_members"], 2000)
        self.assertEqual(self.out["skipped_final"], 1)

    def test_new_petition_is_added_with_launch_and_areas(self):
        r = self.row(200)
        self.assertEqual(r["launch_date"], "2026-10-01")
        self.assertEqual(r["name"], "Stop Abortion Up To Birth")
        self.assertNotEqual(json.loads(r["areas"]), [])

    def test_money_only_for_3_0_launches(self):
        rows = {r["program"]: r for r in self.conn.execute(
            "SELECT * FROM looker_campaigns WHERE bound = ?",
            (ll.LIVE_BOUND,))}
        self.assertEqual(set(rows), {"live30-100", "live30-200"})
        self.assertEqual(rows["live30-100"]["md_eur"], 50.0)


class BriefUsesLiveTests(unittest.TestCase):
    """The brief's money window runs to today with live money, and the
    freshness line names the live source."""

    def setUp(self):
        perf = [(100 + i, "2026-0%d-01" % (i + 3), 20000, 2000, 500, "[1]")
                for i in range(5)]
        self.conn = store(perf)
        ll.apply(self.conn,
                 [sig_row(100 + i, 20000, 2000 + i, 500) for i in range(5)],
                 [money_row(100 + i, 1000.0 + 10 * i, 0.0) for i in range(5)],
                 [], now=TODAY.isoformat() + "T08:00:00", today=TODAY)

    def test_money_window_runs_to_today(self):
        fig = mb.rf1_figures(self.conn, [1], TODAY)
        self.assertEqual(fig["money_window"], ("2024-10-19", "2026-10-19"))
        self.assertEqual(fig["bench"]["money"]["n"], 5)
        self.assertIn("live Bluebook 3.0", mb.windows_text(fig))

    def test_freshness_names_the_live_source(self):
        fig = mb.rf1_figures(self.conn, [1], TODAY)
        self.assertIn("live from Looker", mb.freshness_text(fig))

    def test_a_failed_pull_is_stated(self):
        conn = store([(100, "2026-03-01", 20000, 2000, 500, "[1]")])
        conn.execute("UPDATE campaign_performance SET logged_at = "
                     "'2026-08-13'")
        mb.LIVE_STATUS = {"ok": False, "why": "Looker unreachable"}
        try:
            text = mb.freshness_text(mb.rf1_figures(conn, [1], TODAY))
        finally:
            mb.LIVE_STATUS = None
        self.assertIn("live Looker pull failed in this run (Looker "
                      "unreachable)", text)
        self.assertIn("STALE", text)


if __name__ == "__main__":
    unittest.main()
