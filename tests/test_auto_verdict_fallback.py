"""The shared automatic-verdict fallback and the chambers wired on 23 October
2026 (Chris: "Just go for the Mac Mini suggestions for now. I can't score
hundreds, even thousands, of votes. We can always amend logic in the
future."): src/vote_verdicts.automatic / fallback / with_us_word, the devolved
chambers (sp, sd, ni), the Eerste Kamer (nlek), the Swiss cantons (chc),
Westminster's stance-table reading (uk_combined), and the consumers wired here
(src/readings5ca.automatic_verdicts, src/vote_brief_pages, tools/eu_monitor).
Small temporary stores; no network, no Slack, no AI."""

import datetime
import importlib.util
import os
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import readings5ca as r5  # noqa: E402
from src import vote_verdicts as vv  # noqa: E402

TODAY = "2026-10-23"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def conn_with(sql):
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(sql)
    vv.ensure_table(conn)
    return conn


def judged(conn, cc, key, side, reason="judged", basis="judge"):
    conn.execute("INSERT INTO vote_verdicts (cc, division_key, with_us_side, basis, confidence, "
                 "position_area, reason, rule, positions_version, status, made_on) "
                 "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                 (cc, key, side, basis, "high" if side else None, 1, reason, "claude-code-session",
                  "2", vv.AUTOMATIC, TODAY))
    conn.commit()


def write(path, text):
    with open(path, "w", encoding="utf-8") as h:
        h.write(text)


SP_SQL = """
CREATE TABLE sp_divisions (key TEXT PRIMARY KEY, reference TEXT, title TEXT, dated TEXT,
  session TEXT, vote_for INTEGER, vote_against INTEGER, result TEXT, abstentions INTEGER,
  amendment_no TEXT, source TEXT, item_id TEXT, areas TEXT, matched_terms TEXT, tier INTEGER,
  first_seen TEXT, last_seen TEXT);
CREATE TABLE sp_votes (division_key TEXT, person_id TEXT, vote TEXT, party TEXT, shares_party TEXT);
CREATE TABLE sp_items (id TEXT PRIMARY KEY, kind TEXT, reference TEXT, title TEXT, body TEXT);
CREATE TABLE sp_members (person_id TEXT PRIMARY KEY, name TEXT, preferred_name TEXT, party TEXT);
INSERT INTO sp_divisions VALUES ('m1', 'S6M-1', 'Assisted dying motion', '2026-06-01', NULL, 10, 20,
  'Defeated', 0, NULL, 'votesmotion', 'sp-motion:1', '[1]', NULL, 1, '', '');
INSERT INTO sp_divisions VALUES ('m2', 'S6M-2', 'Abortion buffer zones', '2026-06-02', NULL, 50, 20,
  'Carried', 0, NULL, 'votesmotion', 'sp-motion:2', '[1]', NULL, 1, '', '');
INSERT INTO sp_divisions VALUES ('m3', 'S6M-3', 'Prayer vigil review', '2026-06-03', NULL, 30, 30,
  'Carried', 0, NULL, 'votesmotion', NULL, '[1]', NULL, 1, '', '');
INSERT INTO sp_divisions VALUES ('m4', 'S6M-4', 'Aggregate only', '2026-06-04', NULL, 30, 30,
  'Carried', 0, NULL, 'official-report', NULL, '[1]', NULL, 1, '', '');
INSERT INTO sp_divisions VALUES ('m5', 'S6M-5', 'Migration only', '2026-06-05', NULL, 30, 30,
  'Carried', 0, NULL, 'votesmotion', NULL, '[11]', NULL, 1, '', '');
INSERT INTO sp_items VALUES ('sp-motion:2', 'motion', 'S6M-2', 'Buffer zones', 'That the Parliament...');
INSERT INTO sp_members VALUES ('p1', 'Smith, Ann', 'Ann', 'SNP');
INSERT INTO sp_votes VALUES ('m2', 'p1', 'Yes', 'SNP', 'Yes');
INSERT INTO sp_votes VALUES ('m2', 'p2', 'No', 'Con', 'Yes');
INSERT INTO sp_votes VALUES ('m2', 'p3', 'Abstain', 'Lab', 'Yes');
"""

