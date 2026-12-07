"""The South Carolina Senate's floor sessions (src/us_sc_video.py), against the Legislative Services Agency's feed
and its machine transcript of the Senate on 26 May 2026 (key 16579, part 1; trimmed to the opening and the
cloture debate from 6800 s), as read on 6 December 2026."""

import datetime
import os
import shutil
import tempfile
import unittest
from unittest import mock

from src import file_clips as fc
from src import us_sc_video as sv

HERE = os.path.join(os.path.dirname(__file__), "fixtures", "us_sc")
DAY = datetime.date(2026, 5, 26)
MP4 = "https://video.scstatehouse.gov/mp4/20260526SSenate16579_1.mp4"


def _read(name):
    with open(os.path.join(HERE, name), "rb") as fh:
        return fh.read()


def lsa(url):
    if url == sv.FEED % "senate":
        return _read("senate-feed.xml")
    if url == sv.TRANSCRIPT % ("16579", 1):
        return _read("transcript-16579-1.json")
    raise AssertionError("not fetched in these tests: %s" % url)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        patcher = mock.patch.object(sv, "RAW", self.tmp)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)


class Transcript(Base):
    def setUp(self):
        super().setUp()
        self.doc = sv.transcript(DAY, "16579", 1, get=lsa)

    def test_the_session_from_the_feed(self):
        self.assertEqual(sv.sessions("us-sc-sen", DAY, get=lsa), [{"mp4": MP4, "key": "16579", "part": 1}])
        self.assertEqual(sv.sessions("us-sc-sen", datetime.date(2026, 5, 24), get=lsa), [])

    def test_the_chair(self):
        self.assertEqual(sv.chair(self.doc["entries"]), "S2")

    def test_a_speech_at_the_well_split_across_voices_is_one_turn(self):
        # Grooms: recognised at 8301, answers from his desk, then speaks from 8344 to his motion for cloture
        self.assertEqual([(round(a), round(b)) for a, b in sv.turns(self.doc, "Larry Grooms")], [(8343, 8484)])

    def test_recognised_by_county_and_name(self):
        self.assertEqual([(round(a), round(b)) for a, b in sv.turns(self.doc, "Richard Cash")], [(7411, 8299)])

    def test_asking_minutes_for_another_member_is_not_a_turn(self):
        # Rankin, at 7220, asks four more minutes for the Senator from Darlington, who goes on
        self.assertEqual([(round(a), round(b)) for a, b in sv.turns(self.doc, "Luke Rankin")], [(542, 586)])

    def test_the_roll_call_is_no_ones_turn(self):
        self.assertEqual(sv.turns(self.doc, "Adams"), [])

    def test_an_unknown_schema_is_refused(self):
        with self.assertRaises(ValueError):
            sv.transcript(DAY, "16579", 1, get=lambda u: b'{"error": true}')


class Request(Base):
    def test_the_stretch_in_words_and_the_file_asked_for(self):
        # the video host answers automated requests with a browser check: the lane names the stretch
        tag = {"text": "clip Richard Cash in the South Carolina Senate on 26 May"}
        with self.assertRaises(ValueError) as got:
            fc.us_sc_floor(tag, None, today=datetime.date(2026, 12, 6),
                           find=lambda cc, d, n: sv.find(cc, d, n, get=lsa))
        msg = str(got.exception)
        self.assertIn("from 2:03:30 to 2:18:19", msg)
        self.assertIn("https://www.scstatehouse.gov/video/archives.php?key=16579&part=1", msg)
        self.assertIn("clip Richard Cash in the South Carolina Senate from 2:03:30 to 2:18:19", msg)

    def test_no_session_and_not_found(self):
        with self.assertRaisesRegex(ValueError, "no floor session"):
            fc.us_sc_floor({"text": "clip Richard Cash in the South Carolina Senate on 24 May"}, None,
                           today=datetime.date(2026, 12, 6), find=lambda cc, d, n: sv.find(cc, d, n, get=lsa))
        with self.assertRaisesRegex(ValueError, "couldn't find"):
            fc.us_sc_floor({"text": "clip Jane Doe in the South Carolina Senate on 26 May"}, None,
                           today=datetime.date(2026, 12, 6), find=lambda cc, d, n: sv.find(cc, d, n, get=lsa))

    def test_other_states_pass(self):
        self.assertIsNone(fc.us_sc_floor({"text": "clip John Laird in the California Senate on 28 August"}, None))


if __name__ == "__main__":
    unittest.main()
