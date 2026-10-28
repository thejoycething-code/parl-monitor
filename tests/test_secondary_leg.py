"""Secondary legislation for the country editions (src/secondary_leg.py, the
adapters in src/secondary_leg_sources/, tools/country_secondary_leg.py),
19 October 2026."""

import json
import os
import sys
import types
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, secondary_leg as SL  # noqa: E402
from src.secondary_leg_sources import au, ca, es, ie, nl, pt, us  # noqa: E402

TODAY = "2026-10-19"


def store():
    return db.init_db(db.connect(":memory:"))


def fake(read, code="x"):
    return types.SimpleNamespace(CC="zz", SOURCES=(SL.Source(code=code, name="Test", read=read),))


class StageTests(unittest.TestCase):
    def test_step_refuses_an_unknown_kind(self):
        with self.assertRaises(ValueError):
            SL.step("prayed", "2026-10-01")

    def test_stage_and_deadline(self):
        steps = [SL.step("proposed", "2026-09-01"), SL.step("comment_closes", "2026-11-02")]
        stage, sdate, dl, kind, status = SL.stage_of(steps, TODAY)
        self.assertEqual((stage, dl, kind), ("comment_closes", "2026-11-02", "comment_closes"))
        self.assertEqual(status, "Proposed 2026-09-01; comment period closes 2026-11-02")

    def test_a_final_instrument_outranks_its_proposal(self):
        steps = [SL.step("proposed", "2026-05-01"), SL.step("comment_closes", "2026-06-01"),
                 SL.step("final", "2026-09-10", detail="SOR/2026-1"), SL.step("in_force", "2026-12-01")]
        stage, _sd, dl, _k, status = SL.stage_of(steps, TODAY)
        self.assertEqual(stage, "final")
        self.assertIsNone(dl)
        self.assertTrue(status.startswith("Final instrument published 2026-09-10"), status)

    def test_house_deadlines(self):
        steps = [SL.step("registered", "2026-09-20"), SL.step("laid", "2026-10-06", house="Senate"),
                 SL.step("scrutiny_deadline", "2026-11-26", house="House"),
                 SL.step("scrutiny_deadline", "2026-12-01", house="Senate")]
        _st, _sd, dl, kind, status = SL.stage_of(steps, TODAY)
        self.assertEqual((dl, kind), ("2026-11-26", "scrutiny_deadline"))
        self.assertIn("disallowance period closes (House) 2026-11-26", status)
        self.assertIn("(Senate) 2026-12-01", status)

    def test_norm_title_links_draft_and_made(self):
        self.assertEqual(SL.norm_title("Projet de décret relatif à l'IVG"),
                         SL.norm_title("Décret relatif à l'IVG"))
        self.assertNotEqual(SL.norm_title("Regulations Amending the A Regulations"),
                            SL.norm_title("Regulations Amending the B Regulations"))