SP_STANCE = """divisions:
  - reference: "S6M-1"
    aye: -2
    why_aye: Backed assisted dying.
    no: 2
    why_no: Opposed assisted dying.
  - reference: "S6M-3"
    title: Not placeable on its own words
"""

SP_VOTES = """divisions:
  - key: m2
    our_side: against
    signed_off: false
"""


class SharedFallbackTests(unittest.TestCase):
    def test_fallback_prefers_signed(self):
        self.assertEqual(vv.fallback("signed", "auto"), "signed")
        self.assertEqual(vv.fallback(None, "auto"), "auto")
        self.assertIsNone(vv.fallback(None, None))
        self.assertIsNone(vv.fallback(None, {}))

    def test_with_us_word_marks_automatic_with_an_asterisk(self):
        auto = {"side": "yes", "automatic": True}
        signed = {"side": "no", "automatic": False}
        self.assertEqual(vv.with_us_word(auto, "yea"), "WITH US*")
        self.assertEqual(vv.with_us_word(auto, "nay"), "AGAINST US*")
        self.assertEqual(vv.with_us_word(signed, "nay"), "WITH US")
        self.assertEqual(vv.with_us_word(signed, "yea"), "AGAINST US")
        self.assertIsNone(vv.with_us_word(auto, "abstain"))
        self.assertIsNone(vv.with_us_word(None, "yea"))
        self.assertEqual(vv.AUTO_LABEL, "AUTOMATIC VERDICT, NOT SIGNED OFF")

    def test_automatic_never_fails_and_knows_nothing_it_does_not_cover(self):
        conn = sqlite3.connect(":memory:")
        self.assertEqual(vv.automatic(conn, "zz"), {})
        self.assertEqual(vv.automatic(conn, "pl"), {})          # no tables at all
        self.assertEqual(vv.automatic(conn, "uk"), {})
        with mock.patch.object(vv, "combined", side_effect=RuntimeError("boom")):
            self.assertEqual(vv.automatic(conn, "pl"), {})

    def test_readings5ca_and_page_automatic_read_the_shared_helper(self):
        got = {"k1": {"side": "yes", "automatic": True, "basis": "judge", "confidence": "high",
                      "reason": "why"}}
        with mock.patch.object(vv, "automatic", return_value=got) as m:
            self.assertEqual(r5.automatic_verdicts(None, "pl"), got)
            self.assertEqual(vv.page_automatic(None, "us")["k1"]["ours"], "Yea")
        self.assertEqual(m.call_count, 2)

    def test_every_chamber_is_a_source(self):
        for cc in ("sp", "sd", "ni", "nlek", "chc", "eu", "prov", "aus", "de", "ca", "us", "ie",
                   "au", "fr", "es", "it", "pt", "nl", "be", "at", "ch", "pl", "sk", "hr", "hu",
                   "br", "ar", "mx", "cl", "co"):
            self.assertIn(cc, vv.countries(), cc)

    def test_new_chambers_have_a_current_term(self):
        terms = vv.load_terms()
        for cc in ("sp", "sd", "ni", "eu"):
            self.assertIn(cc, terms)
        self.assertEqual(terms["sp"], "2026-05-07")


class DevolvedSourceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg = self.tmp.name
        write(os.path.join(self.cfg, "sp_stance.yaml"), SP_STANCE)
        write(os.path.join(self.cfg, "holyrood_votes.yaml"), SP_VOTES)
        self.conn = conn_with(SP_SQL)
        self.src = vv.source("sp")

    def tearDown(self):
        self.tmp.cleanup()

    def test_recorded_divisions_only_and_their_text(self):
        rows = {r["key"]: r for r in self.src.divisions(self.conn)}
        self.assertNotIn("m4", rows)                      # aggregate only: no roll call
        self.assertEqual(rows["m2"]["amendment_text"], "That the Parliament...")
        self.assertIn("S6M-2", rows["m2"]["refs"])

    def test_stance_reference_maps_to_the_store_key_and_signs(self):
        self.src.prepare(self.conn)
        e = self.src.entries(self.cfg)
        self.assertEqual(vv.signed_side(self.src, e["m1"]), "no")
        self.assertEqual(self.src.status(e["m3"]), "unplaceable")     # a person wrote no values
        self.assertNotIn("m2", e)                                    # unsigned votes file entry

    def test_signed_wins_evidence_blocks_judge_fills_the_rest(self):
        judged(self.conn, "sp", "m1", "yes")          # never shown: m1 is signed
        judged(self.conn, "sp", "m2", "no")
        judged(self.conn, "sp", "m3", "yes")          # never shown: m3 is evidence only
        got = vv.combined(self.conn, "sp", self.cfg)
        self.assertEqual(got["m1"], dict(got["m1"], side="no", automatic=False))
        self.assertTrue(got["m2"]["automatic"])
        self.assertNotIn("m3", got)
        self.assertEqual(set(vv.automatic(self.conn, "sp", self.cfg)), {"m2"})
        counts = vv.member_counts(self.conn, "sp", self.cfg)
        self.assertEqual(counts["p2"]["with"], 1)
        self.assertEqual(counts["p2"]["with_auto"], 1)
        self.assertEqual(counts["p1"]["against"], 1)
        self.assertNotIn("p3", counts)                # an abstention is no record

    def test_the_judge_is_offered_the_unsigned_votes_on_settled_ground(self):
        _rules, judge, c = vv.plan(self.conn, "sp", self.cfg)
        self.assertEqual([r["key"] for r in judge], ["m2"])
        self.assertEqual((c["signed"], c["evidence"]), (1, 1))
        items = vv.pending(self.conn, ["sp"], self.cfg)
        self.assertEqual([i["row"]["key"] for i in items], ["m2"])

    def test_a_signed_votes_file_entry_signs_and_not_ours_blocks(self):
        write(os.path.join(self.cfg, "holyrood_votes.yaml"),
              "divisions:\n  - key: m2\n    our_side: for\n    signed_off: true\n"
              "  - key: m1\n    not_ours: true\n")
        self.src.prepare(self.conn)
        e = self.src.entries(self.cfg)
        self.assertEqual(vv.signed_side(self.src, e["m2"]), "yes")
        self.assertEqual(vv.signed_side(self.src, e["m1"]), "evidence")

    def test_senedd_and_assembly_words(self):
        sd, ni = vv.source("sd"), vv.source("ni")
        self.assertEqual((sd.side("For"), sd.side("Against"), sd.side("Abstain")),
                         ("yea", "nay", "abstain"))
        self.assertEqual((ni.side("aye"), ni.side("no")), ("yea", "nay"))
        self.assertEqual(ni.kind({"on_amendment": 1, "question": "x"}), "amendment")
        self.assertEqual(ni.kind({"on_amendment": 0, "stage": "Second Stage", "question": "x"}), "final")
        self.assertEqual(vv.source("sp").kind({"reference": "S6M-1.2", "question": "x"}), "amendment")


