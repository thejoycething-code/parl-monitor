"""Canada's vote meanings (22 October 2026): src/ca_vote_meanings.py through
src/vote_meanings.py and tools/vote_meanings.py. Temporary stores; no network, no AI."""

import importlib.util
import os
import sqlite3
import sys
import tempfile
import unittest

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from src import ca_vote_meanings as cav  # noqa: E402
from src import country5ca  # noqa: E402
from src import vote_meanings as vm  # noqa: E402
from test_ca_5ca import ENTRIES, store  # noqa: E402


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


tool = _load("vote_meanings")
QUIET = lambda *a, **k: None  # noqa: E731

C218 = "2nd reading of Bill C-218, An Act to amend the Criminal Code (medical assistance in dying)"
DIVISIONS = [
    ("commons-45-1-177", "2026-10-07T15:45:00", C218, "[2]"),
    ("commons-44-1-645", "2024-02-15T18:00:00", "3rd reading and adoption of Bill, (previous question)", "[2]"),
    ("commons-45-1-176", "2026-10-07T15:30:00", "Opposition Motion (Diesel prices)", "[]"),
    ("commons-45-1-50", "2026-06-01T15:30:00", "2nd reading of Bill C-50, An Act respecting borders", "[11]"),
    ("commons-45-1-99", "2026-06-02T15:30:00", "Something the rules cannot read", "[2]"),
]


def config_with(meanings=None, entries=None):
    d = tempfile.mkdtemp()
    entries = entries if entries is not None else dict(ENTRIES, **{
        "commons-44-1-645": {"key": "commons-44-1-645", "placeable": False,
                             "title": "C-62 third reading: the previous question"}})
    with open(os.path.join(d, "ca_stance.yaml"), "w", encoding="utf-8") as h:
        yaml.safe_dump({"divisions": list(entries.values()), "bills": []}, h)
    if meanings is not None:
        with open(os.path.join(d, "vote-meanings-ca.yaml"), "w", encoding="utf-8") as h:
            yaml.safe_dump({"meanings": meanings}, h)
    return d


def rule(subject, chamber="commons", key="k", **kw):
    r = {"key": key, "chamber": chamber, "subject": subject, "question": subject}
    r.update(kw)
    return cav.rule_meaning(r, {})


