"""The Mac Mini's automatic verdicts as the fallback where no reading is signed,
in the campaign, brief, debate-pack, 5CA-canvas and provinces surfaces
(23 October 2026: Chris, "Just go for the Mac Mini suggestions for now. I
can't score hundreds, even thousands, of votes. We can always amend logic in
the future."). A signed reading still wins; evidence only still blocks; the
automatic placement is labelled. src/vote_verdicts.automatic is patched, so
nothing here depends on the judge's table."""

import importlib.util
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country5ca as c5  # noqa: E402
from src import country5ca_post as post  # noqa: E402
from src import country_briefs as cb  # noqa: E402
from src import country_campaign as camp  # noqa: E402
from src import country_debatepack as dp  # noqa: E402
from src import vote_verdicts as vv  # noqa: E402
from tests import test_country_campaign as tcc  # noqa: E402
from tests import test_prov_monitor as tpm  # noqa: E402

KEY = "pl-10-1-1"
TODAY = tcc.TODAY


def verdict(side="no"):
    return {"side": side, "automatic": True, "basis": "judge", "confidence": "high",
            "reason": "Registered cohabitation contracts weaken marriage.", "area": 9, "version": "2"}


def patched(got):
    return mock.patch.object(vv, "automatic", lambda conn, cc, config_dir=None: dict(got))


class PolishFixture(tcc.Base):
    """test_country_campaign's Polish store, pl-10-1-1 a DRAFT final vote."""

    def make_evidence_only(self):
        """Sign pl-10-1-1 as evidence only (placeable: false, confirmed)."""
        path = c5.stance_path("pl", self.cfg)
        with open(path, encoding="utf-8") as h:
            text = h.read()
        start = text.index('- key: "{0}"'.format(KEY))
        end = text.index("- key:", start + 5)
        block = text[start:end].replace(
            "status: draft", "status: confirmed\n    confirmed_by: Christopher\n"
            "    confirmed_on: \"2026-10-10\"\n    placeable: false")
        with open(path, "w", encoding="utf-8") as h:
            h.write(text[:start] + block + text[end:])


class CampaignTests(PolishFixture):
    def test_unsigned_vote_places_by_the_automatic_verdict_labelled(self):
        with patched({KEY: verdict("no")}):
            c = self.open()
            line = camp.state_line("pl", c["chamber"], 9, c["readings"])
        cols = {r["column"] for r in c["snapshot"]}
        self.assertTrue(cols <= {"+", "-", "0"} and cols - {"0"}, cols)
        placed = [r for r in c["snapshot"] if r["column"] != "0"]
        self.assertTrue(all("[AUTOMATIC]" in r["decision_maker"] for r in placed))
        self.assertEqual(c["state"], "placed (automatic, not signed off)")
        self.assertEqual(c["readings"]["automatic"], 1)
        self.assertEqual(c["readings"]["confirmed"], 0)      # sign-off counts unchanged
        self.assertIn("AUTOMATIC", line)

    def test_a_signed_reading_wins(self):
        self.confirm_soft()
        with patched({KEY: verdict("yes")}):
            c = self.open()
        self.assertEqual(c["state"], "placed")
        self.assertFalse(any("[AUTOMATIC]" in r["decision_maker"] for r in c["snapshot"]))
        self.assertEqual(c["readings"]["automatic"], 0)

    def test_evidence_only_blocks_the_automatic_verdict(self):
        self.make_evidence_only()
        with patched({KEY: verdict("no")}):
            c = self.open()
        self.assertEqual({r["column"] for r in c["snapshot"]}, {"0"})

    def test_no_automatic_verdict_keeps_the_old_awaiting_state(self):
        with patched({}):
            c = self.open()
        self.assertEqual(c["state"], camp.AWAITING)

    def test_an_outcome_shows_the_automatic_verdict_beside_the_stated_side(self):
        with patched({KEY: verdict("no")}):
            c = self.open()
            o = camp.record_outcome(c, self.conn, KEY, "yes", by="Chris", config_dir=self.cfg,
                                    today=TODAY, base=self.camps)
        self.assertIn("automatic verdict (not signed off) puts our side at NO, which DIFFERS",
                      o["basis"])

    def test_a_failing_lookup_never_breaks_the_campaign(self):
        def boom(*a, **k):
            raise RuntimeError("no table")
        with mock.patch.object(vv, "automatic", boom):
            c = self.open()
        self.assertEqual(c["state"], camp.AWAITING)


class BriefTests(PolishFixture):
    def five(self):
        state = {"entries": c5.load("pl", self.cfg)[0], "readings": []}
        return cb.five_columns(self.conn, "pl", {"areas": [9]}, state, TODAY)

    def test_unsigned_area_is_placed_by_the_automatic_verdict(self):
        with patched({KEY: verdict("no")}):
            got = self.five()
        self.assertEqual(got["kind"], "placed")
        self.assertEqual(got["automatic"], 1)
        self.assertIn("AUTOMATIC", got["footer"])
        placed = [r for r in got["rows"] if r["column"] != "0"]
        self.assertTrue(placed and all("[AUTOMATIC]" in r["decision_maker"] for r in placed))

    def test_without_it_the_brief_waits(self):
        with patched({}):
            self.assertEqual(self.five()["kind"], "wait")

    def test_signed_wins(self):
        self.confirm_soft()
        with patched({KEY: verdict("yes")}):
            got = self.five()
        self.assertEqual(got["automatic"], 0)
        self.assertFalse(any("[AUTOMATIC]" in r["decision_maker"] for r in got["rows"]))

    def test_evidence_only_blocks(self):
        self.make_evidence_only()
        with patched({KEY: verdict("no")}):
            self.assertEqual(self.five()["kind"], "wait")


