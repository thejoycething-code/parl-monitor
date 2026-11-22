"""RF#1's numerical expectation table.

Antonio, #campaigns 2026-08-19: record what a campaign is EXPECTED to achieve
numerically at Planning, so Evaluate compares a number with a number rather
than with narrative. Since the sample brief review (19 October 2026) the table
is built from the same cohort as the RF#1 comment: the expected cell is the
cohort median, labelled suggested, and the comment and the table can no longer
disagree.
"""

from __future__ import annotations

import datetime
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db
import make_briefs as mb


# campaign_performance and looker_campaigns are in db.SCHEMA (campaign-brief-
# filler 0.1.2); store() drops them and builds these, so a test can leave the
# Looker table out. Mirrored verbatim from the live table rather than
# approximated, so a column rename upstream fails here.
CREATE_PERF = (
    "CREATE TABLE campaign_performance (petition_id INTEGER PRIMARY KEY, "
    "name TEXT, launch_date TEXT, last_activity TEXT, new_members INTEGER, "
    "reactivated INTEGER, signatures INTEGER, areas TEXT, source TEXT, "
    "logged_at TEXT, raised_eur REAL, donations_once INTEGER, "
    "donations_monthly INTEGER, monthly_12mo_eur REAL, final INTEGER)")

LOOKER = ("CREATE TABLE looker_campaigns (program TEXT PRIMARY KEY, "
          "list_name TEXT, campaign_name TEXT, bound TEXT, looker_topic TEXT, "
          "start_date TEXT, signatures INTEGER, new_members INTEGER, "
          "otd_eur REAL, md_eur REAL, sent_emails INTEGER, areas TEXT, "
          "logged_at TEXT, area_source TEXT)")
TODAY = datetime.date(2026, 10, 12)


def store(perf, looker=(), with_looker=True):
    """perf: (pid, launch, sigs, new, reactivated, areas);
    looker: (pid, start, sigs, otd, md, areas[, list_name])."""
    conn = db.init_db(db.connect(":memory:"))
    conn.execute("DROP TABLE campaign_performance")
    conn.execute("DROP TABLE looker_campaigns")
    conn.execute(CREATE_PERF)
    if with_looker:
        conn.execute(LOOKER)
    for pid, launch, sig, new, rea, areas in perf:
        conn.execute("INSERT INTO campaign_performance (petition_id, name, "
                     "launch_date, signatures, new_members, reactivated, "
                     "areas, logged_at) VALUES (?,?,?,?,?,?,?,"
                     "'2026-10-01')",
                     (pid, "Campaign %d" % pid, launch, sig, new, rea, areas))
    for row in looker:
        pid, start, sig, otd, md, areas = row[:6]
        list_name = row[6] if len(row) > 6 else "EN_GB"
        conn.execute("INSERT INTO looker_campaigns (program, list_name, "
                     "start_date, signatures, otd_eur, md_eur, area_source, "
                     "areas, logged_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, "
                     "'2026-10-12')", ("p%d" % pid, list_name, start, sig,
                                       otd, md,
                                       "petition-id join (%d)" % pid, areas))
    conn.commit()
    return conn


def five(areas="[6]"):
    """Five ordinary campaigns with complete money."""
    perf = [(100 + i, "2026-0%d-01" % (i + 1), 20000 + 1000 * i,
             2000 + 100 * i, 500, areas) for i in range(5)]
    looker = [(100 + i, "2025-12-01", 20000, 1000.0 + 100 * i, 100.0, areas)
              for i in range(5)]
    return store(perf, looker)


METRICS = ["Expected signatures", "Expected new members",
           "Expected reactivated members", "Expected unsubscribes",
           "Expected audience additions", "Expected EUR raised"]


def table(conn, areas=(6,)):
    return {m: (e, b) for m, e, b in
            mb.rf1_expectation(conn, list(areas), TODAY)}


