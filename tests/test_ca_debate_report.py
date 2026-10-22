"""Canada in the country debate report (22 October 2026, branch ca-debate-report):
src/country_debatereport.py and tools/country_debate_report.py for "ca",
through src/ca_country_source.py. A temp store; no network, no Slack, no AI."""

import contextlib
import importlib.util
import io
import json
import os
import sqlite3
import sys
import tempfile
import unittest

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from src import ca_country_source as cas  # noqa: E402
from src import country5ca  # noqa: E402
from src import country_debatereport as cdr  # noqa: E402
from test_ca_5ca import ENTRIES, store  # noqa: E402

DAY = "2026-09-23"
TEXT = {
    "1": "Madam Speaker, this bill protects people who live with mental illness. They deserve "
         "treatment and hope, not an assisted death. The exclusion must stay in the Criminal Code "
         "for good, and I ask every member to support it at second reading.",
    "2": "Madam Speaker, these are deeply personal decisions about medical assistance in dying. "
         "They are best made by patients with their doctors and families. The government will "
         "not support this private member's bill at second reading.",
}


def ca_store():
    """test_ca_5ca's store, plus the 45th Parliament's C-218 (MAID) and the
    43rd's C-218 (sports betting: the same number, another bill), and a
    sitting of speeches on C-218."""
    conn = store()
    # "Ally Member" would trip the verdict-word check ('ally'): real names.
    conn.execute("UPDATE ca_members SET name='Anne Keller' WHERE person_id='1'")
    conn.execute("UPDATE ca_members SET name='Omar Lewis' WHERE person_id='2'")
    for key, date, subject, bill, areas, tier in (
            ("commons-45-1-177", "2026-10-07T15:45:00",
             "2nd reading of Bill C-218, An Act to amend the Criminal Code (medical assistance in dying)",
             "C-218", "[2]", 2),
            ("commons-43-2-52", "2021-02-17T15:05:00",
             "2nd reading of Bill C-218, An Act to amend the Criminal Code (sports betting)",
             "C-218", "[]", None)):
        _, parl, sess, number = key.split("-")
        conn.execute("INSERT INTO ca_divisions (division_key, chamber, parliament, session, number, date, "
                     "subject, result, bill_number, areas, tier, yeas, nays, positions_fetched) "
                     "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,1)",
                     (key, "commons", int(parl), int(sess), int(number), date, subject, "Negatived",
                      bill, areas, tier, 2, 1))
    for pid, pos in (("1", "Yea"), ("3", "Yea"), ("2", "Nay")):
        conn.execute("INSERT INTO ca_votes (division_key, person_id, position, party) VALUES (?,?,?,?)",
                     ("commons-45-1-177", pid, pos, "Conservative" if pid != "2" else "Liberal"))
    rows = [
        ("s1", "1", "Anne Keller (Riding One, CPC)", "Conservative", "Debate", TEXT["1"]),
        ("s2", None, "The Acting Speaker (Mrs. Chair Person)", "", "Debate",
         "Resuming debate. The hon. member for Riding Two."),
        ("s3", "2", "Omar Lewis (Riding Two, Lib.)", "", "Debate", TEXT["2"]),
        ("s4", None, "Some hon. members", "", "Interjection", "Hear, hear!"),
    ]
    for i, (sid, pid, label, party, kind, text) in enumerate(rows):
        conn.execute("INSERT INTO ca_speeches (speech_id, sitting_key, date, time, rubric, subject, "
                     "bill_number, kind, person_id, speaker, party, text, areas, matched_terms, excerpt) "
                     "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     (sid, "45-1-142", DAY, "17:{0:02d}".format(40 + i), "Private Members' Business",
                      "Criminal Code", "C-218", kind, pid, label, party, text, "[2]",
                      json.dumps(["medical assistance in dying"]), text[:80]))
    conn.commit()
    return conn


C218 = {"key": "commons-45-1-177", "yea": 2, "nay": -2, "why_yea": "keeps the exclusion",
        "why_nay": "against keeping it"}


def config_with(entries):
    d = tempfile.mkdtemp()
    with open(os.path.join(d, "ca_stance.yaml"), "w", encoding="utf-8") as h:
        yaml.safe_dump({"divisions": list(entries.values()), "bills": []}, h)
    return d


