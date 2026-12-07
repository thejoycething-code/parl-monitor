"""The Council of the EU's video site (src/consilium.py), against its own pages for 4 December 2026: the
day's public sessions, the Competitiveness Council's morning session (28805) with each delegation's turn,
and that session's playlists (trimmed)."""

import datetime
import os
import shutil
import tempfile
import unittest
from unittest import mock

from src import consilium as co
from src import file_clips as fc

HERE = os.path.join(os.path.dirname(__file__), "fixtures", "consilium")
DAY = datetime.date(2026, 12, 4)


def _read(name):
    with open(os.path.join(HERE, name), "rb") as fh:
        return fh.read()


def site(url):
    """The site as the fixtures have it."""
    if "/home/en?" in url:
        assert "from=2026-12-04&to=2026-12-05" in url and "page=" not in url, url
        return _read("home-20261204.html")
    if "/event/en/" in url:
        return _read("event-%s.html" % url.rsplit("/", 1)[1])
    for name in ("index", "720p", "a01"):
        if "/%s.m3u8" % name in url:
            return _read("%s-28805.m3u8" % name)
    raise AssertionError("not fetched in these tests: %s" % url)


def no_sleep(_s):
    return None


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        patcher = mock.patch.object(co, "RAW", self.tmp)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)


class Site(Base):
    def test_the_days_public_sessions(self):
        got = co.day_events(DAY, site, no_sleep)
        self.assertEqual([e["publicId"] for e in got], [28803, 28805, 28807, 28808])
        # every page archived before it is read
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "2026-12-04", "home-1.html")))

    def test_a_sessions_turns(self):
        ev = co.event(28805, site, DAY)
        self.assertEqual(ev["category"], "Competitiveness Council")
        self.assertEqual(ev["day"], DAY)
        self.assertIn("Poland", co.delegations(ev))
        poland = co.turns(ev, "Poland")
        self.assertEqual([t[0] for t in poland], ["European Innovation Act", "European Partnerships"])
        self.assertEqual(poland[0][1].strftime("%H:%M:%S"), "09:04:21")

    def test_the_floor_sound_and_the_clock(self):
        ev = co.event(28805, site, DAY)
        r = co.renditions(ev["play"], site, DAY, 28805, sleep=no_sleep)
        self.assertIn("/720p.m3u8", r["video"])
        self.assertIn("/a01.m3u8", r["audio"])          # "Original": the floor, not an interpretation
        # the sound's first segment is dated 75 ms before the picture's: the clip's zero is the earlier
        self.assertEqual(r["zero"].strftime("%H:%M:%S.%f"), "08:43:19.466000")

    def test_naming(self):
        names = ["European Commission", "Ireland", "Poland", "Netherlands"]
        self.assertEqual(co.named("clip Poland at the Competitiveness Council", names), "Poland")
        self.assertEqual(co.named("clip the Commission at the Council on 4 December", names), "European Commission")
        self.assertEqual(co.named("clip the Dutch minister", names), None)
        self.assertEqual(co.named("clip Holland at the Council", names), "Netherlands")

    def test_asked_and_linked(self):
        self.assertTrue(co.asked("clip Poland at the Competitiveness Council on 4 December"))
        self.assertTrue(co.asked("clip https://video.consilium.europa.eu/event/en/28805 from 20:00 to 23:10"))
        self.assertFalse(co.asked("clip the UK at the Security Council yesterday"))
        self.assertFalse(co.asked("clip Mularczyk at the European Parliament"))
        self.assertEqual(co.linked("https://video.consilium.europa.eu/event/en/28805"), 28805)
        self.assertEqual(co.span("from 20:00 to 23:10"), (1200, 1390))
        self.assertEqual(co.span("from 1:20:00 to 1:21:30"), (4800, 4890))


