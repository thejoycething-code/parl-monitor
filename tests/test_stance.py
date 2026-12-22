"""Stance layer + 5CA sheet generation (docs/5ca-notes.md)."""

import datetime
import json
import unittest.mock
import os
import sqlite3
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import db, intel, stance


def fresh_conn():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    return db.init_db(conn)


def member(conn, mid, name, party="Con", seat="Seatville", house="Commons"):
    conn.execute("INSERT INTO members (id, name, party, seat, house) VALUES (?,?,?,?,?)",
                 (mid, name, party, seat, house))


class ClassificationPlumbingTests(unittest.TestCase):
    def test_payload_carries_member_action_fields(self):
        ev = stance.Evidence(ref="pq:1", kind="pq", line="Asylum Hotels",
                             areas=[11], text="To ask HM Government...")
        payload = stance._build_payload([ev])
        body = json.loads(payload["messages"][0]["content"])
        self.assertEqual(body[0]["ref"], "pq:1")
        self.assertEqual(body[0]["areas"], [11])
        self.assertIn("To ask", body[0]["text"])

    def test_parse_reply_and_store_clamps_range(self):
        conn = fresh_conn()
        reply = {"content": [{"text": json.dumps(
            [{"ref": "pq:1", "stance": 5, "why": "over-range"},
             {"ref": "edm:2", "stance": -1, "why": "leans against"}])}]}
        results = stance._parse_reply(reply)
        stance.store_scores(conn, results, "2026-08-04")
        rows = {r["ref"]: r["stance"] for r in conn.execute("SELECT ref, stance FROM stance")}
        self.assertEqual(rows, {"pq:1": 2, "edm:2": -1})  # 5 clamped to +2

    def test_parse_reply_tolerates_preamble_prose(self):
        """Live failure 2026-08-04: occasional replies opened with prose
        before the JSON array and the whole batch was lost."""
        reply = {"content": [{"text":
            'Here are the classifications:\n[{"ref": "pq:1", "stance": 0, "why": "w"}]'}]}
        self.assertEqual(stance._parse_reply(reply)[0].ref, "pq:1")

    def test_parse_reply_strips_markdown_fences(self):
        reply = {"content": [{"text": '```json\n[{"ref": "pq:1", "stance": 1, "why": "w"}]\n```'}]}
        self.assertEqual(stance._parse_reply(reply)[0].ref, "pq:1")

    def test_parse_reply_salvages_break_inside_a_string(self):
        """A cut landing mid-string defeated the old last-'}' salvage, which
        lost 39 whole batches (2026-08-05)."""
        reply = {"content": [{"text":
            '[{"ref": "pq:1", "stance": 1, "why": "fine"}, '
            '{"ref": "pq:2", "stance": 0, "why": "broken } mid string'}]}
        results = stance._parse_reply(reply)
        self.assertEqual([r.ref for r in results], ["pq:1"])

    def test_parse_reply_salvages_truncated_array(self):
        """A max_tokens cut mid-array keeps every complete object (live
        failure 2026-08-04: batch reply truncated, whole run died)."""
        reply = {"content": [{"text":
            '[{"ref": "pq:1", "stance": 0, "why": "a"}, {"ref": "pq:2", "stance": 2, "why": "b"}, {"ref": "pq:3", "st'}]}
        results = stance._parse_reply(reply)
        self.assertEqual([r.ref for r in results], ["pq:1", "pq:2"])

    def test_unscored_refs_dedupe_shared_refs(self):
        conn = fresh_conn()
        intel.record_event(conn, 1, "2026-08-01", "edm", "edm:9", "Sponsored", areas=[2])
        intel.record_event(conn, 2, "2026-08-01", "edm-signed", "edm:9", "Signed", areas=[2])
        intel.record_event(conn, 3, "2026-08-01", "vote", "div:c5:aye", "Voted Aye: X", areas=[2])
        intel.record_event(conn, 4, "2026-08-01", "vote", "div:c5:aye", "Voted Aye: X", areas=[2])
        intel.record_event(conn, 5, "2026-08-01", "pq", "pq:7", "No area at all")
        refs = sorted(r["ref"] for r in stance.unscored_refs(conn))
        # One row per motion (sponsor + signer share it) and per vote
        # direction (both Aye voters share it). The area-less row is skipped:
        # it renders nowhere, so scoring it would be paying for nothing.
        self.assertEqual(refs, ["div:c5:aye", "edm:9"])

    def test_rescoring_is_idempotent(self):
        conn = fresh_conn()
        intel.record_event(conn, 1, "2026-08-01", "pq", "pq:1", "L", areas=[11])
        stance.store_scores(conn, [stance.StanceResult("pq:1", 1, "w")], "2026-08-04")
        self.assertEqual(stance.unscored_refs(conn), [])


class EvidenceTextTests(unittest.TestCase):
    """The classifier sees the matched passage in context, never alone."""

    def test_excerpt_centred_in_surrounding_text(self):
        text = ("A" * 1000) + "the matched words" + ("B" * 1000)
        ev = stance.Evidence(ref="h:1", kind="debate", line="L",
                             text=text, excerpt="the matched words")
        out = stance._evidence_text(ev)
        self.assertIn("the matched words", out)
        self.assertIn("A", out)   # context before survives
        self.assertIn("B", out)   # context after survives
        self.assertLessEqual(len(out), 1500)

    def test_excerpt_not_in_text_sends_both(self):
        ev = stance.Evidence(ref="h:2", kind="debate", line="L",
                             text="full contribution", excerpt="matched bit")
        out = stance._evidence_text(ev)
        self.assertTrue(out.startswith("matched bit"))
        self.assertIn("full contribution", out)

    def test_prefix_when_no_excerpt(self):
        ev = stance.Evidence(ref="h:3", kind="pq", line="L", text="Q" * 2000)
        self.assertEqual(len(stance._evidence_text(ev)), 1500)


class SuggestRowsTests(unittest.TestCase):
    def setUp(self):
        self.conn = fresh_conn()
        member(self.conn, 1, "Ally Sponsor")
        member(self.conn, 2, "Neutral Asker")
        member(self.conn, 3, "Opponent Signer", party="Lab")

    def seed(self, mid, kind, ref, line, st=None, why="", date="2026-07-01", areas=(11,)):
        intel.record_event(self.conn, mid, date, kind, ref, line, areas=list(areas))
        if st is not None:
            stance.store_scores(self.conn, [stance.StanceResult(ref, st, why)], date)

    def test_columns_from_stance_and_gradient_ordering(self):
        self.seed(1, "edm", "edm:1", "Sponsored EDM: stop the boats", st=2)
        self.seed(2, "pq", "pq:1", "Asylum Hotels", st=0)
        self.seed(3, "edm-signed", "edm:2", "Signed EDM: welcome refugees", st=-1)
        rows = stance.suggest_rows(self.conn, 11)
        self.assertEqual([(r["decision_maker"].split(" (")[0], r["column"]) for r in rows],
                         [("Ally Sponsor", "++"), ("Neutral Asker", "0"),
                          ("Opponent Signer", "-")])

    def test_most_directional_evidence_wins_and_conflict_flagged(self):
        self.seed(1, "pq", "pq:1", "Neutral question", st=0, date="2026-07-30")
        self.seed(1, "edm-signed", "edm:1", "Signed EDM: directional", st=-2, date="2026-03-01")
        self.seed(1, "pq", "pq:2", "Leaning question", st=1, date="2026-07-01")
        rows = stance.suggest_rows(self.conn, 11)
        self.assertEqual(rows[0]["column"], "--")   # |stance| beats recency
        self.assertTrue(rows[0]["conflict"])        # + and - evidence both present
        self.assertIn("CONFLICTING SIGNALS", rows[0]["comments"])

    def test_unscored_evidence_sits_at_zero_not_invented(self):
        self.seed(2, "pq", "pq:9", "No stance row yet")
        rows = stance.suggest_rows(self.conn, 11)
        self.assertEqual(rows[0]["column"], "0")
        self.assertIn("[unscored]", rows[0]["comments"])

    def test_a_speech_scored_issue_by_issue_counts_only_on_its_own_issue(self):
        # 22 Dec 2026: an abortion speech also filed under gender medicine placed
        # its speaker at -- on gender medicine. With stance_area rows the speech
        # counts on abortion and is 0 on gender medicine.
        self.seed(1, "debate", "hansard:x", "Spoke: Crime and Policing Bill", st=-2, areas=(1, 3))
        self.conn.execute("INSERT INTO stance_area VALUES ('hansard:x', 1, -2, 'abortion', 'm', '2026-12-22')")
        self.conn.commit()
        self.assertEqual(stance.suggest_rows(self.conn, 1)[0]["column"], "--")
        self.assertEqual(stance.suggest_rows(self.conn, 3)[0]["column"], "0")

    def test_votes_ignore_area_rows(self):
        self.seed(1, "vote", "div:c1:aye", "Voted Aye: X", st=2, areas=(1, 3))
        self.conn.execute("INSERT INTO stance_area VALUES ('div:c1:aye', 1, 2, 'x', 'm', '2026-12-22')")
        self.conn.commit()
        self.assertEqual(stance.suggest_rows(self.conn, 3)[0]["column"], "++")

    def test_only_requested_area_included(self):
        self.seed(1, "pq", "pq:1", "Migration q", areas=(11,))
        self.seed(2, "pq", "pq:2", "Abortion q", areas=(1,))
        rows = stance.suggest_rows(self.conn, 11)
        self.assertEqual(len(rows), 1)