class DebatePackTests(PolishFixture):
    def test_automatic_placements_are_labelled_and_not_counted_as_confirmed(self):
        with patched({KEY: verdict("no")}):
            place, n = dp.placements(self.conn, "pl", [9], self.cfg, TODAY)
        self.assertEqual(n, 0)
        self.assertTrue(place)
        self.assertTrue(all("[AUTOMATIC, not signed off]" in p for ps in place.values() for p in ps))

    def test_nothing_without_a_verdict_or_a_reading(self):
        with patched({}):
            self.assertEqual(dp.placements(self.conn, "pl", [9], self.cfg, TODAY), ({}, 0))

    def test_signed_wins(self):
        self.confirm_soft()
        with patched({KEY: verdict("yes")}):
            place, n = dp.placements(self.conn, "pl", [9], self.cfg, TODAY)
        self.assertEqual(n, 1)
        self.assertFalse(any("AUTOMATIC" in p for ps in place.values() for p in ps))

    def test_evidence_only_blocks(self):
        self.make_evidence_only()
        with patched({KEY: verdict("no")}):
            place, _ = dp.placements(self.conn, "pl", [9], self.cfg, TODAY)
        self.assertEqual(place, {})


class CanvasTests(PolishFixture):
    def plan(self):
        return post.plan(["pl"], {"pl": self.db}, self.db, config_dir=self.cfg, state={},
                         today=TODAY, log=lambda *a: None)

    def test_an_unsigned_country_gets_a_canvas_from_automatic_verdicts_labelled(self):
        with patched({KEY: verdict("no")}):
            todo, gaps = self.plan()
        self.assertEqual(gaps, [])
        self.assertEqual(len(todo), 1)
        self.assertIn("AUTOMATIC VERDICT, NOT SIGNED OFF", todo[0]["body"])
        self.assertIn("placed by an AUTOMATIC verdict", todo[0]["summary"])
        self.assertIn("AUTOMATIC verdicts from our settled positions on 1 vote(s)", todo[0]["body"])

    def test_nothing_to_post_without_a_reading_or_a_verdict(self):
        with patched({}):
            todo, _ = self.plan()
        self.assertEqual(todo, [])

    def test_signed_wins_and_the_old_fingerprint_stands(self):
        self.confirm_soft()
        with patched({KEY: verdict("yes")}):
            todo, _ = self.plan()
        self.assertEqual(len(todo), 1)
        self.assertNotIn("AUTOMATIC VERDICT", todo[0]["body"])
        listed = [e for e in c5.load("pl", self.cfg)[0].values()]
        self.assertEqual(post.fingerprint(listed), post.fingerprint(listed, [
            {"decision_maker": "A (PiS)", "column": "+", "person_id": "1"}]))

    def test_evidence_only_blocks(self):
        self.make_evidence_only()
        with patched({KEY: verdict("no")}):
            todo, _ = self.plan()
        self.assertEqual(todo, [])


class ProvincesTests(unittest.TestCase):
    def setUp(self):
        self.t = tpm.EditionTests("test_no_em_dashes")
        self.t.setUp()
        # The evidence-only reading's division, recorded, on our ground.
        tpm.division(self.t.conn, "ab-31-3-2026-10-09-1", "ab-31-3/9", [3], "2026-10-09",
                     votes=tpm.VOTES, stage="Committee of the Whole")
        self.t.conn.commit()

    def tearDown(self):
        self.t.tearDown()

    def render(self, got):
        with mock.patch.object(tpm.pm, "automatic_verdicts", lambda conn: dict(got)):
            return self.t.render()

    def test_unsigned_division_shows_the_automatic_verdict_labelled(self):
        text = self.render({"ab-31-3-2026-10-08-2": verdict("yes")})
        self.assertIn("AUTOMATIC VERDICT, NOT SIGNED OFF (judge, high): our side Yea*.", text)

    def test_signed_wins(self):
        text = self.render({"ab-31-3-2026-10-08-1": verdict("no")})
        self.assertIn("Signed reading (config/prov_stance.yaml): Yea +2, Nay -2.", text)
        self.assertNotIn("AUTOMATIC VERDICT", text)

    def test_evidence_only_blocks(self):
        text = self.render({"ab-31-3-2026-10-09-1": verdict("no")})
        self.assertNotIn("AUTOMATIC VERDICT", text)
        self.assertIn("evidence only", text)

    def test_the_5ca_headline_says_automatic_when_nothing_is_signed(self):
        lines = tpm.pm.fiveca_headline("ab", {}, {}, {9: "gender medicine children"},
                                       self.t.sheets)
        self.assertIn("AUTOMATIC VERDICTS, NOT SIGNED OFF", lines[0])
        self.assertTrue(any("++ 47" in ln for ln in lines[1:]))

    def test_the_5ca_headline_with_no_placement_and_nothing_signed_is_unchanged(self):
        os.remove(os.path.join(self.t.sheets, "prov-5ca-ab-gender-medicine-children.csv"))
        lines = tpm.pm.fiveca_headline("ab", {}, {}, {9: "gender medicine children"},
                                       self.t.sheets)
        self.assertEqual(len(lines), 1)
        self.assertIn("no signed reading for Alberta yet, so nobody is placed", lines[0])


if __name__ == "__main__":
    unittest.main()
