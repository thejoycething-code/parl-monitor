"""Automatic "with us" verdicts from our settled positions (src/vote_verdicts.py,
tools/vote_verdicts.py, config/settled_positions.yaml). Small temporary
stores; no network, no Slack, no AI."""

import datetime
import importlib.util
import json
import os
import re
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from src import country5ca as c5  # noqa: E402
from src import party_line as pl  # noqa: E402
from src import vote_verdicts as vv  # noqa: E402
from test_country_5ca import PL_STANCE, pl_store_at  # noqa: E402

QUIET = lambda *a, **k: None  # noqa: E731


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read(path):
    with open(path, encoding="utf-8") as h:
        return h.read()


def norm(text):
    return " ".join(str(text).split())


class PositionsTests(unittest.TestCase):
    def setUp(self):
        self.pos = vv.load_positions()

    def test_every_area_is_there_and_migration_never_gets_a_verdict(self):
        self.assertEqual(sorted(self.pos["areas"]), list(range(1, 14)))
        self.assertEqual(vv.settled(self.pos, 11), "none")
        self.assertTrue(self.pos["version"].startswith("7 "))
        self.assertEqual(self.pos["number"], 7)
        for a, ar in self.pos["areas"].items():
            self.assertIn(ar["settled"], ("full", "partial", "none"), a)
            self.assertTrue(ar.get("positions"), a)
            for p in ar["positions"]:
                self.assertTrue(p.get("source") and p.get("signed"), a)

    def test_each_position_is_quoted_verbatim_from_its_first_source(self):
        # Nothing new: every position line is in the file it cites.
        for a, ar in self.pos["areas"].items():
            for p in ar["positions"]:
                path = p["source"].split(";")[0].split(":")[0].split(" (")[0].strip()
                body = norm(re.sub(r"\n\s*#\s?", " ", read(os.path.join(ROOT, path))))
                text = re.sub(r"\s*\(UK tracker stance phrase\)$", "", norm(p["text"]))
                self.assertTrue(text in body, "area {0}: {1} not in {2}".format(a, text, path))

    def test_version_2_is_chris_s_message_of_20_october(self):
        # Chris's own words, verbatim with the date, are the source cited.
        doc = norm(read(os.path.join(ROOT, "docs", "positions-2026-10-20.md")))
        self.assertIn("Christopher, 20 October 2026", doc)
        self.assertIn(norm("we're against embryology and IVF, in favour of privacy and against Digital ID, "
                           "pandemic treaty measures on freedom grounds and chat control. Conversion "
                           "practice bans will harm parental rigts and free speech. Prostitution beyond "
                           "coerced adults should be banned. We are against same-sex marriage."), doc)
        new = {a: [p["text"] for p in ar["positions"] if "positions-2026-10-20" in p["source"]]
               for a, ar in self.pos["areas"].items()}
        self.assertEqual(sorted(a for a, t in new.items() if t), [4, 7, 9, 10, 12])
        for a in (4, 7, 10, 12):
            # Area 7 changed again in versions 4 (age-gating, 28 October 2026)
            # and 5 (22 December 2026).
            self.assertEqual(self.pos["areas"][a]["changed_in"], 7 if a in (7, 12) else 2, a)
            self.assertIn("Christopher, 20 October 2026",
                          [p["signed"] for p in self.pos["areas"][a]["positions"]], a)
        self.assertEqual({a for a, ar in self.pos["areas"].items() if ar["changed_in"] == 2},
                         {4, 10})                   # area 12 changed again in version 7
        self.assertEqual([vv.settled(self.pos, a) for a in (4, 7, 9, 10, 12)],
                         ["full", "partial", "full", "full", "full"])
        # Every quote kept: version 1's lines are all still there.
        self.assertIn("conversion practices bans (concerned re therapy/parental/religious freedom)",
                      [p["text"] for p in self.pos["areas"][4]["positions"]])
        self.assertIn("surrogacy (opposed to commercial surrogacy)",
                      [p["text"] for p in self.pos["areas"][10]["positions"]])
        # NOT COVERED: only what Chris did not settle is left.
        nc = " ".join(" ".join(ar.get("not_covered") or []) for ar in self.pos["areas"].values())
        for gone in ("digital ID", "chat control", "Embryology, IVF", "same-sex marriage",
                     "A ban as such", "Nordic model"):
            self.assertNotIn(gone, nc)
        self.assertIn("Blasphemy laws at home", " ".join(self.pos["areas"][7]["not_covered"]))

    def test_version_3_is_chris_s_rulings_of_11_and_12_october(self):
        # The general rulings he gave on the country bills, quoted from the
        # decision files; the children-online ruling is left out (it points
        # the other way from the signed UK issue on area 6).
        v3 = {a: [p["text"] for p in ar["positions"] if "country-decisions-2026-10-1" in p["source"]]
              for a, ar in self.pos["areas"].items()}
        self.assertEqual(sorted(a for a, t in v3.items() if t), [2, 6, 8, 9])
        # Areas 6 and 9 changed again later (versions 4 and 5).
        self.assertEqual({a for a, ar in self.pos["areas"].items() if ar["changed_in"] == 3},
                         {2, 8})
        self.assertIn("Religious-symbol bans are all with us, veils included.", v3[8])
        self.assertIn("Smacking bans: against", v3[6])
        every = " ".join(p["text"] for ar in self.pos["areas"].values() for p in ar["positions"])
        self.assertNotIn("Children online", every)
        self.assertEqual(vv.changed_since(self.pos, [6, 7], "2 (20 October 2026)"), [6, 7])

    def test_version_4_is_chris_s_line_against_age_gating(self):
        # 28 October 2026, decisions page: his answer on children online.
        a7 = self.pos["areas"][7]
        self.assertEqual(a7["changed_in"], 7)
        self.assertTrue(any(p["text"].startswith("We're against age-gating the internet")
                            and p["signed"] == "Chris, 28 October 2026" for p in a7["positions"]))
        self.assertEqual(vv.changed_since(self.pos, [6, 7], "3 (27 October 2026)"), [6, 7])
        # His UK ruling the same night: the under-16 ban precedent is now
        # against the ban, on area 7, and area 6 no longer carries one.
        self.assertTrue(any(p["text"].startswith("against an under-16 social media ban")
                            for p in a7["precedents"]))
        self.assertFalse(any("social media" in p["text"] for p in self.pos["areas"][6]["precedents"]))

    def test_version_5_is_chris_s_sign_off_of_22_december(self):
        # Six drafted lines, signed on the sign-off page and in the thread.
        doc = norm(read(os.path.join(ROOT, "docs", "positions-2026-12-22.md")))
        self.assertIn("All drafts look right to me", doc)
        self.assertIn("Christopher, 22 December 2026", doc)
        v5 = {a: [p["text"] for p in ar["positions"] if "positions-2026-12-22" in p["source"]
                  and p["signed"] == "Christopher, 22 December 2026" and "Chris on" not in p["source"]]
              for a, ar in self.pos["areas"].items()}
        self.assertEqual(sorted(a for a, t in v5.items() if t), [1, 3, 5, 6, 7, 9])
        self.assertEqual(sorted(a for a, ar in self.pos["areas"].items() if ar["changed_in"] == 5),
                         [1, 3, 5, 6, 9])            # area 7 changed again in version 6
        self.assertEqual(len(v5[6]), 2)
        self.assertTrue(any("emergency contraception" in t for t in v5[1]))
        self.assertEqual(v5[3], v5[5])

    def test_version_6_porn_bans_and_age_checks_are_not_scored(self):
        doc = norm(read(os.path.join(ROOT, "docs", "positions-2026-12-22.md")))
        self.assertIn(norm("Porn is a moral wrong but age checks are also bad. I think we definitely "
                           "wouldn't score a MP negatively for voting in favour of a ban. Keep on "
                           "profiles but don't score it."), doc)
        a7 = self.pos["areas"][7]
        self.assertTrue(any(p["text"] == "Keep on profiles but don't score it." and "UNCLEAR" in p["note"]
                            for p in a7["positions"]))
        # Version 7: age checks only; a ban on pornography or its sale is with us (area 12).
        self.assertIn(norm("Age checks are unscored. Bans are different. Banning the actual activity or "
                           "sale of it would score positively"), doc)
        self.assertTrue(any(p["text"] == "Banning the actual activity or sale of it would score positively"
                            for p in self.pos["areas"][12]["positions"]))
        self.assertEqual((a7["changed_in"], self.pos["areas"][12]["changed_in"]), (7, 7))
        un = vv.load_directions()["unscored"]
        self.assertIn("10/2697", un["pl"])
        self.assertIn("25.4892", un["ch"])
        self.assertTrue(vv.is_unscored({"key": "x", "refs": ["10/2697"]}, un["pl"]))
        self.assertFalse(vv.is_unscored({"key": "x", "refs": ["10/2121"]}, un["pl"]))
        self.assertFalse(vv.is_unscored({"key": "x", "refs": []}, {}))

    def test_changed_since(self):
        self.assertEqual(vv.version_number("1 (20 October 2026)"), 1)
        self.assertEqual(vv.version_number("?"), 0)
        self.assertEqual(vv.changed_since(self.pos, [10, 9], "1 (20 October 2026)"), [10, 9])
        self.assertEqual(vv.changed_since(self.pos, [11, 13], "1 (20 October 2026)"), [])
        self.assertEqual(vv.changed_since(self.pos, [1, 2], "2 (20 October 2026)"), [1, 2])
        self.assertEqual(vv.changed_since(self.pos, [2, 8, 9], "4 (28 October 2026)"), [9])
        self.assertEqual(vv.changed_since(self.pos, [10, 12], self.pos["version"]), [])

    def test_ground(self):
        self.assertEqual(vv.ground(self.pos, [1]), ("rules", [1]))
        self.assertEqual(vv.ground(self.pos, [1, 7]), ("judge", [1, 7]))
        self.assertEqual(vv.ground(self.pos, [11]), (None, []))
        self.assertEqual(vv.ground(self.pos, [1, 11]), ("rules", [1]))
        self.assertEqual(vv.ground(self.pos, []), (None, []))