class VoteEvidenceTests(unittest.TestCase):
    """Division votes: direction-encoded refs, top of the evidence hierarchy."""

    def setUp(self):
        self.conn = fresh_conn()
        member(self.conn, 1, "Voting MP")

    def test_vote_outranks_contrary_edm_signature(self):
        intel.record_event(self.conn, 1, "2026-05-01", "edm-signed", "edm:1",
                           "Signed EDM", areas=[11])
        stance.store_scores(self.conn, [stance.StanceResult("edm:1", 2, "pro")], "d")
        intel.record_event(self.conn, 1, "2026-03-01", "vote", "div:c9:aye",
                           "Voted Aye: Safety of Rwanda Bill", areas=[11])
        stance.store_scores(self.conn, [stance.StanceResult("div:c9:aye", -2, "anti")], "d")
        rows = stance.suggest_rows(self.conn, 11)
        self.assertEqual(rows[0]["column"], "--")  # equal |stance|: vote weight wins

    def test_aye_and_no_refs_classify_independently(self):
        member(self.conn, 2, "Other MP")
        intel.record_event(self.conn, 1, "2026-03-01", "vote", "div:c9:aye", "Voted Aye: X", areas=[11])
        intel.record_event(self.conn, 2, "2026-03-01", "vote", "div:c9:no", "Voted No: X", areas=[11])
        refs = sorted(r["ref"] for r in stance.unscored_refs(self.conn))
        self.assertEqual(refs, ["div:c9:aye", "div:c9:no"])


class HansardTests(unittest.TestCase):
    ROW = {"ContributionExtId": "ABC-123", "MemberId": 4511,
           "MemberName": "Dr Rupa Huq", "SittingDate": "2024-03-26T00:00:00",
           "House": "Commons", "DebateSection": "Topical Questions",
           "ContributionTextFull": "Full speech text about abortion clinics.",
           "DebateSectionExtId": "DEF-456"}

    def test_parse_and_public_deep_link(self):
        from src.ingest import hansard
        c = hansard.parse_contribution(self.ROW)
        self.assertEqual((c.member_id, c.date.isoformat()), (4511, "2024-03-26"))
        self.assertEqual(
            c.url,
            "https://hansard.parliament.uk/Commons/2024-03-26/debates/DEF-456/#contribution-ABC-123")
        self.assertIn("Full speech", c.text)

    def test_speech_outranks_edm_sponsorship_but_not_vote(self):
        self.assertGreater(stance.KIND_WEIGHT["debate"], stance.KIND_WEIGHT["edm"])
        self.assertGreater(stance.KIND_WEIGHT["vote"], stance.KIND_WEIGHT["debate"])


class BreakdownParseTests(unittest.TestCase):
    def test_commons_breakdown(self):
        from src.ingest import divisions
        payload = {"DivisionId": 1798, "Number": 1, "Title": "Rwanda Bill",
                   "Date": "2024-04-22T00:00:00", "AyeCount": 1, "NoCount": 1,
                   "Ayes": [{"MemberId": 14, "Name": "A MP", "Party": "Con",
                             "MemberFrom": "Wokingham"}],
                   "Noes": [{"MemberId": 15, "Name": "B MP", "Party": "Lab",
                             "MemberFrom": "Leeds"}]}
        division, voters = divisions.parse_commons_breakdown(payload)
        self.assertEqual(division.id, 1798)
        self.assertEqual([(v.member_id, v.vote) for v in voters],
                         [(14, "aye"), (15, "no")])

    def test_lords_breakdown_normalises_content(self):
        from src.ingest import divisions
        payload = {"divisionId": 3128, "number": 1, "title": "Rwanda Bill",
                   "date": "2024-04-22T00:00:00",
                   "contents": [{"memberId": 147, "name": "Lord A",
                                 "party": "Lab", "memberFrom": "Life peer"}],
                   "notContents": [{"memberId": 148, "name": "Lord B",
                                    "party": "Con", "memberFrom": "Life peer"}]}
        division, voters = divisions.parse_lords_breakdown(payload)
        self.assertEqual([(v.member_id, v.vote) for v in voters],
                         [(147, "aye"), (148, "no")])


class WeeklySectionAreaGuardTests(unittest.TestCase):
    """An issue area is the precondition for appearing in a section headed
    "on our issues" (Christopher, 2026-08-05)."""

    def _event(self, kind, areas, line="L", mid=1):
        return {"member_id": mid, "kind": kind, "line": line, "name": "N",
                "party": "P", "seat": "S", "areas": areas}

    def test_area_less_rows_never_render(self):
        from src import digest
        events = [self._event("debate", None, "Spoke: Extreme Heat: Preparedness"),
                  self._event("pq", "[]", "Dementia: Health Services", mid=2)]
        self.assertEqual(digest.mp_lines_from_events(events), [])

    def test_questions_omitted_they_have_their_own_section(self):
        """Christopher, 2026-08-05: every captured question reaches the Written
        questions section or its companion page, so repeating them here printed
        the same item twice with less detail."""
        from src import digest
        events = [self._event("pq", "[7]", "Internet: Age Assurance"),
                  self._event("debate", "[7]", "Spoke: Online Safety Act", mid=2)]
        lines = digest.mp_lines_from_events(events)
        self.assertEqual(len(lines), 1)
        self.assertIn("Spoke: Online Safety Act", lines[0])

    def test_tagged_rows_still_render(self):
        from src import digest
        lines = digest.mp_lines_from_events([self._event("debate", "[2]", "Spoke: Hospices")])
        self.assertEqual(len(lines), 1)
        self.assertIn("Spoke: Hospices", lines[0])


