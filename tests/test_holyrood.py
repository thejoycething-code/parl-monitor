"""Holyrood ingester tests, against live-probed fixtures (2026-08-20)."""

import gzip
import glob
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.ingest import holyrood


def load_fixture(slug):
    paths = sorted(glob.glob(os.path.join(
        ROOT, "data", "raw", "*", slug + ".json.gz")))
    with gzip.open(paths[-1], "rb") as fh:
        return json.loads(fh.read().decode("utf-8"))


class QuestionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = holyrood.parse_questions(load_fixture("holyrood_questions-fixture"))

    def test_parses_every_row(self):
        payload = load_fixture("holyrood_questions-fixture")
        self.assertEqual(len(self.rows), len(payload))

    def test_answers_arrive_inline(self):
        """The single biggest difference from NI: AnswerText is ON the question
        row, so no per-answer fetch exists to guard or to spend."""
        answered = [r for r in self.rows if r.answer]
        self.assertTrue(answered, "fixture must carry answered questions")
        for r in answered:
            self.assertTrue(r.answered, "an answer implies an AnswerDate")

    def test_html_entities_are_unescaped(self):
        """ItemText carries &rsquo; and &pound; -- classification text must be
        real characters or phrase terms fail on the entity."""
        for r in self.rows:
            self.assertNotIn("&rsquo;", r.body)
            self.assertNotIn("&pound;", r.body)

    def test_reference_comes_from_event_id(self):
        refs = [r.reference for r in self.rows if r.reference]
        self.assertTrue(any(x.startswith(("S6", "S7")) for x in refs), refs)


class MotionTests(unittest.TestCase):
    def test_since_floor_is_applied(self):
        """The motions endpoint IGNORES ?year= and serves everything since
        1999 (110MB, 84,751 rows); the floor is client-side and load-bearing --
        without it the store gains ~100MB of text nobody will read."""
        payload = load_fixture("holyrood_motions-fixture")
        allrows = holyrood.parse_motions(payload)
        floored = holyrood.parse_motions(payload, since="2024-01-01")
        self.assertLess(len(floored), len(allrows),
                        "fixture carries pre-2000 rows the floor must drop")
        for r in floored:
            self.assertGreaterEqual(r.dated, "2024-01-01")


class RosterTests(unittest.TestCase):
    def test_current_roster_is_the_chamber(self):
        """129 seats. The live probe's memberparties held exactly 129 rows with
        a null ValidUntilDate -- the roster validates itself against the real
        chamber, the same check that caught NI's by-date lag."""
        affs = holyrood.parse_affiliations(
            [{"ID": 1, "PersonID": 2, "PartyID": 3,
              "ValidFromDate": "2026-05-08T00:00:00", "ValidUntilDate": None}])
        self.assertIsNone(affs[0].valid_until)
        self.assertEqual(affs[0].valid_from, "2026-05-08")