class StoreTests(unittest.TestCase):
    def inst(self, areas=(1,), house_day="2026-11-26"):
        return SL.instrument("frl", "F2026L01", "Abortion Instrument 2026", "Legislative instrument",
                             [SL.step("registered", "2026-10-01"),
                              SL.step("scrutiny_deadline", house_day, house="House")],
                             areas=list(areas), body="Health")

    def test_collect_stores_on_ground_and_records_the_run(self):
        conn = store()
        off = SL.instrument("frl", "F2026L02", "Fisheries Instrument", "LI",
                            [SL.step("registered", "2026-10-02")])
        mig = SL.instrument("frl", "F2026L03", "Visa Instrument", "LI",
                            [SL.step("registered", "2026-10-02")], areas=[11])
        mod = fake(lambda c, cl, t, log: SL.got([self.inst(), off, mig], note="ok"))
        listed, kept, gaps = SL.collect(conn, "au", None, TODAY, log=lambda *a: None, mod=mod)
        self.assertEqual((listed, kept, gaps), (3, 1, 0))
        row = conn.execute("SELECT * FROM sec_leg").fetchone()
        self.assertEqual((row["stage"], row["deadline"]), ("scrutiny_deadline", "2026-11-26"))
        run = conn.execute("SELECT ok, listed, kept FROM sec_leg_runs").fetchone()
        self.assertEqual(tuple(run), (1, 3, 1))
        got = SL.deadline_rows(conn, "au", TODAY, "2026-12-31")
        self.assertEqual([r["what"] for r in got], ["House disallowance period closes"])
        self.assertEqual(SL.deadline_words("comment_closes"), "comment period closes")
        # The EU's end date is counted, never printed (Chris, 28 October 2026).
        self.assertEqual(SL.deadline_words("scrutiny_deadline", "European Parliament", "eu"),
                         "European Parliament objection period (counted) closes")
        self.assertTrue(SL.deadline_words("scrutiny_deadline", cc="eu").endswith("closes"))
        self.assertEqual(SL.status_line([{"step": "scrutiny_deadline", "date": "2026-11-02",
                                          "house": "Council"}], "2026-10-28", cc="eu"),
                         "Objection period (counted) closes (Council) 2026-11-02")

    def test_a_failed_source_is_a_gap(self):
        conn = store()

        def boom(*a):
            raise RuntimeError("down")
        _l, _k, gaps = SL.collect(conn, "au", None, TODAY, log=lambda *a: None, mod=fake(boom))
        self.assertEqual(gaps, 1)
        self.assertEqual(conn.execute("SELECT ok FROM sec_leg_runs").fetchone()[0], 0)
        self.assertTrue(conn.execute("SELECT 1 FROM gaps WHERE feed='au-secleg-x'").fetchone())
        self.assertIn("gap", SL.coverage_lines(conn, "au")[0])

    def test_steps_accumulate_and_refresh_moves_the_deadline(self):
        conn = store()
        SL.store(conn, "au", [self.inst()], TODAY)
        SL.store(conn, "au", [SL.instrument("frl", "F2026L01", "Abortion Instrument 2026", "LI",
                                            [SL.step("motion", "2026-10-15", house="Senate")],
                                            areas=[1])], TODAY)
        steps = {r[0] for r in conn.execute("SELECT step FROM sec_leg_steps")}
        self.assertEqual(steps, {"registered", "scrutiny_deadline", "motion"})
        SL.refresh_stages(conn, "au", "2026-11-27")
        self.assertIsNone(conn.execute("SELECT deadline FROM sec_leg").fetchone()[0])

    def test_coverage_names_a_country_with_no_adapter(self):
        conn = store()
        self.assertIn("not tracked", SL.coverage_lines(conn, "be")[0])


class GovDocsMirrorTests(unittest.TestCase):
    def add(self, conn, doc_id, title, doc_type, published, closing=None, areas="[1]"):
        conn.execute("INSERT INTO gov_docs (cc, doc_id, title, doc_type, published, closing_date, url, "
                     "areas, matched_terms, tier, first_seen, last_seen, source, watch_keys) VALUES "
                     "('fr',?,?,?,?,?,?,?,'[]',1,?,?,?, '[]')",
                     (doc_id, title, doc_type, published, closing, "https://x/" + doc_id, areas,
                      published, published, doc_id.split(":")[0]))

    def test_a_draft_and_its_decree_are_one_instrument(self):
        conn = store()
        self.add(conn, "dd:1", "Projet de décret relatif à l'interruption volontaire de grossesse",
                 "regulation_draft", "2026-08-01", "2026-08-30")
        self.add(conn, "jorf:2", "Décret relatif à l'interruption volontaire de grossesse",
                 "regulation", "2026-10-10")
        self.add(conn, "jorf:3", "Arrêté sur la PMA", "regulation", "2026-10-11")
        got = SL.from_gov_docs(conn, "fr", TODAY)
        self.assertEqual(len(got.instruments), 2)
        linked = next(i for i in got.instruments if i["inst_id"] == "gd:dd:1")
        self.assertEqual([s["step"] for s in linked["steps"]],
                         ["proposed", "comment_closes", "registered", "final"])
        self.assertIn("jorf:2", linked["refs"])


