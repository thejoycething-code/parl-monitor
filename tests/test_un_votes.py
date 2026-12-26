"""Recorded votes from HRC session reports.

Fixture text is shaped like the real extraction, including the page footer
that the PDF glues into a country list at a page break.
"""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.ingest import un_votes

REPORT = """
90. The Council considered draft resolution A/HRC/58/L.6 at its 55th meeting.
92. A recorded vote was taken on the draft resolution. The voting was as follows:
In favour: Albania, Belgium, France, Netherlands (Kingdom of the), Republic of Korea
Against: Bolivia (Plurinational State of), China, Cuba
Abstaining: Algeria, Côte d'Ivoire, Qatar
95. The Council then turned to draft resolution A/HRC/58/L.30/Rev.1.
96. A recorded vote was taken. The voting was as follows:
In favour: Chile, Germany, Japan
Against: Ethiopia, Sudan
Abstaining: Benin, Brazil, Kenya A/HRC/58/2 GE.25-11364 was issued subsequently.
"""


class UnVotesTests(unittest.TestCase):
    def setUp(self):
        self.votes = un_votes.parse_votes(REPORT)

    def test_finds_each_vote_block(self):
        self.assertEqual(len(self.votes), 2)

    def test_anchors_to_the_nearest_preceding_draft_symbol(self):
        """The prose by the vote says only "the draft resolution"; the symbol
        earlier in the section is what identifies it."""
        self.assertEqual(self.votes[0].draft, "A/HRC/58/L.6")
        self.assertEqual(self.votes[1].draft, "A/HRC/58/L.30/Rev.1")

    def test_keeps_parenthesised_names_whole(self):
        """An early version truncated this to "Bolivia (Plurinational"."""
        self.assertIn("Bolivia (Plurinational State of)", self.votes[0].against)
        self.assertIn("Netherlands (Kingdom of the)", self.votes[0].favour)

    def test_page_furniture_is_not_a_state(self):
        """The PDF glues the running header and job number onto the last name
        in a list at a page break; no state name contains a digit."""
        names = self.votes[1].abstaining
        self.assertIn("Kenya", names)
        self.assertFalse([n for n in names if any(c.isdigit() for c in n)],
                         "no state name contains a digit")

    def test_tally_is_counted_from_the_lists(self):
        """The prose form varies between sections; the lists are the evidence."""
        self.assertEqual(self.votes[0].tally, (5, 3, 3))

    def test_position_lookup(self):
        v = self.votes[0]
        self.assertEqual(v.position("Cuba"), "against")
        self.assertEqual(v.position("France"), "for")
        self.assertEqual(v.position("Qatar"), "abstain")

    def test_a_state_that_did_not_vote_is_none_not_absent_string(self):
        """Absent and not-a-member are indistinguishable in the source, so the
        answer is None rather than a guess."""
        self.assertIsNone(self.votes[0].position("United Kingdom"))


OLD_LAYOUT = """
           22/2.
                Composition of staff of the Office

                [Adopted by a recorded vote of 25 to 13, with 8 abstentions. The voting was as follows:
                         In favour :
                                 Argentina, Austria, Benin, Brazil, Chile, Costa Rica, Czech
                                 Republic, the former Yugoslav Republic of Macedonia
                         Abstaining :
                                 Angola,  Botswana,  Burkina  Faso,  Malaysia]

           22/3.
                Something adopted without a vote
"""


