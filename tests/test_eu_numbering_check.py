"""tools/eu_numbering_check.py: the adopted-text paragraph numbers the EU
split-vote readings quote, checked against the motion (Chris, 28 October
2026, "check before signing"). Offline: documents are paragraph lists."""

import importlib.util
import os
import unittest

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("eu_numbering_check",
                                              os.path.join(ROOT, "tools", "eu_numbering_check.py"))
nc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nc)

MOTION = ["MOTION FOR A EUROPEAN PARLIAMENT RESOLUTION",
          "A. whereas transnational repression targets exiles and their families abroad;",
          "B. whereas diaspora communities in the Union report intimidation by foreign states;",
          "1. Condemns all forms of transnational repression against people living in the Union;",
          "2. Calls on the Member States to protect journalists targeted from abroad by foreign states;",
          "3. Stresses that family reunification reduces exposure to coercion-by-proxy for exiles;",
          "4. Calls for a dedicated contact point in every Member State for victims of repression;",
          "EXPLANATORY STATEMENT",
          "1. A numbered line in the explanatory statement that is not the motion at all;"]
# An amendment inserted a new paragraph 2, so 2-4 became 3-5, and § 4 was reworded.
ADOPTED = ["A. whereas transnational repression targets exiles and their families abroad;",
           "B. whereas diaspora communities in the Union report intimidation by foreign states;",
           "1. Condemns all forms of transnational repression against people living in the Union;",
           "2. Welcomes the Commission's announcement of a strategy on the matter this year;",
           "3. Calls on the Member States to protect journalists targeted from abroad by foreign states;",
           "4. Stresses that family reunification reduces exposure to coercion-by-proxy for exiles;",
           "5. Calls for a dedicated contact point in each Member State for all victims of such repression;"]


class Parsing(unittest.TestCase):
    def test_voted_key(self):
        self.assertEqual(nc.voted_key("Countering ... — A10-0142/2026 – § 41"), ("41", None))
        self.assertEqual(nc.voted_key("Countering ... — § 25"), ("25", None))
        self.assertEqual(nc.voted_key("Cyprus — B10-0333/2026 – Recital B"), ("B", None))
        self.assertEqual(nc.voted_key("Entryism — B10-0424/2026 – Considérant H"), ("H", None))
        self.assertEqual(nc.voted_key("China — A10-0237/2026 – § 1, point aa"), ("1", "aa"))
        self.assertEqual(nc.voted_key("Motion for a resolution (as a whole)"), (None, None))

    def test_doc_id(self):
        self.assertEqual(nc.doc_id("x — A10-0142/2026 – § 41"), "A-10-2026-0142")
        self.assertEqual(nc.doc_id("B10-0424/2026"), "B-10-2026-0424")
        self.assertEqual(nc.doc_id("RC-B10-0345/2026"), "RC-10-2026-0345")
        self.assertIsNone(nc.doc_id("— § 25"))

    def test_motion_from_a_sibling_reading(self):
        entries = {"K1": {"label": "TNR — § 25", "adopted_text": "TA-10-2026-0203"},
                   "K2": {"label": "TNR — A10-0142/2026 – § 41", "adopted_text": "TA-10-2026-0203"},
                   "K3": {"label": "Nigeria — Recital E", "adopted_text": "TA-10-2026-0268"}}
        self.assertEqual(nc.motion_for(entries["K1"], entries), "A-10-2026-0142")
        self.assertEqual(nc.motion_for(entries["K3"], entries), "RC-10-2026-0345")

    def test_the_file_has_the_seventeen(self):
        with open(nc.CONFIG, encoding="utf-8") as h:
            entries = yaml.safe_load(h)["divisions"]
        todo = nc.assumed(entries)
        # 17 on 28 October 2026; the count only falls as the check is applied.
        self.assertLessEqual(len(todo), 17)
        for key, e in todo.items():
            self.assertIsNotNone(nc.voted_key(e["label"])[0], key)
            self.assertIsNotNone(nc.motion_for(e, entries), key)


