"""Automatic verdicts in the older 5CA sheets, and the European Parliament, the
provinces, the Australian states and Colombia in the verdict pipeline
(21 October 2026, branch `parity-verdicts`: src/vote_verdicts.py,
src/readings5ca.py, src/country5ca.with_automatic, tools/us_5ca.py,
ie_5ca.py, au_5ca.py, ca_5ca.py, prov_5ca.py, de_5ca.py, make_eu_5ca.py).
Small temporary stores; no network, no AI."""

import importlib.util
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from src import country5ca as c5  # noqa: E402
from src import db  # noqa: E402
from src import readings5ca as r5  # noqa: E402
from src import vote_verdicts as vv  # noqa: E402
from test_country_5ca import PL_STANCE, pl_store_at  # noqa: E402
from test_us_ie_au_5ca import (AU_ENTRIES, IE_BILLS, IE_ENTRIES, US_BILLS, US_ENTRIES,  # noqa: E402
                               au_conn, ie_conn, signed, us_conn)


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


us5, ie5, au5, de5, eu5 = (_load("us_5ca"), _load("ie_5ca"), _load("au_5ca"), _load("de_5ca"),
                           _load("make_eu_5ca"))
ca5, prov5, enrich = _load("ca_5ca"), _load("prov_5ca"), _load("eu_meps_enrich")


def auto(side, basis="judge"):
    return {"side": side, "automatic": True, "basis": basis, "confidence": "high",
            "reason": "Judge: test reason."}


class HelperTests(unittest.TestCase):
    def test_automatic_value_only_where_nothing_is_signed(self):
        v = auto("no")
        self.assertEqual(r5.automatic_value(None, v, "nay")[0], 1)
        self.assertEqual(r5.automatic_value(None, v, "yea")[0], -1)
        self.assertEqual(r5.automatic_value({"yea": 2, "nay": -2, "draft": True}, v, "nay")[0], 1)
        # A signed reading, or one signed as evidence only, takes none.
        self.assertEqual(r5.automatic_value({"yea": 2, "nay": -2}, v, "nay"), (None, None))
        self.assertEqual(r5.automatic_value({"placeable": False}, v, "nay"), (None, None))
        self.assertEqual(r5.automatic_value(None, None, "nay"), (None, None))
        self.assertIn("AUTOMATIC", r5.automatic_value(None, v, "nay")[1])

    def test_score_prefers_the_signed_value(self):
        self.assertEqual(r5.score({"yea": 2, "nay": -2}, "yea", auto("no"))[:1], (2,))
        self.assertEqual(r5.score({"yea": 2, "nay": -2}, "yea", auto("no"))[2], "vote")
        self.assertEqual(r5.score(None, "yea", auto("no"))[2], r5.AUTO_KIND)

    def test_the_footer_says_automatic_and_plus_or_minus_only(self):
        line = r5.readings_line(0, 2, "Abortion", 2)
        self.assertIn("AUTOMATIC", line)
        self.assertIn("+ or -", line)
        self.assertNotIn("No member is placed", line)
        self.assertIn("No member is placed", r5.readings_line(0, 2, "Abortion"))