class OtherChamberTests(unittest.TestCase):
    def test_eerste_kamer_fractie_votes_are_derived_party_lines(self):
        conn = conn_with("""
            CREATE TABLE nl_ek_divisions (division_key TEXT PRIMARY KEY, date TEXT, kind TEXT,
              dossier TEXT, ref TEXT, title TEXT, result TEXT, voor INTEGER, tegen INTEGER,
              areas TEXT, tier INTEGER);
            CREATE TABLE nl_ek_votes (division_key TEXT, kind TEXT, actor TEXT, fractie TEXT,
              position TEXT);
            INSERT INTO nl_ek_divisions VALUES ('ek-1', '2026-06-01', 'bill', '35870', '35870',
              'Wet x', 'aangenomen', NULL, NULL, '[1]', 1);
            INSERT INTO nl_ek_votes VALUES ('ek-1', 'fractie', 'PVV', NULL, 'tegen');
            INSERT INTO nl_ek_votes VALUES ('ek-1', 'lid', 'J. Jansen', 'CDA', 'voor');
        """)
        src = vv.source("nlek")
        rows = src.divisions(conn)
        self.assertEqual(src.kind(rows[0]), "final")
        pos = src.positions(conn, "ek-1")
        self.assertEqual([p["derived"] for p in pos], [True, False])
        judged(conn, "nlek", "ek-1", "no")
        counts = vv.member_counts(conn, "nlek")
        self.assertEqual(set(counts), {"J. Jansen"})       # a fractie is never a member
        self.assertEqual(counts["J. Jansen"]["against_auto"], 1)

    def test_cantons_offer_roll_calls_only(self):
        conn = conn_with("""
            CREATE TABLE ch_canton_divisions (vote_key TEXT PRIMARY KEY, canton TEXT, act_key TEXT,
              date TEXT, subject TEXT, result TEXT, yes INTEGER, no INTEGER, abstain INTEGER,
              areas TEXT, tier INTEGER);
            CREATE TABLE ch_canton_acts (act_key TEXT PRIMARY KEY, kind TEXT, title TEXT);
            CREATE TABLE ch_canton_votes (vote_key TEXT, member TEXT, member_id TEXT,
              parl_group TEXT, position TEXT, party TEXT);
            INSERT INTO ch_canton_divisions VALUES ('be/v/1', 'be', 'be/a', '2026-06-01', 'Ziff. 1',
              'Annahme', 50, 60, 0, '[1]', 1);
            INSERT INTO ch_canton_divisions VALUES ('be/v/2', 'be', 'be/a', '2026-06-01', 'Ziff. 2',
              'Annahme', 50, 60, 0, '[1]', 1);
            INSERT INTO ch_canton_acts VALUES ('be/a', 'Motion', 'Schwangerschaftsabbruch');
            INSERT INTO ch_canton_votes VALUES ('be/v/1', 'Anna Muster', '', 'SVP', 'Ja', NULL);
            INSERT INTO ch_canton_votes VALUES ('be/v/1', 'Ben Muster', '7', 'SP', 'Antrag GFK', NULL);
        """)
        src = vv.source("chc")
        self.assertEqual([r["key"] for r in src.divisions(conn)], ["be/v/1"])
        judged(conn, "chc", "be/v/1", "yes")
        counts = vv.member_counts(conn, "chc")
        self.assertEqual(set(counts), {"Anna Muster"})      # a named option is no lobby
        self.assertEqual(counts["Anna Muster"]["with_auto"], 1)


UK_SQL = """
CREATE TABLE stance (ref TEXT PRIMARY KEY, stance INTEGER, why TEXT, model TEXT, scored_at TEXT);
CREATE TABLE mp_events (member_id INTEGER, date TEXT, kind TEXT, ref TEXT, line TEXT, areas TEXT,
  excerpt TEXT);
INSERT INTO stance VALUES ('div:c1:aye', -2, 'Tracker sign-off', 'tracker:signed', '');
INSERT INTO stance VALUES ('div:c1:no', 2, 'Tracker sign-off', 'tracker:signed', '');
INSERT INTO stance VALUES ('div:c2:aye', 1, 'Backed the safeguard', 'claude-code-session', '');
INSERT INTO stance VALUES ('div:c2:no', -1, 'Opposed the safeguard', 'claude-code-session', '');
INSERT INTO stance VALUES ('div:c3:aye', -2, 'Model', 'claude-sonnet-5', '');
INSERT INTO stance VALUES ('div:c3:no', -1, 'Override', 'override', '');
INSERT INTO stance VALUES ('div:c4:aye', 0, 'unclear', 'claude-code-session', '');
INSERT INTO stance VALUES ('div:c4:no', 0, 'unclear', 'claude-code-session', '');
INSERT INTO stance VALUES ('div:c5:aye', 2, 'x', 'rule:both-lobbies', '');
INSERT INTO mp_events VALUES (1, '2026-01-01', 'vote', 'div:c1:aye', '', '[1]', '');
INSERT INTO mp_events VALUES (1, '2026-01-01', 'vote', 'div:c2:no', '', '[1]', '');
INSERT INTO mp_events VALUES (1, '2026-01-01', 'vote', 'div:c3:aye', '', '[2]', '');
INSERT INTO mp_events VALUES (1, '2026-01-01', 'vote', 'div:c4:aye', '', '[1]', '');
INSERT INTO mp_events VALUES (1, '2026-01-01', 'vote', 'div:c6:aye', '', '[11]', '');
INSERT INTO mp_events VALUES (1, '2026-01-01', 'vote', 'div:c7:aye', '', '[1]', '');
"""