class Request(Base):
    def find(self, day, text, public_id=None):
        return co.find(day, text, get=site, sleep=no_sleep, public_id=public_id)

    def play(self, url, day=None, public_id=""):
        return co.renditions(url, site, day, public_id, sleep=no_sleep)

    def test_a_delegation_by_day(self):
        tag = {"text": "<@U0CLE85KQEQ> clip Poland at the Competitiveness Council on 4 December"}
        req = fc.council_floor(tag, None, today=datetime.date(2026, 12, 5), find=self.find, play=self.play)
        self.assertEqual((req["kind"], req["country"], req["date"]), ("consilium", "eu-council", "2026-12-04"))
        # the session the message names (the JHA Council also sat that day, and Poland spoke there too)
        self.assertEqual(req["link"], "https://video.consilium.europa.eu/event/en/28805")
        # the longer of Poland's two turns, 10:03:58 to 10:07:07, from the sound's first segment at 08:43:19.466
        self.assertAlmostEqual(req["from_s"], 4838.595, places=2)
        self.assertAlmostEqual(req["to_s"] - req["from_s"], 189.784, places=2)
        self.assertEqual(req["member"]["name"], "Poland")
        self.assertEqual(req["member"]["house"], "the Competitiveness Council")
        self.assertEqual(req["settings"]["captions"], "en")             # EU subs default to English
        self.assertEqual(req["settings"]["credit"], "© European Union, 2026 – Source: Council of the EU")
        self.assertIn("Full session: https://video.consilium.europa.eu/event/en/28805", req["settings"]["post_credit"])
        self.assertIn("(2 turns: the longest)", req["found"])

    def test_a_link_with_times(self):
        tag = {"text": "clip https://video.consilium.europa.eu/event/en/28805 from 20:00 to 23:10"}
        req = fc.council_floor(tag, None, today=datetime.date(2026, 12, 5), play=self.play,
                               event=lambda pid: co.event(pid, site))
        self.assertEqual((req["from_s"], req["to_s"]), (1200, 1390))
        self.assertEqual(req["date"], "2026-12-04")

    def test_a_minister_by_name_goes_to_ebs(self):
        tag = {"text": "clip Peter Burke at the Competitiveness Council on 4 December"}
        self.assertIsNone(fc.council_floor(tag, None, today=datetime.date(2026, 12, 5), find=self.find,
                                           play=self.play))

    def test_not_about_the_council(self):
        self.assertIsNone(fc.council_floor({"text": "clip Kemi Badenoch at PMQs yesterday"}, None))
        self.assertIsNone(fc.council_floor({"text": "clip the UK at the Security Council on 2 December"}, None))

    def test_the_lane_fetches_it(self):
        from tools import live_clip
        self.assertIn("consilium", live_clip.FETCHED)


class Sources(unittest.TestCase):
    def test_the_entry(self):
        entry = fc.sources()["eu-council"]
        self.assertEqual(entry["captions"], "en")
        self.assertEqual(entry["fetch"], "consilium")
        self.assertIn("copyright", entry["terms_url"])


if __name__ == "__main__":
    unittest.main()


class Cut(unittest.TestCase):
    def test_the_lane_cuts_with_the_system_ffmpeg(self):
        # the bundled ffmpeg 7.1 cut an empty file from the Council's HLS (5 December 2026)
        from src import avsync
        from tools import live_clip
        req = {"source": {"video": "https://s/720p.m3u8", "audio": "https://s/a01.m3u8"}, "from_s": 10.0, "to_s": 20.0}
        with mock.patch.object(avsync, "system_ffmpeg", return_value="/sys/ffmpeg"), \
                mock.patch.object(avsync, "cut_renditions") as cut:
            live_clip._fetch_consilium(req, "/tmp/x.mp4", "/bundled/ffmpeg", print)
        self.assertEqual(cut.call_args[0][0], "/sys/ffmpeg")
        self.assertIn("CitizenGO", cut.call_args[1]["user_agent"])

    def test_an_empty_cut_is_an_error(self):
        import subprocess
        from src import avsync
        out = tempfile.mktemp(suffix=".mp4")
        self.addCleanup(lambda: os.path.exists(out) and os.remove(out))

        def run(cmd, **_kw):
            if cmd[-1] == out:
                with open(out, "wb") as fh:
                    fh.write(b"\0" * 261)
            return subprocess.CompletedProcess(cmd, 0, "", "")
        with mock.patch("subprocess.run", side_effect=run), mock.patch.object(avsync, "file_start", return_value=0.0), \
                mock.patch.object(avsync, "_first_packets", return_value=[(0.0, 0.04)]):
            with self.assertRaises(ValueError):
                avsync.cut_renditions("ff", "v.m3u8", "a.m3u8", 10, 20, out)