class MemberStateTests(unittest.TestCase):
    """The distinction that makes the Moved column honest: the member moving
    versus us reassessing the same evidence (Christopher, 2026-08-07)."""

    def setUp(self):
        self.conn = fresh_conn()

    def row(self, mid, column, ref, n=3):
        return {"member_id": mid, "column": column, "decided_ref": ref, "n_events": n}

    def test_first_run_is_a_baseline(self):
        state = stance.update_member_state(self.conn, 2, [self.row(1, "++", "div:c9:no")],
                                          "2026-08-07")
        self.assertEqual(state[1]["movement"], stance.NEW)
        self.assertEqual(stance.movement_label(stance.NEW, None, "++", "2026-08-07"),
                         ("NEW", "first sheet"))

    def test_unchanged_keeps_the_original_change_date(self):
        stance.update_member_state(self.conn, 2, [self.row(1, "++", "div:c9:no")], "2026-08-01")
        state = stance.update_member_state(self.conn, 2, [self.row(1, "++", "div:c9:no")],
                                          "2026-08-08")
        self.assertEqual(state[1]["movement"], stance.UNCHANGED)
        self.assertEqual(state[1]["changed_at"], "2026-08-01")

    def test_new_deciding_evidence_means_the_member_moved(self):
        stance.update_member_state(self.conn, 2, [self.row(1, "0", "pq:1")], "2026-08-01")
        state = stance.update_member_state(self.conn, 2, [self.row(1, "++", "div:c9:no")],
                                           "2026-08-08")
        self.assertEqual(state[1]["movement"], stance.MOVED_UP)
        label, detail = stance.movement_label(state[1]["movement"], state[1]["prev"],
                                              "++", state[1]["changed_at"])
        self.assertEqual(label, "moved up")
        self.assertIn("0 to ++", detail)

    def test_same_deciding_evidence_rescored_means_WE_moved(self):
        """Tonight's rescore shifted ~460 speeches. Without this branch the
        column would have reported hundreds of members changing position."""
        stance.update_member_state(self.conn, 2, [self.row(1, "0", "hansard:A")], "2026-08-01")
        state = stance.update_member_state(self.conn, 2, [self.row(1, "++", "hansard:A")],
                                           "2026-08-08")
        self.assertEqual(state[1]["movement"], stance.REASSESSED)
        self.assertEqual(stance.movement_label(state[1]["movement"], "0", "++", None)[0],
                         "reassessed")

    def test_downward_movement_detected(self):
        stance.update_member_state(self.conn, 2, [self.row(1, "+", "pq:1")], "2026-08-01")
        state = stance.update_member_state(self.conn, 2, [self.row(1, "--", "div:c1:aye")],
                                           "2026-08-08")
        self.assertEqual(state[1]["movement"], stance.MOVED_DOWN)

    def test_an_unchanged_rerun_keeps_the_last_move_on_record(self):
        """12 Sept 2026: a same-day rebuild overwrote every move with UNCHANGED
        and the previous column was lost. The stored row now keeps the last
        real change; only the returned diff says UNCHANGED for this run."""
        stance.update_member_state(self.conn, 2, [self.row(1, "0", "pq:1")], "2026-09-01")
        stance.update_member_state(self.conn, 2, [self.row(1, "++", "div:c9:no")], "2026-09-12")
        state = stance.update_member_state(self.conn, 2, [self.row(1, "++", "div:c9:no")],
                                           "2026-09-12")
        self.assertEqual(state[1]["movement"], stance.UNCHANGED)
        self.assertEqual(stance.recent_moves(self.conn, 2, "2026-09-05"),
                         [(1, "0", "++", stance.MOVED_UP, "2026-09-12")])
        self.assertEqual(stance.recent_moves(self.conn, 2, "2026-09-12"), [],
                         "the window is exclusive of its start date")

    def test_recent_moves_keeps_reassessed_apart_from_moved(self):
        stance.update_member_state(self.conn, 2, [self.row(1, "0", "hansard:A"),
                                                  self.row(2, "0", "pq:1")], "2026-09-01")
        stance.update_member_state(self.conn, 2, [self.row(1, "++", "hansard:A"),
                                                  self.row(2, "--", "div:c1:aye")], "2026-09-12")
        kinds = {m[0]: m[3] for m in stance.recent_moves(self.conn, 2, "2026-09-05")}
        self.assertEqual(kinds, {1: stance.REASSESSED, 2: stance.MOVED_DOWN})

    def test_areas_are_tracked_independently(self):
        stance.update_member_state(self.conn, 1, [self.row(1, "++", "pq:1")], "2026-08-01")
        stance.update_member_state(self.conn, 2, [self.row(1, "--", "pq:2")], "2026-08-01")
        state = stance.update_member_state(self.conn, 1, [self.row(1, "++", "pq:1")],
                                           "2026-08-08")
        self.assertEqual(state[1]["movement"], stance.UNCHANGED)


class BasedOnTests(unittest.TestCase):
    def test_names_the_kind_and_the_age(self):
        today = datetime.date(2026, 8, 7)
        self.assertEqual(stance.based_on("vote", "2026-08-05", today), "a vote, this week")
        self.assertEqual(stance.based_on("debate", "2026-07-01", today), "a speech, 5 weeks ago")
        self.assertEqual(stance.based_on("edm-signed", "2025-06-20", today),
                         "a motion signed, 14 months ago")
        self.assertEqual(stance.based_on("vote", "2020-06-17", today), "a vote, 6 years ago")

    def test_no_evidence_says_so(self):
        self.assertEqual(stance.based_on(None, None), "no evidence")

    def test_a_bad_date_still_names_the_kind(self):
        self.assertEqual(stance.based_on("pq", "not-a-date"), "a question")


class CapTests(unittest.TestCase):
    """Christopher, 2026-08-05: voting for the Northern Ireland abortion
    regulations must not read as strong support, but a member with an
    otherwise good record must not be branded a strong opponent either."""

    CFG = {"overrides": [{"match": "Abortion (Northern Ireland)", "aye": -1,
                          "why_aye": "Voted to extend abortion services to NI"}],
           "caps": [{"match": "Abortion (Northern Ireland)", "direction": "aye",
                     "ceiling": 1, "note": "CAPPED at + : NI regulations"}],
           "free_vote_titles": [], "excluded_from_5ca": []}

    def setUp(self):
        self.conn = fresh_conn()
        member(self.conn, 1, "Good Record MP")
        member(self.conn, 2, "Only NI Vote MP")
        member(self.conn, 3, "Genuine Opponent MP")

    def seed(self, mid, ref, line, st, date="2026-01-01"):
        intel.record_event(self.conn, mid, date, "vote" if ref.startswith("div") else "edm",
                           ref, line, areas=[1])
        stance.store_scores(self.conn, [stance.StanceResult(ref, st, "w")], date)

    def test_a_good_edm_no_longer_outweighs_the_only_vote(self):
        # Until 22 Dec 2026 the EDM won and the 5 Aug cap held it at +. Votes now
        # decide (Chris's rules): the only vote went against us, so -. The UK's
        # live rule for this vote is the AT MOST 0 floor, which leaves - alone.
        self.seed(1, "edm:1", "Sponsored EDM: defend the unborn", 2)
        self.seed(1, "div:c9:aye", "Voted Aye: Abortion (Northern Ireland) Regulations 2021", -2)
        stance.apply_overrides(self.conn, self.CFG, "2026-08-05")
        row = next(r for r in stance.suggest_rows(self.conn, 1, overrides_cfg=self.CFG)
                   if r["member_id"] == 1)
        self.assertEqual(row["column"], "-")
        self.assertIn("VOTES DECIDE", row["comments"])

    def test_votes_decide_but_a_speech_can_still_lift_a_with_us_voter(self):
        self.seed(1, "div:c7:aye", "Voted Aye: Some Bill", 1)
        self.seed(1, "edm:3", "Sponsored EDM: strongly with us", 2)
        row = next(r for r in stance.suggest_rows(self.conn, 1, overrides_cfg=self.CFG)
                   if r["member_id"] == 1)
        self.assertEqual(row["column"], "++")
        self.assertNotIn("VOTES DECIDE", row["comments"])

    def test_a_speech_against_cannot_pull_a_with_us_voter_below_zero(self):
        self.seed(2, "div:c7:aye", "Voted Aye: Some Bill", 1)
        self.seed(2, "edm:4", "Sponsored EDM: strongly against us", -2)
        row = next(r for r in stance.suggest_rows(self.conn, 1, overrides_cfg=self.CFG)
                   if r["member_id"] == 2)
        self.assertEqual(row["column"], "+")
        self.assertIn("VOTES DECIDE", row["comments"])

    def test_ni_vote_alone_is_minus_not_double_minus(self):
        self.seed(2, "div:c9:aye", "Voted Aye: Abortion (Northern Ireland) Regulations 2021", -2)
        stance.apply_overrides(self.conn, self.CFG, "2026-08-05")
        row = next(r for r in stance.suggest_rows(self.conn, 1, overrides_cfg=self.CFG)
                   if r["member_id"] == 2)
        self.assertEqual(row["column"], "-")

    def test_cap_never_rescues_a_genuine_opponent(self):
        self.seed(3, "div:c9:aye", "Voted Aye: Abortion (Northern Ireland) Regulations 2021", -2)
        self.seed(3, "edm:2", "Sponsored EDM: decriminalise abortion fully", -2)
        stance.apply_overrides(self.conn, self.CFG, "2026-08-05")
        row = next(r for r in stance.suggest_rows(self.conn, 1, overrides_cfg=self.CFG)
                   if r["member_id"] == 3)
        self.assertEqual(row["column"], "--")  # caps limit the upside only

    def test_single_direction_rule_leaves_the_other_side_alone(self):
        self.seed(1, "div:c9:no", "Voted No: Abortion (Northern Ireland) Regulations 2021", 2)
        stance.apply_overrides(self.conn, self.CFG, "2026-08-05")
        row = self.conn.execute("SELECT stance, model FROM stance WHERE ref='div:c9:no'").fetchone()
        self.assertEqual((row["stance"], row["model"]), (2, stance.STANCE_MODEL))