class OlderSheetTests(unittest.TestCase):
    def test_ireland(self):
        key = "dail/34/2026-06-17/vote_149"
        rows, _divs, latest = ie5.build_rows(ie_conn(), 1, "dail", IE_ENTRIES, IE_BILLS,
                                             today="2026-10-09", automatic={key: auto("no")})
        by = {r["person_id"]: r for r in rows}
        self.assertEqual(by["T1"]["column"], "+")       # Nil, with us: +1, never ++
        self.assertEqual(by["C1"]["column"], "-")       # Ta: -1, never --
        self.assertIn("[AUTOMATIC]", by["T1"]["decision_maker"])
        self.assertIn("not signed off", by["T1"]["confidence"])
        self.assertIsNone(latest)                       # never decisive
        # A signed reading wins over the automatic verdict.
        rows, _, _ = ie5.build_rows(ie_conn(), 1, "dail", signed(IE_ENTRIES), signed(IE_BILLS),
                                    today="2026-10-09", automatic={key: auto("yes")})
        by = {r["person_id"]: r for r in rows}
        self.assertEqual(by["T1"]["column"], "++")
        self.assertNotIn("[AUTOMATIC]", by["T1"]["decision_maker"])

    def test_australia_lists_a_division_with_no_entry(self):
        rows, divs, _ = au5.build_rows(au_conn(), 5, "senate", {}, today="2026-10-09",
                                       automatic={"senate-2026-07-01-16": auto("yes")})
        by = {r["person_id"]: r for r in rows}
        self.assertEqual([d["division_key"] for d in divs],
                         ["senate-2025-07-31-13", "senate-2026-07-01-16"])
        self.assertEqual(by["1"]["column"], "+")
        self.assertEqual(by["2"]["column"], "-")
        self.assertEqual(by["3"]["column"], "0")        # paired: no direction
        # Without automatic verdicts the sheet is as it was.
        rows, _, _ = au5.build_rows(au_conn(), 5, "senate", AU_ENTRIES, today="2026-10-09")
        self.assertTrue(all(r["column"] == "0" for r in rows))

    def test_us_signed_beats_automatic_and_drafts_take_it(self):
        rows, _, _ = us5.build_rows(us_conn(), 1, "house", US_ENTRIES, US_BILLS, today="2026-10-09",
                                    automatic={"house-119-1-27": auto("yes")})
        by = {r["person_id"]: r for r in rows}
        self.assertEqual(by["A1"]["column"], "+")
        self.assertEqual(by["O1"]["column"], "-")
        self.assertIn("[AUTOMATIC]", by["A1"]["decision_maker"])

    def test_the_sheet_writers_take_a_footer(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "x.csv")
            ca5.write_sheet(path, [], "AUTOMATIC note")
            self.assertIn("AUTOMATIC note", open(path, encoding="utf-8").read())

    def test_canada_and_provinces_gate_on_their_own_status(self):
        v = auto("yes")
        self.assertEqual(r5.automatic_value({"yea": 2, "nay": -2, "draft": True}, v, "yea",
                                            ca5.status)[0], 1)
        self.assertEqual(r5.automatic_value({"placeable": False, "draft": True}, v, "yea",
                                            prov5.status), (None, None))
        self.assertEqual(ca5.KIND_WEIGHT[r5.AUTO_KIND], r5.AUTO_WEIGHT)
        self.assertLess(prov5.KIND_WEIGHT[r5.AUTO_KIND], min(prov5.KIND_WEIGHT["vote"],
                                                            prov5.KIND_WEIGHT["bill"]))

    def test_germany_automatic_is_the_lowest_tier(self):
        self.assertLess(de5.TIER[r5.AUTO_KIND], min(v for k, v in de5.TIER.items() if k != r5.AUTO_KIND))
        self.assertEqual(de5.auto_value(None, auto("yes"), "ja")[0], 1)
        self.assertEqual(de5.auto_value({"key": 1, "ja": 2, "nein": -2}, auto("yes"), "ja"), (None, None))
        self.assertEqual(de5.auto_value({"key": 1, "ja": 2, "nein": -2, "draft": True}, auto("no"),
                                        "ja")[0], -1)
        items = [de5._ev(r5.AUTO_KIND, "2026-01-01", 1, "x"),
                 de5._ev("question", "2025-01-01", -1, "y")]
        best, col, _conf = de5.place(items)
        self.assertEqual(col, "-")                      # a signed question outranks it
        best, col, conf = de5.place(items[:1])
        self.assertEqual((col, conf), ("+", "weak (automatic verdict, not signed off)"))