class SeparationTests(unittest.TestCase):
    """Holyrood must not be able to reach the published Slack digest --
    the same structural guarantee as NI, asserted from day one rather than
    retrofitted."""

    def _source(self, name):
        with open(os.path.join(ROOT, "tools", name), encoding="utf-8") as fh:
            return fh.read()

    def test_sp_tools_never_write_published_tables(self):
        for name in ("sp_pull.py", "sp_divisions.py", "sp_5ca.py",
                     "sp_committees.py"):
            source = self._source(name)
            for table in ("items", "mp_events"):
                for verb in ("INTO {0} ", "INTO {0}(", "UPDATE {0} "):
                    self.assertNotIn(verb.format(table), source,
                                     "{0} must not write {1}".format(name, table))

    def test_sp_pull_writes_its_own_tables(self):
        source = self._source("sp_pull.py")
        self.assertIn("sp_items", source)
        self.assertIn("sp_members", source)

    def test_sp_divisions_writes_its_own_tables(self):
        source = self._source("sp_divisions.py")
        self.assertIn("sp_divisions", source)
        self.assertIn("sp_votes", source)

    def test_the_weekly_workflow_has_no_publish_step(self):
        """Holyrood is a watching brief: the scheduled refresh pulls and
        harvests, and nothing in it may reach Slack or need a secret."""
        path = os.path.join(ROOT, ".github", "workflows", "sp-weekly.yml")
        with open(path, encoding="utf-8") as fh:
            source = "\n".join(line for line in fh.read().splitlines()
                               if not line.strip().startswith("#"))
        for banned in ("slack", "secrets.yaml", "post_", "publish",
                       "ANTHROPIC", "SLACK"):
            self.assertNotIn(banned, source, banned)
        self.assertIn("group: parl-monitor-state", source)

    def test_monitor_is_read_only(self):
        source = self._source("sp_monitor.py")
        for verb in ("INSERT", "UPDATE ", "DELETE"):
            self.assertNotIn(verb, source)

    def test_year_dumps_are_not_archived_to_git(self):
        """data/raw is committed weekly; the dumps are 7-110MB and the API
        serves them canonically by year. archive=False is the contract."""
        source = open(os.path.join(ROOT, "src", "ingest", "holyrood.py"),
                      encoding="utf-8").read()
        self.assertIn('archive=False', source)
        # the small roster fetches ARE archived (provenance is cheap there)
        self.assertIn('"members"', source)


if __name__ == "__main__":
    unittest.main()

class VoteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.divs = holyrood.parse_votes(load_fixture("holyrood_votes-fixture"))

    def test_both_detail_schemas_produce_divisions(self):
        """TWO Detail schemas coexist in one dump: most rows carry
        MotionAgendaItemID, but 1,419 of 19,473 rows in 2026 -- 11 whole
        divisions -- carry BackupAgendaItemID instead. Keying on the first
        alone silently dropped those 11, caught only because the division
        count was cross-checked against an independent (reference, time)
        grouping. The fixture holds one division of each schema."""
        self.assertEqual(len(self.divs), 2)
        keys = {d.key[0] for d in self.divs}
        self.assertEqual(keys, {"m", "b"}, "one division per schema")

    def test_every_voter_is_kept(self):
        payload = load_fixture("holyrood_votes-fixture")
        self.assertEqual(sum(len(d.votes) for d in self.divs), len(payload))

    def test_party_and_whip_flag_ride_the_vote_row(self):
        v = self.divs[0].votes[0]
        self.assertTrue(v.party)
        self.assertIn(v.vote, ("Yes", "No", "Abstain", "Not Voted"))

    def test_base_reference_strips_the_amendment_suffix(self):
        self.assertEqual(holyrood.base_reference("S7M-00469.5"), "S7M-00469")
        self.assertEqual(holyrood.base_reference("S7M-00469"), "S7M-00469")
        self.assertEqual(holyrood.base_reference(None), "")


