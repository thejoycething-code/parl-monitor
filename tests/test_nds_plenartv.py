"""Niedersachsen's Plenar-TV (src/nds_plenartv.py), against its API as read on 7 December 2026: the 2026 sessions,
the 38th Tagungsabschnitt and the 101st sitting of 17 November 2026 (trimmed to Julia Retzlaff's items and the
President's)."""

import datetime
import os
import shutil
import tempfile
import unittest
from unittest import mock

from src import file_clips as fc
from src import nds_plenartv as nv

HERE = os.path.join(os.path.dirname(__file__), "fixtures", "de_ni")
DAY = datetime.date(2026, 11, 17)


def _read(name):
    with open(os.path.join(HERE, name), "rb") as fh:
        return fh.read()


def api(url):
    known = {nv.API + "/session/year/2026": "sessions-2026.json",
             nv.API + "/session/c0fac12f-4e20-4bf9-9c2c-8e12c8853740": "session-c0fac12f-4e20-4bf9-9c2c-8e12c8853740.json",
             nv.API + "/meeting/1816ddb7-d718-49d3-bbb2-44a21e5f007f": "meeting-1816ddb7-d718-49d3-bbb2-44a21e5f007f.json"}
    if url in known:
        return _read(known[url])
    raise AssertionError("not fetched in these tests: %s" % url)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        patcher = mock.patch.object(nv, "RAW", self.tmp)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def find(self, day, name):
        return nv.find(day, name, get=api, sleep=lambda s: None)


class Api(Base):
    def test_a_members_speeches_by_name(self):
        got = self.find(DAY, "Julia Retzlaff")
        self.assertTrue(got["sat"])
        self.assertEqual([(t["start"], t["end"], t["stream"]) for t in got["turns"]],
                         [(2074.0, 2359.0, "session38_meeting101_15251"), (5881.0, 6211.0, "session38_meeting101_8545")])
        self.assertEqual(got["turns"][0]["party"], "SPD")

    def test_the_chair_is_not_a_speech(self):
        self.assertEqual(self.find(DAY, "Hanna Naber")["turns"], [])

    def test_a_day_without_a_sitting(self):
        self.assertEqual(self.find(datetime.date(2026, 11, 20), "Julia Retzlaff"), {"sat": False, "turns": []})

    def test_the_servers_trim_and_where_the_speech_falls_in_it(self):
        url, a, b = nv.window({"start": 5881.0, "end": 6211.0, "stream": "session38_meeting101_8545", "offset": 0})
        self.assertEqual(url, "https://vod.plenartv.de/stream/session38_meeting101_8545/index.m3u8?&start=5871&end=6221")
        # start=5880 answered index587.ts first: segment N starts at 10 N seconds
        self.assertAlmostEqual(nv.lead("#EXTM3U\n#EXTINF:10.0,\nindex587.ts\n", a), 11.0)
        with self.assertRaises(ValueError):
            nv.lead("#EXTM3U\n", a)


class Request(Base):
    def test_the_longest_speech(self):
        req = fc.nds_floor({"text": "clip Julia Retzlaff in the Landtag Niedersachsen on 17 November"}, None,
                           today=datetime.date(2026, 12, 7), find=self.find)
        self.assertEqual((req["kind"], req["country"]), ("nds-plenartv", "de-ni"))
        self.assertEqual((req["source"]["start"], req["source"]["end"]), (5881.0, 6211.0))
        self.assertIn("session38_meeting101_8545", req["source"]["hls"])
        self.assertIn("(2 speeches: the longest)", req["found"])
        self.assertEqual(req["settings"]["credit"], "Niedersächsischer Landtag")
        self.assertNotIn("Warning", req["found"])

    def test_others_pass_and_absence_is_said(self):
        self.assertIsNone(fc.nds_floor({"text": "clip Friedrich Merz in the Bundestag on 3 December"}, None))
        with self.assertRaisesRegex(ValueError, "couldn't find"):
            fc.nds_floor({"text": "clip Jane Doe in the Landtag Niedersachsen on 17 November"}, None,
                         today=datetime.date(2026, 12, 7), find=self.find)


if __name__ == "__main__":
    unittest.main()