class RuleTests(unittest.TestCase):
    def test_second_reading_names_the_bill_by_its_purpose(self):
        m = rule(C218)
        self.assertEqual(m["yes"], "To give Bill C-218 (medical assistance in dying) a second reading: "
                                   "agree its principle and send it to committee.")
        self.assertEqual(m["no"], "Against giving it a second reading.")
        self.assertEqual(m["quality"], "full")

    def test_third_reading_report_stage_and_report_stage_amendment(self):
        long = ("Bill C-16, An Act to amend certain Acts in relation to criminal and correctional "
                "matters (child protection, gender-based violence, delays and other measures)")
        self.assertEqual(rule("3rd reading and adoption of " + long)["yes"],
                         "To pass Bill C-16 (child protection, gender-based violence, delays and other "
                         "measures) at third reading in the House of Commons.")
        self.assertIn("at report stage", rule("Concurrence at report stage of " + long)["yes"])
        m = rule(long[5:] + " (report stage amendment) (Motion No. 2)")
        self.assertEqual(m["yes"], "To adopt report-stage Motion No. 2 to Bill C-16 (child protection, "
                                   "gender-based violence, delays and other measures).")
        self.assertEqual(m["no"], "Against that amendment; the bill stays as the committee reported it.")

    def test_a_year_or_a_bracket_inside_an_acts_name_is_not_a_purpose(self):
        self.assertEqual(rule("2nd reading of Bill C-3, An Act to amend the Citizenship Act (2025)")["yes"],
                         "To give Bill C-3 (An Act to amend the Citizenship Act) a second reading: agree "
                         "its principle and send it to committee.")
        m = rule("2nd reading of Bill C-353, An Act to amend the Proceeds of Crime (Money Laundering) "
                 "and Terrorist Financing Act", short_title="Foreign Hostage Takers Accountability Act")
        self.assertIn("Bill C-353 (Foreign Hostage Takers Accountability Act)", m["yes"])

    def test_amendments_and_procedure(self):
        self.assertTrue(rule(C218 + " (reasoned amendment)")["yes"].startswith(
            "To adopt a reasoned amendment: the House would decline to give Bill C-218"))
        self.assertTrue(rule(C218 + " (amendment)")["yes"].startswith("To amend the second reading motion"))
        self.assertIn("previous question", rule(C218 + " (previous question)")["yes"])
        self.assertIn("back to a committee", rule(
            "Bill C-9, An Act to amend the Criminal Code (hate propaganda) (recommittal to a committee)")["yes"])
        self.assertIn("time allocation", rule(
            "Time allocation for Bill C-9, An Act to amend the Criminal Code (hate propaganda)")["yes"])
        m = rule("Motion respecting Senate amendments to Bill C-9, An Act to amend the Criminal Code "
                 "(hate propaganda) (amendment)")
        self.assertEqual(m["yes"], "To amend the motion responding to the Senate's amendments to Bill C-9 "
                                   "(hate propaganda).")

    def test_motions_and_reports(self):
        self.assertEqual(rule("Opposition Motion (Federal immigration targets)")["yes"],
                         "To adopt the opposition day motion (Federal immigration targets).")
        self.assertEqual(rule("Private Members' Business M-103 (Systemic racism and religious "
                              "discrimination)")["yes"],
                         "To adopt private member's motion M-103 (Systemic racism and religious discrimination).")
        self.assertEqual(rule("Private Members' Business M-62 (Uyghurs and other Turkic Muslims (main "
                              "motion as amended))")["yes"],
                         "To adopt private member's motion M-62 (Uyghurs and other Turkic Muslims), as amended.")
        self.assertEqual(rule("Second report of the Special Joint Committee on Medical Assistance in Dying")["yes"],
                         "To concur in (adopt) the second report of the Special Joint Committee on "
                         "Medical Assistance in Dying.")

    def test_senate_forms(self):
        self.assertEqual(rule("Combatting Hate Act – C-9 – Third Reading – Amendment (Sen. Martin)", "senate")["yes"],
                         "To adopt Senator Martin's amendment to Bill C-9 (Combatting Hate Act) at third reading.")
        self.assertEqual(rule("An Act to amend the Criminal Code (medical assistance in dying) – C-7 – "
                              "Third Reading, as amended", "senate")["yes"],
                         "To pass Bill C-7 (medical assistance in dying) at third reading in the Senate, as amended.")
        self.assertIn("adjourn the debate on Senator Plett's amendment", rule(
            "An Act to amend the Canadian Human Rights Act and the Criminal Code – C-16 – Third Reading – "
            "Amendment (Sen. Plett) – Adjournment of Debate", "senate")["yes"])
        self.assertIn("committee's report", rule(
            "Combatting Hate Act – C-9 – RIDR No. 3 – Report on bill with amendments and observations – "
            "Adoption of Committee Report", "senate")["yes"])
        self.assertIn("House of Commons' response", rule(
            "Government Motion to Concur in Message from House of Commons on Senate Amendments to Bill C-11",
            "senate", short_title="Online Streaming Act")["yes"])

    def test_unreadable_is_none_and_no_line_takes_a_side(self):
        self.assertIsNone(rule("Something the rules cannot read"))
        subjects = [C218, C218 + " (reasoned amendment)", "Opposition Motion (Religious freedom)",
                    "Combatting Hate Act – C-9 – Third Reading"]
        for s in subjects:
            m = rule(s, "senate" if "–" in s else "commons")
            self.assertIsNone(vm.refusal(m["yes"]) or vm.refusal(m["no"]), s)

    def test_the_stance_title_names_a_bill_the_subject_does_not(self):
        r = {"key": "commons-44-1-645", "chamber": "commons",
             "subject": "3rd reading and adoption of Bill, (previous question)"}
        m = cav.rule_meaning(r, {"commons-44-1-645": {"title": "C-62 third reading: the previous question"}})
        self.assertIn("third reading of Bill C-62", m["yes"])