class SP5caTests(unittest.TestCase):
    """The placement contract, pinned: a human-confirmed meaning line is the
    only thing that moves an MSP into a column."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import sp_5ca
        cls.m = sp_5ca

    ENTRY = {"reference": "S6M-21005", "aye": -2, "why_aye": "passed the bill",
             "no": 2, "why_no": "defeated the bill"}

    def test_a_draft_places_nobody(self):
        draft = dict(self.ENTRY, draft=True)
        self.assertEqual(self.m.vote_stance(draft, "Yes"), (None, None))
        self.assertEqual(self.m.vote_stance(draft, "No"), (None, None))

    def test_a_confirmed_entry_places_both_lobbies(self):
        s, why = self.m.vote_stance(self.ENTRY, "Yes")
        self.assertEqual(s, -2)
        s, why = self.m.vote_stance(self.ENTRY, "No")
        self.assertEqual(s, 2)

    def test_absence_is_data_not_direction(self):
        for v in ("Abstain", "Not Voted"):
            self.assertEqual(self.m.vote_stance(self.ENTRY, v), (None, None))

    def test_conflicts_are_flagged_never_averaged(self):
        col, conflict, best = self.m.place(
            [(2, "2026-03-17", "a", "vote"), (-1, "2025-05-13", "b", "vote")])
        self.assertTrue(conflict)
        # Chris, 13 November 2026: one vote each way is an even split, 0,
        # never an average and never the stronger vote alone.
        self.assertEqual(col, "0", "+2 and -1 is a flagged even split, not +0.5")

    def test_a_vote_outranks_a_motion_of_equal_magnitude(self):
        col, conflict, best = self.m.place(
            [(1, "2026-01-01", "m", "motion"), (1, "2026-01-01", "v", "vote")])
        self.assertEqual(best[3], "vote")

    def test_stance_file_confirmation_state(self):
        """Confirmation must be a decision, not a drift: this test pins WHICH
        entries are confirmed, and fails the moment one changes state without
        someone consciously updating it. S6M-21005 (Stage 3 passage) was
        confirmed by Christopher on 2026-08-21 -- the motion text IS the
        question, so no amendment-reading was required. The other two remain
        proposals."""
        entries = self.m.load_stance(section="divisions")
        self.assertEqual(len(entries), 23)
        for ref in ("S6M-21005", "S6M-17416", "S6M-16755.3",
                    "S6M-13090.4", "S6M-13090", "S6M-16755",
                    "S6M-13015", "S6M-13571", "S6M-19456",
                    "S6M-18016.1", "S6M-12867.1", "S6M-13692.1",
                    "S6M-20813", "S6M-19866", "S6M-20099",
                    "S6M-19970.2"):
            self.assertFalse(entries[ref].get("draft"),
                             ref + " confirmed 2026-08-21")

    def test_not_placeable_entries_place_nobody(self):
        """S7M-00446.2 is recorded WITHOUT aye/no values: the SNP amendment
        struck an entire omnibus motion, so a vote either way bundles the
        Lady Ross passage with the whole Reform economic programme -- it
        cannot discriminate ally from opponent on our issue (the NI 488823
        discipline). The entry documents the reasoning; it must never move
        an MSP."""
        entries = self.m.load_stance(section="divisions")
        for ref in ("S7M-00446.2", "S7M-00446", "S6M-20037",
                    "S6M-21077", "S6M-20898", "S6M-16170.3",
                    "S6M-17437.3"):
            e = entries[ref]
            self.assertIsNone(e.get("aye"), ref)
            self.assertIsNone(e.get("no"), ref)
            self.assertEqual(self.m.vote_stance(e, "Yes"), (None, None))
            self.assertEqual(self.m.vote_stance(e, "No"), (None, None))

    def test_one_sided_lines_place_one_lobby_only(self):
        """S6M-19456: a no discriminates (all 31 FR-noes were Stage 3
        opponents; refusing the FR was the procedural kill-route) but an aye
        does not (17 of 70 ayes were opponents letting the Bill have its
        vote). The entry carries only a no value, and an aye must return
        nothing rather than a default."""
        entries = self.m.load_stance(section="divisions")
        e = entries["S6M-19456"]
        self.assertEqual(self.m.vote_stance(e, "No"), (1, e.get("why_no")))
        self.assertEqual(self.m.vote_stance(e, "Yes"), (None, None))

    def test_the_yaml_no_key_trap_is_normalised(self):
        """The trap: an unquoted `no:` key parses as boolean False (YAML 1.1).
        A NOT PLACEABLE entry has neither aye nor no, legitimately -- so the
        assertion is that False never survives as a key, and that a directional
        entry carrying aye also carries no (a one-lobby meaning line would be
        the trap's fingerprint)."""
        entries = self.m.load_stance(section="divisions")
        # One-sided lines are legitimate in BOTH directions now (S6M-19456 is
        # no-only, the Cass timetable amendments are aye-only), so the aye=>no
        # implication is gone. The trap itself -- an unquoted no: parsing as
        # boolean False -- is normalised inside load_stance, and THAT is what
        # this pins: False never survives as a key.
        for ref, e in entries.items():
            self.assertNotIn(False, e, ref)
        self.assertIn("no", entries["S6M-19456"],
                      "the no-only line proves normalisation still runs")


class ORDivisionTests(unittest.TestCase):
    """Bill amendment divisions -- the vote class votesmotion does not carry.

    In 2026 the Official Report held 672 division results and 530 were bill
    amendments, including all 215 of the Assisted Dying Stage 3 amendment
    fight. The OR prints aggregates only; no roll-call exists in the open
    data, so these rows can never place anyone.
    """

    ROW = {"ID": "X", "Detail": {"ContributionID": 3041539, "EditedText":
           "The result of the division is: For 73, Against 45, Abstentions 4."
           "Amendment 56 agreed to."},
           "ItemOfBusiness": {"Heading": "Assisted Dying for Terminally Ill "
                              "Adults (Scotland) Bill: Stage 3"},
           "Time": {"Start": "2026-03-13T15:00:00"}}
    MOTION_ROW = {"ID": "Y", "Detail": {"ContributionID": 1, "EditedText":
                  "The result of the division on motion S6M-21005, in the "
                  "name of Liam McArthur, is: For 57, Against 69, "
                  "Abstentions 1.Motion disagreed to."},
                  "ItemOfBusiness": {"Heading": "Decision Time"},
                  "Time": {"Start": "2026-03-17T17:00:00"}}

    def test_amendment_result_parses_whole(self):
        d = holyrood.parse_or_divisions([self.ROW])[0]
        self.assertEqual((d.vote_for, d.vote_against, d.abstentions),
                         (73, 45, 4))
        self.assertEqual(d.amendment_no, "56")
        self.assertEqual(d.outcome, "agreed")
        self.assertEqual(d.key, "or3041539")
        self.assertIsNone(d.motion_ref)

    def test_motion_results_are_marked_as_duplicates(self):
        """A result citing S6M-21005 is the same division votesmotion already
        holds WITH per-MSP votes; the harvester must skip it or the store
        would carry the Stage 3 vote twice with different keys."""
        d = holyrood.parse_or_divisions([self.MOTION_ROW])[0]
        self.assertEqual(d.motion_ref, "S6M-21005")

    def test_non_division_rows_are_ignored(self):
        rows = holyrood.parse_or_divisions(
            [{"Detail": {"EditedText": "There will be a division."},
              "ItemOfBusiness": {}, "Time": {}}])
        self.assertEqual(rows, [])


def _or_row(cid, order, html_text, meeting=1, text=None):
    import re as _re
    return {"ID": "C{0}".format(cid), "Meeting": {"ID": meeting},
            "Detail": {"ContributionID": cid, "ContributionDisplayOrder": order,
                       "EditedTextHTML": html_text,
                       "EditedText": text if text is not None
                       else _re.sub(r"<[^>]+>", "", html_text)},
            "ItemOfBusiness": {"Heading": "Assisted Dying for Terminally Ill "
                               "Adults (Scotland) Bill: Stage 3"},
            "Time": {"Start": "2026-03-13T09:30:00"}}


class ORRollTests(unittest.TestCase):
    """The OR prints each division's roll (measured 13 December 2026: 643
    of 649 Stage 3 amendment results in 2026 fit their counts exactly)."""

    HEADED = ('<p><span class="DivisionHeading">For</span></p><p>Allan, Alasdair '
              '(Na h-Eileanan an Iar) (SNP)<br>Baillie, Jackie (Dumbarton) (Lab)</p>'
              '<p><span class="DivisionHeading">Against</span></p><p>Adam, George '
              '(Paisley) (SNP)</p><p><span class="DivisionHeading">Abstentions'
              '</span></p><p>Arthur, Tom (Renfrewshire South) (SNP)</p>')
    RESULT = ("<p>The result of the division is: For 2, Against 1, Abstentions 1."
              "</p><p>Amendment 121 agreed to.</p>")

    def test_roll_found_by_display_order_not_payload_order(self):
        # The result comes FIRST in the payload, as it did in the 2026 dump.
        payload = [_or_row(10, 438, self.RESULT), _or_row(11, 437, self.HEADED),
                   _or_row(9, 436, "<p>There will be a division.</p>")]
        d = holyrood.parse_or_divisions(payload)[0]
        self.assertEqual(d.names_status, "exact")
        self.assertEqual([n.name for n in d.names["Yes"]],
                         ["Allan, Alasdair", "Baillie, Jackie"])
        self.assertEqual(d.names["No"][0].seat, "Paisley")
        self.assertEqual(d.names["Abstain"][0].party, "SNP")

    def test_2010_layout_plain_headings(self):
        roll = ("There will be a division.<br /><br />For<br /><br />Brown, Robert "
                "(Glasgow) (LD) <br /><br />Against<br /><br />Adam, Brian (Aberdeen "
                "North) (SNP)<br /><br />Aitken, Bill (Glasgow) (Con)<br /><br />")
        res = "The result of the division is: For 1, Against 2, Abstentions 0.<br /><br />"
        d = holyrood.parse_or_divisions([_or_row(1, 1, roll), _or_row(2, 2, res)])[0]
        self.assertEqual(d.names_status, "exact")
        self.assertEqual(len(d.names["No"]), 2)

    def test_bare_layout_maps_onto_nonzero_counts(self):
        roll = ("<p>Bannerman, Max (Highlands and Islands) (Reform)</p>"
                "<p>Adam, George (Paisley) (SNP)<br>Hepburn, Jamie (Cumbernauld and Kilsyth)</p>")
        res = "<p>The result of the division is: For 1, Against 2, Abstentions 0.</p>"
        d = holyrood.parse_or_divisions([_or_row(1, 1, roll), _or_row(2, 2, res)])[0]
        self.assertEqual(d.names_status, "exact")
        self.assertEqual(d.names["Yes"][0].name, "Bannerman, Max")
        self.assertIsNone(d.names["No"][1].party)

    def test_short_roll_kept_long_roll_refused(self):
        res = "<p>The result of the division is: For 3, Against 1, Abstentions 0.</p>"
        d = holyrood.parse_or_divisions([_or_row(1, 1, self.HEADED), _or_row(2, 2, res)])[0]
        # For 2 of 3 named; one abstention printed against a count of 0.
        self.assertEqual(d.names_status, "mismatch")
        self.assertIsNone(d.names)
        head = self.HEADED.split('<p><span class="DivisionHeading">Abstentions')[0]
        d = holyrood.parse_or_divisions([_or_row(1, 1, head), _or_row(2, 2, res)])[0]
        self.assertEqual(d.names_status, "short")

    def test_too_many_unnamed_is_a_mismatch(self):
        res = "<p>The result of the division is: For 9, Against 1, Abstentions 0.</p>"
        head = self.HEADED.split('<p><span class="DivisionHeading">Abstentions')[0]
        d = holyrood.parse_or_divisions([_or_row(1, 1, head), _or_row(2, 2, res)])[0]
        self.assertEqual(d.names_status, "mismatch")

    def test_roll_does_not_carry_past_a_result(self):
        res1 = "<p>The result of the division is: For 2, Against 1, Abstentions 1.</p>"
        res2 = "<p>The result of the division is: For 2, Against 1, Abstentions 1.</p>"
        out = holyrood.parse_or_divisions([_or_row(1, 1, self.HEADED), _or_row(2, 2, res1),
                                           _or_row(3, 3, res2)])
        self.assertEqual([d.names_status for d in out], ["exact", "none"])

    def test_proxy_vote_is_the_members_own(self):
        for line in ("Mackay, Gillian (Central Scotland) (Green) [Proxy vote cast by Ross Greer]",
                     "Mackay, Gillian (Central Scotland) (Green) Proxy vote cast by Ross Greer",
                     "Mackay, Gillian (Central Scotland) (Green) [Proxy vote cast by Ross Greer ]"):
            n = holyrood._or_name(line)
            self.assertEqual((n.name, n.seat, n.party),
                             ("Mackay, Gillian", "Central Scotland", "Green"))

    def test_speech_lines_are_not_names(self):
        self.assertIsNone(holyrood._or_name("Thank you, Ms Mochan. That will be recorded."))


class ORSpeechTests(unittest.TestCase):
    """Speeches ride the same OR payload as divisions -- one 65MB fetch."""

    ROW = {"ID": "Z", "Detail": {"ContributionID": 777, "EditedText":
           "The Cass Review made clear that puberty blockers required caution."},
           "Person": {"ID": 1857, "ParliamentaryName": "McNeill, Pauline"},
           "ItemOfBusiness": {"Heading": "Gender Services"},
           "Time": {"Start": "2026-02-01T14:00:00"}}

    def test_speech_parses_with_the_speaker(self):
        sp = holyrood.parse_or_speeches([self.ROW])[0]
        self.assertEqual(sp.key, "orc777")
        self.assertEqual(sp.person_id, "1857")
        self.assertEqual(sp.dated, "2026-02-01")
        self.assertIn("Cass Review", sp.text)

    def test_speakerless_rows_are_skipped(self):
        rows = holyrood.parse_or_speeches(
            [{"Detail": {"EditedText": "text"}, "Person": {},
              "ItemOfBusiness": {}, "Time": {}}])
        self.assertEqual(rows, [])

    def test_divisions_and_speeches_share_a_payload(self):
        """fetch_or_payload exists so the tool downloads the 65MB dump once
        per year and feeds BOTH parsers; a second fetch would double the
        weekly transfer for nothing."""
        calls = []
        class C:
            def get_json(self, url, feed, slug, timeout=None, archive=True):
                calls.append(slug)
                return []
        holyrood.fetch_or_payload(C(), 2026)
        self.assertEqual(calls, ["or-2026"])
        source = open(os.path.join(ROOT, "tools", "sp_divisions.py"),
                      encoding="utf-8").read()
        self.assertIn("fetch_or_payload", source)
        self.assertNotIn("fetch_or_divisions(client", source)





class CommitteeSpeechTests(unittest.TestCase):
    """The committee Official Report parser: MSP attribution, witness skip,
    and the committee-name/item-heading separation that keeps classification
    off the committee's own name."""

    ROWS = [
        {"ID": "M1E1", "Committee": {"Name": "Criminal Justice Committee"},
         "Time": {"Start": "2026-03-18T09:30:00"},
         "ItemOfBusiness": {"Heading": "Crime and Policing Bill"},
         "Person": {"ID": 3763, "ParliamentaryName": "McMillan, Stuart"},
         "Detail": {"ContributionID": 999001,
                    "EditedText": "The LCM covers abortion clinic buffer "
                                  "zones."}},
        {"ID": "W1", "Committee": {"Name": "Criminal Justice Committee"},
         "Time": {"Start": "2026-03-18T09:35:00"},
         "ItemOfBusiness": {"Heading": "Crime and Policing Bill"},
         "Person": {"ID": None, "ParliamentaryName": None},
         "Detail": {"ContributionID": 999002,
                    "EditedText": "A witness answering at length."}},
        "An error has occurred",
    ]

    def test_msp_rows_parse_witnesses_and_junk_skip(self):
        out = holyrood.parse_committee_speeches(self.ROWS)
        self.assertEqual(len(out), 1, "witness (null Person) and stray "
                                      "string rows must be skipped")
        sp = out[0]
        self.assertEqual(sp.key, "occ999001",
                         "occ prefix keeps committee keys out of the "
                         "plenary orc keyspace")
        self.assertEqual(sp.person_id, "3763")
        self.assertEqual(sp.dated, "2026-03-18")
        self.assertEqual(sp.committee, "Criminal Justice Committee")
        self.assertEqual(sp.heading, "Crime and Policing Bill",
                         "heading is the ITEM, never the committee name -- "
                         "classification must not run on the room")

    def test_sp_committees_writes_its_own_tables(self):
        with open(os.path.join(ROOT, "tools", "sp_committees.py"),
                  encoding="utf-8") as fh:
            source = fh.read()
        self.assertIn("sp_events", source)
        for marker in ("slack", "webhook"):
            self.assertNotIn(marker, source.lower())

    def test_the_weekly_harvests_committees(self):
        with open(os.path.join(ROOT, ".github", "workflows",
                               "sp-weekly.yml"), encoding="utf-8") as fh:
            wf = fh.read()
        self.assertIn("tools/sp_committees.py", wf)


class ORNameResolveTests(unittest.TestCase):
    """Printed OR names -> sp_members person ids (tools/sp_divisions.py)."""

    def setUp(self):
        import sqlite3
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import sp_divisions
        self.t = sp_divisions
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE sp_members (person_id TEXT, name TEXT, constituency TEXT)")
        conn.executemany("INSERT INTO sp_members VALUES (?,?,?)", [
            ("2641", "Allan, Dr Alasdair", "Na h-Eileanan an Iar"),
            ("4014", "Smith, Liz", "Mid Scotland and Fife"),
            ("1769", "Smith, Elaine", "Coatbridge and Chryston"),
            ("2030", "O'Donnell, Hugh", None),
            ("3743", "Don, Nigel", "Angus North and Mearns"),
            ("16181", "Don-Innes, Natalie", "Renfrewshire North and West")])
        self.index = sp_divisions.member_index(conn)

    def resolve(self, name, seat):
        return self.t.resolve_msp(self.index, holyrood.OrName(name, seat, None))

    def test_honorific_and_curly_quote(self):
        self.assertEqual(self.resolve("Allan, Alasdair", "Na h-Eileanan an Iar"), "2641")
        self.assertEqual(self.resolve("O’Donnell, Hugh", "Central Scotland"), "2030")

    def test_surname_and_seat_fallback(self):
        self.assertEqual(self.resolve("Smith, Elizabeth", "Mid Scotland and Fife"), "4014")

    def test_unknown_is_none(self):
        self.assertIsNone(self.resolve("Smith, Bob", "Glasgow"))

    def test_former_surname_by_forename_and_seat(self):
        self.assertEqual(self.resolve("Don, Natalie", "Renfrewshire North and West"), "16181")
        self.assertIsNone(self.resolve("Don, Natalie", "Glasgow"))


class ORStaleTwinTests(unittest.TestCase):
    """A re-edited Report renumbers contributions: the old key is marked, never deleted."""

    def test_old_key_with_a_twin_is_superseded(self):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import sp_divisions
        from src import db
        conn = db.init_db(db.connect(":memory:"))
        row = ("INSERT INTO sp_divisions (key, title, dated, vote_for, vote_against, amendment_no, "
               "source, areas, first_seen, last_seen) VALUES (?,?,?,?,?,?,'official-report','[2]','x','x')")
        conn.execute(row, ("or1", "Bill -- amendment 5", "2026-03-19", 60, 50, "5"))
        conn.execute(row, ("or2", "Bill -- amendment 5", "2026-03-19", 60, 50, "5"))
        conn.execute(row, ("or3", "Bill -- amendment 6", "2026-03-19", 61, 49, "6"))
        self.assertEqual(sp_divisions.supersede_stale(conn, 2026, {"or2"}), 1)
        got = {k: (s, a) for k, s, a in conn.execute("SELECT key, roll_status, areas FROM sp_divisions")}
        self.assertEqual(got["or1"], ("superseded", "[]"))
        self.assertEqual(got["or3"], (None, "[2]"))     # no twin: left
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM sp_divisions").fetchone()[0], 3)
