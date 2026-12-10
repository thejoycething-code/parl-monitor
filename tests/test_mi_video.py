"""The Michigan Senate found by name and day in the captions of its own Castus Cloud archive (src/mi_video.py,
file_clips.mi_floor, answered in words), on replies read 8 December 2026: the session of 25 June 2025, its
captions cut to 33:50 to 38:40."""

import datetime
import json
import os
import unittest

from src import file_clips as fc
from src import mi_video as mi

FX = os.path.join(os.path.dirname(__file__), "fixtures", "mi_video")
DAY = datetime.date(2025, 6, 25)
TODAY = datetime.date(2026, 12, 8)
VID = "685c25c61308d90002e0ac73"


def read(name):
    with open(os.path.join(FX, name), encoding="utf-8") as fh:
        return fh.read()


def post(url, obj):
    if url == mi.SEARCH and obj == {"userId": mi.USER, "search": "Senate Session 25-06-25"}:
        return json.loads(read("search-25-06-25.json"))
    if url == mi.SEARCH:
        return {"files": []}
    if url == mi.API + "/upload/get-captions" and obj["file"] == {"_id": VID}:
        return json.loads(read("get-captions-685c25c6.json"))
    raise OSError("404 " + url)


def get(url):
    if url.startswith("https://castus-vod-dev.s3.us-east-1.amazonaws.com/captions/%s.vtt?" % VID):
        return read("captions-685c25c6.vtt")
    raise OSError("404 " + url)


class Parsing(unittest.TestCase):
    def test_the_days_recordings(self):
        self.assertEqual("Senate Session 25-06-25", mi.title(DAY))
        self.assertEqual([(VID, 9310.0)], mi.recordings(DAY, post))
        self.assertEqual([], mi.recordings(datetime.date(2025, 6, 26), post))

    def test_rolling_captions_unrolled(self):
        text = " ".join(w for _t, w in mi.unrolled(read("captions-685c25c6.vtt")))
        self.assertIn("The president recognizes Senator Bellino. Thank you Madam President.", text)
        self.assertEqual(1, text.count("I request permission to speak to the whole package"))


class Floor(unittest.TestCase):
    def setUp(self):
        self.find = lambda cc, day, name: mi.find(cc, day, name, post=post, get=get)

    def test_recognised_answered_in_words(self):
        turns = self.find("us-mi-sen", DAY, "Bellino")["turns"]
        self.assertEqual(1, len(turns))
        lo, hi, vid = turns[0]
        self.assertTrue(2055 < lo < 2070 and 2290 < hi < 2310 and vid == VID, turns)
        with self.assertRaises(ValueError) as e:
            fc.mi_floor({"text": "clip Bellino in the Michigan Senate on 25 June 2025"}, None, today=TODAY, src={},
                        find=self.find, routed=lambda vid: False)
        self.assertIn("Bellino has the floor in the Michigan Senate's session on 25 June 2025 from 0:34:", str(e.exception))
        self.assertIn(mi.PAGE % VID, str(e.exception))

    def test_fetched_through_the_us_route(self):
        # 10 December 2026: the recordings' host serves only the United States; with the US route up the
        # stretch is a request the lane fetches (tools/live_clip.py "mi-senate").
        req = fc.mi_floor({"text": "clip Bellino in the Michigan Senate on 25 June 2025"}, None, today=TODAY,
                          src={}, find=self.find, routed=lambda vid: vid == VID)
        self.assertEqual(("mi-senate", "us-mi-sen", VID, "2025-06-25"),
                         (req["kind"], req["country"], req["source"]["video"], req["date"]))
        self.assertTrue(2055 < req["from_s"] < 2070 and 2290 < req["to_s"] < 2310)
        self.assertEqual(mi.PAGE % VID, req["link"])

    def test_media_url_and_route(self):
        def post_get(url, obj):
            self.assertEqual((url, obj["file"]), (mi.API + "/upload/get", {"_id": VID}))
            return {"response": {"success": True, "payload": {"data": mi.MEDIA % VID}}}
        self.assertEqual(mi.media_url(VID, post_get), mi.MEDIA % VID)
        self.assertEqual(mi.media_url(VID, lambda u, o: {}), mi.MEDIA % VID)
        from src import geo_routes
        self.assertEqual(geo_routes.country_for(mi.MEDIA % VID), "us")
        with self.assertRaises(ValueError):
            from unittest import mock
            with mock.patch.object(geo_routes, "proxy_for", return_value=None):
                mi.fetch_stretch(VID, 1, 2, "/nonexistent.mp4", "ffmpeg", post=post_get)

    def test_no_session(self):
        with self.assertRaises(ValueError) as e:
            fc.mi_floor({"text": "clip Bellino in the Michigan Senate on 26 June 2025"}, None, today=TODAY, src={},
                        find=self.find)
        self.assertIn("no Michigan Senate floor session on 26 June", str(e.exception))

    def test_other_chambers_left_alone(self):
        self.assertIsNone(fc.mi_floor({"text": "clip Smith in the Michigan House on 25 June"}, None))


if __name__ == "__main__":
    unittest.main()