class KindTests(unittest.TestCase):
    def test_english_wordings(self):
        k = vv.english_kind
        self.assertEqual(k("On Passage: Born-Alive Abortion Survivors Protection Act"), "final")
        self.assertEqual(k("On Motion to Suspend the Rules and Pass: Stop Forced Organ Harvesting Act"),
                         "final")
        self.assertEqual(k("On Motion to Table"), "procedural")
        self.assertEqual(k("On Cloture on the Motion to Proceed H.R. 3633"), "procedural")
        self.assertEqual(k("On Motion to Reconsider: Providing for consideration of the bills"),
                         "procedural")
        self.assertEqual(k("On Agreeing to the Amendment:"), "amendment")
        self.assertEqual(k("3rd reading of Bill C-311"), "final")
        self.assertEqual(k('Question put: "That Fourth Stage is hereby completed; and the Bill is '
                           'hereby passed."'), "final")
        self.assertEqual(k("On Motion to Concur in the Senate Amendments"), "final")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg = os.path.join(self.tmp.name, "config")
        os.makedirs(self.cfg)
        self.write_stance(PL_STANCE)
        self.path = os.path.join(self.tmp.name, "store.db")
        pl_store_at(self.path).close()
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        vv.ensure_table(self.conn)

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def write_stance(self, text):
        with open(os.path.join(self.cfg, "pl_stance.yaml"), "w", encoding="utf-8") as h:
            h.write(text)


class RuleTests(Base):
    def test_rules_follow_the_bill_direction_and_the_kind_of_vote(self):
        rules, judge, counts = vv.plan(self.conn, "pl", self.cfg)
        # Final vote on a bill whose passing is against us: No with us (a draft direction).
        self.assertEqual(rules["pl-10-1-1"]["with_us_side"], "no")
        self.assertEqual(rules["pl-10-1-1"]["confidence"], "medium")
        self.assertIn("A9 Marriage and family", rules["pl-10-1-1"]["reason"])
        # A motion to reject it swaps the sides.
        self.assertEqual(rules["pl-10-1-4"]["with_us_side"], "yes")
        # Procedure never gets a verdict; an amendment, a partial area (7) and a
        # bill with no direction go to the judge.
        self.assertNotIn("pl-10-1-3", rules)
        self.assertEqual(counts["procedural"], 1)
        self.assertEqual(sorted(r["key"] for r in judge), ["pl-10-1-2", "pl-10-1-5", "pl-10-1-6"])

    def test_a_confirmed_direction_is_high_confidence(self):
        self.write_stance(PL_STANCE.replace(
            "    status: draft\n    areas: [9]",
            "    status: confirmed\n    confirmed_by: \"Christopher\"\n    confirmed_on: 2026-10-20\n"
            "    areas: [9]"))
        rules, _, _ = vv.plan(self.conn, "pl", self.cfg)
        self.assertEqual(rules["pl-10-1-1"]["confidence"], "high")

    def test_a_signed_reading_wins_and_evidence_only_gets_nothing(self):
        self.write_stance(PL_STANCE + """  - key: pl-10-1-1
    status: confirmed
    confirmed_by: "Christopher"
    confirmed_on: 2026-10-20
    yea: 2
    nay: -2
    why_yea: "Voted for it."
    why_nay: "Voted against it."
  - key: pl-10-1-6
    status: confirmed
    confirmed_by: "Christopher"
    confirmed_on: 2026-10-20
    placeable: false
    reason: "unanimous"
""")
        rules, judge, counts = vv.plan(self.conn, "pl", self.cfg)
        self.assertNotIn("pl-10-1-1", rules)
        self.assertNotIn("pl-10-1-6", [r["key"] for r in judge])
        self.assertEqual((counts["signed"], counts["evidence"]), (1, 1))
        vv.write_rules(self.conn, "pl", "2026-10-20", self.cfg, log=QUIET)
        got = vv.combined(self.conn, "pl", self.cfg)
        self.assertEqual(got["pl-10-1-1"], dict(got["pl-10-1-1"], side="yes", automatic=False))
        self.assertTrue(got["pl-10-1-4"]["automatic"])
        self.assertNotIn("pl-10-1-6", got)

    def test_write_rules_replaces_rule_rows_and_keeps_judge_rows(self):
        vv.write_rules(self.conn, "pl", "2026-10-20", self.cfg, log=QUIET)
        st = vv.stored(self.conn, "pl")
        self.assertEqual({k: v["basis"] for k, v in st.items()},
                         {"pl-10-1-1": "rules", "pl-10-1-4": "rules"})
        self.assertTrue(all(v["status"] == "automatic" for v in st.values()))
        vv.write_judged(self.conn, "pl", "pl-10-1-2", "yes", "medium", 9, "Judge: x.", "2026-10-20",
                        vv.load_positions()["version"])
        vv.write_rules(self.conn, "pl", "2026-10-21", self.cfg, log=QUIET)
        st = vv.stored(self.conn, "pl")
        self.assertEqual(st["pl-10-1-2"]["basis"], "judge")
        self.assertEqual(st["pl-10-1-1"]["made_on"], "2026-10-21")

    def test_a_rule_replaces_a_judge_unclear_but_never_a_yes_or_no(self):
        # An area newly settled `full` lets a rule decide a vote the judge
        # had left UNCLEAR; the UNCLEAR is no verdict, so the rule replaces it.
        version = vv.load_positions()["version"]
        vv.write_judged(self.conn, "pl", "pl-10-1-1", None, None, None, "Judge: unclear.", "2026-10-20",
                        "1 (20 October 2026)")
        vv.write_judged(self.conn, "pl", "pl-10-1-4", "no", "medium", 9, "Judge: x.", "2026-10-20", version)
        self.conn.commit()
        vv.write_rules(self.conn, "pl", "2026-10-21", self.cfg, log=QUIET)
        st = vv.stored(self.conn, "pl")
        self.assertEqual((st["pl-10-1-1"]["basis"], st["pl-10-1-1"]["with_us_side"]), ("rules", "no"))
        self.assertEqual((st["pl-10-1-4"]["basis"], st["pl-10-1-4"]["with_us_side"]), ("judge", "no"))