class USTests(unittest.TestCase):
    def fr(self, num, kind, title, date, dockets, close=None, eff=None):
        return {"document_number": num, "doc_type": kind, "subtype": None, "title": title,
                "action": "x", "agencies": '["FDA"]', "publication_date": date,
                "comments_close_on": close, "effective_on": eff, "docket_ids": json.dumps(dockets),
                "comment_url": None, "html_url": None, "areas": "[1]", "matched_terms": "[]", "tier": 1}

    def test_docket_links_proposal_and_rule_and_cra(self):
        rows = [self.fr("2026-1", "Proposed Rule", "Mifepristone REMS", "2026-03-01", ["FDA-2026-N-1"],
                        close="2026-05-01"),
                self.fr("2026-9", "Rule", "Mifepristone REMS Final", "2026-09-01", ["FDA-2026-N-1"],
                        eff="2026-11-01")]
        insts = us.build_fr(rows)
        self.assertEqual(list(insts), ["fr:2026-1"])
        bills = [{"bill_key": "119/sjres/40", "bill_type": "sjres", "congress": 119, "number": 40,
                  "title": 'Providing for congressional disapproval under chapter 8 of title 5, United '
                           'States Code, of the rule submitted by the Food and Drug Administration '
                           'relating to "Mifepristone REMS Final".',
                  "introduced": "2026-10-01", "sponsor_name": "Sen. X", "law": None,
                  "latest_action_at": None, "areas": "[1]", "matched_terms": "[]", "tier": 1},
                 {"bill_key": "119/hjres/9", "bill_type": "hjres", "congress": 119, "number": 9,
                  "title": "A joint resolution about something else", "introduced": "2026-10-01",
                  "sponsor_name": None, "law": None, "latest_action_at": None, "areas": "[1]",
                  "matched_terms": "[]", "tier": 1}]
        matched, own = us.attach_cra(insts, bills)
        self.assertEqual((matched, own), (1, 0))
        steps = [s["step"] for s in insts["fr:2026-1"]["steps"]]
        self.assertEqual(steps, ["proposed", "comment_closes", "final", "registered", "in_force", "motion"])


    def test_same_day_rule_is_not_the_final_and_old_resolutions_do_not_attach(self):
        rows = [self.fr("2026-20277", "Proposed Rule", "Federal Scholarship Tax Credit", "2026-10-02", [],
                        close="2026-12-01"),
                self.fr("2026-20264", "Rule", "Federal Scholarship Tax Credit", "2026-10-02", [])]
        insts = us.build_fr(rows)
        self.assertEqual(sorted(insts), ["fr:2026-20264", "fr:2026-20277"])
        old = [{"bill_key": "118/hjres/31", "bill_type": "hjres", "congress": 118, "number": 31,
                "title": 'Providing for congressional disapproval under chapter 8 of title 5 of the rule '
                         'relating to "Federal Scholarship Tax Credit".', "introduced": "2023-02-07",
                "sponsor_name": None, "law": None, "latest_action_at": None, "areas": "[]",
                "matched_terms": "[]", "tier": None}]
        self.assertEqual(us.attach_cra(insts, old), (0, 1))
        self.assertEqual(us.docket_key("Docket No. CMS-1851-F"), "CMS-1851")
        self.assertEqual(us.docket_key("DOCKET DOT-OST-2021-0093"), "DOT-OST-2021-0093")


class CATests(unittest.TestCase):
    def row(self, key, part, title, date, section="Proposed Regulations", reg=None, until=None):
        return {"item_key": key, "part": part, "date": date, "section": section, "department": "Health",
                "title": title, "url": "https://g/" + key, "registration": reg, "comment_days": 30,
                "comment_until": until, "areas": "[2]", "matched_terms": "[]", "tier": 1}

    def test_unambiguous_titles_link_parts_one_and_two(self):
        rows = [self.row("a", 1, "Regulations Amending the Medical Assistance in Dying Regulations",
                         "2026-05-01", until="2026-05-31"),
                self.row("b", 1, "Regulations Amending the Food Regulations", "2026-05-01"),
                self.row("b2", 1, "Regulations Amending the Food Regulations", "2026-06-01"),
                self.row("c", 2, "Regulations Amending the Medical Assistance in Dying Regulations",
                         "2026-09-10", section="Regulations", reg="SOR/2026-150"),
                self.row("d", 2, "Regulations Amending the Food Regulations", "2026-09-10",
                         section="Regulations", reg="SOR/2026-151")]
        insts = ca.build(rows)
        self.assertIn("SOR/2026-150", insts["p1:a"]["refs"])
        self.assertIn("p2:SOR/2026-151", insts)          # two proposals: no link made


class AUTests(unittest.TestCase):
    def test_au_instrument_with_a_motion(self):
        row = {"title_id": "F2026L00968", "name": "Health Instrument", "collection": "LegislativeInstrument",
               "making_date": "2026-09-01", "registered_at": "2026-09-03", "last_day_house": "2026-11-26",
               "last_day_senate": None, "enabling_acts": '["C2004A01"]', "bill_id": None,
               "areas": "[1]", "matched_terms": "[]", "tier": 1,
               "scrutiny": json.dumps([{"type": "Tabled", "date": "2026-10-06", "house": "senate"},
                                       {"type": "DisallowanceMotion", "date": "2026-10-14",
                                        "house": "senate", "sponsor": "Senator Y"}])}
        inst = au.from_au_instruments(row)
        kinds = [(s["step"], s["house"]) for s in inst["steps"]]
        self.assertIn(("scrutiny_deadline", "House"), kinds)
        self.assertIn(("laid", "Senate"), kinds)
        self.assertIn(("motion", "Senate"), kinds)
        self.assertNotIn(("scrutiny_deadline", "Senate"), kinds)


