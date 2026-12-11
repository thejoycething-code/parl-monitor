"""Members called by place (src/us_places.py): lines heard 11 December 2026 in real sittings of Missouri's House
(15 April 2026), West Virginia's Senate (4 March) and Idaho's House (31 March)."""

import datetime
import unittest

from src import file_clips as fc
from src import us_floor_video as uv
from src import us_places as up

REST = "This is a good bill and here is why. " * 12
WV = ("Further discussion before I recognize the junior senator from second to close. Junior senator from second. "
      "Thank you, Mr. President. This bill is not a mandate. " + REST +
      "I declare the bill passed. Senator from Lewis. Thank you, Mr. President. I move the bill be made effective. "
      + REST + "Senator from Lewis moves the bill be made effective July 1, 2026. All those in favor vote aye. " + REST
      + "Questions on passage of bill. Junior Senator from 15th. Thank you, Mr. President. " + REST
      + "Junior Senator from the 16th. Thank you, Mr. President. " + REST
      + "Will the Junior Senator from the 15th please yield for some questions? " + REST)
MO = ("Further discussion. Lady from Jackson for our first year rise. Yes, Mr. Speaker. May I inquire? Does the "
      "gentleman from St. Charles yield to a lady from Jackson? I do. You may proceed. " + REST
      + "Further discussion. Gentleman from St. Louis County, for what purpose do you rise? Thank you, Mr. Speaker. "
      + REST + "The gentleman from Greene County said so, and I disagree. " + REST
      + "Further discussion. Lady from Jefferson, Williams District, for what purpose do you rise? Thank you. " + REST
      + "Further discussion. Gentleman from Barry, for what purpose do you rise? Thank you, Mr. Speaker. " + REST)
ID = ("Senate Bill 1437, good gentleman 29. Thank you, Speaker. " + REST
      + "House Bill 758 is amended in the Senate, good lady from 33. thank you mr speaker i do request " + REST
      + "would the job 15? Thank you, Mr. Speaker, to debate. " + REST
      + "jump 22 mr speaker I move that all rules be suspended. " + REST + "It passed 20 to 15. " + REST)


def said(text):
    return [(i * 0.4, w) for i, w in enumerate(text.split())]


def got(cc, text, name, day):
    ro = up.members(cc, day)
    return up.turns(said(text), cc, up.find(ro, name), day, ro)


class Calls(unittest.TestCase):
    def test_west_virginia(self):
        for name, sure in (("Chris Rose", 1), ("Charles Clements", 0), ("Patrick Martin", 1), ("Tom Willis", 1),
                           ("Darren Thorne", 0), ("Jason Barrett", 1), ("Patricia Rucker", 0)):
            self.assertEqual((sure, 0), tuple(map(len, got("us-wv-sen", WV, name, "2026-03-04"))), name)

    def test_the_vote_ends_the_turn(self):
        (lo, hi), = got("us-wv-sen", WV, "Patrick Martin", "2026-03-04")[0]
        self.assertTrue(lo < hi < said(WV)[-1][0] * 0.6)

    def test_missouri(self):
        for name, sure, maybe in (("Keri Ingle", 0, 1), ("Cecelie Williams", 1, 0), ("Renee Reuter", 0, 0),
                                  ("Scott Cupps", 1, 0), ("Bill Owen", 0, 0)):
            self.assertEqual((sure, maybe), tuple(map(len, got("us-mo-house", MO, name, "2026-04-15"))), name)

    def test_the_county_is_not_the_city(self):
        ro = up.members("us-mo-house", "2026-04-15")
        call, = [c for _i, _k, c in up.calls(said(MO), "us-mo-house") if "st louis" in c["place"]]
        fits = up.who("us-mo-house", call, ro)
        self.assertTrue(fits)
        self.assertTrue(all("St. Louis" in r["places"] for r in fits))

    def test_wisconsin(self):       # heard: the Senate of 17 March 2026, the Assembly of 19 February
        sen = ("This is for you Senator from the 19th. Last session it was charged. " + REST + "Thank you. Senator from the "
               "32nd. Well, thank you, Madam President. " + REST + "My thanks to the Senator from the 2nd, "
               "Representative Mursau. " + REST + "Senator from the 26th. Thank you. I was not planning to speak. " + REST)
        ro = up.members("us-wi-sen", "2026-03-17")
        one = {r["seat"]: r["name"] for r in ro}
        for seat, n in (("32", 1), ("26", 1), ("19", 0), ("2", 0)):
            self.assertEqual((n, 0), tuple(map(len, got("us-wi-sen", sen, one[seat], "2026-03-17"))), seat)
        asm = ("Representative from the 52nd. Thank you, Mr. Speaker. " + REST + "I give credit to the representative from "
               "the 53rd for calling partisan caucus. " + REST)
        one = {r["seat"]: r["name"] for r in up.members("us-wi-house", "2026-02-19")}
        for seat, n in (("52", 1), ("53", 0)):
            self.assertEqual((n, 0), tuple(map(len, got("us-wi-asm", asm, one[seat], "2026-02-19"))), seat)

    def test_idaho(self):
        for name, sure, maybe in (("Dustin Manwaring", 1, 0), ("Barbara Ehardt", 1, 0), ("Marco Erickson", 0, 0),
                                  ("Steve Berch", 1, 0), ("Jason Monks", 0, 1)):
            self.assertEqual((sure, maybe), tuple(map(len, got("us-id-house", ID, name, "2026-03-31"))), name)

    def test_idaho_senate(self):           # heard 11 December 2026 (the Senate of 27 March)
        t = ("Is there further debate? Mr. President, Senator Lenny to debate the bill, you have the floor. " + REST +
             "It was mentioned by the Senator from 25. Is there further debate? Hearing none. Senator Anthony, you're "
             "recognized to close the debate. Thank you, Mr. President. " + REST + "The Secretary will call the roll. Adams, "
             "aye. Nichols. 60 seconds. 60 seconds to explain your vote, Senator Nichols. Thank you, Mr. President. " + REST +
             "With that, Mr. President, this Senator votes aye. Mr. President. Senator Den Hartog. Mr. President, I ask "
             "unanimous consent. " + REST + "Thank you, Senator Cook. Mr. President, I agree with him. " + REST)
        for name, n in (("Brian Lenney", 1), ("Kelly Anthon", 1), ("Tammy Nichols", 1), ("Lori Den Hartog", 1),
                        ("Kevin Cook", 0), ("Josh Kohl", 0)):
            self.assertEqual((n, 0), tuple(map(len, got("us-id-sen", t, name, "2026-03-27"))), name)

    def test_the_roster_of_the_day(self):
        for cc, n in (("us-mo-house", 163), ("us-wv-sen", 34), ("us-id-house", 70), ("us-id-sen", 35), ("us-wi-sen", 33), ("us-wi-asm", 99)):
            for day in ("2026-02-10", "2026-04-15"):
                rows = up.members(cc, day)
                self.assertTrue(n * 0.95 <= len(rows) <= n, (cc, day, len(rows)))
                if cc in ("us-mo-house", "us-wv-sen"):
                    self.assertEqual([], [r["name"] for r in rows if not r["places"]])


