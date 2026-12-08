"""Utah's House and Senate by name and day from the Legislature's own streaming archive (src/ut_video.py,
src/file_clips.ut_floor), on replies read 8 December 2026: day 45 of the 2026 General Session, 6 March 2026."""

import datetime
import json
import os
import unittest

from src import file_clips as fc
from src import ut_video as ut

FX = os.path.join(os.path.dirname(__file__), "fixtures", "ut_video")
DAY = datetime.date(2026, 3, 6)
TODAY = datetime.date(2026, 12, 8)
FIRST = "https://player.vimeo.com/video/1170900467?h=5bd458f6b1"


def read(name):
    with open(os.path.join(FX, name), encoding="utf-8") as fh:
        return fh.read()


def get(url):
    if url == ut.LIST.format(house="H"):
        return read("index-H.html")
    if url == ut.INDEX.format(sess="2026GS", house="H"):
        return read("index-2026GS-H.html")
    if url == ut.STREAM.format(sess="2026GS", house="H", day=45):
        return read("floor-2026GS-H-45.html")
    if url == ut.config_url(FIRST):
        return read("config-1170900467.json")
    if url.startswith("https://player.vimeo.com/video/"):
        return json.dumps({"request": {"files": {"hls": {}}, "text_tracks": []}})
    if url.startswith("https://captions.vimeo.com/captions/286566862.vtt"):
        return read("cap-1170900467.vtt")
    raise OSError("404 " + url)


class Parsing(unittest.TestCase):
    def test_sessions_and_days(self):
        self.assertEqual(["2026GS"], ut.sessions_in(read("index-H.html"), 2026))
        days = ut.days(read("index-2026GS-H.html"))
        self.assertEqual(45, days[DAY])
        self.assertEqual(1, days[datetime.date(2026, 1, 20)])
        self.assertNotIn(datetime.date(2026, 1, 24), days)
        self.assertEqual(("2026GS", 45), ut.day_of("us-ut-house", DAY, get))
        self.assertIsNone(ut.day_of("us-ut-house", datetime.date(2026, 3, 7), get))

    def test_recordings_of_the_day(self):
        recs = ut.recordings(read("floor-2026GS-H-45.html"))
        self.assertEqual(3, len(recs))
        self.assertEqual(FIRST, recs[0])
        self.assertEqual("https://player.vimeo.com/video/1170900467/config?h=5bd458f6b1", ut.config_url(FIRST))

    def test_media_of_a_recording(self):
        hls, caps = ut.media(json.loads(read("config-1170900467.json")))
        self.assertIn("vimeocdn.com", hls)
        self.assertTrue(caps.startswith("https://captions.vimeo.com/captions/286566862.vtt"))


class Floor(unittest.TestCase):
    def setUp(self):
        self.find = lambda cc, day, name: ut.find(cc, day, name, get=get)

    def test_personal_privilege(self):
        got = self.find("us-ut-house", DAY, "Rosalba Dunnigan")
        self.assertTrue(got["sat"])
        lo, hi, vod = max(got["turns"], key=lambda t: t[1] - t[0])
        self.assertEqual(FIRST, vod)
        self.assertTrue(2630 < lo < 2640 and hi > 2700, (lo, hi))

    def test_request(self):
        req = fc.ut_floor({"text": "clip Rosalba Dunnigan in the Utah House on 6 March"}, None, today=TODAY, src={},
                          find=self.find)
        self.assertEqual(("utleg", "us-ut-house"), (req["kind"], req["country"]))
        self.assertEqual(FIRST, req["source"]["vimeo"])
        self.assertIn("Utah House of Representatives", req["found"])

    def test_no_sitting(self):
        with self.assertRaises(ValueError) as e:
            fc.ut_floor({"text": "clip Rosalba Dunnigan in the Utah House on 7 March"}, None, today=TODAY, src={},
                        find=self.find)
        self.assertIn("didn't sit on 7 March", str(e.exception))

    def test_other_states_left_alone(self):
        self.assertIsNone(fc.ut_floor({"text": "clip Smith in the Oregon Senate on 12 March"}, None))


if __name__ == "__main__":
    unittest.main()