class DispatchTests(unittest.TestCase):
    def setUp(self):
        self.conn = store(divisions=DIVISIONS, votes={})

    def test_canada_has_votes_but_stays_out_of_the_drafting_registry(self):
        self.assertNotIn("ca", country5ca.SPECS)
        self.assertTrue(vm.has_votes("ca"))
        self.assertIn("ca", vm.COUNTRIES)
        self.assertEqual(vm.labels("ca"), ("Yea", "Nay"))

    def test_qualifying_is_our_ground_or_a_stance_entry_and_not_area_11(self):
        cfg = config_with()
        keys = [r["key"] for r in vm.qualifying(self.conn, "ca", cfg)]
        self.assertEqual(keys, ["commons-45-1-177", "commons-45-1-99", "commons-44-1-645"])

    def test_write_rules_then_a_person_overrides_and_the_line_renders(self):
        cfg = config_with()
        counts = vm.write_rules(self.conn, "ca", "2026-10-22", cfg, log=QUIET)
        self.assertEqual((counts["divisions"], counts["rule"], counts["none"], counts["written"]), (3, 2, 1, 2))
        st = vm.stored(self.conn, "ca")
        self.assertEqual(st["commons-45-1-177"]["source"], "rule")
        m = vm.lookup(self.conn, "ca", "commons-45-1-177", cfg)
        self.assertEqual(vm.line(m, "ca"),
                         "Meaning: **Yea** = to give Bill C-218 (medical assistance in dying) a second "
                         "reading: agree its principle and send it to committee; **Nay** = against giving "
                         "it a second reading. _(by rule, from the vote's wording and the bill)_")
        self.assertEqual(vm.for_position(m, "ca", "Nay"), "Against giving it a second reading.")
        self.assertIsNone(vm.for_position(m, "ca", "Paired"))
        cfg2 = config_with({"commons-45-1-177": {"meaning_yes": "To send C-218 to committee.",
                                                 "meaning_no": "Against sending it.", "by": "Greg"}})
        m2 = vm.lookup(self.conn, "ca", "commons-45-1-177", cfg2)
        self.assertEqual((m2["source"], m2["yes"], m2["by"]), ("person", "To send C-218 to committee.", "Greg"))

    def test_the_judge_is_offered_only_what_the_rules_cannot_read(self):
        cfg = config_with()
        todo = vm.pending(self.conn, ["ca"], cfg)
        self.assertEqual([p["row"]["key"] for p in todo], ["commons-45-1-99"])
        text = tool.queue_text("2026-10-22", todo, cfg)
        self.assertIn("### item: ca:commons-45-1-99", text)
        self.assertIn("- country: Canada, House of Commons; date 2026-06-02", text)
        vm.write_judged(self.conn, "ca", "commons-45-1-99", "To do the thing.", "Against it.", "2026-10-22")
        self.assertEqual(vm.lookup(self.conn, "ca", "commons-45-1-99", cfg)["source"], "judge")
        self.assertEqual(vm.pending(self.conn, ["ca"], cfg), [])

    def test_annotate_puts_a_meaning_on_a_canadian_vote_item(self):
        items = [{"cc": "ca", "kind": "vote", "key": "commons-45-1-177", "watched": True}]
        vm.annotate(self.conn, items)
        self.assertEqual(items[0]["meaning"]["source"], "rule")

    def test_the_tool_writes_canadas_rules_by_default(self):
        path = os.path.join(tempfile.mkdtemp(), "store.db")
        disk = sqlite3.connect(path)
        self.conn.backup(disk)
        disk.close()
        self.assertEqual(tool.main(["--db", path, "--rules", "--cc", "ca", "--date", "2026-10-22"]), 0)
        got = sqlite3.connect(path).execute(
            "SELECT COUNT(*) FROM vote_meanings WHERE cc='ca' AND source='rule'").fetchone()[0]
        self.assertGreaterEqual(got, 1)


if __name__ == "__main__":
    unittest.main()