def _tool():
    spec = importlib.util.spec_from_file_location(
        "country_debate_report", os.path.join(ROOT, "tools", "country_debate_report.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class SourceTests(unittest.TestCase):
    def setUp(self):
        self.conn = ca_store()

    def test_canada_is_covered_without_joining_the_drafting_registry(self):
        self.assertIn("ca", cdr.COUNTRIES)
        self.assertNotIn("ca", country5ca.SPECS)

    def test_sessions_and_session_qualified_bills(self):
        self.assertEqual(cas.session_of("commons-45-1-177"), "45-1")
        self.assertEqual(cas.session_of("45-1-142"), "45-1")
        self.assertEqual(cas.session_of("451/086db_2026-06-18"), "45-1")
        self.assertEqual(cas.session_refs({"key": "commons-43-2-52", "bill_number": "C-218"}), ["43-2/C-218"])
        self.assertEqual(cas.session_refs({"key": "commons-45-1-9", "bill_number": None}), [])

    def test_vote_kinds_from_the_houses_wording(self):
        self.assertEqual(cas.vote_kind("2nd reading of Bill C-218"), "final")
        self.assertEqual(cas.vote_kind("3rd reading and adoption of Bill C-7"), "final")
        self.assertEqual(cas.vote_kind("C-7 - Third Reading - Amendment (Sen. White)"), "amendment")
        self.assertEqual(cas.vote_kind("Time allocation motion"), "procedural")

    def test_speech_rows_in_the_shared_shape(self):
        rows = {r["speech_id"]: r for r in cas.speech_rows(self.conn, date=DAY)}
        r = rows["s1"]
        self.assertEqual(r["speaker"], "Anne Keller")                 # the roster's name
        self.assertEqual(r["debate"], "Criminal Code (Bill C-218)")
        self.assertEqual(r["debate_id"], "commons/{0}/C-218".format(DAY))
        self.assertEqual(r["chamber"], "House of Commons")
        self.assertEqual(r["session"], "45-1")
        self.assertIn("sitting-142/hansard", r["url"])
        self.assertEqual(rows["s3"]["party"], "Liberal", "the roster's party when none is printed")
        self.assertEqual(rows["s2"]["role"], "chair")
        self.assertEqual(rows["s4"]["role"], "interjection")


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.conn = ca_store()
        rows = cdr.from_store(self.conn, "ca", DAY)
        self.debate = cdr.pick_debate(rows)[0]

    def gather(self, entries):
        cfg = config_with(entries)
        return cdr.gather("ca", self.debate, DAY, self.conn, config_dir=cfg), cfg

    def test_the_chair_and_the_benches_are_not_speakers(self):
        names = [s["speaker"] for s in cdr.speakers_of(self.debate)]
        self.assertEqual(names, ["Anne Keller", "Omar Lewis"])

    def test_the_bill_is_this_sessions_c218_never_the_old_one(self):
        inp, _ = self.gather(ENTRIES)
        bill = [d["key"] for d in inp["divisions"] if d["on_bill"]]
        self.assertEqual(bill, ["commons-45-1-177"])
        self.assertNotIn("commons-43-2-52", [d["key"] for d in inp["divisions"]])
        self.assertIn("45-1/C-218", inp["item_ids"])
        d = inp["divisions"][0]
        self.assertEqual(d["tally"], "Yea 2, Nay 1")
        self.assertEqual(inp["speakers"][0]["member_id"], "1")
        self.assertEqual(d["positions"]["2"]["position"], "Nay")
        topic = [d["key"] for d in inp["divisions"] if not d["on_bill"]]
        self.assertTrue(topic and set(topic) <= set(ENTRIES), topic)

    def test_the_bill_vote_carries_its_meaning_line(self):
        inp, _ = self.gather(ENTRIES)
        d = [d for d in inp["divisions"] if d["key"] == "commons-45-1-177"][0]
        self.assertTrue(d["meaning"], "src/ca_vote_meanings.py gives every Canadian division a line")
        self.assertIn("second reading", d["meaning"]["yes"].lower())

    def test_no_reading_of_the_bill_vote_means_awaiting_sign_off(self):
        inp, cfg = self.gather(ENTRIES)                        # no entry for commons-45-1-177
        entries = cdr.load_entries("ca", cfg)
        report, state = cdr.render_report(inp, entries, {})
        social, sstate = cdr.render_social(inp, entries, {})
        self.assertFalse(state["signed"])
        self.assertIn("AWAITING SIGN-OFF", report)
        self.assertNotIn("with us", report)
        self.assertNotIn("[translation pending]", report + social)
        self.assertEqual(cdr.checks(inp, report, social, state, {}, sstate), [])

    def test_a_confirmed_reading_signs_the_report(self):
        inp, cfg = self.gather(dict(ENTRIES, **{C218["key"]: C218}))
        entries = cdr.load_entries("ca", cfg)
        report, state = cdr.render_report(inp, entries, {})
        self.assertTrue(state["signed"])
        self.assertIn("confirmed by the signer of config/ca_stance.yaml", report)
        self.assertIn("- Voted with us: Anne Keller.", report)
        self.assertIn("- Voted against us: Omar Lewis.", report)
        self.assertNotIn("*Translation", report)

    def test_a_draft_reading_never_places(self):
        inp, cfg = self.gather(dict(ENTRIES, **{C218["key"]: dict(C218, draft=True)}))
        report, state = cdr.render_report(inp, cdr.load_entries("ca", cfg), {})
        self.assertFalse(state["signed"])
        self.assertNotIn("Voted with us", report)

    def test_no_translations_to_queue_for_an_english_record(self):
        inp, _ = self.gather(ENTRIES)
        self.assertEqual(cdr.translation_items(inp), [])


class ToolTests(unittest.TestCase):
    def test_generate_and_render_without_a_dm(self):
        d = tempfile.mkdtemp()
        db = os.path.join(d, "store.db")
        src = ca_store()
        dst = sqlite3.connect(db)
        src.backup(dst)
        dst.close()
        cfg = config_with(dict(ENTRIES, **{C218["key"]: C218}))
        out = os.path.join(d, "report")
        tool = _tool()
        with contextlib.redirect_stdout(io.StringIO()):
            rc = tool.main(["--country", "ca", "--date", DAY, "--debate", "commons/{0}/C-218".format(DAY),
                            "--db", db, "--config-dir", cfg, "--out", out, "--no-dm"])
        self.assertEqual(rc, 0)
        with open(os.path.join(out, "report.json"), encoding="utf-8") as fh:
            state = json.load(fh)
        self.assertTrue(state["signed"])
        self.assertEqual(state["problems"], [])
        self.assertNotIn("approved", state)
        self.assertNotIn("published", state)

    def test_no_live_read_for_canada(self):
        tool = _tool()
        with self.assertRaises(SystemExit):
            tool.main(["--country", "ca", "--date", DAY, "--live", "--no-dm"])


if __name__ == "__main__":
    unittest.main()
