"""The Hungarian Assembly's committees by name and day, from its own YouTube channel (src/hu_video.committee_find,
21 December 2026), by the chair's handover in the captions."""

import datetime
import unittest

from src import file_clips as fc
from src import hu_video as hv

DAY = datetime.date(2026, 12, 17)
LISTED = [("plen", "2026. december 17. - Az Országgyűlés ülésének élő közvetítése"),
          ("vizsg", "2026. december 17. 14:00 - A Végrehajtási Visszaéléseket Feltáró Vizsgálóbizottság ülése"),
          ("tab", "2026. december 17. - A Törvényalkotási Bizottság ülése"),
          ("old", "2026. december 16. - A Végrehajtási Visszaéléseket Feltáró Vizsgálóbizottság ülése")]


def said(text, at, step=0.4):
    return [(at + i * step, w) for i, w in enumerate(text.split())]


WORDS = (said("Kérdezem, ki kíván hozzászólni? Megadom a szót Héjj Dávid képviselő úr részére. >> Köszönöm szépen a szót. "
              + "Államtitkár úr, a javaslat " * 50, 1458)
         + said("Köszönöm. Megadom a szót az előterjesztőnek, tessék. >> Köszönöm szépen. " + "A kormány " * 30, 1494 + 120)
         + said("Gulyás Gergely képviselő úr, parancsoljon. >> Köszönöm. " + "Elnök úr " * 30, 1800))


class Streams(unittest.TestCase):
    def test_the_committee_named(self):
        got, titles = hv.committee_videos(DAY, "the Hungarian legislative committee", list_fn=lambda: LISTED)
        self.assertEqual(["tab"], [i for i, _t in got])
        self.assertEqual(2, len(titles))

    def test_the_date_matches_no_committee(self):
        got, _titles = hv.committee_videos(DAY, "clip at the Hungarian Parliament legislative committee on 17 December",
                                           list_fn=lambda: LISTED)
        self.assertEqual(["tab"], [i for i, _t in got])

    def test_every_committee_that_day_when_none_is_named(self):
        got, _titles = hv.committee_videos(DAY, "a Hungarian committee", list_fn=lambda: LISTED)
        self.assertEqual(["tab", "vizsg"], [i for i, _t in got])

    def test_asked(self):
        self.assertTrue(hv.asked("clip Héjj Dávid at the Hungarian legislative committee"))
        self.assertTrue(hv.asked("clip Héjj Dávid a Törvényalkotási Bizottság ülésén"))
        self.assertFalse(hv.asked("clip Héjj Dávid in the Hungarian Parliament"))


class Turns(unittest.TestCase):
    def find(self, name):
        return hv.committee_find(DAY, name, "legislative committee", list_fn=lambda: LISTED,
                                 captions_fn=lambda v: WORDS if v == "tab" else [])[0]

    def test_the_name_after_the_handover(self):
        got = self.find("Dávid Héjj")
        self.assertTrue(got and 1460 < got[0]["from"] < 1465 and got[0]["to"] < 1620, got)

    def test_in_hungarian_order_too(self):
        self.assertTrue(self.find("Héjj Dávid"))

    def test_the_name_before_parancsoljon(self):
        got = self.find("Gergely Gulyás")
        self.assertTrue(got and 1800 < got[0]["from"] < 1803, got)

    def test_the_chairs_thanks_are_no_handover(self):
        self.assertEqual([], [i for i in range(len(WORDS)) if hv.mark_szot(WORDS, i) and "szépen" in WORDS[i][1]])


class Request(unittest.TestCase):
    def test_a_committee_request(self):
        def find(day, name, text):
            self.assertEqual((DAY, "Dávid Héjj"), (day, name))
            self.assertNotIn("Héjj", text)
            return [{"video": "tab", "title": LISTED[2][1], "from": 1462.0, "to": 1600.0}], [LISTED[2][1]]
        req = fc.hu_floor({"text": "clip Dávid Héjj at the Hungarian Parliament's legislative committee on 17 December"},
                          None, today=datetime.date(2026, 12, 21), src={}, find=find)
        self.assertEqual(("hu", "tab", 1462.0), (req["country"], req["video"], req["from_s"]))
        self.assertIn("committee", req["found"])

    def test_not_heard_lists_the_days_committees(self):
        with self.assertRaises(ValueError) as e:
            fc.hu_floor({"text": "clip Dávid Héjj at the Hungarian Parliament's legislative committee on 17 December"},
                        None, today=datetime.date(2026, 12, 21), src={}, find=lambda d, n, t: ([], [LISTED[2][1]]))
        self.assertIn("Törvényalkotási", str(e.exception))

    def test_a_bare_handover_names_nobody_before_it(self):
        words = said("Köszönöm, Gulyás Gergely. A kormány álláspontjukról. Megadom a szót. Tessék. >> Köszönöm a szót.", 0)
        i = [k for k, (_t, w) in enumerate(words) if w == "szót."][0]
        self.assertEqual((0, 0), hv.mark_szot(words, i))