class NewerCountryGateTests(unittest.TestCase):
    def test_a_verdict_with_no_stance_entry_reaches_the_sheet(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = os.path.join(tmp, "config")
            os.makedirs(cfg)
            with open(os.path.join(cfg, "pl_stance.yaml"), "w", encoding="utf-8") as h:
                h.write(PL_STANCE)
            conn = pl_store_at(os.path.join(tmp, "s.db"))
            conn.row_factory = sqlite3.Row
            entries = c5.load("pl", cfg)[0]
            self.assertNotIn("pl-10-1-2", entries)
            got = {"pl-10-1-2": auto("yes")}
            sheets = [s for s in c5.publishable_sheets(conn, "pl", cfg, "2026-10-20", entries, got)
                      if s["rows"]]
            self.assertEqual(len(sheets), 1)
            by = {r["person_id"]: r for r in sheets[0]["rows"]}
            self.assertEqual(by["10/1"]["column"], "+")
            self.assertEqual(by["10/2"]["column"], "-")
            # Nothing is written to the stance file.
            self.assertNotIn("pl-10-1-2", c5.load("pl", cfg)[0])
            conn.close()


def eu_conn():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    db.init_db(conn)
    enrich.ensure_columns(conn)
    for pid, name, group in [("1", "Ann", "EPP"), ("2", "Bo", "S&D")]:
        conn.execute("INSERT INTO eu_meps (person_id, name, country, group_label, first_seen, last_seen) "
                     "VALUES (?,?,?,?, 'x', 'x')", (pid, name, "Malta", group))
    rows = [("V1", "2026-07-09", "Nigeria — RC-B10-0345/2026 – Motion for a resolution (as a whole)", "[8]"),
            ("V2", "2026-10-08", "Islamist entryism — B10-0424/2026 – § 1 – Am 31/2: ‘sexual health’", "[1]"),
            ("V3", "2026-10-08", "Something — C10-0178/2026 – Request for an urgent decision", "[7]"),
            ("V4", "2026-10-08", "Migration pact — A10-0001/2026 – Motion for a resolution", "[11]")]
    for key, date, label, areas in rows:
        conn.execute("INSERT INTO eu_divisions (vote_id, date, label, areas, first_seen, last_seen) "
                     "VALUES (?,?,?,?, 'x', 'x')", (key, date, label, areas))
        for pid, pos in (("1", "favor"), ("2", "against")):
            conn.execute("INSERT INTO eu_votes (vote_id, person_id, position) VALUES (?,?,?)",
                         (key, pid, pos))
    conn.commit()
    return conn


EU_YAML = """divisions:
  V1:
    short: "Nigeria"
    our_side: favor
    meaning_favor: "Backed it."
    meaning_against: "Opposed it."
    signed_off: true
  V2:
    short: "SRHR words"
    our_side: against
    meaning_favor: "Kept the words."
    meaning_against: "Struck the words."
    draft: true
    signed_off: false
"""


class EUTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        with open(os.path.join(self.tmp.name, "eu_divisions.yaml"), "w", encoding="utf-8") as h:
            h.write(EU_YAML)
        self.conn = eu_conn()
        vv.ensure_table(self.conn)

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def test_the_new_sources_are_registered(self):
        for cc in ("eu", "prov", "aus", "co"):
            self.assertIn(cc, vv.countries())
        self.assertEqual(vv.parse_id("prov:ab-31-1-2024-12-03-1"),
                         ("prov", "ab-31-1-2024-12-03-1", None, None))

    def test_kinds(self):
        k = vv.eu_kind
        self.assertEqual(k("Iran — RC-B10-0260/2026 – Motion for a resolution (as a whole)"), "final")
        self.assertEqual(k("China — A10-0237/2026 - Vautmans - Proposition de résolution (ensemble du texte)"),
                         "final")
        self.assertEqual(k("Iran — RC-B10-0260/2026 – After § 5 – Am 5"), "amendment")
        self.assertEqual(k("SDG — A10-0187/2026 – Recital B"), "amendment")
        self.assertEqual(k("ePrivacy — C10-0178/2026 – Request for an urgent decision"), "procedural")
        self.assertEqual(k("The need for an EU strategy to counter Islamist entryism"), "other")
        self.assertEqual(vv.stage_kind("Third Reading", ""), "final")
        self.assertEqual(vv.stage_kind("Committee of the Whole", ""), "amendment")
        self.assertEqual(vv.stage_kind("Production of Documents: Order", ""), "procedural")
        self.assertEqual(vv.stage_kind("Adoption du principe", ""), "final")

    def test_signed_reading_rule_and_judge(self):
        rules, judge, counts = vv.plan(self.conn, "eu", self.tmp.name)
        self.assertEqual(counts["on_ground"], 3)        # V4 is migration only: never
        self.assertEqual(counts["signed"], 1)           # V1
        self.assertEqual(counts["procedural"], 1)       # V3
        self.assertEqual(rules["V2"]["with_us_side"], "no")   # the unflagged draft, area 1 (full)
        self.assertIn("Struck the words", rules["V2"]["reason"])
        self.assertEqual(judge, [])
        got = vv.combined(self.conn, "eu", self.tmp.name)
        self.assertEqual(got["V1"], dict(got["V1"], side="yes", automatic=False))
        src = vv.source("eu")
        self.assertEqual([p["position"] for p in src.positions(self.conn, "V1")], ["favor", "against"])
        self.assertEqual(src.side("favor"), "yea")
        self.assertEqual(src.side("abstention"), "abstain")

    def test_a_flagged_draft_goes_to_the_judge(self):
        text = EU_YAML.replace("    draft: true\n", "    draft: true\n    flag: \"read the split\"\n")
        with open(os.path.join(self.tmp.name, "eu_divisions.yaml"), "w", encoding="utf-8") as h:
            h.write(text)
        rules, judge, _ = vv.plan(self.conn, "eu", self.tmp.name)
        self.assertNotIn("V2", rules)
        self.assertEqual([r["key"] for r in judge], ["V2"])

    def test_the_eu_grid_counts_automatic_verdicts_at_plus_or_minus(self):
        divs = [{"vote_id": "V2", "short": "x", "our_side": "against", "date": "2026-10-08",
                 "automatic": True}]
        rows = {r["name"].split(" [")[0]: r for r in eu5.placements(self.conn, [], divs)}
        self.assertEqual(rows["Ann"]["column"], "-")
        self.assertEqual(rows["Bo"]["column"], "+")
        self.assertTrue(rows["Bo"]["name"].endswith("[AUTOMATIC]"))
        self.assertIn("not signed off", rows["Bo"]["comments"])
        # A signed record decides, automatic verdicts aside.
        signed_ = [{"vote_id": "V1", "short": "Nigeria", "our_side": "favor", "date": "2026-07-09"}]
        rows = {r["name"].split(" [")[0]: r for r in eu5.placements(self.conn, signed_, divs)}
        self.assertEqual(rows["Ann"]["column"], "++")    # one signed decisive vote (28 October 2026)
        self.assertNotIn("[AUTOMATIC]", rows["Ann"]["name"])


if __name__ == "__main__":
    unittest.main()