class QueueTests(Base):
    def fill(self, path, answers):
        lines = read(path).split("\n")
        cur = None
        for i, line in enumerate(lines):
            m = re.match(r"^### item:\s*(.+?)\s*$", line)
            if m:
                cur = m.group(1)
                continue
            if cur in answers:
                for field, value in zip(("WITH_US:", "CONFIDENCE:", "POSITION:", "WHY:"), answers[cur]):
                    if line.startswith(field):
                        lines[i] = field + " " + value
        with open(path, "w", encoding="utf-8") as h:
            h.write("\n".join(lines))

    def test_round_trip(self):
        path = os.path.join(self.tmp.name, "q.md")
        n, left = vv.queue_out(self.conn, path, "2026-10-20", 10, ["pl"], log=QUIET, config_dir=self.cfg)
        self.assertEqual((n, left), (3, 0))
        text = read(path)
        self.assertIn(vv.QUEUE_MARKER, text.split("\n")[1])
        self.assertIn("### item: pl:pl-10-1-5", text)
        self.assertIn("free speech (defends; wary of online safety overreach)", text)
        self.assertIn("NOT COVERED", text)
        self.assertIn("bill direction on file (context): passing 10/2110 is against us", text)
        self.fill(path, {
            "pl:pl-10-1-5": ("YES", "medium", "7", "It protects speech."),
            "pl:pl-10-1-6": ("NO", "high", "3", "Wrong area."),       # not this vote's area
            "pl:pl-10-1-2": ("UNCLEAR", "", "", "A bare number with no text."),
        })
        out = []
        got = vv.queue_in(self.conn, path, "2026-10-20", ["pl"], log=out.append, config_dir=self.cfg)
        self.assertEqual(got, (2, 1, 0))
        self.assertTrue(any("POSITION 3 is not a settled area" in x for x in out))
        st = vv.stored(self.conn, "pl")
        self.assertEqual(st["pl-10-1-5"]["with_us_side"], "yes")
        self.assertEqual(st["pl-10-1-5"]["basis"], "judge")
        self.assertIn("A7 Free speech", st["pl-10-1-5"]["reason"])
        self.assertIsNone(st["pl-10-1-2"]["with_us_side"])
        # Read once per positions version: only the refused item is offered again.
        left = [p["row"]["key"] for p in vv.pending(self.conn, ["pl"], self.cfg)]
        self.assertEqual(left, ["pl-10-1-6"])
        # An unclear verdict is not a verdict.
        self.assertNotIn("pl-10-1-2", vv.combined(self.conn, "pl", self.cfg))

    def test_strict_reading(self):
        path = os.path.join(self.tmp.name, "q.md")
        vv.queue_out(self.conn, path, "2026-10-20", 10, ["pl"], log=QUIET, config_dir=self.cfg)
        self.fill(path, {"pl:pl-10-1-5": ("MAYBE", "", "", "x"),
                         "pl:pl-10-1-6": ("YES", "low", "1", "x"),
                         "pl:pl-10-1-2": ("YES", "high", "9", "")})
        answers, refused, blank = vv.read_queue(path)
        self.assertEqual(answers, {})
        self.assertEqual(sorted(i for i, _ in refused), ["pl:pl-10-1-2", "pl:pl-10-1-5", "pl:pl-10-1-6"])
        other = os.path.join(self.tmp.name, "other.md")
        with open(other, "w", encoding="utf-8") as h:
            h.write("# not ours\n\n### item: pl:pl-10-1-5\nWITH_US: YES\n")
        self.assertIsNone(vv.read_queue(other))


