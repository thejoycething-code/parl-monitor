"""The Senedd by name: the Record's exact second on Senedd.tv, answered as a link and times (src/senedd_tv.py)."""

import datetime
import unittest

from src import file_clips as fc
from src import senedd_tv as st


def block(order, name, mid, at, lang, text, item="2. Questions to the Minister", spoken=True):
    link = "http://www.senedd.tv/en/16473?startPos=%d&amp;l=en" % at if at is not None else ""
    return ("<XML_Plenary_English><Contribution_Order_ID>%d</Contribution_Order_ID><contribution_language>%s"
            "</contribution_language><contribution_spoken_seneddTv>%s</contribution_spoken_seneddTv>"
            "<contribution_translated_seneddTv>%s</contribution_translated_seneddTv><Agenda_item_english>%s"
            "</Agenda_item_english><Member_Id>%s</Member_Id><Member_name_English>%s</Member_name_English>"
            "<Contribution_English>&lt;p&gt;%s&lt;/p&gt;</Contribution_English></XML_Plenary_English>"
            % (order, lang, link if spoken else "", "" if spoken else link, item, mid, name, text))


XML = "<root>" + "".join([
    block(1, "Kerry Ferguson", "12177", 8, "Cy", "Croeso.", spoken=False),
    block(2, "Zaynub Akbar", "9001", 664, "En", "Thank you, Llywydd. " * 20),
    block(3, "Sioned Williams", "9002", 729, "Cy", "Diolch. " * 50, spoken=False),
    block(4, "Aelod o'r Senedd / Member of the Senedd", "", 865, "Cy", "Some Members are speaking."),
    block(5, "Zaynub Akbar", "9001", 872, "En", "Briefly."),
    block(6, "", "", None, "Cy", ""),
]) + "</root>"

INDEX = ("<table><tr><td>02/12/2026 13:30</td><td><a href=\"?meetingID=16473&amp;xmlDownloadType=Votes\">v</a>"
         "</td></tr><tr><td>26/11/2026 13:30</td><td><a href=\"?meetingID=16470\">x</a></td></tr></table>")


def fake_get(url, timeout=60):
    if "committee=908" in url:
        return INDEX.encode()
    if "meetingID=16473" in url:
        return XML.encode()
    raise AssertionError(url)


class RecordTest(unittest.TestCase):
    def test_contributions_carry_their_second(self):
        rows = st.contributions(XML)
        self.assertEqual([r["at"] for r in rows], [8, 664, 729, 865, 872, None])
        self.assertEqual(rows[1]["text"][:19], "Thank you, Llywydd.")

    def test_longest_turn_ends_where_the_next_begins(self):
        got = st.speech(st.contributions(XML), "Zaynub Akbar")
        self.assertEqual((got["at"], got["end"], got["turns"]), (664, 729, 2))
        self.assertIsNone(st.speech(st.contributions(XML), "Nobody"))

    def test_sittings_of_the_day(self):
        self.assertEqual(st.sittings(datetime.date(2026, 12, 2), get=fake_get), [16473])
        self.assertEqual(st.sittings(datetime.date(2026, 12, 1), get=fake_get), [])

    def test_clock(self):
        self.assertEqual(st.clock(664), "11:04")
        self.assertEqual(st.clock(8664), "2:24:24")


class FloorTest(unittest.TestCase):
    def ask(self, text):
        with self.assertRaises(ValueError) as e:
            fc.wls_floor({"text": text}, None, today=datetime.date(2026, 12, 5), get=fake_get)
        return str(e.exception)

    def test_not_about_the_senedd(self):
        self.assertIsNone(fc.wls_floor({"text": "clip Zaynub Akbar on 2 December, Holyrood"}, None,
                                       today=datetime.date(2026, 12, 5), get=fake_get))

    def test_answered_with_the_link_and_times(self):
        got = self.ask("<@U1> clip Zaynub Akbar on 2 December, Senedd")
        self.assertIn("11:04 to 12:09", got)
        self.assertIn("https://www.senedd.tv/en/16473?startPos=664", got)
        self.assertIn("longest of 2 turns", got)
        self.assertIn("attach the video", got)

    def test_the_records_furniture_is_nobody(self):
        self.assertIn("Whose speech?", self.ask("clip a Member of the Senedd on 2 December, Senedd"))

    def test_no_sitting_that_day(self):
        self.assertIn("no plenary on 1 December", self.ask("clip Zaynub Akbar on 1 December, Senedd"))


if __name__ == "__main__":
    unittest.main()