class OldLayoutTests(unittest.TestCase):
    """17 December 2026: reports to about 2015 print 'In favour :' with a
    space, leave out an empty list, and bracket the vote under the
    resolution's number."""

    def test_spaced_colons_missing_list_and_bracket_end(self):
        votes = un_votes.parse_votes(OLD_LAYOUT)
        self.assertEqual(len(votes), 1)
        v = votes[0]
        self.assertEqual(v.draft, "A/HRC/RES/22/2")
        self.assertEqual(v.tally, (8, 0, 4))
        self.assertIn("The former Yugoslav Republic of Macedonia", v.favour)
        self.assertEqual(v.abstaining[-1], "Malaysia")


    def test_shared_report_keeps_only_its_sessions_votes(self):
        text = ("22/24.\n  Some text\n  [Adopted by a recorded vote of 2 to 1.\n"
                "  In favour:\n   Angola, Benin\n  Against:\n   Austria]\n\n"
                "23/3.\n  Other text\n  [Adopted by a recorded vote of 1 to 1.\n"
                "  In favour:\n   Chile\n  Against:\n   Japan]\n")
        votes = un_votes.parse_votes(text)
        self.assertEqual(len(votes), 2)
        kept = un_votes.of_session(votes, 23)
        self.assertEqual([v.draft for v in kept], ["A/HRC/RES/23/3"])
        self.assertEqual(un_votes.EARLY_REPORTS[23], "A/68/53")

    def test_early_reports_use_their_own_symbol_and_bare_headings(self):
        self.assertEqual(un_votes.EARLY_REPORTS[14], "A/HRC/14/37")
        text = OLD_LAYOUT.replace("22/2.", "22/2")
        self.assertEqual(un_votes.parse_votes(text)[0].draft, "A/HRC/RES/22/2")


if __name__ == "__main__":
    unittest.main()


class RevisionJoinTests(unittest.TestCase):
    """Votes are taken on the REVISED text; the harvest only holds the base."""

    def test_revision_suffix_is_stripped(self):
        self.assertEqual(un_votes.base_symbol("A/HRC/58/L.30/Rev.1"),
                         "A/HRC/58/L.30")

    def test_unrevised_symbols_are_untouched(self):
        self.assertEqual(un_votes.base_symbol("A/HRC/58/L.6"), "A/HRC/58/L.6")

    def test_multiple_revisions_collapse_to_the_base(self):
        self.assertEqual(un_votes.base_symbol("A/C.3/80/L.20/Rev.2"),
                         "A/C.3/80/L.20")

    def test_none_is_survivable(self):
        """A vote block with no preceding symbol has draft=None."""
        self.assertEqual(un_votes.base_symbol(None), "")


class GaRecordTests(unittest.TestCase):
    """26 December 2026: sessions 60-63 read from the General Assembly's
    record, whose resolution heads carry their title on the same line."""

    TEXT = ("\n61/2. Advancing human rights in South Sudan\nThe Human Rights Council,\n"
            "1. Decides ...\n51st meeting\n[Adopted by a recorded vote of 2 to 1, with 1 abstention. "
            "The voting was as follows:\nIn favour:\nAngola, Benin\nAgainst:\nChina\n"
            "Abstaining:\nCuba]\n62/6. Another text\n[Adopted by a recorded vote of 1 to 0. "
            "The voting was as follows:\nIn favour:\nKenya]\n")

    def test_inline_heads_key_each_vote_on_its_resolution(self):
        from src.ingest import un_votes as uv
        votes = uv.parse_votes(self.TEXT, inline_heads=True)
        self.assertEqual([(v.draft, v.tally) for v in votes],
                         [("A/HRC/RES/61/2", (2, 1, 1)), ("A/HRC/RES/62/6", (1, 0, 0))])
        self.assertEqual([v.draft for v in uv.of_session(votes, 62)], ["A/HRC/RES/62/6"])

    def test_a_missing_session_report_falls_back_to_the_ga_record(self):
        from src.ingest import un_votes as uv
        asked = []

        class Docs:
            @staticmethod
            def document_text(client, symbol, layout=False):
                asked.append(symbol)
                return self.TEXT if symbol == "A/81/53" else ""
        votes, report = uv.fetch_session_votes(None, 61, Docs)
        self.assertEqual(report, "A/81/53")
        self.assertEqual(asked, ["A/HRC/61/2", "A/81/53"])
        self.assertEqual([v.draft for v in votes], ["A/HRC/RES/61/2"])
