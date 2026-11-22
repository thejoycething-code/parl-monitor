"""campaign-brief-filler 0.1.2 (19 October 2026) in the generator.

Every RF4 row carries a suggested score labelled "(unapproved)" (a human
decides the final one), urgency means a dated decision within 10 days, and
the timeline carries the actions Evaluate measures. Fixture names are
invented.
"""

from __future__ import annotations

import datetime
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import brief_narratives as bn
import make_briefs as mb


class SuggestedScoreTests(unittest.TestCase):
    HINTS = ["RF#1 lines\nScore: audience 2 | money 3",
             "5CA: 40 with us\nOne ally helps.\nScore: 3 - one ally directly",
             "[CAMPAIGNER: your knowledge]",
             "The gain\nScore: 4 - a narrow new law",
             "The cost\nBacklash check: none\nScore: -14 - backlash"]

    def test_scores_come_from_the_score_lines(self):
        got = mb.suggested_scores(self.HINTS, rf1_score=2)
        self.assertEqual(got, {"RF#1": 2, "RF#2": 3, "RF#4/1": 4,
                               "RF#4/2": -10})

    def test_rf1_text_is_never_parsed_for_a_score(self):
        self.assertNotIn("RF#1", mb.suggested_scores(self.HINTS))

    def test_only_rf4_2_goes_negative(self):
        got = mb.suggested_scores(["", "Score: -2 - harm", "Score: -1", "",
                                   ""])
        self.assertEqual(got["RF#2"], 0)
        self.assertEqual(got["RF#3"], 0)

    def test_labels(self):
        self.assertEqual(mb.suggested_label(3),
                         "Suggested score 3 (unapproved).\n")
        self.assertEqual(mb.suggested_label(None),
                         "Suggested score: unavailable.\n")

    def test_labels_carry_the_row_range(self):
        """One label per row with its own range (sample brief review, 19
        October 2026): RF#1 is 0 to 10, only RF#4/2 runs -10 to +10."""
        self.assertEqual(mb.suggested_label(2, "RF#1"),
                         "Suggested score 2 (unapproved; range 0 to 10).\n")
        self.assertEqual(mb.suggested_label(0, "RF#4/2"),
                         "Suggested score 0 (unapproved; range -10 to "
                         "+10).\n")


class RuleScoreTests(unittest.TestCase):
    """Without a drafted narrative every row still gets a suggestion from
    the ladders and the monitor's own evidence (sample brief review, 19
    October 2026); a drafted Score: line always wins."""

    BILL = {"kind": "bill"}

    def test_all_five_rows_scored_without_a_narrative(self):
        hints = ["RF#1", "5CA: 94 with us", "[CAMPAIGNER: opponent]",
                 mb.RF4_GAIN_NEEDED, mb.RF4_COST_NEEDED]
        hints = mb.add_rule_scores(hints, mb.rule_scores(self.BILL, 94, 508))
        got = mb.suggested_scores(hints, rf1_score=2)
        self.assertEqual(got, {"RF#1": 2, "RF#2": 2, "RF#3": 1,
                               "RF#4/1": 4, "RF#4/2": 0})
        self.assertIn("provisional rule default, no drafted narrative yet",
                      hints[1])
        self.assertIn("not a committed alliance", hints[1])

    def test_a_drafted_score_wins(self):
        hints = ["RF#1", "One ally\nScore: 3 - one ally", "x", "y", "z"]
        hints = mb.add_rule_scores(hints, mb.rule_scores(self.BILL, 94, 508))
        self.assertEqual(mb.suggested_scores(hints)["RF#2"], 3)
        self.assertNotIn("rule default", hints[1])

    def test_no_evidence_scores_low(self):
        got = mb.rule_scores({"kind": "consultation"})
        self.assertEqual(got["RF#2"][0], 1)
        self.assertEqual(got["RF#3"][0], 0)
        self.assertEqual(got["RF#4/1"][0], 3)


