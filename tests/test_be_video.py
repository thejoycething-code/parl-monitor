"""The Belgian Chamber's plenary video (src/be_video.py), against the Chamber's archive API: the listing on 5
December 2026 (trimmed) and the plenary of 3 December 2026 (56-020590-P153) with its event table."""

import datetime
import os
import shutil
import tempfile
import unittest
from unittest import mock

from src import be_video as bv
from src import file_clips as fc

HERE = os.path.join(os.path.dirname(__file__), "fixtures", "be_video")
DAY = datetime.date(2026, 12, 3)


def _read(name):
    with open(os.path.join(HERE, name), "rb") as fh:
        return fh.read()


def chamber(url):
    if url == bv.API + "?limit=50":
        return _read("archive-20261205.json")
    if url == bv.API + "/56-020590-P153":
        return _read("meeting-56-020590-P153.json")
    raise AssertionError("not fetched in these tests: %s" % url)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        patcher = mock.patch.object(bv, "RAW", self.tmp)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)


class Archive(Base):
    def test_the_days_plenary(self):
        got = bv.plenaries(DAY, chamber, lambda _s: None)
        self.assertEqual([m["key"] for m in got], ["56-020590-P153"])     # the committees (U) are not plenaries
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "2026-12-03", "archive-0.json")))

    def test_a_members_turns(self):
        m = bv.meeting("56-020590-P153", DAY, chamber)
        got = bv.turns(m, "Wouter Vermeersch")
        self.assertEqual(len(got), 7)
        a, b, label, party = got[0]
        self.assertEqual((a, b, party), (7177.0, 7177.0 + bv.LONGEST, "VB"))   # 01:59:37, capped at 15 minutes
        self.assertEqual(got[1][:2], (11792.0, 12061.0))                         # 03:16:32 to just before the next

    def test_names(self):
        self.assertEqual(bv.speaker_name("min. Annelies VERLINDEN"), "Annelies Verlinden")
        self.assertEqual(bv.speaker_name("1M Bart DE WEVER"), "Bart De Wever")
        self.assertEqual(bv.speaker_name("Jean-Marie DEDECKER (Onafhankelijk)"), "Jean-Marie Dedecker")
        m = bv.meeting("56-020590-P153", DAY, chamber)
        self.assertEqual(bv.turns(m, "Bart De Wever")[0][:2], (1587.0, 1746.0))
        self.assertEqual(bv.turns(m, "Président"), [])                           # never the chair


class Request(Base):
    def test_a_member_by_day(self):
        tag = {"text": "<@U0CLE85KQEQ> clip Wouter Vermeersch in the Belgian Chamber on 3 December"}
        req = fc.be_floor(tag, None, today=datetime.date(2026, 12, 5),
                          find=lambda d, n, **kw: bv.find(d, n, get=chamber, sleep=lambda _s: None, **kw))
        self.assertEqual((req["kind"], req["country"], req["date"]), ("be-chamber", "be", "2026-12-03"))
        self.assertEqual(req["source"]["mp4"], "https://www1.lachambre.be/broadcast_lq_x/56/020590-P153.mp4")
        self.assertEqual((req["from_s"], req["to_s"]), (7177.0, 8077.0))
        self.assertEqual(req["member"]["party"], "VB")
        self.assertIn("(7 turns: the longest)", req["found"])

    def test_not_found_says_so(self):
        tag = {"text": "clip Wouter Vermeersch in the Belgian Chamber on 4 December"}
        with self.assertRaises(ValueError):
            fc.be_floor(tag, None, today=datetime.date(2026, 12, 5), find=lambda d, n, **kw: [])

    def test_not_belgium(self):
        self.assertIsNone(fc.be_floor({"text": "clip Kemi Badenoch at PMQs yesterday"}, None))

    def test_the_lane_fetches_it(self):
        from tools import live_clip
        self.assertIn("be-chamber", live_clip.FETCHED)


if __name__ == "__main__":
    unittest.main()


