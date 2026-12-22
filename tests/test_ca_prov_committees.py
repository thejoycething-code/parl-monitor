"""Canadian provincial committees on their Assembly's own channel, by name (22 December 2026): Alberta, Nova Scotia and
Manitoba stream them beside the House; the chair introduces the members and calls "MLA Wazny" (heard "Emila Wazny")."""

import datetime
import unittest

from src import es_youtube as yt
from src import file_clips as fc

ROSTER = [("Paul Wozney", "Sackville-Cobequid"), ("Susan Leblanc", "Dartmouth North"),
          ("Tom Taggart", "Colchester North"), ("Trevor Boudreau", "Richmond"), ("Becky Druhan", "Lunenburg West")]
TITLE = "Dec. 16, 2026 - Public Accounts Committee Proceedings"
TEXT = ("My name is Susan Leblanc. I'm the MLA for Dartmouth North and I'm the chair of the committee. "
        "Tom Taggart and I am the MLA for Colchester North. >> Trevor Boudreau, the MLA for Richmond. "
        ">> Becky Druhan, MLA for Lunenburg West. >> Paul Wozney, MLA for Sackville-Cobequid. "
        + "the deputy minister explains the program " * 40 + "and I will open the floor and call on Emila Wazny to "
        "begin. Thank you, Chair. My question is about the appeals " + "and the waiting list " * 30
        + "Thank you. MLA Taggart. Thank you, Chair. " + "words " * 60)


def words():
    return [(900 + i * 0.6, w) for i, w in enumerate(TEXT.split())]


class Routes(unittest.TestCase):
    def test_a_committee_request_goes_to_the_committees(self):
        for cc in ("ca-ab", "ca-ns", "ca-mb"):
            com = yt.committee_of(cc, "clip X at the committee on 16 December")
            self.assertEqual(cc + "-com", com)
            self.assertIn(com, yt.MLA_CALLED)
            self.assertNotIn(com, yt.READ_AS_LATAM)
            self.assertNotIn(com, yt.HEAR_ON_REQUEST)
            self.assertTrue(yt.CHANNELS[com][1].endswith("(committees)"))
        self.assertIn("Dec. 16, 2026", yt.date_forms(datetime.date(2026, 12, 16), "ca-ns-com"))

    def test_the_member_called(self):
        got = yt._turns_mla(words(), "Paul Wozney", [n for n, _r in ROSTER])
        self.assertEqual(1, len(got))
        a, b, heard = got[0]
        self.assertTrue(heard.startswith("Wazny"), heard)
        self.assertLess(b, a + 241)

    def test_through_the_floor(self):
        def find(cc, day, name, **kw):
            self.assertEqual("ca-ns-com", cc)
            self.assertEqual("Paul Wozney", name)
            got = yt._turns_mla(words(), name, kw["roster"])
            return [{"video": "vf-_9kn6pfA", "title": TITLE, "at": a, "end": b} for a, b, _h in got]
        import sqlite3
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE prov_members (prov, name, riding, party, sitting)")
        conn.executemany("INSERT INTO prov_members VALUES ('ns', ?, ?, 'NDP', 1)", ROSTER)
        req = fc.es_yt_floor({"text": "clip Paul Wozney at the Nova Scotia Public Accounts Committee on 16 December"},
                             conn, today=datetime.date(2026, 12, 22), speeches=find)
        self.assertEqual("ca-ns-com", req["country"])
        self.assertIn("Nova Scotia House of Assembly (committees)", req["found"])


class Manitoba(unittest.TestCase):
    def test_mr_and_ms_with_the_surname(self):
        # the whole Assembly, as the store gives it: the chair introduces nobody, and only the election of the chair
        # names two members ("Ms. Robbins. >> I nominate MLA Stone."), which is no list of who is there
        roster = ["Ron Schuler", "Colleen Robbins", "Wayne Ewasko", "Lauren Stone", "Mark Wasyliw", "Jim Maloway"] + [
            "Member Number%s" % c for c in "ABCDEFGHIJ"]
        text = ("Are there any nominations? Ms. Robbins. >> I nominate MLA Stone. >> MLA Stone has been nominated. "
                "Hearing no other nominations, Ms. Stone, will you please take the chair? " + "the auditor speaks " * 50
                + "Other questions? Mr. Schuler. >> Sure. Thank you for the report " + "and the audit " * 40
                + "Mr. Chichalo, please answer. >> " + "the deputy minister answers " * 30 + "MLA Wasko. >> Thank you "
                + "words " * 50)
        words = [(i * 0.6, w) for i, w in enumerate(text.split())]
        got = yt._turns_mla(words, "Ron Schuler", roster)
        self.assertEqual(1, len(got))
        self.assertTrue(got[0][2].startswith("Schuler"))
        self.assertEqual(1, len(yt._turns_mla(words, "Wayne Ewasko", roster)))
        self.assertEqual([], yt._turns_mla(words, "Mark Wasyliw", roster))      # "Mr. Chichalo" is nobody's


class PrinceEdwardIsland(unittest.TestCase):
    ROSTER = ["Carolyn Simpson", "Tyler DesRoches", "Peter Bevan-Baker", "Sidney MacEwen", "Matthew MacFarlane",
              "Matthew MacKay", "Gordon McNeilly"]
    TEXT = ("I shall end there, Chair. >> Thank you very much. Um Carolyn? >> Thank you. Thank you, Chair. "
            + "I don't disagree with the motion " * 30 + ">> Sydney. >> Thank you, Chair. Her first one of the letters "
            + "was in camera " * 20 + "list, Tyler. >> Thank you, Chair. Uh thank you, Lorae. " + "my question " * 20
            + ">> Matthew. >> Thank you, Chair. " + "words " * 20 + "Thank you, Lorae. >> Thank you, Chair. " + "end " * 10)

    def words(self):
        return [(i * 0.5, w) for i, w in enumerate(self.TEXT.split())]

    def test_by_given_name(self):
        for name in ("Carolyn Simpson", "Sidney MacEwen", "Tyler DesRoches"):
            self.assertEqual(1, len(yt._turns_given(self.words(), name, self.ROSTER)), name)
        a, b = yt._turns_given(self.words(), "Carolyn Simpson", self.ROSTER)[0]
        self.assertLess(b - a, 120)              # to the chair's next call ("Sydney.")

    def test_a_shared_given_name_or_a_staff_name_is_nobodys(self):
        self.assertEqual([], yt._turns_given(self.words(), "Matthew MacKay", self.ROSTER))
        self.assertEqual([], yt._turns_given(self.words(), "Gordon McNeilly", self.ROSTER))

    def test_routed(self):
        self.assertEqual("ca-pe-com", yt.committee_of("ca-pe", "clip X at the PEI Public Accounts committee"))
        self.assertIn("ca-pe-com", yt.GIVEN_CALLED)


if __name__ == "__main__":
    unittest.main()