class ScrutinyMirrorTests(unittest.TestCase):
    def test_spanish_decree_law_convalidation(self):
        base = {"expediente": "130/000053", "json_url": None, "areas": "[9]", "matched_terms": "[]",
                "tier": 1, "abstain": 7}
        rows = [dict(base, division_key="c-1", date="2026-09-16", yes=304, no=33,
                     title="Real Decreto-ley 22/2026, de 1 de septiembre, por el que se aprueban medidas."),
                dict(base, division_key="c-2", date="2026-09-16", yes=20, no=300,
                     title="Tramitación como Proyecto de Ley por el procedimiento de urgencia del Real "
                           "Decreto-ley 22/2026, de 1 de septiembre, por el que se aprueban medidas.")]
        insts = es.build_rdl(rows)
        inst = insts["rdl:RDL 22/2026"]
        self.assertEqual([(s["step"], s["date"]) for s in inst["steps"]],
                         [("made", "2026-09-01"), ("approved", "2026-09-16"), ("committee", "2026-09-16")])
        self.assertIn("Not to be processed", inst["steps"][2]["detail"])

    def test_portuguese_apreciacao(self):
        rows = [{"ini_key": "XVII/A/18", "ini_id": 1, "authors_gp": '["BE", "PCP"]', "author_other": None,
                 "entered": "2026-08-21", "latest_phase": "Cessação de vigência", "latest_phase_at": "2026-10-15",
                 "areas": "[9]", "matched_terms": "[]", "tier": 1,
                 "title": "Decreto-Lei n.º 166/2026, de 13 de agosto, cria a prestação social única"}]
        inst = pt.build_ap(rows)["ap:DL 166/2026"]
        self.assertEqual([s["step"] for s in inst["steps"]], ["registered", "motion", "disallowed"])
        self.assertEqual(inst["steps"][0]["date"], "2026-08-13")

    def test_irish_motion_amendment_only_is_not_a_result(self):
        div = {"chamber": "seanad", "date": "2026-03-24", "debate_uri": None, "areas": "[]",
               "matched_terms": "[]", "tier": None, "ta": 8, "nil": 35, "outcome": "Lost",
               "debate_title": "Civil Law (Section 4(2)) (Scheme Termination Date) Order 2026: Motion",
               "subject": "Amendment put:", "vote_id": 1}
        dail = dict(div, chamber="dail", date="2026-03-25", subject='Question put: "That the motion be agreed to."',
                    outcome="Carried", ta=101, nil=45)
        eu = dict(div, debate_title="EU Regulations: Motions", subject="Question put:")
        insts = ie.build_motions([div, dail, eu], {})
        self.assertEqual(len(insts), 1)
        steps = [(s["step"], s["house"]) for s in list(insts.values())[0]["steps"]]
        self.assertEqual(steps, [("motion", "Seanad"), ("approved", "Dáil")])

    def test_voorhang_subjects(self):
        self.assertTrue(nl.VOORHANG.search("Voorhang ontwerpbesluit houdende wijziging van het Besluit"))
        self.assertFalse(nl.VOORHANG.search("Antwoord op vragen over abortus"))


class CountdownTests(unittest.TestCase):
    def test_deadline_rows_reach_the_country_countdown(self):
        from src import country_countdown as cc
        conn = store()
        SL.store(conn, "fr", [SL.instrument("gd", "dd:1", "Projet de décret IVG", "draft regulation",
                                            [SL.step("proposed", "2026-10-01"),
                                             SL.step("comment_closes", "2026-10-30")],
                                            areas=[1], body="Ministère", refs=["dd:1"])], TODAY)
        got = cc.secondary_leg_items(conn, "fr", TODAY, "2026-12-31", {})
        self.assertEqual(len(got), 1)
        self.assertEqual((got[0]["detail"], got[0]["where"], got[0]["date"]),
                         ("comment period closes", "GOVT", "2026-10-30"))
        rows = SL.countdown_rows(conn, "fr", TODAY, "2026-12-31")
        self.assertEqual(rows[0].kind, "deadline")


if __name__ == "__main__":
    unittest.main()


class ToolTests(unittest.TestCase):
    def test_gaps_and_unknown_country(self):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import country_secondary_leg as tool
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(tool.main(["--gaps"]), 0)
        self.assertIn("be:", out.getvalue())
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            tool.main(["be"])

    def test_every_adapter_imports_and_names_its_sources(self):
        import importlib
        for cc in SL.countries():
            mod = importlib.import_module("src.secondary_leg_sources." + cc)
            self.assertEqual(mod.CC, cc)
            self.assertTrue(mod.SOURCES, cc)
            self.assertNotIn(cc, SL.GAPS, cc + " has an adapter and a gap")
