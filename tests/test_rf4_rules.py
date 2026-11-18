"""RF4 scoring-rule summaries in generated briefs.

Agreed with the UK team (October 2026): each Red Fox Four question carries the
rule it is scored by, so Plan and Evaluate use the same rule. Scores stay
blank (the campaigner's judgement), and the summaries carry nothing internal:
this repo is public.
"""

from __future__ import annotations

import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import make_briefs as mb


class RF4RulesTest(unittest.TestCase):

    def test_every_question_has_a_rule(self):
        self.assertEqual([code for code, _ in mb.RF4], list(mb.RF4_RULES))

    def test_rules_follow_each_hint_in_order(self):
        got = mb.with_rules(["a", "b", "c", "d", "e"])
        for (code, _), hint, base in zip(mb.RF4, got, "abcde"):
            self.assertTrue(hint.startswith(base + " "))
            self.assertTrue(hint.endswith(mb.RF4_RULES[code]))

    def test_hints_beyond_the_five_questions_are_untouched(self):
        got = mb.with_rules(["a", "b", "c", "d", "e", "extra"])
        self.assertEqual(got[5], "extra")

    def test_agreed_rules_are_stated(self):
        r = mb.RF4_RULES
        self.assertIn("never negative", r["RF#1"])
        self.assertIn("85/15", r["RF#1"])
        self.assertIn("never lifts RF#2", r["RF#2"])
        self.assertIn("status quo (0)", r["RF#4/2"])
        self.assertIn("0 if there is no real opponent", r["RF#3"])
        self.assertIn("4 for a narrow new law", r["RF#4/1"])

    def test_the_topic_gradient_is_not_presented_as_this_subjects_opponents(self):
        src = open(os.path.join(ROOT, "tools", "make_briefs.py"),
                   encoding="utf-8").read()
        self.assertIn("This is a TOPIC stance", src)
        # Whitespace-blind: the string's indentation moved with write_one.
        self.assertRegex(src, r"not this \"\n\s+\"subject's backers")

    def test_scores_stay_blank_in_the_csv(self):
        import csv
        import tempfile
        subject = {"title": "Example Bill", "slug": "example-bill",
                   "nation": None}
        fields = {"general": [], "plan": [], "prepare": [],
                  "urgency": "Non-Urgent"}
        hints = mb.with_rules(["", "", "", "", ""])
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "b.csv")
            mb.write_csv(path, subject, fields, hints, [], [],
                         __import__("datetime").date(2026, 10, 10))
            with open(path, encoding="utf-8") as handle:
                rows = list(csv.reader(handle))
        rf = [r for r in rows if r and r[0] in dict(mb.RF4)]
        self.assertEqual(len(rf), 5)
        for row in rf:
            self.assertEqual(row[2], "")   # Plan score blank
            self.assertEqual(row[4], "")   # Evaluate score blank
            self.assertIn("Scoring rule:", row[3])

    def test_nothing_internal_in_the_public_summaries(self):
        text = " ".join(mb.RF4_RULES.values())
        for pattern in (r"https?://", r"looker", r"asana", r"\bdashboards?/",
                        r"@citizengo", r"—"):
            self.assertIsNone(re.search(pattern, text, re.I), pattern)




class ItemHouse(unittest.TestCase):
    """A Lords item's brief takes the Lords 5CA (18 November 2026): items carry
    their House in items.legislature; before, every item got the Commons sheet."""

    def test_house_from_legislature(self):
        self.assertEqual(mb._item_house({"legislature": "Lords"}), "Lords")
        self.assertEqual(mb._item_house({"legislature": "Commons"}), "Commons")
        self.assertIsNone(mb._item_house({"legislature": "Holyrood"}))
        self.assertIsNone(mb._item_house({"legislature": None}))
        self.assertIsNone(mb._item_house({}))


class FiveColumnTargets(unittest.TestCase):
    """The 5CA sheet's Target column follows Chris's brief-filling instructions
    (18 November 2026): Y for 0, + and -, N for ++ and --."""

    def test_target_rule(self):
        self.assertEqual([mb.target_of(c) for c in ("++", "+", "0", "-", "--")], ["N", "Y", "Y", "Y", "N"])
        self.assertIn("drafts", mb.DRAFT_NOTE)


if __name__ == "__main__":
    unittest.main()