class ReofferTests(Base):
    """OFFERED AGAIN (20 October 2026): an UNCLEAR is offered again when what
    the judge reads has changed; a YES or NO judged without text when text
    arrives; rows stored before inputs_hash are backfilled, not re-offered."""

    fill = QueueTests.fill

    def answer_all(self, answers):
        path = os.path.join(self.tmp.name, "q.md")
        vv.queue_out(self.conn, path, "2026-10-20", 10, ["pl"], log=QUIET, config_dir=self.cfg)
        self.fill(path, answers)
        vv.queue_in(self.conn, path, "2026-10-20", ["pl"], log=QUIET, config_dir=self.cfg)

    def add_text(self, key, text):
        self.conn.execute("CREATE TABLE IF NOT EXISTS amendment_text (cc TEXT, division_key TEXT, "
                          "texts TEXT, PRIMARY KEY (cc, division_key))")
        self.conn.execute("INSERT OR REPLACE INTO amendment_text (cc, division_key, texts) "
                          "VALUES ('pl', ?, ?)", (key, json.dumps([{"label": "Poprawka 3", "text": text}])))
        self.conn.commit()

    def waiting(self):
        return {p["row"]["key"]: p.get("reoffered") for p in vv.pending(self.conn, ["pl"], self.cfg)}

    def test_an_unclear_with_no_text_waits_until_its_text_arrives(self):
        self.answer_all({"pl:pl-10-1-2": ("UNCLEAR", "", "", "A bare number with no text."),
                         "pl:pl-10-1-5": ("UNCLEAR", "", "", "No text."),
                         "pl:pl-10-1-6": ("UNCLEAR", "", "", "No text.")})
        self.assertTrue(vv.judged_inputs(self.conn, "pl")["pl-10-1-2"].startswith("n"))
        self.assertEqual(self.waiting(), {})            # nothing new to read: not offered again
        self.add_text("pl-10-1-2", "Skreśla się art. 5, który wprowadza nową definicję małżeństwa.")
        self.assertEqual(self.waiting(), {"pl-10-1-2": "inputs"})
        path = os.path.join(self.tmp.name, "q2.md")
        vv.queue_out(self.conn, path, "2026-10-21", 10, ["pl"], log=QUIET, config_dir=self.cfg)
        self.assertIn("Skreśla się art. 5", read(path))
        self.fill(path, {"pl:pl-10-1-2": ("NO", "medium", "9", "It removes the new definition.")})
        vv.queue_in(self.conn, path, "2026-10-21", ["pl"], log=QUIET, config_dir=self.cfg)
        self.assertEqual(vv.stored(self.conn, "pl")["pl-10-1-2"]["with_us_side"], "no")
        self.assertTrue(vv.judged_inputs(self.conn, "pl")["pl-10-1-2"].startswith("t"))
        self.assertEqual(self.waiting(), {})

    def test_a_yes_judged_without_text_is_offered_again_when_text_arrives(self):
        self.answer_all({"pl:pl-10-1-2": ("YES", "medium", "9", "Read from the wording."),
                         "pl:pl-10-1-5": ("UNCLEAR", "", "", "No text."),
                         "pl:pl-10-1-6": ("UNCLEAR", "", "", "No text.")})
        self.assertEqual(self.waiting(), {})
        self.add_text("pl-10-1-2", "Dodaje się klauzulę sumienia.")
        self.assertEqual(self.waiting(), {"pl-10-1-2": "text"})

    def test_rows_stored_before_the_column_are_backfilled_not_offered_again(self):
        self.answer_all({"pl:pl-10-1-2": ("UNCLEAR", "", "", "A bare number."),
                         "pl:pl-10-1-5": ("YES", "medium", "7", "It protects speech."),
                         "pl:pl-10-1-6": ("UNCLEAR", "", "", "No text.")})
        before = vv.judged_inputs(self.conn, "pl")
        self.conn.execute("UPDATE vote_verdicts SET inputs_hash=NULL")       # the 20 Oct batch
        self.conn.commit()
        self.assertEqual(self.waiting(), {})
        self.assertEqual(vv.judged_inputs(self.conn, "pl"), before)          # backfilled, the same
        self.assertEqual(self.waiting(), {})                                 # and again: idempotent
        self.assertEqual(vv.judged_inputs(self.conn, "pl"), before)
        self.add_text("pl-10-1-2", "Skreśla się art. 5.")
        self.assertEqual(self.waiting(), {"pl-10-1-2": "inputs"})

    def test_a_group_member_whose_text_arrives_is_offered_on_its_own(self):
        version = vv.load_positions()["version"]
        for k in ("pl-10-1-2", "pl-10-1-5", "pl-10-1-6"):                   # one group answer
            vv.write_judged(self.conn, "pl", k, None, None, None, "Judge: unclear.", "2026-10-20", version)
        self.conn.commit()
        self.assertEqual(self.waiting(), {})
        self.add_text("pl-10-1-6", "Nowy tekst.")
        self.assertEqual(self.waiting(), {"pl-10-1-6": "inputs"})

    def test_a_bill_summary_reoffers_an_unclear_but_not_a_yes(self):
        # 23 October 2026: Chris, "Build 2 now". What the store holds about the
        # bill (src/vote_context.py) is part of what the judge reads: an
        # UNCLEAR is offered again when it arrives, a YES or NO is not (only
        # text re-offers those), and the item shows it with the vote's EFFECT.
        self.answer_all({"pl:pl-10-1-2": ("UNCLEAR", "", "", "A bare number."),
                         "pl:pl-10-1-5": ("YES", "medium", "7", "It protects speech."),
                         "pl:pl-10-1-6": ("UNCLEAR", "", "", "No text.")})
        self.assertEqual(self.waiting(), {})
        self.conn.executemany(
            "INSERT INTO pl_processes (process_key, term, number, title, description) VALUES (?,10,?,?,?)",
            [("10/2110", 2110, "Rządowy projekt ustawy o rejestrowanych związkach partnerskich",
              "projekt dotyczy wprowadzenia rejestrowanych związków partnerskich dla par tej samej płci"),
             ("10/50", 50, "Poselski projekt ustawy o mowie", "projekt dotyczy kar za mowę")])
        self.conn.commit()
        self.assertEqual(self.waiting(), {"pl-10-1-2": "inputs"})
        path = os.path.join(self.tmp.name, "q3.md")
        vv.queue_out(self.conn, path, "2026-10-23", 10, ["pl"], log=QUIET, config_dir=self.cfg)
        body = read(path)
        self.assertIn("what was voted on", body)
        self.assertIn("projekt dotyczy wprowadzenia rejestrowanych", body)
        self.assertIn("- EFFECT: A YES (Za) vote adopts amendment 1", body)
        self.assertIn("Judge the CHANGE, not the bill.", body)
        self.assertIn("states the vote's EFFECT", vv.VERDICT_PROMPT)

    def test_nothing_new_keeps_the_fingerprint(self):
        row = {"key": "pl-10-1-6", "question": "głosowanie nad całością projektu.", "subject": "Pkt. 5",
               "areas": "[1]", "process_keys": '["10/999"]'}
        before = vv.inputs_hash(self.conn, "pl", row, {}, None)
        self.conn.execute("INSERT INTO pl_processes (process_key, term, number, title) VALUES "
                          "('10/999', 10, 999, 'Pkt. 5')")          # says nothing the record does not
        self.assertEqual(vv.inputs_hash(self.conn, "pl", row, {}, None), before)

    def test_a_version_bump_reoffers_only_unclears_in_changed_areas(self):
        # POSITIONS VERSIONED PER AREA (version 2): areas 4, 7, 9, 10 and 12
        # changed; area 1 did not. pl-10-1-2 is area 9, pl-10-1-5 area 7,
        # pl-10-1-6 area 1.
        v1 = "1 (20 October 2026)"
        self.answer_all({"pl:pl-10-1-2": ("UNCLEAR", "", "", "No position on this."),
                         "pl:pl-10-1-5": ("YES", "medium", "7", "It protects speech."),
                         "pl:pl-10-1-6": ("UNCLEAR", "", "", "No text.")})
        self.conn.execute("UPDATE vote_verdicts SET positions_version=? WHERE basis='judge'", (v1,))
        self.conn.commit()
        # Only the UNCLEARs in changed areas (area 1 changed in version 5):
        # not the YES (area 7 changed too).
        self.assertEqual(self.waiting(), {"pl-10-1-2": "positions", "pl-10-1-6": "positions"})
        path = os.path.join(self.tmp.name, "q2.md")
        vv.queue_out(self.conn, path, "2026-10-21", 10, ["pl"], log=QUIET, config_dir=self.cfg)
        self.assertIn("We are against same-sex marriage.", read(path))
        self.fill(path, {"pl:pl-10-1-2": ("NO", "medium", "9", "It recognises same-sex couples."),
                         "pl:pl-10-1-6": ("UNCLEAR", "", "", "Still no text.")})
        vv.queue_in(self.conn, path, "2026-10-21", ["pl"], log=QUIET, config_dir=self.cfg)
        st = vv.stored(self.conn, "pl")
        self.assertEqual(st["pl-10-1-2"]["positions_version"], vv.load_positions()["version"])
        self.assertEqual(st["pl-10-1-5"]["positions_version"], v1)        # the YES stands
        self.assertEqual(self.waiting(), {})
        # An answer still follows OFFERED AGAIN when its inputs change.
        self.add_text("pl-10-1-6", "Nowy tekst.")
        self.assertEqual(self.waiting(), {"pl-10-1-6": "inputs"})

    def test_an_unscored_vote_has_no_verdict_and_is_not_offered(self):
        # Chris, 22 December 2026 (porn bans and age checks): "Keep on
        # profiles but don't score it." A stored answer is not used, and
        # the vote is never offered to the judge.
        self.answer_all({"pl:pl-10-1-5": ("YES", "medium", "7", "It protects speech.")})
        self.assertIn("pl-10-1-5", vv.combined(self.conn, "pl", self.cfg))
        real = vv.load_directions
        def held(path=None):
            d = real(path)
            d["unscored"] = {"pl": {"pl-10-1-5": "held"}}
            return d
        vv.load_directions = held
        try:
            self.assertNotIn("pl-10-1-5", vv.combined(self.conn, "pl", self.cfg))
            _rules, judge, counts = vv.plan(self.conn, "pl", self.cfg)
            self.assertNotIn("pl-10-1-5", [r["key"] for r in judge])
            self.assertGreaterEqual(counts["evidence"], 1)
        finally:
            vv.load_directions = real

    def test_the_column_is_added_to_an_older_table(self):
        c = sqlite3.connect(":memory:")
        c.execute("CREATE TABLE vote_verdicts (cc TEXT, division_key TEXT, with_us_side TEXT, "
                  "basis TEXT, positions_version TEXT)")
        vv.ensure_table(c)
        vv.ensure_table(c)
        self.assertIn("inputs_hash", [r[1] for r in c.execute("PRAGMA table_info(vote_verdicts)")])