class WaveringTests(unittest.TestCase):
    def _ev(self, kind, stance, date="2026-06-01"):
        return {"kind": kind, "stance": stance, "date": date, "ref": "r", "line": "l"}

    def test_two_good_votes_flag_a_supporter_and_a_thin_majority_alone_does_not(self):
        from src import stance
        import datetime
        today = datetime.date(2026, 9, 11)
        two_votes = [self._ev("vote", -2), self._ev("vote", 2), self._ev("vote", 2)]
        self.assertEqual(stance.wavering("--", two_votes, 20000, today), (True, "backed our side in 2 votes"))
        thin_only = [self._ev("vote", -2)]
        flag, why = stance.wavering("--", thin_only, 214, today)
        self.assertFalse(flag); self.assertEqual(why, "majority 214")
        thin_and_words = [self._ev("vote", -2), self._ev("debate", 0, "2026-05-01")]
        self.assertTrue(stance.wavering("--", thin_and_words, 214, today)[0])
        self.assertEqual(stance.wavering("++", two_votes, 214, today), (False, ""))   # only supporters of the other side waver


class AssistedSuicideCapTests(unittest.TestCase):
    """Christopher, 12 Sept 2026: nobody who ever voted for assisted suicide is a ++,
    however they voted since. The seven who moved to No at the 2026 Second Reading
    read as + with the cap's note."""

    def test_an_earlier_aye_caps_a_later_convert_at_plus(self):
        import sqlite3
        from src import db, members, stance
        conn = db.init_db(sqlite3.connect(":memory:"))
        conn.row_factory = sqlite3.Row
        members.cache_put(conn, members.Member(id=1, name="Convert MP", party="Labour", seat="Seat", house="Commons", since="2024-07-04"))
        conn.execute("UPDATE members SET current_mp = 1")
        stance.ensure_table(conn)
        for ref, date, line, sc in (("div:c2071:aye", "2025-06-20", "Voted Aye: Terminally Ill Adults (End of Life) Bill: Third Reading", -2),
                                    ("div:c2428:no", "2026-09-11", "Voted No: Terminally Ill Adults (End of Life) Bill: Second Reading", 2)):
            conn.execute("INSERT INTO mp_events (member_id, date, kind, ref, line, areas) VALUES (1, ?, 'vote', ?, ?, '[2]')", (date, ref, line))
            conn.execute("INSERT INTO stance (ref, stance, why, model, scored_at) VALUES (?, ?, 'w', 'm', '2026-09-12')", (ref, sc))
        conn.commit()
        import os as _os
        root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
        cfg = stance.load_overrides(_os.path.join(root, "config", "stance_overrides.yaml"))
        row = stance.suggest_rows(conn, 2, full_roster=True, overrides_cfg=cfg, house="Commons")[0]
        # 15 November 2026 (Chris: "If they switched at Third Reading then
        # that's a mixed vote and we should put them at 0 despite the change
        # of heart"): Aye at a reading, No at a later one is fixed at 0.
        self.assertEqual(row["column"], "0")
        self.assertIn("FIXED at 0 : voted for an assisted suicide Bill at a reading, then against it", row["comments"])
        self.assertTrue(row["conflict"])

    def _one(self, votes):
        import sqlite3, os as _os
        from src import db, members, stance
        conn = db.init_db(sqlite3.connect(":memory:"))
        conn.row_factory = sqlite3.Row
        members.cache_put(conn, members.Member(id=1, name="MP", party="Labour", seat="Seat", house="Commons", since="2024-07-04"))
        conn.execute("UPDATE members SET current_mp = 1")
        stance.ensure_table(conn)
        for ref, date, line, sc in votes:
            conn.execute("INSERT INTO mp_events (member_id, date, kind, ref, line, areas) VALUES (1, ?, 'vote', ?, ?, '[2]')", (date, ref, line))
            conn.execute("INSERT INTO stance (ref, stance, why, model, scored_at) VALUES (?, ?, 'w', 'm', '2026-09-12')", (ref, sc))
        conn.commit()
        root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
        cfg = stance.load_overrides(_os.path.join(root, "config", "stance_overrides.yaml"))
        return stance.suggest_rows(conn, 2, full_roster=True, overrides_cfg=cfg, house="Commons")[0]

    def test_an_aye_at_every_reading_outweighs_safeguard_amendments(self):
        """Julia Buckley (15 Nov 2026): Aye at all three readings, Aye on four
        safeguard amendments, was + by the count. Chris: a vote for assisted
        suicide puts them at -."""
        row = self._one([
            ("div:c1877:aye", "2024-11-29", "Voted Aye: Terminally Ill Adults (End of Life) Bill: Second Reading", -2),
            ("div:c2060:aye", "2025-06-13", "Voted Aye: Terminally Ill Adults (End of Life) Bill: New Clause 1", 2),
            ("div:c2061:aye", "2025-06-13", "Voted Aye: Terminally Ill Adults (End of Life) Bill: New Clause 2", 2),
            ("div:c2066:aye", "2025-06-20", "Voted Aye: Terminally Ill Adults (End of Life) Bill: New Clause 16", 2),
            ("div:c2067:aye", "2025-06-20", "Voted Aye: Terminally Ill Adults (End of Life) Bill: Amendment 24", 2),
            ("div:c2071:aye", "2025-06-20", "Voted Aye: Terminally Ill Adults (End of Life) Bill: Third Reading", -2),
            ("div:c2428:aye", "2026-09-11", "Voted Aye: Terminally Ill Adults (End of Life) Bill: Second Reading", -2)])
        self.assertEqual(row["column"], "-")
        self.assertIn("AT MOST - : voted for an assisted suicide Bill at a reading", row["comments"])

    def test_against_in_2015_for_in_2024_is_negative(self):
        row = self._one([
            ("div:h1591:no", "2015-09-11", "Voted No: Assisted Dying (No. 2) Bill: That the Bill be now read a Second time.", 2),
            ("div:c1877:aye", "2024-11-29", "Voted Aye: Terminally Ill Adults (End of Life) Bill: Second Reading", -2)])
        self.assertEqual(row["column"], "-")

    def test_a_member_already_at_minus_two_stays_there(self):
        row = self._one([
            ("div:c1877:aye", "2024-11-29", "Voted Aye: Terminally Ill Adults (End of Life) Bill: Second Reading", -2),
            ("div:c2071:aye", "2025-06-20", "Voted Aye: Terminally Ill Adults (End of Life) Bill: Third Reading", -2)])
        self.assertEqual(row["column"], "--")

    def test_an_aye_on_a_report_stage_amendment_is_not_a_vote_for_the_bill(self):
        """Kruger voted Aye on New Clause 16 (excluding 'burden' motivations), a vote for
        our side; the first cut of the cap read it as support for the Bill and capped 278
        members including him."""
        import sqlite3
        from src import db, members, stance
        conn = db.init_db(sqlite3.connect(":memory:"))
        conn.row_factory = sqlite3.Row
        members.cache_put(conn, members.Member(id=1, name="Kruger MP", party="Con", seat="Seat", house="Commons", since="2024-07-04"))
        conn.execute("UPDATE members SET current_mp = 1")
        stance.ensure_table(conn)
        for ref, date, line, sc in (("div:c2066:aye", "2025-06-20", "Voted Aye: Terminally Ill Adults (End of Life) Bill: Report Stage: New Clause 16", 2),
                                    ("div:c2071:no", "2025-06-20", "Voted No: Terminally Ill Adults (End of Life) Bill: Third Reading", 2)):
            conn.execute("INSERT INTO mp_events (member_id, date, kind, ref, line, areas) VALUES (1, ?, 'vote', ?, ?, '[2]')", (date, ref, line))
            conn.execute("INSERT INTO stance (ref, stance, why, model, scored_at) VALUES (?, ?, 'w', 'm', '2026-09-12')", (ref, sc))
        conn.commit()
        import os as _os
        root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
        cfg = stance.load_overrides(_os.path.join(root, "config", "stance_overrides.yaml"))
        row = stance.suggest_rows(conn, 2, full_roster=True, overrides_cfg=cfg, house="Commons")[0]
        self.assertEqual(row["column"], "++")
        self.assertNotIn("CAPPED", row["comments"])


