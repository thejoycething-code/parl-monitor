"""Canada's floor video from ParlVU and SenVU (src/ca_parlvu.py) and the request in words
(src/file_clips.ca_floor), against shapes read from ParlVU on 4 December 2026."""

import datetime
import json
import sqlite3
import unittest
import urllib.error

from src import ca_parlvu as pv
from src import file_clips as fc

DAY = {"ContentEntityDatas": [
    {"Id": 46224, "Title": "SBLI Meeting No. 10", "ActualStart": "2026-12-02T13:05:24"},
    {"Id": 46298, "Title": "Question Period for HoC Sitting No. 177", "ActualStart": "2026-12-02T14:02:35"},
    {"Id": 46201, "Title": "HoC Sitting No. 177", "ActualStart": "2026-12-02T14:02:28"}]}
SEN_DAY = {"ContentEntityDatas": [
    {"Id": 15812, "Title": "SECD meeting no. 35", "ActualStart": "2026-11-25T09:56:25.363"},
    {"Id": 15769, "Title": "Senate sitting no. 106", "ActualStart": "2026-11-25T14:00:00"}]}
BASE = "https://parlvuvod01.azureedge.net/pvvodhoc-%s/_definst_/mp4:azrhoc02/archives/%s/2026/2026-12-02/"
FILE = "46201_HoC%20Sitting%20No.%20177_14-01-58_"
STREAMS = [
    {"Tag": "English Video SD", "AudioOnly": False, "Url": BASE % ("en", "PV750") + FILE + "VL.mp4/playlist.m3u8?audioindex=1"},
    {"Tag": "Floor Video SD", "AudioOnly": False, "Url": BASE % ("fl", "PV750") + FILE + "VL.mp4/playlist.m3u8?audioindex=2"},
    {"Tag": "Floor Video", "AudioOnly": False, "Url": BASE % ("fl", "PVHD") + FILE + "VH.mp4/playlist.m3u8?audioindex=2"},
    {"Tag": "Floor Audio", "AudioOnly": True, "Url": BASE % ("fl", "PV750") + FILE + "FL.mp4/playlist.m3u8?audioindex=0"}]
CHUNKS = "#EXTM3U\n#EXT-X-TARGETDURATION:12\n" + "".join(
    "#EXTINF:10.01,\nmedia_%d.ts?audioindex=2\n" % i for i in range(5000)) + "#EXT-X-ENDLIST\n"


def get(url, timeout=60):
    if "GetContentEntityByYMD/20261202" in url:
        return json.dumps(DAY).encode()
    if "GetContentEntityByYMD/20261125" in url:
        return json.dumps(SEN_DAY).encode()
    if "GetContentEntityByYMD" in url:
        return json.dumps({"ContentEntityDatas": []}).encode()
    if "GetStreamData" in url:
        return json.dumps(STREAMS).encode()
    raise AssertionError(url)


class Layout(unittest.TestCase):
    def test_the_sitting_not_question_period_or_a_committee(self):
        self.assertEqual(pv.sitting(datetime.date(2026, 12, 2), get)["id"], 46201)
        self.assertEqual(pv.sitting(datetime.date(2026, 11, 25), get, "Senate")["id"], 15769)
        self.assertIsNone(pv.sitting(datetime.date(2026, 12, 5), get))

    def test_floor_video_in_full_height_and_the_recordings_clock_start(self):
        url, start = pv.floor_stream(46201, get)
        self.assertIn("pvvodhoc-fl", url)
        self.assertIn("_VH.mp4", url)
        self.assertEqual(start, datetime.datetime(2026, 12, 2, 14, 1, 58))

    def test_hansard_time_to_seconds_into_the_recording(self):
        rec = datetime.datetime(2026, 11, 30, 11, 0, 58)
        self.assertEqual(pv.clock_offset(datetime.date(2026, 11, 30), "23:15", rec), 44042.0)
        self.assertEqual(pv.clock_offset(datetime.date(2026, 11, 30), "24:25", rec), 48242.0)   # after midnight

    def test_only_the_segments_over_the_window(self):
        segs = pv.segments(CHUNKS)
        self.assertEqual(segs[3][2], "media_3.ts?audioindex=2")
        got = pv.window(segs, 100.0, 160.0)
        self.assertEqual([s[2].split("?")[0] for s in got], ["media_9.ts", "media_10.ts", "media_11.ts",
                                                            "media_12.ts", "media_13.ts", "media_14.ts",
                                                            "media_15.ts"])

    def test_the_window_runs_from_before_the_time_through_the_guessed_length(self):
        w = pv.speech_window(datetime.date(2026, 12, 2), "15:20", 600, get)
        at = (15 * 3600 + 20 * 60) - (14 * 3600 + 1 * 60 + 58)
        self.assertEqual(w["start_s"], at - pv.BEFORE)
        self.assertEqual(w["end_s"], at + pv.HANSARD_STEP + 240.0)
        self.assertTrue(w["page"].endswith("/20261202/-1/46201"))
        long = pv.speech_window(datetime.date(2026, 12, 2), "15:20", 10000, get)
        self.assertLessEqual(long["end_s"] - long["start_s"], pv.CAP + pv.BEFORE)