class CountTests(Base):
    def setUp(self):
        super().setUp()
        vv.write_rules(self.conn, "pl", "2026-10-20", self.cfg, log=QUIET)

    def test_member_counts_and_party_lines(self):
        got = vv.member_counts(self.conn, "pl", self.cfg)
        # pl-10-1-1 (No with us): Adamska NO -> with; Bielski YES -> against; Czarnecka absent.
        # pl-10-1-4 (Yes with us): Adamska YES, Czarnecka YES -> with; Bielski NO -> against.
        self.assertEqual((got["10/1"]["with"], got["10/1"]["against"]), (2, 0))
        self.assertEqual((got["10/2"]["with"], got["10/2"]["against"]), (0, 2))
        self.assertEqual((got["10/3"]["with"], got["10/3"]["with_auto"]), (1, 1))
        rows = vv.issue_votes(self.conn, "pl", area=9, config_dir=self.cfg)
        self.assertEqual([r["key"] for r in rows if r["with_us_side"]], ["pl-10-1-4", "pl-10-1-1"])
        self.assertTrue(all("not signed off" in r["label"] for r in rows if r["with_us_side"]))
        c = vv.counts(self.conn, "pl", self.cfg)
        self.assertEqual((c["on_ground"], c["rules"]), (6, 2))

    def test_party_line_helpers(self):
        line = {"PiS": "yea", "KO": "nay"}
        self.assertEqual(pl.with_us_line(line, {"side": "no"}), {"PiS": "against", "KO": "with"})
        self.assertEqual(pl.with_us_line(line, None), {})
        self.assertEqual(pl.with_us_counts([{"with_us": "with", "verdict_automatic": True},
                                            {"with_us": "against"}, {}]),
                         {"with": 1, "against": 1, "automatic": 1})


class FiveCATests(Base):
    def test_an_automatic_verdict_places_at_plus_or_minus_one_only(self):
        c5.draft(self.conn, "pl", self.cfg, "2026-10-20", log=QUIET)
        entries = c5.load("pl", self.cfg)[0]
        auto = {"pl-10-1-2": {"side": "yes", "automatic": True, "basis": "judge",
                              "reason": "Judge: test."}}
        rows, _listed, _latest = c5.build_rows(self.conn, "pl", "sejm", 9, entries, "2026-10-20", auto)
        by = {r["person_id"]: r for r in rows}
        # pl-10-1-2: Adamska YES (with us, +1), Bielski NO (-1); nothing signed.
        self.assertEqual(by["10/1"]["column"], "+")
        self.assertEqual(by["10/2"]["column"], "-")
        self.assertIn("[AUTOMATIC]", by["10/1"]["decision_maker"])
        self.assertIn("not signed off", by["10/1"]["confidence"])
        self.assertTrue(any("AUTOMATIC verdict" in c for c in by["10/1"]["comments"]))
        # Without it, nobody is placed.
        rows, _, _ = c5.build_rows(self.conn, "pl", "sejm", 9, entries, "2026-10-20")
        self.assertTrue(all(r["column"] == "0" for r in rows))


class PageTests(unittest.TestCase):
    def test_vote_page_marks(self):
        from src import country_votes as cv

        class Idx(dict):
            def __call__(self, v):
                return self.setdefault(v, len(self))
        from src import member_profiles as mp
        at = mp.AT_VOTE
        rows = [(0, "PiS", "YES", at), (1, "PiS", "YES", at), (2, "PiS", "YES", at),
                (3, "KO", "NO", at), (4, "KO", "NO", at), (5, "KO", "NO", at),
                (6, "KO", "YES", None)]                 # DERIVED: never counted
        groups = Idx()
        wu, wa, pw, pa = cv.with_us_marks("pl", rows, {"side": "no", "automatic": True}, groups)
        self.assertEqual((wu, wa), ([3, 4, 5], [0, 1, 2]))
        self.assertEqual(([k for k, v in groups.items() if v in pw], [k for k, v in groups.items()
                                                                       if v in pa]), (["KO"], ["PiS"]))
        self.assertEqual(cv.with_us_marks("pl", rows, None, groups), ([], [], [], []))
        v = cv.verdict_of({"side": "yes", "automatic": True, "basis": "rules", "confidence": "high",
                           "reason": "Rules: x."})
        self.assertEqual(v, {"s": "yes", "auto": True, "basis": "rules", "conf": "high",
                             "why": "Rules: x."})

    def test_templates_label_automatic_verdicts(self):
        page = read(os.path.join(ROOT, "templates", "country-votes.html"))
        self.assertIn("AUTOMATIC VERDICT, NOT SIGNED OFF", page)
        self.assertIn("not signed off", page)
        # (23 October 2026: Chris, 'Move them onto the shared template'): the us-, ie-, au- and
        # de-votes templates are gone; their pages are this template's, which marks
        # a member's vote on an automatic verdict "with us*" / "against us*".
        self.assertIn('with us${d.v.auto ? "*" : ""}', page)
        self.assertIn('against us${d.v.auto ? "*" : ""}', page)


PURPOSE = ("Skreśla rejestrację umów o wspólnym pożyciu dla par tej samej płci w urzędzie stanu "
           "cywilnego oraz przepisy o dziedziczeniu ustawowym partnerów.")


class FasterBase(Base):
    """The PL fixture plus four amendment votes (20 October 2026, `verdicts-faster`):
    two near-identical on 10/2110, the same text on another bill, one with no text,
    and one vote of an earlier term."""

    def setUp(self):
        super().setUp()
        c = self.conn
        c.execute("CREATE TABLE IF NOT EXISTS amendment_text (cc TEXT, division_key TEXT, texts TEXT, "
                  "PRIMARY KEY (cc, division_key))")
        rows = [("pl-10-2-1", 21, "poprawka 2", ["10/2110"], "2026-06-02T10:00:00", PURPOSE),
                ("pl-10-2-2", 22, "poprawka 3", ["10/2110"], "2026-06-03T10:00:00",
                 PURPOSE.replace("oraz", "a także")),
                ("pl-10-2-3", 23, "poprawka 4", ["10/50"], "2026-06-04T10:00:00", PURPOSE),
                ("pl-10-2-4", 24, "poprawka 5", ["10/2110"], "2026-06-05T10:00:00", None),
                ("pl-10-2-5", 25, "poprawka 6", ["10/777"], "2023-01-10T10:00:00", None)]
        for key, num, topic, procs, at, text in rows:
            c.execute("INSERT INTO pl_divisions (division_key, term, sitting, number, voted_at, title, "
                      "topic, process_keys, areas, tier, yes, no) VALUES (?,10,2,?,?,?,?,?,?,1,200,210)",
                      (key, num, at, "Pkt. 7", topic, json.dumps(procs), json.dumps([9])))
            if text:
                c.execute("INSERT INTO amendment_text (cc, division_key, texts) VALUES ('pl',?,?)",
                          (key, json.dumps([{"label": topic, "purpose": text, "text": text}])))
        c.commit()

    def groups(self, **kw):
        return vv.group_pending(self.conn, vv.pending(self.conn, ["pl"], self.cfg, **kw))

    def group_of(self, key, groups=None):
        for g in groups or self.groups():
            if key in [m["key"] for m in g["members"]]:
                return g
        return None


