"""RF#1's comment and suggested score (Christopher, 12 October 2026;
definitions and cohort from campaign-brief-filler 0.1.2, 19 October 2026).

He scores every RF4 question at Plan, so RF#1 carries labelled lines --
expected figures, definitions, comparables, the EN GB benchmark, the score
arithmetic, channels -- and a Plan score when the numbers allow one. The
lifetime basis (the store) and the email-series basis (Bluebook) are never
mixed, and the cell names the one it uses. Fixture names are invented.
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
from tests.test_rf1_expectation import CREATE_PERF

LOOKER = ("CREATE TABLE looker_campaigns (program TEXT PRIMARY KEY, "
          "list_name TEXT, campaign_name TEXT, bound TEXT, looker_topic TEXT, "
          "start_date TEXT, signatures INTEGER, new_members INTEGER, "
          "otd_eur REAL, md_eur REAL, sent_emails INTEGER, areas TEXT, "
          "logged_at TEXT, area_source TEXT)")
TODAY = datetime.date(2026, 10, 12)


def store(perf, looker=()):
    """perf: (pid, launch, sigs, new, reactivated, areas);
    looker: (pid, start, sigs, otd, md[, areas])."""
    conn = db.init_db(db.connect(":memory:"))
    conn.execute("DROP TABLE campaign_performance")
    conn.execute("DROP TABLE looker_campaigns")
    conn.execute(CREATE_PERF)
    conn.execute(LOOKER)
    for pid, launch, sig, new, rea, areas in perf:
        conn.execute("INSERT INTO campaign_performance (petition_id, name, "
                     "launch_date, signatures, new_members, reactivated, "
                     "areas) VALUES (?,?,?,?,?,?,?)",
                     (pid, "Campaign %d" % pid, launch, sig, new, rea, areas))
    for row in looker:
        pid, start, sig, otd, md = row[:5]
        areas = row[5] if len(row) > 5 else None
        conn.execute("INSERT INTO looker_campaigns (program, list_name, "
                     "start_date, signatures, otd_eur, md_eur, area_source, "
                     "areas, logged_at) VALUES (?, 'EN_GB', ?, ?, ?, ?, ?, ?, "
                     "'2026-10-12')", ("p%d" % pid, start, sig, otd, md,
                                       "petition-id join (%d)" % pid, areas))
    conn.commit()
    return conn


class BandTests(unittest.TestCase):
    NET = {25: 714, 50: 1692, 75: 3117, 90: 6578, "n": 102}
    MONEY = {25: 605, 50: 1417, 75: 2035, 90: 3249, "n": 89}

    def test_audience_bands(self):
        band = lambda v: mb.rf1_band(v, self.NET, mb.AUDIENCE_STEPS)[0]
        # Option 1 (Christopher, 19 October 2026): the money ladder, so
        # 2,500 (about P65 on EN GB) is band 3.
        self.assertEqual([band(0), band(100), band(714), band(1692),
                          band(2500), band(3117), band(6578), band(13156)],
                         [0, 1, 2, 3, 3, 4, 5, 6])

    def test_money_bands(self):
        band = lambda v: mb.rf1_band(v, self.MONEY, mb.MONEY_STEPS)[0]
        self.assertEqual([band(100), band(605), band(1417), band(2035),
                          band(3249), band(6498)], [1, 2, 3, 4, 5, 6])

    def test_never_above_ten(self):
        self.assertEqual(mb.rf1_band(10 ** 9, self.NET,
                                     mb.AUDIENCE_STEPS)[0], 10)

    def test_reason_names_the_interval(self):
        _, why = mb.rf1_band(2841, self.NET, mb.AUDIENCE_STEPS)
        self.assertEqual(why, "2,841 is between the median (1,692) and p75 "
                              "(3,117) = 3")


class CommentTests(unittest.TestCase):
    """campaign-brief-filler 0.1.2 (19 October 2026): audience additions
    before unsubscribes, the topic cohort's medians and bands, and the
    sub-topic -> topic -> unavailable fallback."""

    def _comps(self, n=5, areas="[6]", money_areas="[6]"):
        perf = [(100 + i, "2026-0%d-01" % (i + 1), 20000 + i,
                 2000 + 100 * i, 500, areas) for i in range(n)]
        # Money only where attribution is complete (before February 2026).
        looker = [(100 + i, "2025-12-01", 20000, 1000.0 + 100 * i, 100.0,
                   money_areas) for i in range(n)]
        return store(perf, looker)

    def test_lines_in_order_with_a_score(self):
        conn = self._comps()
        text, score = mb.rf1_comment(conn, [6], "Acquisition", TODAY)
        lines = text.splitlines()
        self.assertTrue(lines[0].startswith(
            "Expected by the end of the classical series: "))
        self.assertIn("audience additions before unsubscribes", lines[0])
        self.assertIn("raised (email attributed)", lines[0])
        self.assertTrue(lines[1].startswith(
            "Audience additions = new members + reactivated, all sources"))
        self.assertIn("one-time + first monthly donations, email attributed",
                      lines[1])
        self.assertTrue(lines[2].startswith("Basis: lifetime totals"))
        self.assertIn("matching definitions", lines[2])
        self.assertNotIn("like for like", text)
        self.assertIn("5 campaigns on the sub-topic", lines[3])
        # Each input states its own window (sample brief review, 19
        # October 2026): audience to today, money to the attribution cutoff.
        self.assertIn("audience from campaigns launched 2024-10-12 to "
                      "2026-10-12", lines[3])
        self.assertIn("\u20ac from campaigns started 2024-02-01 to "
                      "2026-01-31", lines[3])
        self.assertTrue(lines[4].startswith("Data freshness:"))
        self.assertTrue(lines[5].startswith("Why these numbers"))
        self.assertRegex(lines[6], r"^Campaign \d+ \(\d+, [A-Z][a-z]+ 2026\): "
                                   r"[\d,]+ signatures \| [\d,]+ new \| "
                                   r"[\d,]+ reactivated \| audience [\d,]+ \| ")
        score_line = next(ln for ln in lines if ln.startswith("Score:"))
        self.assertIn("RF#1 = 85% x", score_line)
        self.assertIn("rounded to {0}".format(score), score_line)
        # The cohort's own medians against its own bands: an ordinary
        # campaign, 3 on both inputs since option 1 (19 October 2026).
        self.assertEqual(score, 3)
        self.assertTrue(any(ln.startswith("Channels:") for ln in lines))
        self.assertFalse(any(ln.startswith("* ") for ln in lines))

    def test_unsubscribes_are_never_subtracted(self):
        conn = self._comps()
        text, _ = mb.rf1_comment(conn, [6], "Acquisition", TODAY)
        # medians: new 2,200 + reactivated 500
        self.assertIn("2,700 audience additions before unsubscribes", text)

    def test_purpose_sets_the_weights(self):
        text, _ = mb.rf1_comment(self._comps(), [6], "Fundraising", TODAY)
        self.assertIn("RF#1 = 30% x", text)

    def test_thin_sub_topic_widens_to_the_topic_with_both_counts(self):
        # Area 6 has 3 campaigns; area 9 (same topic, Family & Education)
        # adds 3 more: the topic cohort of 6 is used, and the cell says so.
        perf = ([(100 + i, "2026-03-01", 20000, 2000, 500, "[6]")
                 for i in range(3)]
                + [(200 + i, "2026-04-01", 20000, 2000, 500, "[9]")
                   for i in range(3)])
        looker = [(100 + i, "2025-12-01", 20000, 1000.0, 100.0, "[6]")
                  for i in range(3)] + [
                  (200 + i, "2025-12-01", 20000, 1000.0, 100.0, "[9]")
                  for i in range(3)]
        text, score = mb.rf1_comment(store(perf, looker), [6], "Acquisition",
                                     TODAY)
        self.assertIn("6 campaigns on the whole topic (sub-topic had 3, "
                      "under 5)", text)
        self.assertIsNotNone(score)

    def test_thin_topic_is_unavailable(self):
        conn = self._comps(n=3)
        text, score = mb.rf1_comment(conn, [6], "Acquisition", TODAY)
        self.assertIsNone(score)
        self.assertIn("unavailable: thin cohort (sub-topic 3, topic 3", text)
        self.assertIn("Score: unavailable: thin cohort for audience", text)
        self.assertIn("series*:", text)
        self.assertIn("Suggested: the cohort medians.", text)
        self.assertIn("* Thin cohort", text)
        self.assertIn("[CAMPAIGNER", text)

    def test_other_topics_never_count(self):
        # Area 1 is Life: five Life campaigns say nothing about area 6.
        conn = self._comps(areas="[1]", money_areas="[1]")
        _, score = mb.rf1_comment(conn, [6], "Acquisition", TODAY)
        self.assertIsNone(score)

    def test_benchmark_windows(self):
        """Audience: launched in the last 24 months, >= 3,000 sigs.
        Money: the 24 months before MONEY_COMPLETE_BEFORE."""
        conn = store([(1, "2024-11-01", 5000, 100, 0, "[1]"),
                      (2, "2024-09-01", 5000, 999, 0, "[1]"),
                      (3, "2026-01-01", 2000, 999, 0, "[1]")],
                     [(1, "2024-03-01", 5000, 100.0, 10.0, "[1]"),
                      (2, "2024-01-01", 5000, 999.0, 0.0, "[1]"),
                      (3, "2026-03-01", 5000, 999.0, 0.0, "[1]")])
        b = mb.rf1_benchmark(conn, TODAY)
        self.assertEqual(b["net"]["n"], 1)
        self.assertEqual(b["net"][50], 100)
        self.assertEqual(b["money"]["n"], 1)
        self.assertEqual(b["money"][50], 110.0)

    def test_series_figures_are_a_note_never_scored(self):
        conn = self._comps()
        plain, plain_score = mb.rf1_comment(conn, [6], "Acquisition", TODAY)
        text, score = mb.rf1_comment(
            conn, [6], "Acquisition", TODAY,
            series={"new": 1200, "reactivated": 300, "unsubscribes": 150,
                    "eur": 1000})
        self.assertIn("Email-series note (Bluebook, not scored): 1,200 new | "
                      "300 reactivated | 150 unsubscribes | net 1,350", text)
        self.assertEqual(score, plain_score)


class PlanScoreInCsvTests(unittest.TestCase):
    def test_rf1_plan_score_written_others_blank(self):
        import csv
        import tempfile
        subject = {"title": "Example", "slug": "example", "nation": None}
        fields = {"general": [], "plan": [], "prepare": [],
                  "urgency": "Non-Urgent"}
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "b.csv")
            mb.write_csv(path, subject, fields, ["a\nb", "", "", "", ""], [],
                         [], TODAY, rf4_scores={"RF#1": 3})
            with open(path, encoding="utf-8") as handle:
                rows = list(csv.reader(handle))
        rf = {r[0]: r for r in rows if r and r[0] in dict(mb.RF4)}
        self.assertEqual(rf["RF#1"][2], "3")
        self.assertEqual(rf["RF#2"][2], "")
        total = [r for r in rows if r and r[0] == "TOTAL IF WE WIN"][0]
        self.assertEqual(total[2], "0")



class FreshnessTests(unittest.TestCase):
    """The brief says how old the campaign results are, and flags stale
    data inside the brief, not only on the console (sample brief review,
    19 October 2026: 67 days old and the brief never said so)."""

    def _fig(self, logged, today):
        conn = store([(100 + i, "2026-03-01", 20000, 2000, 500, "[6]")
                      for i in range(5)], [])
        conn.execute("UPDATE campaign_performance SET logged_at = ?",
                     (logged,))
        return mb.rf1_figures(conn, [6], today)

    def test_fresh_data_states_its_date(self):
        text = mb.freshness_text(self._fig("2026-10-01T09:00:00", TODAY))
        self.assertIn("last logged 2026-10-01 (11 days", text)
        self.assertNotIn("STALE", text)

    def test_stale_data_is_flagged(self):
        text = mb.freshness_text(self._fig("2026-08-13T17:56:09", TODAY))
        self.assertIn("STALE", text)
        self.assertIn("campaigns launched since 2026-08-13 are missing", text)


if __name__ == "__main__":
    unittest.main()