class SameCohortTests(unittest.TestCase):
    """The table and the RF#1 comment quote the same figures."""

    def test_metrics_always_returned_in_order_with_three_cells(self):
        rows = mb.rf1_expectation(five(), [6], TODAY)
        self.assertEqual([r[0] for r in rows], METRICS)
        self.assertTrue(all(len(r) == 3 for r in rows))

    def test_expected_cells_match_the_rf1_comment(self):
        conn = five()
        comment, _ = mb.rf1_comment(conn, [6], "Acquisition", TODAY)
        t = table(conn)
        # Medians: signatures 22,000, new 2,200, reactivated 500,
        # audience 2,700, EUR 1,300 (one-time 1,200 + monthly 100).
        self.assertEqual(t["Expected signatures"][0], "22,000")
        self.assertEqual(t["Expected new members"][0], "2,200")
        self.assertEqual(t["Expected reactivated members"][0], "500")
        self.assertEqual(t["Expected audience additions"][0], "2,700")
        self.assertEqual(t["Expected EUR raised"][0], "€1,300")
        self.assertIn("22,000 signatures | 2,200 new members | 500 "
                      "reactivated | 2,700 audience additions before "
                      "unsubscribes | €1,300 raised", comment)

    def test_basis_names_the_same_cohort_and_window(self):
        basis = table(five())["Expected signatures"][1]
        self.assertIn("n=5", basis)
        self.assertIn("launched 2024-10-12 to 2026-10-12", basis)
        self.assertIn("5 campaigns on the sub-topic", basis)

    def test_a_distribution_backs_each_figure(self):
        basis = table(five())["Expected new members"][1]
        for token in ("median", "p25", "p75", "n="):
            self.assertIn(token, basis)

    def test_rows_below_the_floor_are_not_in_the_cohort(self):
        perf = [(100 + i, "2026-03-01", 20000, 2000, 500, "[6]")
                for i in range(5)] + [(200, "2026-03-01", 139, 3, 0, "[6]")]
        basis = table(store(perf))["Expected signatures"][1]
        self.assertIn("n=5", basis)
        self.assertIn("3,000+ signatures", basis)


class MoneyTests(unittest.TestCase):
    """One revenue definition: one-time + first monthly, email attributed."""

    def test_money_is_one_time_plus_first_monthly(self):
        money = table(five())["Expected EUR raised"][1]
        self.assertIn("One-time + first monthly donations, email attributed",
                      money)
        self.assertNotIn("One-time donations only", money)

    def test_money_states_its_own_window(self):
        money = table(five())["Expected EUR raised"][1]
        self.assertIn("started 2024-02-01 to 2026-01-31", money)
        self.assertIn("incomplete from 2026-02-01", money)

    def test_campaigns_after_attribution_stops_give_no_money(self):
        perf = [(100 + i, "2026-03-01", 20000, 2000, 500, "[6]")
                for i in range(5)]
        looker = [(100 + i, "2026-03-02", 20000, 0.0, 0.0, "[6]")
                  for i in range(5)]
        expected, money = table(store(perf, looker))["Expected EUR raised"]
        self.assertEqual(expected, "[CAMPAIGNER]")
        self.assertIn("NOT HELD", money)

    def test_only_en_gb_looker_rows_are_used(self):
        perf = [(100 + i, "2026-03-01", 20000, 2000, 500, "[6]")
                for i in range(5)]
        looker = [(100 + i, "2025-12-01", 20000, 5000.0, 0.0, "[6]", "DE")
                  for i in range(5)]
        self.assertIn("NOT HELD",
                      table(store(perf, looker))["Expected EUR raised"][1])

    def test_a_missing_looker_table_does_not_break_the_brief(self):
        perf = [(100 + i, "2026-03-01", 20000, 2000, 500, "[6]")
                for i in range(5)]
        rows = mb.rf1_expectation(store(perf, with_looker=False), [6], TODAY)
        self.assertEqual(len(rows), 6)