class TimDefaultTests(unittest.TestCase):
    TODAY = datetime.date(2026, 10, 19)

    def test_candidates_are_listed_by_id(self):
        cands = [{"id": 16360, "title": "Statement for Life",
                  "signatures": 15652, "new_members": 804},
                 {"id": 15755, "title": "Mifepristone", "signatures": 6745,
                  "new_members": 133}]
        text = mb.tim_default(cands, self.TODAY)
        self.assertIn("16360 Statement for Life (15,652 signatures)", text)
        self.assertIn("launched 2024-10-19 to 2026-01-19", text)
        self.assertIn("[CAMPAIGNER: confirm]", text)

    def test_absence_is_stated_with_the_window(self):
        text = mb.tim_default([], self.TODAY)
        self.assertIn("None found", text)
        self.assertIn("2024-10-19 to 2026-01-19", text)


class UrgencyTests(unittest.TestCase):
    TODAY = datetime.date(2026, 10, 19)

    def urgency(self, deadline):
        return mb.urgency_of({"deadline": deadline}, self.TODAY)

    def test_ten_days_is_urgent_eleven_is_not(self):
        self.assertEqual(self.urgency("2026-10-29"),
                         "Urgent Campaign (10 days to 2026-10-29)")
        self.assertEqual(self.urgency("2026-10-30"),
                         "Non-Urgent Campaign (by default)")

    def test_a_passed_or_missing_date_is_not_urgent(self):
        self.assertEqual(self.urgency("2026-10-01"),
                         "Non-Urgent Campaign (by default)")
        self.assertEqual(self.urgency(None),
                         "Non-Urgent Campaign (by default)")


class TimelineTests(unittest.TestCase):
    def test_measurable_actions_planned_never_invented(self):
        rows = mb.build_timeline({"kind": "consultation",
                                  "next_key_date": "2026-12-01",
                                  "deadline": "2026-12-01",
                                  "stage": None})
        actions = [r[1] for r in rows]
        self.assertEqual(actions, ["Deadline", "Launch (planned)",
                                   "Paid boost (planned, if any)",
                                   "Delivery (planned)",
                                   "Report-back (planned)"])
        text = " ".join(" ".join(r) for r in rows)
        self.assertIn("WhatsApp", text)
        self.assertIn("UTM", text)
        self.assertIn("2026-11-27 (close: 2026-12-01)", text)

    def test_unknown_dates_are_tba(self):
        rows = mb.build_timeline({"kind": "bill", "next_key_date": None,
                                  "deadline": None})
        dates = {r[1]: r[0] for r in rows}
        self.assertEqual(dates["Delivery (planned)"], "TBA")
        self.assertEqual(dates["Report-back (planned)"], "TBA")


class JudgeChecksTests(unittest.TestCase):
    def test_rf2_and_rf3_are_optional_but_need_a_score_line(self):
        self.assertIn("rf2", bn.OPTIONAL)
        self.assertIn("rf3", bn.OPTIONAL)
        ids = [f for f, _ in mb.NARRATIVE_FIELDS]
        self.assertIn("rf2", ids)
        self.assertIn("rf3", ids)
        self.assertIn("Score:", mb.DRAFT_SYSTEM.split("- rf2:")[1])


class RulesVersionTests(unittest.TestCase):
    """A brief names the rules version that made it (19 October 2026): the
    monitor, Christopher's Claude skill and Atlas carry one number."""

    def test_the_version_is_the_skill_release(self):
        self.assertRegex(mb.RULES_VERSION,
                         r"^campaign-brief-filler \d+\.\d+\.\d+$")

    def test_every_brief_says_which_rules_made_it(self):
        subject = {"title": "Test Bill", "kind": "bill"}
        fields = {"campaign_name": "Test Bill", "general": [], "plan": [],
                  "prepare": [], "urgency": "Non-Urgent Campaign (by default)"}
        md = mb.render_markdown(subject, fields, ["a", "b", "c", "d", "e"],
                                [], "", [], "2026-10-19")
        self.assertIn("Generated by parl-monitor ({0} rules) on 2026-10-19"
                      .format(mb.RULES_VERSION), md)


if __name__ == "__main__":
    unittest.main()
