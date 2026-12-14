"""Montana's turns (src/us_mt_turns.py), on words the Mini heard from the House floor session of 3 March 2025."""

import unittest

from src import us_mt_turns as mt

ROSTER = ["Ed Byrne", "James Reavis", "Morgan Thiel", "Tony Tezak", "Steve Gist", "Jane Gillette", "Eric Tilleman",
          "Bill Mercer", "John Fitzpatrick", "Steve Fitzpatrick", "Kerri Seekins-Crowe", "Terry Falk"]
TALK = " ".join(["the workers compensation system covers many people today"] * 6) + ". "


def said(text, pace=0.4):
    return [(round(i * pace, 2), w) for i, w in enumerate(text.split())]


def text_of(words, turn):
    return " ".join(w for t, w in words if turn[0] <= t < turn[1])


class Turns(unittest.TestCase):
    def test_the_mover_is_called_twice_and_the_vote_is_no_call(self):
        w = said("Madam Chair. What is your pleasure, Representative Mercer? Thank you, Madam Chair. I move that when this "
                 "committee does rise and report it recommend the same do pass. Representative Mercer. Thank you, Madam "
                 "Chair. House Bill 687 pertains to this. " + TALK + "Is there discussion? The question now arises on the motion of "
                 "Representative Mercer that when this committee does rise. Are there any absentee votes? Madam Chair, "
                 "Representative Byrne votes no. Has every member voted? " + TALK)
        got, who, others = mt.turns(w, "Bill Mercer", ROSTER)
        self.assertEqual(("Bill Mercer", []), (who, others))
        self.assertEqual(2, len(got))
        self.assertTrue(text_of(w, got[1]).startswith("Thank you, Madam Chair. House Bill 687"))
        self.assertNotIn("discussion?", text_of(w, got[1]))
        self.assertEqual([], mt.turns(w, "Ed Byrne", ROSTER)[0])

    def test_a_sponsors_answer_is_not_the_questioners(self):
        w = said("Does the sponsor yield? I yield. Representative Byrne? Madam Chair, Representative, good sponsor. Inside the fiscal note "
                 "there are two technical issues about lawful delegations and equal protection. Can you address those "
                 "for all of us here today? Madam Chair, Representative, I certainly can. " + TALK + "Representative Gist. Thank you, Madam Chair. " + TALK)
        got = mt.turns(w, "Ed Byrne", ROSTER)[0]
        self.assertEqual(1, len(got))
        self.assertTrue(text_of(w, got[0]).startswith("Madam Chair, Representative, good sponsor."))
        self.assertTrue(text_of(w, got[0]).endswith("here today?"), text_of(w, got[0]))
        self.assertEqual(1, len(mt.turns(w, "Steve Gist", ROSTER)[0]))

    def test_names_misheard(self):
        w = said("Representative Teal. Members of the body, I must stand in opposition. " + TALK
                 + "Representative Jillana. Thank you, Madam Chair. " + TALK + "Representative Revis. Thank you, Madam Chair. " + TALK)
        self.assertEqual([], mt.turns(w, "Morgan Thiel", ROSTER)[0])        # faint, and as near to Tezak
        got = mt.turns(w + [(t + 200, x) for t, x in said("Representative Thiel. Thank you, Madam Chair. " + TALK)], "Morgan Thiel", ROSTER)[0]
        self.assertEqual(["Teal", ""], [h for _a, _b, h in got])
        self.assertEqual([], mt.turns(w, "Eric Tilleman", ROSTER)[0])
        self.assertEqual(1, len(mt.turns(w, "James Reavis", ROSTER)[0]))

    def test_two_of_one_surname(self):
        w = said("Representative J. Fitzpatrick. Thank you, Madam Chair. " + TALK + "Representative Jay Fitzpatrick. Thank you. " + TALK
                 + "Chair recognizes Majority leader Fitzpatrick. Thank you, Madam Chair. " + TALK)
        self.assertEqual(3, len(mt.turns(w, "John Fitzpatrick", ROSTER)[0]))
        got, who, others = mt.turns(w, "Steve Fitzpatrick", ROSTER)
        self.assertEqual((1, ["John Fitzpatrick"]), (len(got), others))
        with self.assertRaises(ValueError):
            mt.turns(w, "Fitzpatrick", ROSTER)

    def test_a_double_surname_heard_as_two_words(self):
        w = said("Is there further discussion on the bill? Representative Seekins Crow. Madam Chair, members of the body. " + TALK)
        for asked in ("Kerri Seekins-Crowe", "Kerri Seekins Crowe"):
            got, who, _o = mt.turns(w, asked, ROSTER)
            self.assertEqual((1, "Kerri Seekins-Crowe"), (len(got), who))

    def test_the_senate_chair_thanks_one_and_calls_the_next(self):
        roster = ["Shane Morigeau", "Jeremy Trebas", "Jonathan Windy Boy", "Bruce Gillespie", "John Fuller"]
        w = said("Senator Morigeau? Thank you, Mr. Chair. " + TALK + "Thank you, Senator Trebus. Thank you, Mr. Chair. Since nurses "
                 "were mentioned. " + TALK + "Senator Windyboy. Thank you, Mr. Chairman. " + TALK + "Senator Gillespie. Thank you, "
                 "Mr. Chair. A question for the sponsor about this bill and what it does for our schools? Senator Fuller, do you "
                 "yield? Why did you bring it here? Mr. Chair, good senator, thank you for that question. " + TALK)
        said_by = {n: [text_of(w, t) for t in mt.turns(w, n, roster)[0]] for n in roster}
        self.assertNotIn("nurses", said_by["Shane Morigeau"][0])
        self.assertTrue(said_by["Jeremy Trebas"][0].startswith("Thank you, Mr. Chair. Since nurses"))
        self.assertEqual(1, len(said_by["Jonathan Windy Boy"]))
        self.assertTrue(said_by["Bruce Gillespie"][0].endswith("bring it here?"), said_by["Bruce Gillespie"])
        self.assertEqual([], said_by["John Fuller"])

    def test_a_committee(self):
        roster = ["Sue Vinton", "Theresa Manzella", "Daniel Emrich", "Tom France"]
        w = said("Senator Emmerich. Here. Senator Vinton. Here. Chair Usher. Here. " + TALK + "It wasn't Representative France. "
                 "It was another. " + TALK + "Questions from the committee? Senator Vinton. Thank you, Mr. Chair. For Ms. Koepke, "
                 "please. Mr. Chair, Senator Vinton. Thank you, Mr. Chair, Ms. Koepke. How are the offenders treated and prosecuted "
                 "under this bill if they are minors themselves in our state? Mr. Chair, Senator Vinton, I'm not a youth expert. "
                 + TALK + "Senator Emmerich. Thank you, Mr. Chair. Question for Mr. Spencer? Mr. Chairman, Senator. I don't have to turn "
                 "sideways, Senator. Mr. Chair, Mr. Spencer, the bar has changed its position on this. " + TALK + "Seeing none. " + TALK)
        vinton = [text_of(w, t) for t in mt.turns(w, "Sue Vinton", roster)[0]]
        self.assertEqual(1, len(vinton))
        self.assertTrue(vinton[0].endswith("in our state?"), vinton)
        emrich = [text_of(w, t) for t in mt.turns(w, "Daniel Emrich", roster)[0]]
        self.assertEqual(1, len(emrich))
        self.assertIn("changed its position", emrich[0])
        self.assertNotIn("Seeing", emrich[0])
        self.assertEqual([], mt.turns(w, "Tom France", roster)[0])

    def test_a_call_answered_yes_is_not_the_roll(self):
        w = said("Without objection, so ordered. Representative Close. Yes, my apologies, sir, for filling the queue. I hereby move "
                 "that my vote be changed from yea to nay. Without objection, so ordered.")
        self.assertEqual(1, len(mt.turns(w, "Brian Close", ["Brian Close"])[0]))

    def test_a_recess_ends_a_turn(self):
        a = said("Senator Vinton. Thank you, Mr. Chair. " + TALK)
        b = [(t + a[-1][0] + 30, x) for t, x in said("thirty seconds of nothing then talk. " + TALK)]
        self.assertLess(mt.turns(a + b, "Sue Vinton", ["Sue Vinton"])[0][0][1], a[-1][0] + 2)

    def test_named_in_passing(self):
        w = said("William is sponsored by Representative Gist. " + TALK + "Thank you, Representative Falk. " + TALK
                 + "I think that representative from Billings makes good arguments. " + TALK)
        self.assertEqual([], mt.turns(w, "Steve Gist", ROSTER)[0])
        self.assertEqual([], mt.turns(w, "Terry Falk", ROSTER)[0])


if __name__ == "__main__":
    unittest.main()