class GroupTests(FasterBase):
    def test_near_identical_amendments_on_one_bill_are_one_item(self):
        groups = self.groups()
        g = self.group_of("pl-10-2-1", groups)
        self.assertEqual(sorted(m["key"] for m in g["members"]), ["pl-10-2-1", "pl-10-2-2"])
        self.assertRegex(g["id"], r"^pl:pl-10-2-2\+1@[0-9a-f]{8}$")      # the newer leads
        self.assertEqual(vv.parse_id(g["id"])[:3], ("pl", "pl-10-2-2", 1))
        # The same text on another bill, a vote with no text: each on its own.
        self.assertEqual(len(self.group_of("pl-10-2-3", groups)["members"]), 1)
        self.assertEqual(len(self.group_of("pl-10-2-4", groups)["members"]), 1)
        self.assertEqual(len(groups), len(vv.pending(self.conn, ["pl"], self.cfg)) - 1)

    def test_a_yes_that_rejects_never_joins_a_yes_that_adopts(self):
        self.conn.execute("UPDATE pl_divisions SET topic='poprawka 3, wniosek mniejszości o odrzucenie "
                          "poprawki' WHERE division_key='pl-10-2-2'")
        self.conn.commit()
        self.assertEqual(len(self.group_of("pl-10-2-1")["members"]), 1)

    def test_current_term_first_then_newer_and_the_filters(self):
        keys = [p["row"]["key"] for p in vv.pending(self.conn, ["pl"], self.cfg)]
        self.assertEqual(keys[-1], "pl-10-2-5")                 # 2023-01: before the 10th Sejm
        self.assertLess(keys.index("pl-10-2-4"), keys.index("pl-10-2-1"))
        cur = [p["row"]["key"] for p in vv.pending(self.conn, ["pl"], self.cfg, current_only=True)]
        self.assertNotIn("pl-10-2-5", cur)
        since = [p["row"]["key"] for p in vv.pending(self.conn, ["pl"], self.cfg, since="2026-06-03")]
        self.assertEqual(sorted(since), ["pl-10-2-2", "pl-10-2-3", "pl-10-2-4"])


class BatchTests(FasterBase):
    fill = QueueTests.fill

    def test_a_filled_group_applies_to_every_member(self):
        path = os.path.join(self.tmp.name, "q.md")
        n, left = vv.queue_out(self.conn, path, "2026-10-20", 0, ["pl"], log=QUIET, config_dir=self.cfg,
                               everything=True)
        self.assertEqual(left, 0)
        g = self.group_of("pl-10-2-1")
        text = read(path)
        self.assertIn("### item: " + g["id"], text)
        self.assertIn("- members: pl-10-2-2 pl-10-2-1", text)
        self.assertIn("ONE answer applies", text)
        self.fill(path, {g["id"]: ("NO", "medium", "9", "It removes the registration of cohabitation.")})
        got = vv.queue_in(self.conn, path, "2026-10-20", ["pl"], log=QUIET, config_dir=self.cfg)
        self.assertEqual(got, (1, 0, n - 1))
        st = vv.stored(self.conn, "pl")
        self.assertEqual((st["pl-10-2-1"]["with_us_side"], st["pl-10-2-2"]["with_us_side"]), ("no", "no"))
        self.assertIn("one answer for 2 votes", st["pl-10-2-1"]["reason"])

    def test_a_rewritten_members_line_and_a_repeated_answer(self):
        """20 December 2026: a session rewrote a group's members line and
        repeated its answer under it; the group is the one its id names, and
        the same answer twice is one answer (two that differ are refused)."""
        path = os.path.join(self.tmp.name, "q.md")
        vv.queue_out(self.conn, path, "2026-10-20", 0, ["pl"], log=QUIET, config_dir=self.cfg, everything=True)
        g = self.group_of("pl-10-2-1")
        self.fill(path, {g["id"]: ("NO", "medium", "9", "It removes the registration of cohabitation.")})
        text = read(path).replace("- members: pl-10-2-2 pl-10-2-1", "- members: pl-10-2-2, pl-10-2-1 (both)")
        text = text.replace("WITH_US: NO\n", "WITH_US: NO\nWITH_US: no\n", 1)
        with open(path, "w", encoding="utf-8") as h:
            h.write(text)
        got = vv.queue_in(self.conn, path, "2026-10-20", ["pl"], log=QUIET, config_dir=self.cfg)
        self.assertEqual(got[:2], (1, 0))
        st = vv.stored(self.conn, "pl")
        self.assertEqual((st["pl-10-2-1"]["with_us_side"], st["pl-10-2-2"]["with_us_side"]), ("no", "no"))

    def test_two_answers_that_differ_are_refused(self):
        path = os.path.join(self.tmp.name, "q.md")
        vv.queue_out(self.conn, path, "2026-10-20", 0, ["pl"], log=QUIET, config_dir=self.cfg, everything=True)
        g = self.group_of("pl-10-2-1")
        self.fill(path, {g["id"]: ("NO", "medium", "9", "It removes the registration of cohabitation.")})
        text = read(path).replace("WITH_US: NO\n", "WITH_US: NO\nWITH_US: YES\n", 1)
        with open(path, "w", encoding="utf-8") as h:
            h.write(text)
        out = []
        vv.queue_in(self.conn, path, "2026-10-20", ["pl"], log=out.append, config_dir=self.cfg)
        self.assertIn("two WITH_US lines that differ", "\n".join(out))
        self.assertNotIn("pl-10-2-1", vv.stored(self.conn, "pl"))

    def test_a_reworded_why_keeps_the_last(self):
        path = os.path.join(self.tmp.name, "q.md")
        vv.queue_out(self.conn, path, "2026-10-20", 0, ["pl"], log=QUIET, config_dir=self.cfg, everything=True)
        g = self.group_of("pl-10-2-1")
        self.fill(path, {g["id"]: ("NO", "medium", "9", "It removes the registration of cohabitation.")})
        text = read(path).replace("WHY: It removes", "WHY: First try.\nWHY: It removes", 1)
        with open(path, "w", encoding="utf-8") as h:
            h.write(text)
        vv.queue_in(self.conn, path, "2026-10-20", ["pl"], log=QUIET, config_dir=self.cfg)
        st = vv.stored(self.conn, "pl")
        self.assertIn("cohabitation", st["pl-10-2-1"]["reason"])

    def test_an_id_with_a_space(self):
        """20 December 2026: the European Parliament's older vote keys hold a
        space ("PT-2019-03-28 00:00:00-8."); their header must still be read."""
        self.conn.execute("UPDATE pl_divisions SET division_key='pl 10-2-4 00:00:00-8.' "
                          "WHERE division_key='pl-10-2-4'")
        self.conn.commit()
        path = os.path.join(self.tmp.name, "q.md")
        vv.queue_out(self.conn, path, "2026-10-20", 0, ["pl"], log=QUIET, config_dir=self.cfg, everything=True)
        iid = self.group_of("pl 10-2-4 00:00:00-8.")["id"]
        self.assertIn("### item: " + iid + "\n", read(path))
        self.fill(path, {iid: ("NO", "medium", "9", "It removes the registration of cohabitation.")})
        out = []
        got = vv.queue_in(self.conn, path, "2026-10-20", ["pl"], log=out.append, config_dir=self.cfg)
        self.assertEqual(got[:2], (1, 0), "\n".join(out))
        self.assertEqual(vv.stored(self.conn, "pl")["pl 10-2-4 00:00:00-8."]["with_us_side"], "no")

    def test_the_answers_file(self):
        g = self.group_of("pl-10-2-1")
        path = os.path.join(self.tmp.name, "answers.txt")
        with open(path, "w", encoding="utf-8") as h:
            h.write("\n".join([
                vv.ANSWERS_MARKER, "",
                "{0} | YES | high | 9 | It keeps marriage law as it stands | for a test.".format(g["id"]),
                "pl:pl-10-2-3+1@00000000 | NO | high | 9 | A group that never was.",
                "pl:pl-10-2-4 | UNCLEAR | | | A bare amendment number.",
                "pl:pl-10-2-5 | YES | low | 9 | Bad confidence.",
                "pl:pl-10-2-4 | NO | high | 9 | Twice.",
                "not an answer"]))
        out = []
        got = vv.queue_in(self.conn, path, "2026-10-20", ["pl"], log=out.append, config_dir=self.cfg)
        self.assertEqual(got[0], 1)
        st = vv.stored(self.conn, "pl")
        self.assertEqual((st["pl-10-2-1"]["with_us_side"], st["pl-10-2-2"]["with_us_side"]), ("yes", "yes"))
        self.assertIn("| for a test", st["pl-10-2-1"]["reason"])
        self.assertNotIn("pl-10-2-4", st)                      # given twice: refused
        self.assertNotIn("pl-10-2-5", st)
        joined = "\n".join(out)
        self.assertIn("the group changed since it was exported", joined)
        self.assertIn("the id appears twice", joined)
        self.assertIn("line 8: not ID | WITH_US", joined)
        other = os.path.join(self.tmp.name, "other.txt")
        with open(other, "w", encoding="utf-8") as h:
            h.write("pl:pl-10-2-4 | NO | high | 9 | No marker line.\n")
        self.assertIsNone(vv.read_queue(other))

    def test_the_cli_exports_everything_and_reports_the_queue(self):
        tool = _load("vote_verdicts")
        path = os.path.join(self.tmp.name, "all.md")
        self.assertEqual(tool.main(["--db", self.path, "--queue-out", path, "--all", "--cc", "pl"]), 0)
        self.assertGreater(read(path).count("### item: "), 1)
        self.assertEqual(tool.main(["--db", self.path, "--pending", "--cc", "pl", "--current-term-only"]), 0)