class Compare(unittest.TestCase):
    def test_same(self):
        r = nc.compare(MOTION, ADOPTED, "1")
        self.assertEqual((r["outcome"], r["at"]), ("same", ("1", None)))
        self.assertEqual(nc.compare(MOTION, ADOPTED, "B")["outcome"], "same")

    def test_renumbered(self):
        r = nc.compare(MOTION, ADOPTED, "3")
        self.assertEqual((r["outcome"], r["at"]), ("renumbered", ("4", None)))
        self.assertTrue(r["adopted"].startswith("4. Stresses that family reunification"))

    def test_a_small_change_is_never_same(self):
        adopted = ADOPTED[:2] + ["1. Condemns all forms of transnational repression against people "
                                 "living outside the Union;"] + ADOPTED[3:]
        r = nc.compare(MOTION, adopted, "1")
        self.assertEqual((r["outcome"], r["at"]), ("amended", ("1", None)))
        self.assertIn("reworded", nc.new_text_voted(dict(r, voted=("1", None)), "2026-10-28"))

    def test_unchanged_words_elsewhere_outrank_a_reworded_twin_at_the_number(self):
        adopted = ADOPTED[:3] + ["2. Calls on the Member States to protect journalists targeted from "
                                 "abroad by hostile foreign states;",
                                 "3. Calls on the Member States to protect journalists targeted from "
                                 "abroad by foreign states;"]
        r = nc.compare(MOTION, adopted, "2")
        self.assertEqual((r["outcome"], r["at"]), ("renumbered", ("3", None)))

    def test_amended(self):
        r = nc.compare(MOTION, ADOPTED, "4")
        self.assertEqual((r["outcome"], r["at"]), ("amended", ("5", None)))

    def test_not_adopted_and_unresolved(self):
        motion = MOTION[:5] + ["5. Calls for sanctions on officials of states that kidnap dissidents abroad;"] \
            + MOTION[5:]
        self.assertEqual(nc.compare(motion, ADOPTED, "5")["outcome"], "not adopted")
        self.assertEqual(nc.compare(MOTION, ADOPTED, "9")["outcome"], "unresolved")

    def test_sub_point(self):
        motion = ["1. Recommends that the Council:", "(a) uphold human rights in all dialogue with China;",
                  "(aa) raise the persecution of religious minorities at every summit;", "2. Instructs its President"]
        adopted = ["1. Recommends that the Council:", "(a) uphold human rights in all dialogue with China;",
                   "(b) raise the persecution of religious minorities at every summit;", "2. Instructs its President"]
        r = nc.compare(motion, adopted, "1", "aa")
        self.assertEqual((r["outcome"], r["at"]), ("renumbered", ("1", "b")))


class Write(unittest.TestCase):
    def test_new_text_and_rewrite(self):
        r = dict(nc.compare(MOTION, ADOPTED, "3"), voted=("3", None))
        line = nc.new_text_voted(r, "2026-10-28")
        self.assertTrue(line.startswith("Adopted § 4 (checked against the motion, 2026-10-28: "
                                        "the motion's § 3 is adopted § 4): 4. Stresses"))
        r = dict(nc.compare(MOTION, ADOPTED, "B"), voted=("B", None))
        self.assertTrue(nc.new_text_voted(r, "2026-10-28").startswith(
            "Adopted recital B (adopted-text numbering checked against the motion, 2026-10-28: unchanged)"))
        self.assertIsNone(nc.new_text_voted({"outcome": "unresolved"}, "2026-10-28"))
        text = ("divisions:\n  K1:\n    short: \"x\"\n    text_voted: \"Adopted § 3 {0}: old\"\n"
                "    signed_off: false\n  K2:\n    text_voted: \"keep\"\n").format(nc.ASSUMED)
        out = nc.rewrite(text, "K1", line)
        got = yaml.safe_load(out)["divisions"]
        self.assertEqual(got["K1"]["text_voted"], line)
        self.assertEqual(got["K2"]["text_voted"], "keep")
        self.assertNotIn(nc.ASSUMED, out)


if __name__ == "__main__":
    unittest.main()
