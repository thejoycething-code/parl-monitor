"""US state committees by name (src/us_committees.py). Titles and words as the archives gave them, 15 December 2026."""

import datetime
import json
import sqlite3
import unittest

from src import clip_describe as cd
from src import file_clips as fc
from src import us_committees as uc
from src import us_floor_video as uv
from src import us_mt_turns as mt

DAY = datetime.date(2026, 3, 4)
WHERE = "clip Janice Benavidez in the Colorado Senate Education committee on 4 March 2026"


def colorado(url, *_a):
    if "GetContentEntityByYMD" in url or "YMD" in url or "Month" in url:
        rows = [(1, "Senate in Session"), (2, "Senate Education"), (3, "House Education"), (4, "Senate Judiciary")]
        return json.dumps({"ContentEntityDatas": [{"Id": i, "Title": t, "ActualStart": "2026-03-04T13:%02d:00" % i}
                                                  for i, t in rows]})
    return json.dumps([{"Url": "https://sg001.example/%s.m3u8" % url[-12:], "AudioOnly": False}])


def store():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE uss_people (name, party, state, chamber)")
    conn.executemany("INSERT INTO uss_people VALUES (?, ?, ?, ?)", [
        ("Janice Benavidez", "Democratic", "co", "upper"), ("Scott Bright", "Republican", "co", "upper"),
        ("Cathy Kipp", "Democratic", "co", "upper")])
    return conn


def words(text, step=0.4):
    return [[i * step, w] for i, w in enumerate(text.split())]


class Asked(unittest.TestCase):
    def test_a_committee_and_not_the_floor(self):
        self.assertTrue(uc.asked(WHERE))
        self.assertFalse(uc.asked("clip Janice Benavidez in the Colorado Senate on 4 March 2026"))
        self.assertFalse(uc.asked("clip X in the Maine Senate in the Committee of the Whole on 4 March"))

    def test_the_state_of_a_joint_committee(self):
        self.assertTrue((fc.named_country("clip X at the Maine Judiciary committee on 4 March") or "").startswith("us-me"))

    def test_a_number_in_a_committees_name_is_not_the_day(self):
        self.assertEqual(cd.when("clip Donna Campbell in the Texas Senate Education K-16 committee on 4 March 2026",
                                 datetime.date(2026, 12, 15)), (DAY, DAY))


class Pick(unittest.TestCase):
    ROWS = [("Senate Education", 1), ("House Education", 2), ("Senate Judiciary", 3), ("House Judiciary [Mar 04, 2026 - 1:30 PM]", 4)]

    def test_by_chamber_and_name(self):
        got = uc.pick("us-co-sen", "in the Colorado Senate Education committee", self.ROWS)
        self.assertEqual([r for _t, r in got], [1])
        got = uc.pick("us-co-house", "in the Colorado House Judiciary committee", self.ROWS)
        self.assertEqual([r for _t, r in got], [4])

    def test_one_that_did_not_meet_lists_those_that_did(self):
        with self.assertRaises(uv.Told) as e:
            uc.pick("us-co-sen", "in the Colorado Senate Agriculture committee", self.ROWS)
        self.assertIn("Senate Education; Senate Judiciary", str(e.exception))


class RhodeIsland(unittest.TestCase):
    def test_titles_typed_by_hand(self):
        page = ('{"showId":"11","title":"House of Representative: 5-12-2026"}{"showId":"12","title":"House Of Representatives: '
                '5-12-2026"}{"showId":"13","title":"House of Representatives: 5-1-2026"}')
        self.assertEqual([i for i, _t in uv.ri_shows(page, "us-ri-house", datetime.date(2026, 5, 12))], ["11", "12"])