class Clips(unittest.TestCase):
    DAY = datetime.date(2026, 4, 15)
    KEY = "us-mo-house-2026-04-15-0"

    def ask(self, text, words=None):
        from unittest import mock
        with mock.patch.object(uv, "sitting", return_value=[("https://x/p.m3u8", 9000.0, "Day")]):
            return fc.us_heard_floor({"text": text}, None, today=datetime.date(2026, 12, 11), src={},
                                     heard_words=lambda k: words if k == self.KEY else None)

    def test_one_fit(self):
        req = self.ask("clip Cupps in the Missouri House on 15 April", said(MO))
        self.assertEqual("Scott Cupps", req["name"])

    def test_several_fit_gives_the_times(self):
        with self.assertRaises(ValueError) as e:
            self.ask("clip Keri Ingle in the Missouri House on 15 April", said(MO))
        self.assertIn("Send the times", str(e.exception))
        self.assertIn("0:00:0", str(e.exception))

    def test_the_times_are_cut_without_hearing(self):
        req = self.ask("clip Keri Ingle in the Missouri House on 15 April from 1:02:10 to 1:05:00")
        self.assertEqual((3730.0, 3900.0), (req["from_s"], req["to_s"]))

    def test_not_a_member(self):
        with self.assertRaises(ValueError) as e:
            self.ask("clip Zebedee Quux in the Missouri House on 15 April", said(MO))
        self.assertIn("couldn't find", str(e.exception))


class Idaho(unittest.TestCase):
    PAGE = ('<tr> <td>March 30, 2026</td><td>x</td><td><a href="https://insession.idaho.gov/IIS/2026/House/Chambers/'
            'HouseChambers03-30-2026.mp4">v</a></td></tr>\n<tr> <td>March 31, 2026</td> <td>x</td> <td> '
            '<a href="https://insession.idaho.gov/IIS/2026/House/Chambers/HouseChambers03-31-2026.mp4">v</a></td></tr>')

    def test_sitting(self):
        self.assertEqual(["https://insession.idaho.gov/IIS/2026/House/Chambers/HouseChambers03-31-2026.mp4"],
                         [u for u, _s, _t in uv.sitting("us-id-house", datetime.date(2026, 3, 31),
                                                        get=lambda u: self.PAGE)])

    def test_the_hour(self):
        self.assertEqual([1, 2, 3, 2], [uv.hour_asked(t) for t in ("clip X", "hour 2 please", "the third hour", "2nd hour")])

    def test_one_hour_is_heard_and_its_times_moved(self):
        from src import heard
        asked = []

        def ask(k, source, label, tag=None, seconds=None):
            asked.append((k, source["span"], seconds))
            raise heard.Queued("Queued: %s" % label)
        text, kw = "clip Barbara Ehardt in the Idaho House on 31 March hour 2", dict(
            today=datetime.date(2026, 12, 11), src={}, get=lambda u: self.PAGE)
        with self.assertRaises(heard.Queued):
            fc.us_heard_floor({"text": text}, None, heard_words=lambda k: None, ask=ask, **kw)
        self.assertEqual([("us-id-house-2026-03-31-0-h2", [3600, 7200], 3600.0)], asked)
        req = fc.us_heard_floor({"text": text}, None, heard_words=lambda k: said(ID), **kw)
        self.assertTrue(3600 < req["from_s"] < req["to_s"] < 7200)


if __name__ == "__main__":
    unittest.main()