class ThinAndEmptyTests(unittest.TestCase):
    def test_thin_cohort_leaves_the_figure_to_the_campaigner(self):
        perf = [(100 + i, "2026-03-01", 20000, 2000, 500, "[6]")
                for i in range(3)]
        expected, basis = table(store(perf))["Expected signatures"]
        self.assertEqual(expected, "[CAMPAIGNER]")
        self.assertIn("No usable RF#1 cohort", basis)

    def test_an_empty_store_does_not_raise(self):
        rows = mb.rf1_expectation(store([]), [1], TODAY)
        self.assertEqual(len(rows), 6)

    def test_unsubscribes_are_not_held_and_never_subtracted(self):
        expected, basis = table(five())["Expected unsubscribes"]
        self.assertEqual(expected, "[CAMPAIGNER]")
        self.assertIn("NOT HELD", basis)
        self.assertIn("never subtracted", basis)

    def test_no_cell_breaks_the_markdown_table(self):
        """A "|" inside a cell splits the Markdown row (sample brief
        review, 19 October 2026)."""
        for _m, expected, basis in mb.rf1_expectation(five(), [6], TODAY):
            self.assertNotIn("|", expected + basis)

    def test_freshness_is_stated_in_the_table(self):
        basis = table(five())["Expected signatures"][1]
        self.assertIn("Data freshness: campaign results last logged "
                      "2026-10-01", basis)


class RenderTests(unittest.TestCase):
    """Expected ships filled (suggested), Actual and Delta blank, and the CSV
    shape does not change."""

    SUBJECT = {"title": "T", "kind": "bill", "slug": "s", "areas": [1],
               "url": "", "next_key_date": None}
    FIELDS = {"general": [("a", "b")], "plan": [("c", "d")],
              "prepare": [("e", "f")], "urgency": "ROUTINE"}
    HINTS = ["h1", "h2", "h3", "h4", "h5"]
    EXPECT = [("Expected signatures", "100", "median 100 (n=3)"),
              ("Expected new members", "5", "median 5 (n=3)"),
              ("Expected EUR raised", "[CAMPAIGNER]", "NOT HELD")]

    def test_markdown_fills_expected_and_leaves_actual_blank(self):
        out = mb.render_markdown(self.SUBJECT, self.FIELDS, self.HINTS,
                                 self.EXPECT, "", [], datetime.date(2026, 8, 20))
        self.assertIn("## RF#1 numerical expectation", out)
        self.assertNotIn("BLANK on purpose", out)
        row = [l for l in out.splitlines()
               if l.startswith("| Expected signatures")][0]
        cells = [c.strip() for c in row.split("|")[1:-1]]
        self.assertEqual(cells[1], "100")
        self.assertEqual(cells[2], "")
        self.assertEqual(cells[3], "")
        self.assertIn("median 100", cells[4])

    def test_csv_block_keeps_the_seven_column_shape(self):
        """The CSV is pasted into the Brief template, so a different column
        count in this block would break the paste. RF#1's expected/actual/delta
        reuses the existing Plan/Evaluate/Delta geometry exactly."""
        import csv as csvmod
        import tempfile
        path = os.path.join(tempfile.mkdtemp(), "b.csv")
        mb.write_csv(path, self.SUBJECT, self.FIELDS, self.HINTS, self.EXPECT,
                     [], datetime.date(2026, 8, 20))
        rows = list(csvmod.reader(open(path)))
        start = [n for n, r in enumerate(rows)
                 if r and r[0] == "RF#1 NUMERICAL EXPECTATION"][0]
        self.assertEqual(len(rows[start + 1]), 7)
        body = rows[start + 2:start + 5]
        for r in body:
            self.assertEqual(len(r), 7)
            self.assertEqual(r[4], "", "Actual (Evaluate) must ship blank")
        self.assertEqual(body[0][2], "100")

    def test_rf4_rows_without_a_score_stay_blank(self):
        import csv as csvmod
        import tempfile
        path = os.path.join(tempfile.mkdtemp(), "b.csv")
        mb.write_csv(path, self.SUBJECT, self.FIELDS, self.HINTS, self.EXPECT,
                     [], datetime.date(2026, 8, 20),
                     rf4_scores={"RF#1": 2})
        rows = [r for r in csvmod.reader(open(path))
                if len(r) == 7 and r[0].startswith("RF#") and r[1]]
        self.assertEqual(len(rows), len(mb.RF4))
        self.assertEqual(rows[0][2], "2")
        self.assertTrue(all(r[2] == "" for r in rows[1:]))


if __name__ == "__main__":
    unittest.main()