class WestminsterTests(unittest.TestCase):
    def setUp(self):
        self.conn = conn_with(UK_SQL)

    def test_signed_lobbies_first_then_the_session_judge(self):
        got = vv.uk_combined(self.conn)
        self.assertEqual((got["c1"]["side"], got["c1"]["automatic"]), ("no", False))
        self.assertEqual((got["c2"]["side"], got["c2"]["automatic"], got["c2"]["basis"]),
                         ("yes", True, "judge"))
        # an override on one lobby outranks the model on the other
        self.assertEqual((got["c3"]["side"], got["c3"]["automatic"]), ("yes", False))
        self.assertNotIn("c4", got)                         # both 0: unclear
        self.assertEqual(got["c5"]["basis"], "rules")
        self.assertEqual(set(vv.automatic(self.conn, "uk")), {"c2", "c5"})

    def test_counts_on_settled_ground(self):
        self.assertEqual(vv.uk_counts(self.conn), {"on_ground": 5, "signed": 2, "rules": 0,
                                                    "judge": 1, "unclear": 1, "none": 1})

    def test_vote_brief_pages_fall_back_to_the_automatic_reading(self):
        from src import vote_brief_pages as vbp
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = os.path.join(tmp.name, "vote_tracker.yaml")
        write(path, 'divisions:\n  - id: 1\n    our_side: "no"\n    signed_off: true\n')
        rows = [{"code": vbp.UK, "cc": "uk", "uk_id": u, "key": None, "votes": [], "text": "",
                 "date": TODAY, "title": "t"} for u in ("1", "2", "4")]
        vbp.attach_verdicts(rows, self.conn, path)
        self.assertEqual(rows[0]["verdict"], "with us: No (signed off)")
        self.assertEqual(rows[1]["verdict"], "with us: Aye (automatic, not signed off)")
        self.assertIsNone(rows[2]["verdict"])
        rows = [dict(rows[1], verdict=None)]
        vbp.attach_verdicts(rows, None, path)                 # no store: no fallback
        self.assertIsNone(rows[0]["verdict"])


class EUMonitorTests(unittest.TestCase):
    def test_the_digest_names_an_automatic_verdict_with_its_label(self):
        em = _load("eu_monitor")
        conn = conn_with("""
            CREATE TABLE eu_divisions (vote_id TEXT, date TEXT, label TEXT, favor INTEGER,
              against INTEGER, abstention INTEGER, areas TEXT, triage_score INTEGER);
            INSERT INTO eu_divisions VALUES ('v1', '{0}', 'Report on x - motion for a resolution',
              400, 200, 10, '[1]', NULL);
            INSERT INTO eu_divisions VALUES ('v2', '{0}', 'Report on y - motion for a resolution',
              100, 300, 10, '[1]', NULL);
        """.format(TODAY))
        auto = {"v1": {"side": "no", "automatic": True, "basis": "judge"}}
        with mock.patch.object(vv, "automatic", return_value=auto):
            lines = em.plenary_lines(conn, TODAY)
        text = "\n".join(lines)
        self.assertIn("WENT AGAINST US** (automatic verdict, not signed off: our side against)", text)
        self.assertIn("no verdict signed; places nobody", text)


class DocsTests(unittest.TestCase):
    def test_chris_s_decision_is_quoted_where_the_verdict_rules_are(self):
        quote = ("Just go for the Mac Mini suggestions for now. I can't score hundreds, even "
                 "thousands, of votes. We can always amend logic in the future.")
        for path in ("src/vote_verdicts.py", "docs/mac-mini.md"):
            with open(os.path.join(ROOT, path), encoding="utf-8") as h:
                self.assertIn(quote, " ".join(h.read().replace("#", " ").split()), path)


if __name__ == "__main__":
    unittest.main()