class DecriminalisationFloorTests(unittest.TestCase):
    """Chris, 22 Oct 2026: any MP who voted for abortion decriminalisation is --,
    regardless of their other votes. Before this rule it held only by tie-breaking:
    a +2 free vote (NI regulations No) could outrank the NC1 Aye."""

    def _row(self, events, area=1):
        import sqlite3
        from src import db, members
        conn = db.init_db(sqlite3.connect(":memory:"))
        conn.row_factory = sqlite3.Row
        members.cache_put(conn, members.Member(id=1, name="Test MP", party="Labour", seat="Seat", house="Commons", since="2024-07-04"))
        conn.execute("UPDATE members SET current_mp = 1")
        stance.ensure_table(conn)
        for ref, date, line, sc in events:
            conn.execute("INSERT INTO mp_events (member_id, date, kind, ref, line, areas) VALUES (1, ?, 'vote', ?, ?, ?)",
                         (date, ref, line, "[%d]" % area))
            conn.execute("INSERT INTO stance (ref, stance, why, model, scored_at) VALUES (?, ?, 'w', 'm', '2026-10-22')", (ref, sc))
        conn.commit()
        cfg = stance.load_overrides(os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "config", "stance_overrides.yaml"))
        return stance.suggest_rows(conn, area, full_roster=True, overrides_cfg=cfg, house="Commons")[0]

    def test_nc1_aye_is_minus_minus_despite_a_newer_free_vote_for_us(self):
        row = self._row((("div:c2058:aye", "2025-06-17", "Voted Aye: Crime and Policing Bill Report Stage: New Clause 1", -2),
                         ("div:c9001:no", "2026-03-01", "Voted No: Abortion (Northern Ireland) Regulations", 2)))
        self.assertEqual(row["column"], "--")
        self.assertEqual(row["decided_ref"], "div:c2058:aye")
        self.assertIn("FIXED at -- : voted to decriminalise abortion", row["comments"])

    def test_2017_motion_aye_is_minus_minus(self):
        row = self._row((("div:c243:aye", "2017-03-13", "Voted Aye: Reproductive Health (Access to Terminations)", 0),
                         ("div:c9002:no", "2024-01-01", "Voted No: Abortion something", 2)))
        self.assertEqual(row["column"], "--")

    def test_member_without_a_floor_vote_is_unaffected(self):
        row = self._row((("div:c2058:no", "2025-06-17", "Voted No: Crime and Policing Bill Report Stage: New Clause 1", 2),))
        self.assertEqual(row["column"], "++")
        self.assertNotIn("FIXED", row["comments"])

    def test_floor_applies_only_on_its_area(self):
        row = self._row((("div:c2058:aye", "2025-06-17", "Voted Aye: Crime and Policing Bill Report Stage: New Clause 1", 2),), area=2)
        self.assertEqual(row["column"], "++")

    NC1_NO = ("div:c2058:no", "2025-06-17", "Voted No: Crime and Policing Bill Report Stage: New Clause 1", 2)
    NI_2021_AYE = ("div:c1022:aye", "2021-04-27", "Voted Aye: Abortion (Northern Ireland) Regulations 2021", -2)

    def test_nc1_no_and_ni_2021_aye_is_mixed_zero(self):
        # Tom Tugendhat's record: NC1 No, NC106 Aye (in-person consultation), NI 2021 Aye.
        row = self._row((self.NC1_NO, self.NI_2021_AYE,
                         ("div:c2059:aye", "2025-06-17", "Voted Aye: Crime and Policing Bill Report Stage: New Clause 106", 2)))
        self.assertEqual(row["column"], "0")
        self.assertIn("FIXED at 0 : mixed record", row["comments"])
        self.assertNotIn("CAPPED", row["comments"])

    def test_mixed_rule_needs_both_votes(self):
        self.assertEqual(self._row((self.NC1_NO,))["column"], "++")
        self.assertEqual(self._row((self.NI_2021_AYE,))["column"], "--")

    def test_mixed_rule_applies_only_on_its_area(self):
        # Off its area the floor never fires (the votes there are a mixed
        # record, so the stance.mixed_record rule places them instead).
        self.assertNotEqual(self._row((self.NC1_NO, self.NI_2021_AYE), area=2)["column"], "--")

    # Chris, 15 Nov 2026: a vote for the NI regulations is "a - or mixed":
    # at most 0, and a member already counting to - stays -.
    GOOD = (("div:c9101:no", "2023-01-01", "Voted No: Something on abortion", 2),
            ("div:c9102:no", "2023-02-01", "Voted No: Something else on abortion", 2),
            ("div:c9103:no", "2023-03-01", "Voted No: A third abortion vote", 2))

    def test_ni_regulations_aye_brings_a_good_record_down_to_zero(self):
        row = self._row(self.GOOD + (("div:c1324:aye", "2022-06-15",
                                      "Voted Aye: Abortion (Northern Ireland) Regulations 2022", -1),))
        self.assertEqual(row["column"], "0")
        self.assertIn("AT MOST 0 : voted for the Northern Ireland abortion regulations", row["comments"])

    def test_ni_regulations_aye_never_lifts_a_minus(self):
        bad = (("div:c9104:aye", "2023-01-01", "Voted Aye: A bad abortion vote", -2),
               ("div:c9105:aye", "2023-02-01", "Voted Aye: Another bad abortion vote", -2))
        row = self._row(bad + self.GOOD[:1] + (("div:c798:aye", "2020-06-17",
                                                "Voted Aye: Abortion (Northern Ireland) (No. 2) Regulations 2020", -1),))
        self.assertEqual(row["column"], "-")

    def test_lords_vote_against_blocking_counts_like_an_aye(self):
        row = self._row(self.GOOD + (("div:l2517:no", "2021-06-09",
                                      "Voted No: Abortion (Northern Ireland) Regulations 2021", -1),))
        self.assertEqual(row["column"], "0")


class OverrideScopeTests(unittest.TestCase):
    """15 Nov 2026: Lords motions to block the NI abortion regulations carry
    the instrument's own title; their Aye is OUR side, not a vote for it."""

    def _cfg(self):
        return stance.load_overrides(os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "config", "stance_overrides.yaml"))

    def _scored(self, ref, title):
        for rule in self._cfg()["overrides"]:
            d = ref.rsplit(":", 1)[1]
            if d in rule and stance._rule_matches(rule, title, ref):
                return rule[d]
        return None

    def test_commons_approval_aye_is_negative(self):
        self.assertEqual(self._scored("div:c1022:aye", "Abortion (Northern Ireland) Regulations 2021"), -1)

    def test_lords_blocking_motion_aye_is_our_side(self):
        self.assertEqual(self._scored("div:l2517:aye", "Abortion (Northern Ireland) Regulations 2021"), 2)
        self.assertEqual(self._scored("div:l2517:no", "Abortion (Northern Ireland) Regulations 2021"), -2)

    def test_an_unlisted_division_with_the_title_is_left_to_the_classifier(self):
        self.assertIsNone(self._scored("div:c9999:aye", "Abortion (Northern Ireland) Regulations 2030"))


class ExcludedAreaTests(unittest.TestCase):
    def test_excluded_areas_parsed_from_config(self):
        cfg = stance.load_overrides(os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "config", "stance_overrides.yaml"))
        # Migration is collated but never a 5CA sheet (Christopher, 2026-08-05).
        self.assertIn(11, cfg["excluded_from_5ca"])

    def test_missing_key_defaults_empty(self):
        self.assertEqual(stance.load_overrides("/nonexistent")["excluded_from_5ca"], [])


class WeeklyScoringPassTests(unittest.TestCase):
    """The weekly pass must be cost-bounded and never silently truncate."""

    def setUp(self):
        self.conn = fresh_conn()
        member(self.conn, 1, "Some MP")
        for n in range(50):
            intel.record_event(self.conn, 1, "2026-08-01", "pq",
                               "pq:{0}".format(n), "Question {0}".format(n), areas=[11])

    def _fake_transport(self, payload, api_key):
        body = json.loads(payload["messages"][0]["content"])
        return {"content": [{"text": json.dumps(
            [{"ref": row["ref"], "stance": 0, "why": "neutral"} for row in body])}]}

    def test_cap_defers_the_remainder_and_reports_it(self):
        with unittest.mock.patch.object(stance, "_default_transport", self._fake_transport):
            stats = stance.score_pending(self.conn, "/nonexistent", "key",
                                         "2026-08-05", max_refs=20)
        self.assertEqual(stats["scored"], 20)
        self.assertEqual(stats["deferred"], 30)
        self.assertEqual(len(stance.unscored_refs(self.conn)), 30)

    def test_second_run_picks_up_the_deferred_refs(self):
        with unittest.mock.patch.object(stance, "_default_transport", self._fake_transport):
            stance.score_pending(self.conn, "/nonexistent", "key", "2026-08-05", max_refs=20)
            stats = stance.score_pending(self.conn, "/nonexistent", "key", "2026-08-05")
        self.assertEqual(stats["scored"], 30)
        self.assertEqual(stance.unscored_refs(self.conn), [])

    def test_failed_batch_keeps_earlier_batches(self):
        calls = {"n": 0}

        def flaky(payload, api_key):
            calls["n"] += 1
            if calls["n"] == 2:
                raise RuntimeError("HTTP 400: credit balance is too low")
            return self._fake_transport(payload, api_key)

        with unittest.mock.patch.object(stance, "_default_transport", flaky):
            stats = stance.score_pending(self.conn, "/nonexistent", "key", "2026-08-05")
        self.assertEqual(stats["failed_batches"], 1)
        self.assertEqual(stats["scored"], 30)          # 20 lost, the rest banked
        self.assertEqual(len(stance.unscored_refs(self.conn)), 20)