class ByName(unittest.TestCase):
    FILL = "I have read the fiscal note and the number in it does not match what we were told last week . " * 8

    def ask(self, said, cc="us-co-sen", text=WHERE, conn=None):
        real, uc.sitting = uc.sitting, lambda *_a: ("Colorado Senate Education committee", "senate-education",
                                                    [("https://v/1.m3u8", 3600, "Senate Education")])
        try:
            return fc.us_heard_floor({"text": text}, conn or store(), today=datetime.date(2026, 12, 15), src={},
                                     get=lambda *_a: "", heard_words=lambda _k: words(said))
        finally:
            uc.sitting = real

    def test_the_chair_calls_the_senator(self):
        req = self.ask("Do we have any questions ? Senator Benavides. Thank you to the sponsors. " + self.FILL +
                       " Senator Bright. Thank you, Mr. Chair. " + self.FILL)
        self.assertEqual(req["member"]["name"], "Janice Benavidez")
        self.assertEqual(req["member"]["party"], "Democratic")
        self.assertIn("Colorado Senate Education committee", req["found"])
        self.assertTrue(4 < req["to_s"] - req["from_s"] < 90)

    def test_witnesses_nobody_calls_do_not_lengthen_a_senators_turn(self):
        call, thanks = " Senator Kipp. ", " Senator Bright. Thank you, Mr. Chair. "
        ask = "clip Cathy Kipp in the Colorado Senate Education committee on 4 March 2026"
        req = self.ask("Questions? " + call + self.FILL + thanks + self.FILL + call + self.FILL * 12, text=ask)
        self.assertLess(req["to_s"], 70)                    # the one the chair ended, not the long one after it
        req = self.ask("Questions? " + call + self.FILL * 12, text=ask)
        self.assertEqual(req["to_s"] - req["from_s"], uc.LONGEST)
        self.assertIn("held to 4 minutes", req["found"])

    def test_a_chamber_without_a_committee_list_says_so(self):
        with self.assertRaises(ValueError) as e:
            fc.us_heard_floor({"text": "clip Jane Doe in the Idaho Senate Education committee on 4 March 2026"}, store(),
                              today=datetime.date(2026, 12, 15), src={}, get=lambda *_a: "")
        self.assertIn("not its committees", str(e.exception))


class Relayed(unittest.TestCase):
    """Nebraska's and Massachusetts's lists, as their sites gave them on 15 December 2026, cut down."""

    def test_nebraskas_hearing_and_not_its_floor(self):
        row = {"start_date": "2026-02-04T19:30:00Z", "url": "https://x.test/judiciary.m3u8"}
        doc = json.dumps({"sessions": [dict(row, series_title="Legislative Hearing", title="Judiciary Committee  - Room 1525"),
                                       dict(row, series_title="Unicameral", title="Legislative Morning Session")]})
        where, _key, parts = uc.sitting("us-ne", datetime.date(2026, 2, 4), "in the Nebraska Judiciary committee", lambda _u: doc)
        self.assertEqual((where, len(parts)), ("Nebraska Judiciary Committee", 1))

    def test_a_massachusetts_hearing_is_opened_for_its_recording(self):
        def row(n, name, video):
            return '<tr><td>1:00 pm</td><td><a href="/Events/Hearings/Detail/%d"><span>%s</span></a></td><td>%s</td></tr>' % (
                n, name, video)
        page = row(1, "Joint Committee on Transportation", "Archived video") + row(2, "Joint Committee on Health", "No video")
        detail = ("<td>Transport.mp4</td> <td>3/3/2026 1:00 PM</td> <td> 01:34:34 </td> <td class=\"x\"> <button onclick=\""
                  "switchVideo('https://x.test/t.mp4', '1')\">")
        asked = []

        def get(url):
            asked.append(url)
            return detail if "Detail" in url else page
        day = datetime.date(2026, 3, 3)
        where, _key, parts = uc.sitting("us-ma-house", day, "in the Massachusetts Joint Committee on Transportation", get)
        self.assertEqual(parts[0][:2], ("https://x.test/t.mp4", 5674.0))
        self.assertEqual([t for t, _f in uc.listing("us-ma-sen", day, get)], ["Joint Committee on Transportation"])
        self.assertTrue(asked[0].endswith("/03-03-2026/03-03-2026"))


class NotAName(unittest.TestCase):
    TALK = "this bill would change the rule for every county and it needs another look before we vote on it " * 4

    def test_a_county_is_not_a_surname(self):
        w = words("The chair recognizes the senator from Brooke. Thank you, Mr. Chairman. " + self.TALK +
                  " The chair recognizes the senator from Wood. Thank you, Mr. Chairman. " + self.TALK)
        for name in ("Eric Brooks", "Jack Woodrum"):
            self.assertEqual(mt.turns(w, name, ["Eric Brooks", "Jack Woodrum"])[0], [])

    def test_a_member_spoken_to_is_not_called(self):
        w = words("Thank you, Madam Chair. Madam Chair, Representative Ortez, thank you for your changes. " + self.TALK)
        self.assertEqual(mt.turns(w, "Kristina Ortez", ["Kristina Ortez"])[0], [])


if __name__ == "__main__":
    unittest.main()