class Polite(unittest.TestCase):
    class Resp:
        def __init__(self, body):
            self.body = body

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return self.body

    def test_five_seconds_between_requests_and_our_own_name(self):
        slept, seen, now = [], [], [100.0]
        opener = lambda req, timeout: (seen.append(req.get_header("User-agent")), self.Resp(b"{}"))[1]
        g = pv.Polite(opener=opener, sleep=lambda s: (slept.append(s), now.__setitem__(0, now[0] + s)),
                      clock=lambda: now[0])
        g("https://x/1")
        now[0] += 1.0
        g("https://x/2")
        self.assertEqual(slept, [4.0])
        self.assertTrue(all(ua.startswith("CitizenGO") for ua in seen))

    def test_a_refusal_stops_everything(self):
        def opener(req, timeout):
            raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, None)
        with self.assertRaises(pv.Refused):
            pv.Polite(opener=opener, sleep=lambda s: None)("https://x")


def store():
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
        CREATE TABLE ca_members (person_id, name, party, constituency, last_seen);
        CREATE TABLE ca_senators (person_id, name, affiliation, province, last_seen);
        INSERT INTO ca_members VALUES ('105120', 'Leslyn Lewis', 'Conservative', 'Haldimand—Norfolk', '2026-12-01');
        INSERT INTO ca_senators VALUES ('senator-2818', 'Housakos, Leo', 'C', 'Quebec', '2026-12-01');
        CREATE TABLE ca_speeches (speech_id, sitting_key, date, time, text, person_id, chamber, forum);
        INSERT INTO ca_speeches VALUES ('13746947', '45-1-175', '2026-11-30', '23:15',
            'Mr. Speaker, I rise to speak to Bill C-36.', '105120', NULL, NULL);
        INSERT INTO ca_speeches VALUES ('99', '45-1-175', '2026-11-30', '16:00', 'A committee remark.', '105120',
            'commons', 'committee');
    """)
    return conn


class Request(unittest.TestCase):
    def setUp(self):
        self.asked = []

    def window(self, day, hhmm, words, get, house):
        self.asked.append((day, hhmm, house))
        return {"hls": "https://v/playlist.m3u8", "start_s": 1.0, "end_s": 2.0, "page": "https://parlvu/x",
                "event": 1}

    def test_an_mp_by_name_and_day(self):
        req = fc.ca_floor({"text": "clip Leslyn Lewis on 30 November, Canada"}, store(),
                          today=datetime.date(2026, 12, 4), window=self.window,
                          src={"ca": {"status": "manual", "credit": "Video: House of Commons of Canada"}})
        self.assertEqual((req["kind"], req["house"], req["date"]), ("ca-parlvu", "Commons", "2026-11-30"))
        self.assertEqual(self.asked, [(datetime.date(2026, 11, 30), "23:15", "Commons")])   # the floor speech
        self.assertIn("#Int-13746947", req["link"])
        self.assertIn("ParlVU", req["found"])

    def test_not_about_canada_is_not_ours(self):
        self.assertIsNone(fc.ca_floor({"text": "clip Kemi Badenoch at PMQs"}, store(), window=self.window))
        self.assertIsNone(fc.fetched({"text": "clip Kemi Badenoch at PMQs"}, store()))

    def test_a_refusal_is_said_and_nothing_more_is_tried(self):
        def refused(*a):
            raise pv.Refused("ParlVU refused the request (HTTP 403)")
        with self.assertRaises(ValueError) as e:
            fc.ca_floor({"text": "clip Leslyn Lewis on 30 November, Canada"}, store(),
                        today=datetime.date(2026, 12, 4), window=refused, src={})
        self.assertIn("I've stopped", str(e.exception))


if __name__ == "__main__":
    unittest.main()
