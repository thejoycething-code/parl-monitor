"""Florida's House and Senate from The Florida Channel by name and day (src/fl_video.py, file_clips.fl_floor), on
replies read 8 December 2026: the House's session of 12 March 2026."""

import datetime
import os
import unittest

from src import file_clips as fc
from src import fl_video as fl

FX = os.path.join(os.path.dirname(__file__), "fixtures", "fl_video")
DAY = datetime.date(2026, 3, 12)
TODAY = datetime.date(2026, 12, 8)
SUBS = ("https://cfvod.kaltura.com/api_v3/index.php/service/caption_captionasset/action/serveWebVTT/captionAssetId/"
        "1_8ig4bbgg/segmentDuration/300/ks/stand-in/")


def read(name):
    with open(os.path.join(FX, name), encoding="utf-8") as fh:
        return fh.read()


def get(url):
    if url == fl.PAGE % "3-12-26-house-session":
        return read("page-3-12-26-house-session.html")
    if url == fl.MANIFEST % "1_l8uuc90k":
        return read("manifest-1_l8uuc90k.m3u8")
    if url == SUBS + "a.m3u8":
        return read("subs.m3u8")
    if url.startswith(SUBS + "segmentIndex/"):
        return read("seg-%s" % url.rsplit("/", 1)[1])
    raise OSError("404 " + url)


class Parsing(unittest.TestCase):
    def test_pages_of_the_day(self):
        self.assertEqual("3-12-26-house-session", fl.slug("us-fl-house", DAY))
        self.assertEqual("3-12-26-senate-session-part-2", fl.slug("us-fl-sen", DAY, 2))
        self.assertEqual(["1_l8uuc90k"], fl.entries("us-fl-house", DAY, get))
        self.assertEqual([], fl.entries("us-fl-sen", DAY, get))

    def test_media(self):
        hls, subs = fl.media(read("manifest-1_l8uuc90k.m3u8"))
        self.assertIn("/flavorId/1_f1of4wuk/", hls)          # the 720p rendition
        self.assertEqual(SUBS + "a.m3u8", subs)

    def test_captions_joined_on_the_sessions_clock(self):
        vtt = fl.captions(SUBS + "a.m3u8", get, pause=0)
        self.assertTrue(vtt.startswith("WEBVTT") and "03:05:01.740" in vtt)


class Floor(unittest.TestCase):
    def setUp(self):
        self.find = lambda cc, day, name: fl.find(cc, day, name, get=get)

    def test_recognised(self):
        req = fc.fl_floor({"text": "clip Anna Eskamani in the Florida House on 12 March"}, None, today=TODAY, src={},
                          find=self.find)
        self.assertEqual(("flchannel", "us-fl-house", "1_l8uuc90k"), (req["kind"], req["country"], req["source"]["entry"]))
        self.assertTrue(11275 < req["from_s"] < 11290 and req["to_s"] > req["from_s"] + 30, req["from_s"])
        self.assertIn("The Florida Channel", req["found"])

    def test_no_session(self):
        with self.assertRaises(ValueError) as e:
            fc.fl_floor({"text": "clip Anna Eskamani in the Florida Senate on 12 March"}, None, today=TODAY, src={},
                        find=self.find)
        self.assertIn("no Florida Senate floor session on 12 March", str(e.exception))

    def test_other_states_left_alone(self):
        self.assertIsNone(fc.fl_floor({"text": "clip Smith in the Oregon Senate on 12 March"}, None))


if __name__ == "__main__":
    unittest.main()
