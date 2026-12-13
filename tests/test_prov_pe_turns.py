"""Who opens a turn in a PEI Hansard, and who that is (13 December 2026):
before this, "Mr. J. Brown:", "Leader of the Opposition:" and a witness's
name opened nothing, and their words joined the member's who spoke before."""

import unittest

from src import db
from src.ingest import prov_pe_hansard as ph

DAY = """[The Legislature met at 2:00 p.m.]

Mr. Gallant: Thank you. We heard from the
Minister of Health: a good answer.

Leader of the Opposition: I disagree.

Mr. J. Brown: So do I.

Gordon MacFadyen: Assistant Secretary to the Treasury Board.

Chair: Thank you.

Total Corporate Services: 1,000

Question to the Premier: will you act?

[The Legislature adjourned at 5:00 p.m.]
"""

PEOPLE = [("hannah-bell", "Hannah", "Bell"), ("zack-bell", "Zack", "Bell"), ("doug-currie", "Doug", "Currie"),
          ("michael-currie", "Michael", "Currie"), ("jordan-brown", "Jordan", "Brown"),
          ("richard-brown", "Richard", "Brown"), ("steven-myers", "Steven", "Myers"),
          ("peter-bevan-baker", "Peter", "Bevan-Baker")]


class TurnTests(unittest.TestCase):
    def test_a_hansard_with_no_opening_line_starts_at_the_speakers_first_words(self):      # 21 June 2019
        text = ("PRINCE EDWARD ISLAND LEGISLATIVE ASSEMBLY\n\nSpeaker: Hon. Colin LaVie Hansard\n\n"
                "HANSARD PEI LEGISLATIVE ASSEMBLY 21 JUNE 2019\n\n206\n\nSpeaker: I'll call on the hon. Premier.\n\n"
                "Premier King: Good morning to everybody.\n")
        self.assertEqual([t["label"] for t in ph.parse_day(text)], ["Speaker", "Premier King"])
        self.assertEqual(ph.parse_day("Speaker: Hon. Colin LaVie Hansard\n\nMr. Myers: Words.\n"), [])

    def test_finance_minister_of_november_2022(self):
        from src.ingest import prov_pe_spoken as spoken
        people = [{"key": "mark-mclane", "name": "Mark McLane", "surname": "McLane", "riding": "Cornwall-Meadowbank"},
                  {"key": "darlene-compton", "name": "Darlene Compton", "surname": "Compton",
                   "riding": "Belfast-Murray River"}]
        for date, want in (("2022-11-09", "mark-mclane"), ("2022-05-06", None)):
            self.assertEqual(spoken.SpokenResolver(people, [], date).resolve("Minister of Finance")[0], want, date)

    def test_every_speaker_opens_a_turn_and_a_figure_or_a_question_does_not(self):
        turns = ph.parse_day(DAY)
        self.assertEqual([t["label"] for t in turns], ["Mr. Gallant", "Leader of the Opposition", "Mr. J. Brown",
                                                       "Gordon MacFadyen", "Chair"])
        self.assertEqual(turns[0]["paras"], ["Thank you. We heard from the Minister of Health: a good answer."])
        self.assertIn("will you act?", " ".join(turns[-1]["paras"]))

    def test_a_wrapped_line_that_looks_like_a_name_opens_nothing(self):
        turns = ph.parse_day("[The Legislature met at 2:00 p.m.]\n\nMr. Gallant: I was told by\n"
                             "Gordon MacFadyen: it is done.\n")
        self.assertEqual(len(turns), 1)


class WhoTests(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(db.connect(":memory:"))
        for key, given, surname in PEOPLE:
            self.conn.execute("INSERT INTO prov_members (prov, member_key, name, given, surname, first_seen, last_seen) "
                              "VALUES ('pe',?,?,?,?,'2026-12-13','2026-12-13')",
                              (key, given + " " + surname, given, surname))

        class Ctx:
            conn = self.conn
        self.res = ph.resolver(Ctx())

    def who(self, label, date):
        return self.res.resolve(label, date, 66)[0]

    def test_one_surname_is_told_apart_by_who_sat_and_by_title(self):
        self.assertEqual(self.who("Ms. Bell", "2018-05-03"), "hannah-bell")
        self.assertEqual(self.who("Ms. Bell", "2021-04-06"), "hannah-bell")
        self.assertEqual(self.who("Mr. Bell", "2021-04-06"), "zack-bell")
        self.assertEqual(self.who("Mr. Currie", "2014-04-15"), "doug-currie")
        self.assertEqual(self.who("Mr. Brown", "2013-04-17"), "richard-brown")
        self.assertEqual(self.who("Mr. J. Brown", "2016-04-06"), "jordan-brown")

    def test_two_who_both_sat_stay_ambiguous(self):
        self.assertIsNone(self.who("Mr. Currie", "2010-04-29"))
        self.assertIsNone(self.who("Mr. Brown", "2016-04-06"))

    def test_the_leader_of_the_opposition_is_whoever_led_that_day(self):
        self.assertEqual(self.who("Leader of the Opposition", "2014-05-13"), "steven-myers")
        self.assertEqual(self.who("Leader of the Opposition", "2021-04-06"), "peter-bevan-baker")
        self.assertIsNone(self.who("Leader of the Opposition", "2012-06-01"))

    def test_a_witness_is_nobody(self):
        self.assertIsNone(self.who("Peter Brown", "2018-05-03"))


if __name__ == "__main__":
    unittest.main()
