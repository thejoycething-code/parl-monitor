"""Automatic "with us" verdicts from our settled positions (src/vote_verdicts.py,
tools/vote_verdicts.py, config/settled_positions.yaml). Small temporary
stores; no network, no Slack, no AI."""

import importlib.util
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
        self.assertTrue(self.pos["version"].startswith("1 "))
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


class QueueTests(Base):
    def fill(self, path, answers):
        lines = read(path).split("\n")
        cur = None
        for i, line in enumerate(lines):
            m = re.match(r"^### item:\s*(\S+)", line)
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
        for cc in ("us", "ie", "au", "de"):
            t = read(os.path.join(ROOT, "templates", "{0}-votes.html".format(cc)))
            self.assertIn("NOT SIGNED OFF", t.upper(), cc)
            self.assertIn("WITH US*", t, cc)


class JobTests(unittest.TestCase):
    def test_the_job_runs_rules_then_the_judge_on_its_own_budget(self):
        text = read(os.path.join(ROOT, "jobs", "editions-session-judge.sh"))
        five = text.index("tools/country_5ca.py --all-countries")
        rules = text.index("python3 tools/vote_verdicts.py --rules")
        whylines = text.index("tools/session_judge.sh tools/country_whylines.py")
        judge = text.index("tools/session_judge.sh tools/vote_verdicts.py \"${VOTE_VERDICTS_MAX:-150}\" 25")
        pages = text.index("  vote_pages\n", judge)
        self.assertLess(five, rules)
        self.assertLess(rules, judge)
        self.assertLess(whylines, judge)
        self.assertLess(judge, pages)
        self.assertLess(judge, text.index("tools/db_state.py --push"))
        self.assertIn("vote_verdicts.VERDICT_PROMPT", text)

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