class EditorialOverrideTests(unittest.TestCase):
    """Christopher, 2026-08-04: the org's judgement on named bills outranks
    the classifier; Border Security Bill votes carry no enforcement weight."""

    CFG = {"overrides": [
        {"match": "Illegal Migration Bill",
         "when_any": ["motion to disagree", "Second Reading"],
         "unless_any": ["amendment to second reading"],
         "aye": 2, "no": -2,
         "why_aye": "Backed the deterrence framework",
         "why_no": "Voted against enforcement"},
        {"match": "Border Security, Asylum and Immigration Bill",
         "aye": 0, "no": 0,
         "why_aye": "No enforcement weight", "why_no": "No enforcement weight"},
    ], "free_vote_titles": ["Terminally Ill Adults (End of Life) Bill"]}

    def setUp(self):
        self.conn = fresh_conn()
        member(self.conn, 1, "Swing MP", party="Lab")

    def seed_vote(self, ref, line, claude_stance):
        intel.record_event(self.conn, 1, "2023-07-11", "vote", ref, line, areas=[11])
        stance.store_scores(self.conn, [stance.StanceResult(ref, claude_stance, "claude why")], "d")

    def test_against_enforcement_scores_badly_regardless_of_claude(self):
        self.seed_vote("div:c100:no",
                       "Voted No: Illegal Migration Bill: motion to disagree with Lords Amendment 9",
                       0)  # classifier called it procedural
        stance.apply_overrides(self.conn, self.CFG, "2026-08-04")
        row = self.conn.execute("SELECT stance, why, model FROM stance").fetchone()
        self.assertEqual((row["stance"], row["model"]), (-2, "override"))
        self.assertIn("against enforcement", row["why"])

    def test_border_security_bill_zeroed_never_offsets(self):
        self.seed_vote("div:c100:no", "Voted No: Illegal Migration Bill: motion to disagree with Lords Amendment 9", 0)
        self.seed_vote("div:c200:aye", "Voted Aye: Border Security, Asylum and Immigration Bill: Third Reading", 2)
        stance.apply_overrides(self.conn, self.CFG, "2026-08-04")
        rows = stance.suggest_rows(self.conn, 11, overrides_cfg=self.CFG)
        self.assertEqual(rows[0]["column"], "--")     # the anti-enforcement record dominates
        self.assertFalse(rows[0]["conflict"])         # BSB aye no longer manufactures a conflict

    def test_wrecking_amendment_excluded_from_override(self):
        self.seed_vote("div:c300:aye",
                       "Voted Aye: Illegal Migration Bill amendment to second reading", -1)
        stance.apply_overrides(self.conn, self.CFG, "2026-08-04")
        row = self.conn.execute("SELECT stance, model FROM stance").fetchone()
        self.assertEqual((row["stance"], row["model"]), (-1, stance.STANCE_MODEL))

    def test_free_vote_noted_in_comments_and_preferred(self):
        self.seed_vote("div:c400:no",
                       "Voted No: Terminally Ill Adults (End of Life) Bill: Third Reading", 2)
        rows = stance.suggest_rows(self.conn, 11, overrides_cfg=self.CFG)
        self.assertIn("; free vote]", rows[0]["comments"])

    def test_lords_whip_flag_noted(self):
        stance.ensure_whip_table(self.conn)
        self.conn.execute("INSERT INTO division_whip VALUES ('div:l500', 1)")
        self.seed_vote("div:l500:aye", "Voted Aye: Some Lords Division", 1)
        rows = stance.suggest_rows(self.conn, 11, overrides_cfg=self.CFG)
        self.assertIn("; whipped]", rows[0]["comments"])


class FullRosterTests(unittest.TestCase):
    """Christopher, 2026-08-04: the 5CA sheet covers all sitting MPs."""

    def setUp(self):
        self.conn = fresh_conn()
        member(self.conn, 1, "Active MP")
        member(self.conn, 2, "Quiet MP")
        member(self.conn, 3, "Active Peer", house="Lords", seat="Life peer")
        self.conn.execute("UPDATE members SET current_mp = 1 WHERE id IN (1, 2)")
        for mid in (1, 3):
            intel.record_event(self.conn, mid, "2026-07-01", "pq",
                               "pq:{0}".format(mid), "Q", areas=[11])
            stance.store_scores(self.conn,
                                [stance.StanceResult("pq:{0}".format(mid), 1, "w")],
                                "2026-08-04")

    def test_every_sitting_mp_gets_a_row_peers_excluded(self):
        rows = {r["decision_maker"].split(" (")[0]: r
                for r in stance.suggest_rows(self.conn, 11, full_roster=True)}
        self.assertEqual(set(rows), {"Active MP", "Quiet MP"})
        self.assertEqual(rows["Active MP"]["column"], "+")
        self.assertEqual(rows["Quiet MP"]["column"], "0")
        self.assertIn("No recorded activity", rows["Quiet MP"]["comments"])

    def test_active_only_mode_still_includes_peers(self):
        names = {r["decision_maker"].split(" (")[0]
                 for r in stance.suggest_rows(self.conn, 11)}
        self.assertEqual(names, {"Active MP", "Active Peer"})


class LordsRosterTests(unittest.TestCase):
    def test_full_roster_selects_by_house(self):
        conn = fresh_conn()
        member(conn, 1, "Sitting MP")
        member(conn, 2, "Sitting Peer", house="Lords", seat="Life peer")
        conn.execute("UPDATE members SET current_mp=1 WHERE id=1")
        conn.execute("UPDATE members SET current_peer=1 WHERE id=2")
        intel.record_event(conn, 1, "2026-07-01", "pq", "pq:1", "Q", areas=[11])
        intel.record_event(conn, 2, "2026-07-01", "pq", "pq:2", "Q", areas=[11])
        commons = stance.suggest_rows(conn, 11, full_roster=True)
        lords = stance.suggest_rows(conn, 11, full_roster=True, house="Lords")
        self.assertEqual([r["member_id"] for r in commons], [1])
        self.assertEqual([r["member_id"] for r in lords], [2])
        self.assertEqual(lords[0]["house"], "Lords")


class ConfidenceTests(unittest.TestCase):
    """suggest_confidence encodes the evidence philosophy; each rule pinned."""

    def tier(self, **kw):
        args = {"column": "+", "decided_kind": "vote", "decided_whip": None,
                "n_events": 5, "n_directional": 3, "conflict": False,
                "n_minority": 0}
        args.update(kw)
        return stance.suggest_confidence(**args)

    def test_no_evidence_has_no_marker(self):
        self.assertEqual(self.tier(n_events=0), (None, None))

    def test_genuine_split_is_thin_regardless_of_volume(self):
        tier, why = self.tier(conflict=True, n_events=40, n_directional=20,
                              n_minority=8)
        self.assertEqual(tier, "thin")
        self.assertIn("split", why)

    def test_blemish_under_ten_percent_keeps_tier_but_says_so(self):
        # Danny Kruger: 134 with-us, 6 misread committee speeches (4%).
        tier, why = self.tier(conflict=True, decided_whip="free vote",
                              n_events=173, n_directional=140, n_minority=6)
        self.assertEqual(tier, "strong")
        self.assertIn("6 contrary items", why)

    def test_ten_to_twentyfive_percent_contrary_downgrades_one_tier(self):
        tier, why = self.tier(conflict=True, decided_whip="free vote",
                              n_events=30, n_directional=20, n_minority=3)
        self.assertEqual(tier, "moderate")
        self.assertIn("contrary", why)

    def test_free_vote_is_strong_even_alone(self):
        # Two Terminally Ill Adults (End of Life) Bill free votes say more
        # than twenty whipped ones: volume rules do not apply.
        tier, why = self.tier(decided_whip="free vote", n_events=2,
                              n_directional=2)
        self.assertEqual(tier, "strong")
        self.assertIn("free vote", why)

    def test_whipped_vote_without_corroboration_caps_at_moderate(self):
        tier, why = self.tier(decided_whip="whipped", n_directional=1)
        self.assertEqual(tier, "moderate")
        self.assertIn("whipped", why)

    def test_corroborated_vote_is_strong(self):
        tier, _ = self.tier(n_directional=4)
        self.assertEqual(tier, "strong")

    def test_two_items_are_thin_unless_free_vote(self):
        self.assertEqual(self.tier(n_events=2, n_directional=2)[0], "thin")

    def test_neutral_scales_with_volume(self):
        self.assertEqual(self.tier(column="0", n_events=10, n_directional=0)[0],
                         "moderate")
        self.assertEqual(self.tier(column="0", n_events=3, n_directional=0)[0],
                         "thin")

    def test_speeches_never_reach_strong(self):
        tier, _ = self.tier(decided_kind="debate", n_events=30, n_directional=15)
        self.assertEqual(tier, "moderate")

    def test_questions_only_are_thin(self):
        self.assertEqual(self.tier(decided_kind="pq", n_events=8,
                                   n_directional=3)[0], "thin")


