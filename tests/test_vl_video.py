"""The Vlaams Parlement's plenaries from its open data (src/vl_video.py): each names its YouTube video, so a
day's sitting is found without listing the channel (reply read 7 December 2026)."""

import datetime
import json
import os
import unittest

from src import es_youtube as yt
from src import vl_video as vl

FX = os.path.join(os.path.dirname(__file__), "fixtures", "vl_video")


def read(name):
    with open(os.path.join(FX, name), encoding="utf-8") as fh:
        return fh.read()


class Plenaries(unittest.TestCase):
    def test_listing_titled_as_the_channel(self):
        got = vl.plenaries(json.loads(read("vorige.json")))
        self.assertEqual(("tOHQYvXgY0k", "02-12-2026 - plenaire vergadering"), got[0])
        day = datetime.date(2026, 12, 2)
        self.assertEqual(["tOHQYvXgY0k"], [i for i, _t in yt.on_day(got, day, "be-vl")])
        self.assertTrue(all(__import__("re").search(yt.SITTING["be-vl"], t) for _i, t in got))

    def test_window_reaches_the_day(self):
        asked = []
        vl.listing(datetime.date(2026, 10, 14), today=datetime.date(2026, 12, 7),
                   get=lambda u: asked.append(u) or read("vorige.json"))
        self.assertEqual([vl.LIST % 61], asked)

    def test_speeches_use_the_open_data_first(self):
        days = []

        def captions(video, lang, folder):
            days.append(video)
            return [(0.0, "Collega"), (0.5, "Blankart"), (1.0, "heeft"), (1.5, "het"), (2.0, "woord.")] + \
                [(3.0 + n, "woord%d" % n) for n in range(60)]
        got = yt.speeches("be-vl", datetime.date(2026, 12, 2), "Ann Blankart",
                          own=lambda cc, day: vl.plenaries(json.loads(read("vorige.json"))),
                          list_fn=lambda channel: self.fail("the channel was listed"), captions_fn=captions,
                          facts_fn=lambda v, lang=None: (None, 600.0))
        self.assertEqual(["tOHQYvXgY0k"], days)
        self.assertEqual("tOHQYvXgY0k", got[0]["video"])


if __name__ == "__main__":
    unittest.main()
