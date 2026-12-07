"""The EP's own speech times (src/ep_speeches.py) placing an MEP's speech in the EbS item that broadcast it
(src/ebs.ep_timed), on replies read 7 December 2026."""

import datetime
import json
import os
import unittest

from src import ebs
from src import ep_speeches as eps

FX = os.path.join(os.path.dirname(__file__), "fixtures", "ep_speeches")
DAY = datetime.date(2026, 11, 26)


def read(name):
    with open(os.path.join(FX, name), encoding="utf-8") as fh:
        return fh.read()


def get(url):
    if url == eps.MEPS:
        return read("meps.json")
    if url == eps.speeches_url(DAY, "22858"):
        return read("speeches-2026-11-26-22858.json")
    raise OSError("404 " + url)


ITEM = {"reference": "I-298039", "startDateTime": "2026-11-26T10:26:49.040Z", "duration": 7200}
EARLIER = {"reference": "I-298000", "startDateTime": "2026-11-26T08:00:00.000Z", "duration": 3600}


class Times(unittest.TestCase):
    def test_one_mep_by_name(self):
        reply = json.loads(read("meps.json"))
        self.assertEqual(["22858"], eps.mep_ids(reply, "Fabienne Keller"))
        self.assertEqual(["101039"], eps.mep_ids(reply, "Paolo Borchia"))
        self.assertEqual([], eps.mep_ids(reply, "Nobody Atall"))

    def test_timed_in_utc(self):
        got = eps.timed(DAY, "Fabienne Keller", get=get)
        self.assertEqual(1, len(got))
        self.assertEqual(datetime.datetime(2026, 11, 26, 10, 46, 2, 466000, tzinfo=datetime.timezone.utc), got[0][0])

    def test_placed_in_its_item(self):
        (start, end), = eps.timed(DAY, "Fabienne Keller", get=get)
        self.assertIsNone(eps.in_item(EARLIER, start, end))
        lo, hi = eps.in_item(ITEM, start, end)
        self.assertAlmostEqual(1153.426, lo, places=2)
        self.assertAlmostEqual(59.856, hi - lo, places=2)

    def test_ebs_turn_from_the_times(self):
        got = ebs.ep_timed([EARLIER, ITEM], DAY, "Fabienne Keller",
                           timed=lambda day, name: eps.timed(day, name, get=get))
        self.assertEqual("I-298039", got[0]["media"]["reference"])
        self.assertTrue(got[0]["whole"])
        self.assertAlmostEqual(1152.426, got[0]["at"], places=2)

    def test_unknown_or_unanswered_is_nothing(self):
        self.assertEqual([], ebs.ep_timed([ITEM], DAY, "Nobody", timed=lambda d, n: []))

        def down(d, n):
            raise OSError("timed out")
        self.assertEqual([], ebs.ep_timed([ITEM], DAY, "Fabienne Keller", timed=down))


if __name__ == "__main__":
    unittest.main()