if __name__ == "__main__":
    unittest.main()


class SkipHiddenTests(unittest.TestCase):
    """A backfill scores the displayable ground first; migration-only refs render
    nowhere and are a separate spend (2026-09-08)."""

    def test_skip_hidden_drops_refs_whose_only_areas_are_hidden(self):
        import sqlite3
        from src import db, intel
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row                    # as db.connect does; the filter reads columns by name
        conn = db.init_db(conn)
        intel.record_event(conn, 1, "2019-07-09", "debate", "hansard:A", "Spoke: A", areas=[1])
        intel.record_event(conn, 2, "2019-07-09", "debate", "hansard:B", "Spoke: B", areas=[11])
        intel.record_event(conn, 3, "2019-07-09", "debate", "hansard:C", "Spoke: C", areas=[7, 11])
        self.assertEqual(sorted(r["ref"] for r in stance.unscored_refs(conn)), ["hansard:A", "hansard:B", "hansard:C"])
        self.assertEqual(sorted(r["ref"] for r in stance.unscored_refs(conn, skip_hidden=True)), ["hansard:A", "hansard:C"])


class MixedRecordTests(unittest.TestCase):
    """Chris, 28 October and 13 November 2026: a mixed voting record is + or -
    by the majority of votes (13 November: "A compilation of votes should
    determine the score not just the most recent"), or 0 when the votes split
    evenly; ++ and -- only
    for members whose every vote went one way."""

    def test_not_mixed(self):
        self.assertIsNone(stance.mixed_record([(2, "2026-01-01"), (1, "2026-02-01"), (0, "2026-03-01")]))

    def test_majority_of_votes_gives_direction_not_the_latest(self):
        col, decider, w, a = stance.mixed_record([(2, "2024-01-01"), (2, "2025-01-01"), (-2, "2026-01-01")])
        self.assertEqual((col, decider[1], w, a), ("+", "2025-01-01", 2, 1))
        col, *_ = stance.mixed_record([(-2, "2024-01-01"), (-2, "2025-01-01"), (2, "2026-01-01")])
        self.assertEqual(col, "-")
        # Chris's example: a decriminalisation vote and a pro-abortion vote
        # outweigh one vote against buffer zones, so the member is not "+"
        # (and the floor then fixes them at --).
        col, *_ = stance.mixed_record([(-2, "2024-06-17"), (-2, "2023-03-07"), (2, "2025-11-01")])
        self.assertEqual(col, "-")

    def test_even_split_is_zero(self):
        self.assertEqual(stance.mixed_record([(2, "2024-01-01"), (-2, "2026-01-01")])[0], "0")

    def test_place_mixed_counts_only_votes(self):
        scored = [(2, "2026-01-01", "a", "vote"), (-2, "2026-02-01", "b", "debate")]
        self.assertEqual(stance.place_mixed("++", scored[0], scored), ("++", scored[0], None))
        scored.append((-1, "2026-03-01", "c", "automatic"))
        col, best, note = stance.place_mixed("++", scored[0], scored)
        self.assertEqual(col, "0")
        self.assertIs(best, scored[0])
        self.assertIn("split evenly", note)

    def test_uk_sheet_caps_a_mixed_record(self):
        import sqlite3
        from src import db, members
        conn = db.init_db(sqlite3.connect(":memory:"))
        conn.row_factory = sqlite3.Row
        members.cache_put(conn, members.Member(id=1, name="Mixed MP", party="X", seat="S", house="Commons", since="2010-05-06"))
        conn.execute("UPDATE members SET current_mp = 1")
        stance.ensure_table(conn)
        for ref, date, sc in (("div:c1:aye", "2013-05-21", -2), ("div:c2:no", "2020-01-01", 2),
                              ("div:c3:no", "2022-01-01", 2)):
            conn.execute("INSERT INTO mp_events (member_id, date, kind, ref, line, areas) "
                         "VALUES (1, ?, 'vote', ?, 'Voted', '[9]')", (date, ref))
            conn.execute("INSERT INTO stance (ref, stance, why, model, scored_at) VALUES (?, ?, 'w', 'm', '2026-09-12')", (ref, sc))
        conn.commit()
        row = stance.suggest_rows(conn, 9, full_roster=True, overrides_cfg={}, house="Commons")[0]
        self.assertEqual(row["column"], "+")
        self.assertIn("MIXED RECORD: 2 votes with us, 1 against", row["comments"])
        self.assertEqual(row["decided_ref"], "div:c3:no")


class ChampionTests(unittest.TestCase):
    """Chris, 14 November 2026: ++ is a champion (speaks out, holds office);
    every vote with us alone is +. -- is unchanged."""

    def ev(self, kind, value):
        return {"kind": kind, "stance": value}

    def test_votes_only_is_plus(self):
        evs = [self.ev("vote", 2), self.ev("vote", 2), self.ev("edm-signed", 2)]
        col, note = stance.champion_test(2, evs, 2)
        self.assertEqual(col, 1)
        self.assertIn("NOT A CHAMPION", note)
        # -- is never touched (Chris: "champion rule for ++ only")
        self.assertEqual(stance.champion_test(-2, [self.ev("vote", -2)], 1), (-2, None))

    def test_three_own_acts_keep_plus_plus(self):
        evs = [self.ev("vote", 2), self.ev("debate", 2), self.ev("pq", 1), self.ev("edm", 2)]
        self.assertEqual(stance.champion_test(2, evs, 2), (2, None))
        # acts on the other side do not count
        evs[1] = self.ev("debate", -1)
        self.assertEqual(stance.champion_test(2, evs, 2)[0], 1)

    def test_appg_office_on_that_side_keeps_plus_plus(self):
        evs = [self.ev("vote", 2)]
        self.assertEqual(stance.champion_test(2, evs, 2, {(2, 1)}), (2, None))
        self.assertEqual(stance.champion_test(2, evs, 2, {(2, -1)})[0], 1)

    def test_single_plus_untouched(self):
        self.assertEqual(stance.champion_test(1, [], 1), (1, None))
        self.assertEqual(stance.champion_test(0, [], 1), (0, None))

    def test_appg_offices_reads_latest_register(self):
        import sqlite3
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE appg_officers (edition, slug, member_id)")
        conn.executemany("INSERT INTO appg_officers VALUES (?,?,?)", [
            ("2026-01-01", "pro-life", 7), ("2026-06-29", "dying-well", 8),
            ("2026-06-29", "humanist", 9), ("2026-06-29", "choice-at-the-end-of-life", 10)])
        self.assertEqual(stance.appg_offices(conn), {8: {(2, 1)}, 10: {(2, -1)}})


class CountryChampionTests(unittest.TestCase):
    """The same test on every country sheet (Chris, 14 November 2026: "apply
    5ca logic for all countries, apply everywhere")."""

    def setUp(self):
        self._was = stance.CHAMPIONS_ON
        stance.CHAMPIONS_ON = True

    def tearDown(self):
        stance.CHAMPIONS_ON = self._was

    def test_tuples_and_dicts(self):
        votes = [(2, "2026-01-01", "a", "vote"), (2, "2026-02-01", "b", "automatic")]
        col, note = stance.champion_cap("++", votes)
        self.assertEqual(col, "+")
        self.assertIn("NOT A CHAMPION", note)
        own = votes + [(1, "d", "s", "speech"), (2, "d", "q", "question"), (1, "d", "b", "sponsored")]
        self.assertEqual(stance.champion_cap("++", own), ("++", None))
        dicts = [{"value": 2, "kind": "speech"}] * 3
        self.assertEqual(stance.champion_cap("++", dicts, kinds=("speech",)), ("++", None))
        self.assertEqual(stance.champion_cap("++", dicts, kinds=("question",))[0], "+")

    def test_other_columns_untouched(self):
        for col in ("+", "0", "-", "--"):
            self.assertEqual(stance.champion_cap(col, []), (col, None))

    def test_signatures_and_against_acts_do_not_count(self):
        items = [(2, "d", "x", "motion-signed"), (2, "d", "x", "edm-signed"),
                 (-2, "d", "x", "speech"), (2, "d", "x", "cosponsored")] * 2
        self.assertEqual(stance.champion_cap("++", items)[0], "+")

    def test_country_rows_pass_through_the_test(self):
        from src import stance_pass as sp
        row = {"column": "++", "comments": []}
        out = sp._champion(row, [(2, "2026-01-01", "v", "vote")], [])
        self.assertEqual(out["column"], "+")
        self.assertTrue(out["comments"][0].startswith("NOT A CHAMPION"))