class MoreRulesTests(Base):
    def test_a_drafted_reading_against_a_signed_theme_goes_to_the_judge(self):
        self.write_stance(PL_STANCE + """  - key: pl-10-1-2
    status: draft
    yea: 2
    nay: -2
    why_yea: "Voted for mandatory age verification for minors online."
    why_nay: "Voted against it."
""")
        rules, judge, counts = vv.plan(self.conn, "pl", self.cfg)
        self.assertNotIn("pl-10-1-2", rules)
        row = [r for r in judge if r["key"] == "pl-10-1-2"][0]
        self.assertIn("children online", row["_conflict"])
        self.assertEqual(counts["conflict"], 1)
        # The same draft on a topic no signed theme covers is imported as before.
        self.write_stance(PL_STANCE + """  - key: pl-10-1-2
    status: draft
    yea: 2
    nay: -2
    why_yea: "Voted for keeping marriage in the civil code."
    why_nay: "Voted against it."
""")
        rules, _, _ = vv.plan(self.conn, "pl", self.cfg)
        self.assertEqual(rules["pl-10-1-2"]["rule"], "drafted reading")

    def test_a_motion_under_a_dossier_follows_only_its_own_direction(self):
        src = vv.source("nl")
        pos = vv.load_positions()
        row = {"key": "g1", "question": "Motie: Motie van het lid X over abortus tot 18 weken",
               "refs": ["35737", "2022Z01770", "35737", "g1"], "areas": "[1]", "hint": None}
        self.assertIsNone(vv.rule_verdict(src, row, None, {"35737": ("against", True, "the bill")}, pos))
        got = vv.rule_verdict(src, row, None, {"2022Z01770": ("with", True, "the motion")}, pos)
        self.assertEqual(got["with_us_side"], "yes")
        # A drafted reading of the motion is checked against the motion's own
        # direction, not the dossier's (the Dutch embryo motions under the
        # Embryo Act, 36677, once area 10 turned `full`).
        row = {"key": "g2", "question": "Motie: Motie van het lid Bikker over embryo-onderzoek",
               "refs": ["36677", "2026Z10359", "36677", "g2"], "areas": "[10]", "hint": None}
        entry = {"key": "g2", "status": "draft", "yea": 2, "nay": -2, "why_yea": "for passing it"}
        dirs = {"36677": ("against", True, "signed readings"), "2026Z10359": ("with", True, "the motion")}
        notes = []
        got = vv.rule_verdict(src, row, entry, dirs, pos, [], notes)
        self.assertEqual((got["with_us_side"], got["rule"], notes), ("yes", "drafted reading", []))
        # A Swiss-style motion that IS the item it names still follows it.
        row = {"key": "nr-1", "question": "Motion 25.3944: adopter la motion", "refs": ["25.3944", "nr-1"], "areas": "[2]"}
        self.assertEqual(vv.rule_verdict(vv.source("ch"), row, None,
                                         {"25.3944": ("against", True, "m")}, pos)["with_us_side"], "no")

    def test_withdraw_and_restore(self):
        src = vv.source("us")
        self.assertEqual(vv.kind_of(src, {"question": "On the Motion to Withdraw the Bill H.R. 1"}), "withdraw")
        self.assertEqual(vv.kind_of(src, {"question": "Motion to restore the text of the bill"}), "restore")
        self.assertEqual(vv.english_kind("Wyden motion to commit H.R. 1 to the Committee on Finance"),
                         "procedural")
        pos = vv.load_positions()
        row = {"key": "k", "question": "On the Motion to Withdraw the Bill", "refs": ["b", "k"], "areas": "[1]"}
        self.assertEqual(vv.rule_verdict(src, row, None, {"b": ("against", True, "x")}, pos)["with_us_side"],
                         "yes")

    def test_a_signed_whole_text_reading_gives_the_bill_its_direction(self):
        self.write_stance(c5.header("pl") + """
divisions:
  - key: pl-10-1-4
    status: confirmed
    confirmed_by: "Christopher"
    confirmed_on: 2026-10-20
    yea: 2
    nay: -2
""")
        src = vv.source("pl")
        rows = src.divisions(self.conn)
        entries = src.entries(self.cfg)
        # Signed: Tak on the motion to reject is with us, so passing 10/2110 is against.
        self.assertEqual(vv.signed_directions(src, rows, entries), {"10/2110": "against"})
        dirs = vv.bill_directions(src, rows, entries, self.cfg, {"bills": {}, "themes": []})
        self.assertEqual(dirs["10/2110"][:2], ("against", True))
        rules, _, _ = vv.plan(self.conn, "pl", self.cfg)
        self.assertEqual((rules["pl-10-1-1"]["with_us_side"], rules["pl-10-1-1"]["confidence"]), ("no", "high"))

    def test_signed_sources_that_disagree_leave_no_direction(self):
        src = vv.source("pl")
        extra = {"bills": {"pl": {"10/2110": ("with", "q")}}, "themes": []}
        text = PL_STANCE.replace("status: draft\n    areas: [9]",
                                 "status: confirmed\n    confirmed_by: \"C\"\n    confirmed_on: 2026-10-20\n"
                                 "    areas: [9]")
        self.write_stance(text)
        self.assertNotIn("10/2110", vv.bill_directions(src, [], {}, self.cfg, extra))


