"""Tests for src/core_votes.py and config/core_votes.yaml: Chris's
disqualifying votes on every parliament's 5CA (27 October 2026)."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import yaml  # noqa: E402

from src import core_votes as cv  # noqa: E402


def stance(cc):
    with open(os.path.join(ROOT, "config", "{0}_stance.yaml".format(cc)), encoding="utf-8") as h:
        return yaml.safe_load(h) or {}


class RulesFileTests(unittest.TestCase):
    def setUp(self):
        self.rules = {r["id"]: r for r in cv.load()}

    def test_the_two_rules_quote_chris_from_the_uk_overrides(self):
        self.assertEqual(sorted(self.rules), ["abortion-decriminalisation", "assisted-suicide"])
        with open(os.path.join(ROOT, "config", "stance_overrides.yaml"), encoding="utf-8") as h:
            uk = " ".join(h.read().replace("#", " ").split())
        for r in self.rules.values():
            self.assertIn(" ".join(r["quote"].split()), uk, r["id"])
        self.assertEqual((self.rules["abortion-decriminalisation"]["area"],
                          self.rules["abortion-decriminalisation"]["effect"],
                          self.rules["abortion-decriminalisation"]["column"]), (1, "floor", "--"))
        self.assertEqual((self.rules["assisted-suicide"]["area"],
                          self.rules["assisted-suicide"]["effect"],
                          self.rules["assisted-suicide"]["column"]), (2, "cap", "+"))

    def test_every_listed_bill_is_against_us_in_its_stance_file(self):
        for r in self.rules.values():
            for cc, keys in r["bills"].items():
                dirs = {str(b.get("key")): b for b in stance(cc).get("bill_directions") or []}
                for key in keys:
                    self.assertIn(key, dirs, (r["id"], cc, key))
                    self.assertEqual(dirs[key].get("direction"), "against", (r["id"], cc, key))

    def test_every_listed_division_has_a_reading_scoring_one_lobby_against_us(self):
        for r in self.rules.values():
            for cc, keys in r["divisions"].items():
                cfg = stance(cc)
                entries = {}
                for section in ("divisions", "readings"):
                    for e in cfg.get(section) or []:
                        if isinstance(e, dict) and e.get("key") is not None:
                            entries[str(e["key"])] = e
                for key in keys:
                    self.assertIn(key, entries, (r["id"], cc, key))
                    e = entries[key]
                    values = [e.get(k) for k in ("yea", "nay", "ja", "nein")]
                    self.assertTrue(any(v is not None and v < 0 for v in values), (cc, key))


class MatchAndApplyTests(unittest.TestCase):
    def setUp(self):
        self.rules = cv.load()

    def test_a_final_vote_on_a_listed_bill_matches_an_amendment_does_not(self):
        final = {"watched": "10/176", "vote_kind": "final"}
        reject = {"watched": "10/176", "vote_kind": "reject"}
        amendment = {"watched": "10/176", "vote_kind": "amendment"}
        self.assertEqual(cv.match(self.rules, "pl", 1, key="x", entry=final)["id"],
                         "abortion-decriminalisation")
        self.assertIsNotNone(cv.match(self.rules, "pl", 1, key="x", entry=reject))
        self.assertIsNone(cv.match(self.rules, "pl", 1, key="x", entry=amendment))
        self.assertIsNone(cv.match(self.rules, "pl", 2, key="x", entry=final))   # wrong area
        self.assertIsNone(cv.match(self.rules, "it", 1, key="x", entry=final))   # wrong country

    def test_the_bill_is_read_from_the_why_line_when_not_watched(self):
        e = {"vote_kind": "final", "why_yea": "Voted Za on 10/611 (Kodeks karny: partial ...): for passing it"}
        self.assertIsNotNone(cv.match(self.rules, "pl", 1, entry=e))

    def test_a_listed_division_matches_by_key(self):
        self.assertEqual(cv.match(self.rules, "ca", 2, key="commons-43-2-39")["id"], "assisted-suicide")
        self.assertIsNone(cv.match(self.rules, "ca", 2, key="commons-43-2-71"))

    def test_the_floor_fixes_the_column_and_the_cap_only_lowers(self):
        floor = {r["id"]: r for r in self.rules}["abortion-decriminalisation"]
        cap = {r["id"]: r for r in self.rules}["assisted-suicide"]
        hits = {}
        cv.hit(hits, floor, "VOTE Za: 2024-07-12 Kodeks karny")
        for column in ("++", "+", "0", "-"):
            got, note = cv.apply(column, hits)
            self.assertEqual(got, "--")
            self.assertTrue(note.startswith("FIXED at --: voted to decriminalise abortion"))
        self.assertEqual(cv.apply("--", hits), ("--", None))
        hits = {}
        cv.hit(hits, cap, "VOTE YEA: 2021-03-11 C-7")
        got, note = cv.apply("++", hits)
        self.assertEqual(got, "+")
        self.assertIn("no one who previously voted in favour of assisted suicide can be a ++", note)
        for column in ("+", "0", "-", "--"):
            self.assertEqual(cv.apply(column, hits), (column, None))
        self.assertEqual(cv.apply("++", {}), ("++", None))


class CountrySheetTests(unittest.TestCase):
    def test_country_rows_take_the_hit_only_against_us(self):
        from src import country5ca
        e = {"watched": "35534", "vote_kind": "final"}
        r = {}
        country5ca._core_hit(r, "nl", 2, "nl-x", e, 2, "VOTE Tegen")
        self.assertNotIn("core", r)
        country5ca._core_hit(r, "nl", 2, "nl-x", e, -1, "VOTE Voor")
        self.assertIn("assisted-suicide", r["core"])
        self.assertEqual(cv.apply("++", r["core"])[0], "+")


if __name__ == "__main__":
    unittest.main()