class OpponentTagTests(unittest.TestCase):
    """Chris, 14 November 2026: leading opponent tags, columns unchanged."""

    def setUp(self):
        self._was = stance.CHAMPIONS_ON
        stance.CHAMPIONS_ON = True

    def tearDown(self):
        stance.CHAMPIONS_ON = self._was

    def test_three_acts_against_tag_a_minus(self):
        items = [(-2, "d", "v", "vote")] + [(-1, "d", "s", "speech")] * 3
        note = stance.opponent_tag("--", items)
        self.assertTrue(note.startswith("LEADING OPPONENT: 3 of their own"))
        self.assertIsNotNone(stance.opponent_tag("-", items))

    def test_votes_only_or_plus_columns_untagged(self):
        self.assertIsNone(stance.opponent_tag("--", [(-2, "d", "v", "vote")] * 5))
        self.assertIsNone(stance.opponent_tag("+", [(-1, "d", "s", "speech")] * 5))

    def test_office_tags(self):
        self.assertIn("APPG", stance.opponent_tag("--", [], office=True))

    def test_country_rows_get_the_tag_and_keep_the_column(self):
        from src import stance_pass as sp
        row = {"column": "--", "comments": []}
        out = sp._champion(row, [(-2, "d", "v", "vote")], [(-1, "d", "s", "speech")] * 3)
        self.assertEqual(out["column"], "--")
        self.assertTrue(out["comments"][0].startswith("LEADING OPPONENT"))


class RowItemTests(unittest.TestCase):
    def test_sqlite_rows_are_read_by_name(self):
        import sqlite3
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT 9 AS member_id, -1 AS stance, 'debate' AS kind "
                            "UNION ALL SELECT 9, -2, 'pq' UNION ALL SELECT 9, -1, 'edm'").fetchall()
        was = stance.CHAMPIONS_ON
        stance.CHAMPIONS_ON = True
        try:
            self.assertIsNotNone(stance.opponent_tag("--", rows, stance.CHAMPION_ACT_KINDS))
        finally:
            stance.CHAMPIONS_ON = was


class ShiftTests(unittest.TestCase):
    """Chris, 14 November 2026: flag signs of changing position, keep the weighting."""

    def test_latest_against_the_record_is_flagged(self):
        note = stance.shift_note([(-2, "2020-01-01"), (-2, "2022-01-01"), (2, "2026-01-01")])
        self.assertTrue(note.startswith("SHIFTING? their most recent vote (2026-01-01) went with us"))
        self.assertIn("2 of 2 earlier votes against", note)
        self.assertIn("against us", stance.shift_note([(2, "2020"), (2, "2021"), (-2, "2026")]))

    def test_no_flag_when_latest_agrees_or_record_is_even(self):
        self.assertIsNone(stance.shift_note([(2, "2020"), (-2, "2021"), (2, "2026")]))
        self.assertIsNone(stance.shift_note([(2, "2026")]))

    def test_votes_of_reads_every_shape(self):
        items = [(2, "2020", "a", "vote"), (1, "2021", "b", "speech"), {"value": -1, "date": "2022", "kind": "automatic"}]
        self.assertEqual(stance._votes_of(items), [(2, "2020"), (-1, "2022")])


class AbsenceTests(unittest.TestCase):
    """Chris, 14 November 2026: an absence adds a flag, the column stays."""

    def test_flags_a_serving_member_with_no_vote(self):
        import sqlite3
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE member_service (member_id, started, ended, seat)")
        conn.executemany("INSERT INTO member_service VALUES (?,?,?,?)",
                         [(1, "2024-07-04", None, "A"), (2, "2024-07-04", None, "B"),
                          (3, "2026-01-01", None, "C")])
        ev = lambda ref, stance_, date: {"kind": "vote", "ref": ref, "stance": stance_, "date": date,
                                         "line": "Voted Aye: Bill X: Third Reading"}
        events = {1: [ev("div:c9:aye", 2, "2025-06-20")], 2: []}
        notes = stance.absence_notes(conn, events, [1, 2, 3], min_turnout=1)
        self.assertEqual(stance.absence_notes(conn, events, [1, 2, 3], min_turnout=2), {})
        self.assertNotIn(1, notes)
        self.assertEqual(notes[2], "ABSENT: cast no vote on Bill X: Third Reading (2025-06-20)")
        self.assertNotIn(3, notes)      # not yet an MP on the day


class PartyLineTests(unittest.TestCase):
    """Chris, 14 November 2026: + or - from a party that plainly and
    repeatedly whips the issue, for members with no votes of their own."""

    def _conn(self, parties):
        import sqlite3
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE member_party (member_id, party, started, ended)")
        conn.execute("CREATE TABLE members (id, party)")
        conn.executemany("INSERT INTO members VALUES (?,?)", parties.items())
        return conn

    def _events(self, divisions, votes):
        """votes: {member_id: [stance per division]} (None = no vote)."""
        out = {}
        for mid, stances in votes.items():
            out[mid] = [{"kind": "vote", "ref": "div:c%d:aye" % d, "stance": st,
                         "date": "2025-0%d-01" % (i + 1), "line": "Voted Aye: Bill %d" % d}
                        for i, (d, st) in enumerate(zip(divisions, stances)) if st is not None]
        return out

    def test_three_cohesive_divisions_make_a_line(self):
        parties = {i: "Labour" for i in range(12)}
        parties.update({100 + i: "Conservative" for i in range(12)})
        conn = self._conn(parties)
        votes = {i: [-1, -1, -1] for i in range(12)}
        votes.update({100 + i: [1, 1, 1 if i else -1] for i in range(12)})
        lines = stance.party_lines(conn, self._events([1, 2, 3], votes))
        self.assertEqual(lines["Labour"][0], -1)
        self.assertIn("against us on 3 of its 3 divisions", lines["Labour"][1])
        # 11 of 12 on the third is under 95%: a split, and two is not repeated
        self.assertNotIn("Conservative", lines)

    def test_two_divisions_are_not_repeated(self):
        conn = self._conn({i: "Labour" for i in range(12)})
        lines = stance.party_lines(conn, self._events([1, 2], {i: [-1, -1] for i in range(12)}))
        self.assertEqual(lines, {})

    def test_free_votes_and_whipping_both_ways_never_count(self):
        conn = self._conn({i: "Labour" for i in range(12)})
        ev = self._events([1, 2, 3, 4], {i: [-1, -1, -1, 1] for i in range(12)})
        self.assertEqual(stance.party_lines(conn, ev), {})          # whipped both ways
        for evs in ev.values():
            evs[-1]["line"] = "Voted Aye: Abortion Bill"
        self.assertEqual(stance.party_lines(conn, ev, free_titles=["Abortion"])["Labour"][0], -1)

    def test_party_at_the_date_of_the_vote(self):
        conn = self._conn({i: "Independent" for i in range(12)})
        conn.executemany("INSERT INTO member_party VALUES (?,?,?,?)",
                         [(i, "Labour (Co-op)", "2024-07-04", None) for i in range(12)])
        lines = stance.party_lines(conn, self._events([1, 2, 3], {i: [1, 1, 1] for i in range(12)}))
        self.assertEqual(list(lines), ["Labour"])
        self.assertEqual(lines["Labour"][0], 1)

    def test_the_real_config_leaves_conscience_issues_out(self):
        import os
        cfg = stance.load_overrides(os.path.join(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))), "config", "stance_overrides.yaml"))
        self.assertEqual(cfg["party_line"]["min_divisions"], 3)
        self.assertTrue({1, 2}.issubset(set(cfg["party_line"]["exclude_areas"])))


class LoaderTests(unittest.TestCase):
    def test_the_real_config_switches_the_champion_test_on(self):
        import os
        cfg = stance.load_overrides(os.path.join(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))), "config", "stance_overrides.yaml"))
        self.assertEqual(cfg["champions"], {"min_acts": 3})