class Fetch(unittest.TestCase):
    def test_a_tls_refusal_is_tried_with_another_ffmpeg(self):
        import subprocess
        calls = []

        def run(cmd, **_kw):
            calls.append(cmd[0])
            if cmd[0] == "/bundled/ffmpeg":
                return subprocess.CompletedProcess(cmd, 251, "", "Unable to negotiate TLS/SSL session: -9806")
            return subprocess.CompletedProcess(cmd, 0, "", "")
        with mock.patch("subprocess.run", side_effect=run), mock.patch("shutil.which", return_value="/sys/ffmpeg"), \
                mock.patch("os.path.exists", return_value=True):
            bv.fetch_stretch(bv.MP4 % "56/020590-P153.mp4", 1587, 1746, "/tmp/x.mp4", "/bundled/ffmpeg")
        self.assertEqual(calls, ["/bundled/ffmpeg", "/sys/ffmpeg"])

    def test_any_other_failure_is_raised(self):
        import subprocess
        with mock.patch("subprocess.run", return_value=subprocess.CompletedProcess([], 1, "", "No such file")), \
                mock.patch("shutil.which", return_value="/sys/ffmpeg"), mock.patch("os.path.exists", return_value=True):
            with self.assertRaises(subprocess.CalledProcessError):
                bv.fetch_stretch("https://x/y.mp4", 0, 10, "/tmp/x.mp4", "/bundled/ffmpeg")


def chamber_20(url):            # the listing of 20 December 2026, the Justice committee of 16 December (56-020660-U2335)
    if url == bv.API + "?limit=50":
        return _read("archive-20261220.json")
    if url == bv.API + "/56-020660-U2335":
        return _read("meeting-56-020660-U2335.json")
    if url.startswith(bv.API + "/"):
        return b'{"eventTable": {"topics": []}, "stream": "x.mp4"}'       # the day's other meetings: nobody asked spoke
    raise AssertionError("not fetched in these tests: %s" % url)


class Committees(Base):         # 20 December 2026
    DAY = datetime.date(2026, 12, 16)

    def find(self, d, n, **kw):
        return bv.find(d, n, get=chamber_20, sleep=lambda _s: None, **kw)

    def test_the_days_committees(self):
        got = bv.plenaries(self.DAY, chamber_20, lambda _s: None, kinds=("U",))
        self.assertIn("56-020660-U2335", [m["key"] for m in got])
        self.assertNotIn("56-020675-P158", [m["key"] for m in got])

    def test_a_name_given_surname_first_and_the_chair_left_out(self):
        m = bv.meeting("56-020660-U2335", self.DAY, chamber_20)
        self.assertEqual(13 * 60 + 43, bv.turns(m, "Arthur Orlians")[0][0])
        self.assertEqual([], bv.turns(m, "président"))

    def test_a_committee_after_the_plenary(self):
        req = fc.be_floor({"text": "clip Arthur Orlians in the Belgian Chamber on 16 December"}, None,
                          today=datetime.date(2026, 12, 20), find=self.find)
        self.assertEqual("https://www1.lachambre.be/broadcast_lq_x/56/020660-U2335.mp4", req["source"]["mp4"])
        self.assertIn("in the Chamber's committee, 16 December 2026 (Justice -  Questions orales)", req["found"])
        req = fc.be_floor({"text": "clip Marijke Dillen in the Belgian Chamber on 16 December"}, None,
                          today=datetime.date(2026, 12, 20), find=self.find)
        self.assertEqual("Marijke Dillen", req["name"])          # the table's "Dillen Marijke", as asked

    def test_a_committee_asked_for_is_searched_first(self):
        asked = []
        fc.be_floor({"text": "clip Arthur Orlians at the Belgian Chamber's justice committee on 16 December"}, None,
                    today=datetime.date(2026, 12, 20), find=lambda d, n, **kw: asked.append(kw["kinds"]) or self.find(d, n, **kw))
        self.assertEqual([("U",)], asked)