class ConfigTests(unittest.TestCase):
    def test_every_bill_direction_is_quoted_from_its_stance_file(self):
        cfg = vv._yaml(vv.DIRECTIONS_PATH)
        self.assertTrue(cfg["bills"])
        for b in cfg["bills"]:
            body = norm(read(os.path.join(ROOT, "config", "{0}_stance.yaml".format(b["cc"]))))
            self.assertIn(norm(b["quote"]), body, b)
            self.assertEqual(c5.load(b["cc"])[1][b["key"]]["direction"], b["direction"], b)
            if b.get("position"):
                # a line's own position is Chris's 20 October wording, quoted
                self.assertIn(norm(b["position"]), [norm(p["text"]) for ar in vv.load_positions()[
                    "areas"].values() for p in ar["positions"]], b)
        holyrood = norm(re.sub(r"\n\s*#\s?", " ", read(os.path.join(ROOT, "config", "holyrood_votes.yaml"))))
        self.assertIn(norm(cfg["bills_position"]["quote"]), holyrood)
        decisions = norm(read(os.path.join(ROOT, "docs", "country-decisions-2026-10-12.md")).replace("*", ""))
        for t in cfg["themes"]:
            self.assertIn(norm(t["quote"]), decisions, t["name"])

    def test_terms(self):
        terms = vv.load_terms()
        self.assertTrue(set(terms) <= set(vv.countries()))
        for cc, d in terms.items():
            datetime.date.fromisoformat(d)
        self.assertTrue(vv.current_term("pl", "2023-11-13", terms))
        self.assertFalse(vv.current_term("pl", "2023-10-14", terms))
        self.assertFalse(vv.current_term("zz", "2026-01-01", terms))


class JobTests(unittest.TestCase):
    def test_sunday_keeps_the_rules_and_the_judge_moved_to_its_daily_job(self):
        text = read(os.path.join(ROOT, "jobs", "editions-session-judge.sh"))
        five = text.index("tools/country_5ca.py --all-countries")
        rules = text.index("python3 tools/vote_verdicts.py --rules")
        self.assertLess(five, rules)
        self.assertLess(rules, text.index("tools/db_state.py --push"))
        code = "\n".join(l.split("#", 1)[0] for l in text.split("\n"))
        self.assertNotIn("session_judge.sh tools/vote_verdicts.py", code)
        daily = read(os.path.join(ROOT, "jobs", "vote-verdicts-judge.sh"))
        rules = daily.index("python3 tools/vote_verdicts.py --rules")
        judge = daily.index('tools/session_judge.sh tools/vote_verdicts.py "${VOTE_VERDICTS_DAILY_MAX:-100}" 25')
        self.assertLess(rules, judge)
        self.assertLess(judge, daily.index("tools/db_state.py --push"))
        self.assertIn("vote_verdicts.VERDICT_PROMPT", daily)
        self.assertIn('GITHUB_WORKFLOW:-Vote verdicts judge', daily)

    def test_the_daily_plist(self):
        import plistlib
        with open(os.path.join(ROOT, "ops", "launchd",
                               "net.citizengo.parlmonitor.vote-verdicts-judge.plist"), "rb") as fh:
            doc = plistlib.load(fh)
        self.assertEqual(doc["ProgramArguments"][-1], "vote-verdicts-judge")
        self.assertEqual(doc["StartCalendarInterval"], {"Hour": 5, "Minute": 5})
        self.assertEqual(doc["EnvironmentVariables"]["VOTE_VERDICTS_DAILY_MAX"], "100")
        self.assertFalse(os.path.exists(os.path.join(ROOT, ".github", "workflows", "vote-verdicts-judge.yml")))

    def test_the_apply_job_reads_only_under_the_runner_and_publishes_after(self):
        text = read(os.path.join(ROOT, "jobs", "vote-verdicts-apply.sh"))
        self.assertIn('"$ROOT"/*) ;;', text)
        self.assertLess(text.index("--queue-in \"$FILE\""), text.index("tools/db_state.py --push"))
        self.assertIn('GITHUB_WORKFLOW:-Vote verdicts apply', text)
        import subprocess
        out = subprocess.run(["bash", os.path.join(ROOT, "jobs", "vote-verdicts-apply.sh")],
                             env=dict(os.environ, VERDICTS_FILE="/etc/hosts", RUNNER_HOME="/nonexistent"),
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 2)
        self.assertIn("not under", out.stdout)

    def test_coverage_names_both_jobs(self):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import coverage
        self.assertIn("Vote verdicts judge", coverage.ON_DEMAND)
        self.assertIn("Vote verdicts apply", coverage.ON_DEMAND)

    def test_no_paid_ai_and_the_table_is_declared(self):
        from src import db
        src = read(os.path.join(ROOT, "src", "vote_verdicts.py"))
        self.assertNotIn("paid_ai", src.replace("src/paid_ai.py stays off", ""))
        self.assertNotIn("anthropic", src.lower())
        self.assertIn("vote_verdicts", db.TABLES)
        self.assertIn("CREATE TABLE IF NOT EXISTS vote_verdicts", db.SCHEMA)

    def test_the_cli(self):
        tool = _load("vote_verdicts")
        self.assertEqual(tool.VERDICT_PROMPT, vv.VERDICT_PROMPT)
        self.assertEqual(tool.main(["--positions"]), 0)


if __name__ == "__main__":
    unittest.main()


class HungaryFullTextTests(unittest.TestCase):
    """25 December 2026: the judge reads a Hungarian amendment's stored text, not its purpose."""

    def _conn(self, cc):
        import sqlite3 as _s
        conn = _s.connect(":memory:")
        conn.execute("CREATE TABLE amendment_text (cc TEXT, division_key TEXT, texts TEXT)")
        texts = [{"label": "T/21/27", "purpose": "1. Az egységes javaslat 2. §-a", "text":
                  "1. Az egységes javaslat 2. §-a a következők szerint módosul: nevelési ellátásra jogosult a szülő."}]
        conn.execute("INSERT INTO amendment_text VALUES (?, 'k', ?)", (cc, json.dumps(texts)))
        return conn

    def test_hungary_reads_the_text(self):
        got = vv.amendment_texts(self._conn("hu"), "hu", {"key": "k"})
        self.assertIn("nevelési ellátásra", got)

    def test_others_read_the_purpose(self):
        got = vv.amendment_texts(self._conn("pl"), "pl", {"key": "k"})
        self.assertNotIn("nevelési ellátásra", got)
