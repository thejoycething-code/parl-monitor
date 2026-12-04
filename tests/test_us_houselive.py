"""House floor clips from HouseLive (src/us_houselive.py) and the request in words (src/file_clips.us_floor),
3 December 2026."""

import datetime
import json
import sqlite3
import unittest

from src import file_clips as fc
from src import us_houselive as hl

VTT = """WEBVTT

NOTE CAPTIONS TIME OFFSET: 00:04:37.270

00:00:48.021 --> 00:00:50.741
BEYOND 11:50 A.M. THE CHAIR

00:00:50.741 --> 00:00:51.875
RECOGNIZES THE GENTLEMAN FROM

00:00:51.875 --> 00:00:54.795
MARYLAND, MR. HOYER, FOR FIVE

00:00:54.795 --> 00:01:00.083
MINUTES.

00:01:00.083 --> 00:01:01.118
UNIDENTIFIED SPEAKER: THANK YOU, MR.

00:01:01.118 --> 00:01:04.721
SPEAKER. I ASK UNANIMOUS CONSENT TO REVISE AND EXTEND MY REMARKS.

00:01:04.721 --> 00:01:05.789
UNIDENTIFIED SPEAKER: WITHOUT OBJECTION.

00:01:05.789 --> 00:01:07.691
UNIDENTIFIED SPEAKER: MR. SPEAKER,

00:01:07.691 --> 00:01:40.000
AMERICA'S ANTHEM PROCLAIMS THAT WE ARE THE LAND OF THE FREE.

00:01:40.000 --> 00:01:42.000
UNIDENTIFIED SPEAKER: THE GENTLEMAN'S TIME HAS EXPIRED.

00:01:42.000 --> 00:01:44.000
THE CHAIR NOW RECOGNIZES THE GENTLEMAN FROM WISCONSIN, MR. WIED, FOR FIVE MINUTES.
"""

RECORD = [{"_id": "20261202", "name": "LEGISLATIVE DAY OF DECEMBER  2, 2026", "startDate": "2026-12-02T10:00:00.000",
           "asset": {"files": [
               {"type": "HLS", "url": "https://cdn.example/east/2026-12-02T09-51-55/manifest.m3u8#t=259.27"},
               {"type": "WebVTT", "url": "https://cdn.example/east/2026-12-02T09-51-55/captions.vtt"}]}}]

MASTER = """#EXTM3U
#EXT-X-MEDIA:TYPE=AUDIO,GROUP-ID="AUDIO",NAME="audio_0.m3u8",LANGUAGE="en",URI="audio_0.m3u8"
#EXT-X-STREAM-INF:BANDWIDTH=273000,RESOLUTION=426x240,AUDIO="AUDIO"
video_0.m3u8
#EXT-X-STREAM-INF:BANDWIDTH=3128000,RESOLUTION=1280x720,AUDIO="AUDIO"
video_1.m3u8
#EXT-X-STREAM-INF:BANDWIDTH=5000000,RESOLUTION=1920x1080,AUDIO="AUDIO"
video_5.m3u8
"""


def get(url):
    if "broadcastevents/20261202" in url:
        return json.dumps(RECORD).encode()
    if url.endswith("captions.vtt"):
        return VTT.encode()
    raise OSError("404")


class Captions(unittest.TestCase):
    def test_cues_carry_the_files_offset(self):
        cl = hl.cues(VTT)
        self.assertAlmostEqual(cl[0][0], 48.021 + 277.27, places=2)

    def test_a_turn_runs_from_the_recognition_past_without_objection_to_the_chair(self):
        cl = hl.cues(VTT)
        (a, b), = hl.turns(cl, "HOYER")
        self.assertAlmostEqual(a, 60.083 + 277.27, places=2)       # "THANK YOU, MR. SPEAKER"
        self.assertAlmostEqual(b, 100.0 + 277.27, places=2)        # the chair: time has expired
        self.assertEqual(hl.turns(cl, "ROY"), [])

    def test_the_rendition_is_the_tallest_up_to_720(self):
        self.assertEqual(hl.rendition(MASTER), ("video_1.m3u8", "audio_0.m3u8"))

    def test_find_speech_reads_the_day_and_allows_for_the_caption_lag(self):
        got = hl.find_speech(datetime.date(2026, 12, 2), "Steny H. Hoyer", get=get)
        self.assertEqual(got["hls"], "https://cdn.example/east/2026-12-02T09-51-55/manifest.m3u8")
        self.assertAlmostEqual(got["start"], 60.083 + 277.27 - hl.LAG, places=2)
        self.assertIn("america's anthem proclaims", got["text"])
        self.assertEqual(got["page"], "https://live.house.gov/?date=2026-12-02")
        self.assertIsNone(hl.find_speech(datetime.date(2026, 12, 5), "Steny H. Hoyer", get=get))


def store():
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
        CREATE TABLE us_members (bioguide, name, party, state, district, chamber, lis_id, as_of, first_seen,
                                 last_seen);
        INSERT INTO us_members VALUES ('H000874', 'Steny H. Hoyer', 'D', 'MD', '5', 'house', '', '', '', '2026-11-27');
        INSERT INTO us_members VALUES ('L000575', 'James Lankford', 'R', 'OK', '', 'senate', '', '', '', '2026-11-27');
    """)
    return conn


class Request(unittest.TestCase):
    def find(self, day, name):
        return hl.find_speech(day, name, get=get)

    def test_a_house_member_by_name_and_day(self):
        req = fc.us_floor({"text": "clip Steny Hoyer on the House floor, 2 December, 9:16"}, store(),
                          today=datetime.date(2026, 12, 3), find_speech=self.find)
        self.assertEqual((req["kind"], req["name"], req["date"]), ("us-house", "Steny H. Hoyer", "2026-12-02"))
        self.assertEqual(req["member"]["party"], "Democratic")
        from src import livewatch as lw
        self.assertEqual(lw.who_of(req["member"]), "Democratic Representative Steny H. Hoyer")   # not "MP"
        self.assertEqual(req["shapes"], ["vertical"])
        self.assertTrue(req["settings"]["logo"])
        self.assertIn("HouseLive", req["found"])

    def test_the_last_week_is_searched_when_no_day_is_named(self):
        req = fc.us_floor({"text": "Congress: clip Steny Hoyer"}, store(), today=datetime.date(2026, 12, 4),
                          find_speech=self.find)
        self.assertEqual(req["date"], "2026-12-02")

    def test_a_senator_is_asked_for_the_file(self):
        with self.assertRaises(ValueError) as e:
            fc.us_floor({"text": "clip James Lankford on the Senate floor"}, store(), find_speech=self.find)
        self.assertIn("attach it", str(e.exception))

    def test_not_about_congress_is_not_ours(self):
        self.assertIsNone(fc.us_floor({"text": "clip Kemi Badenoch at PMQs"}, store(), find_speech=self.find))


if __name__ == "__main__":
    unittest.main()
