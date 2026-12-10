"""Ohio's House and Senate from The Ohio Channel by name and day (src/oh_channel.py, file_clips.oh_floor), on
replies read through the US in-country route 10 December 2026: the Senate's session of 2 December 2026 (two
parts; the markers name each member given the floor), the House's of the same day, and the House's farewell event
of 8 December (not a floor session)."""

import datetime
import json
import os
import subprocess
import unittest
from unittest import mock

from src import be_video
from src import file_clips as fc
from src import heard
from src import oh_channel as oc

FX = os.path.join(os.path.dirname(__file__), "fixtures", "oh_channel")
DAY = datetime.date(2026, 12, 2)
TODAY = datetime.date(2026, 12, 10)
MP4 = "https://www.ohiochannel.org/api/public/assets/programming/programs/video/720p/%d.mp4"


def read(name):
    with open(os.path.join(FX, name), encoding="utf-8") as fh:
        return fh.read()


def get(url):
    for cc, series in oc.SERIES.items():
        for day in (DAY, datetime.date(2026, 12, 8), datetime.date(2025, 11, 19)):
            if url == oc.programs_url(cc, day):
                return read("programs-%d-%s.json" % (series, day.isoformat()))
    for pid in (213033, 213034, 213117):
        if url == oc.program_url(pid):
            return read("program-%d.json" % pid)
        if url == oc.markers_url(pid):
            return read("markers-%d.json" % pid)
    raise OSError("404 " + url)


class Parsing(unittest.TestCase):
    def test_floor_sessions_of_the_day_in_order(self):
        doc = json.loads(read("programs-25-2026-12-02.json"))
        self.assertEqual([213033, 213117], [p[0] for p in oc.floor_programs(doc, DAY)])
        self.assertEqual([], oc.floor_programs(doc, datetime.date(2026, 12, 3)))

    def test_parts_named_with_the_chamber(self):
        doc = json.loads(read("programs-25-2025-11-19.json"))
        got = oc.floor_programs(doc, datetime.date(2025, 11, 19))
        self.assertEqual(["11-19-2025", "Ohio Senate - 11-19-2025 part 2", "Ohio Senate - 11-19-2025 part 3",
                          "Ohio Senate - 11-19-2025 part 4"], [p[1] for p in got])

    def test_other_programmes_left_out(self):
        doc = json.loads(read("programs-26-2026-12-08.json"))
        self.assertEqual([], oc.floor_programs(doc, datetime.date(2026, 12, 8)))

    def test_media_is_the_720p_mp4_on_the_channel(self):
        self.assertEqual(MP4 % 213033, oc.media(json.loads(read("program-213033.json"))))
        self.assertIsNone(oc.media({}))

    def test_names(self):
        p = {"firstName": "Andrew", "lastName": "Brenner", "displayName": "Andrew Brenner"}
        for asked in ("Brenner", "Andrew Brenner", "Senator Brenner", "A Brenner"):
            self.assertTrue(oc.same_member(asked, p), asked)
        self.assertFalse(oc.same_member("Kent Brenner", p))
        self.assertFalse(oc.same_member("Smith", p))
        self.assertTrue(oc.same_member("Paula Hicks-Hudson", {"firstName": "Paula", "lastName": "Hicks-Hudson"}))
        self.assertTrue(oc.same_member("Catherine Ingram", {"firstName": "Catherine", "lastName": "Ingram",
                                                            "displayName": "Catherine D. Ingram"}))

    def test_turns_run_to_the_next_marker(self):
        doc = json.loads(read("markers-213033.json"))
        got = oc.turns(doc, "Steve Wilson", 15180)
        self.assertIn((1054.0, 1121.0), got)              # after Blessing, before Gavarone's moment of silence
        self.assertIn((5324.0, 6346.0), got)              # his farewell remarks, to the recess
        for a, b in oc.turns(doc, "Brenner", 15180):
            self.assertLess(a, b)
        self.assertEqual([], oc.turns(doc, "Nobody Atall", 15180))


class Find(unittest.TestCase):
    def test_find_across_parts(self):
        got = oc.find("us-oh-sen", DAY, "Ingram", get=get)
        self.assertTrue(got["sat"])
        self.assertEqual("Catherine D. Ingram", got["who"])
        self.assertTrue(all(mp4 == MP4 % 213033 for _a, _b, mp4 in got["turns"]))
        self.assertIn((817.0, 919.0, MP4 % 213033), got["turns"])

    def test_house(self):
        got = oc.find("us-oh-house", DAY, "Brian Lampton", get=get)
        self.assertEqual((178.0, 386.0, MP4 % 213034), got["turns"][0])


class Floor(unittest.TestCase):
    def setUp(self):
        self.find = lambda cc, day, name: oc.find(cc, day, name, get=get)
        self.src = {"us-oh-sen": {"name": "Ohio Senate", "advocacy": "banned",
                                  "advocacy_quote": 'The Ohio Channel bars use of its footage "for political purposes"'}}

    def test_by_name_and_day(self):
        req = fc.oh_floor({"text": "clip Steve Wilson in the Ohio Senate on 2 December"}, None, today=TODAY,
                          src=self.src, find=self.find)
        self.assertEqual(("isilive", "us-oh-sen", MP4 % 213033), (req["kind"], req["country"], req["source"]["mp4"]))
        self.assertEqual((5324.0, 6346.0), (req["from_s"], req["to_s"]))
        self.assertIn("The Ohio Channel", req["found"])
        self.assertIn("political", req["found"])          # the Channel's terms, as a warning

    def test_house_farewell_is_no_session(self):
        with self.assertRaises(ValueError) as e:
            fc.oh_floor({"text": "clip Brian Lampton in the Ohio House on 8 December"}, None, today=TODAY, src={},
                        find=self.find)
        self.assertIn("no Ohio House of Representatives floor session on 8 December", str(e.exception))

    def test_not_given_the_floor(self):
        with self.assertRaises(ValueError) as e:
            fc.oh_floor({"text": "clip Jane Nobody in the Ohio Senate on 2 December"}, None, today=TODAY, src={},
                        find=self.find)
        self.assertIn("couldn't find Jane Nobody", str(e.exception))

    def test_other_states_left_alone(self):
        self.assertIsNone(fc.oh_floor({"text": "clip Smith in the Oregon Senate on 2 December"}, None))

    def test_in_the_fetchers_before_the_attached_file_answer(self):
        self.assertLess(fc.FETCHERS.index("oh_floor"), fc.FETCHERS.index("us_state_floor"))

    def test_config_entries(self):
        src = fc.sources()
        for cc in ("us-oh-house", "us-oh-sen"):
            self.assertEqual("oh-channel", src[cc]["fetch"])
            self.assertEqual("banned", src[cc]["advocacy"])
        for cc in ("us-il-house", "us-il-sen"):
            self.assertNotIn("unverified", src[cc]["host"])
            self.assertIn("prior written consent", src[cc]["warning"])


class Route(unittest.TestCase):
    """Every child that reads the Channel's media gets the US route's proxy (src.http.ffmpeg_env(url=...))."""
    ENV = {"GEO_PROXY_US": "127.0.0.1:9251", "PATH": os.environ.get("PATH", "")}

    def test_cut_through_the_route(self):
        seen = {}

        def run(cmd, **kw):
            seen.update(kw["env"])
            return subprocess.CompletedProcess(cmd, 0, "", "")
        with mock.patch.dict(os.environ, self.ENV, clear=True), mock.patch("subprocess.run", run):
            be_video.fetch_stretch(MP4 % 213033, 5324.0, 5400.0, "/nonexistent/out.mp4", "ffmpeg")
        self.assertEqual("http://127.0.0.1:9251", seen.get("https_proxy"))

    def test_heard_through_the_route(self):
        seen = {}

        def run(cmd, **kw):
            seen.update(kw["env"])
            return subprocess.CompletedProcess(cmd, 0, "", "")
        with mock.patch.dict(os.environ, self.ENV, clear=True), mock.patch("subprocess.run", run):
            heard._audio({"url": MP4 % 213033}, "/nonexistent/a.wav", "ffmpeg")
        self.assertEqual("http://127.0.0.1:9251", seen.get("https_proxy"))

    def test_unrouted_hosts_go_direct(self):
        seen = {}

        def run(cmd, **kw):
            seen.update(kw["env"])
            return subprocess.CompletedProcess(cmd, 0, "", "")
        with mock.patch.dict(os.environ, self.ENV, clear=True), mock.patch("subprocess.run", run):
            heard._audio({"url": "https://vod.senate.ca.gov/20260101_Floor.mp4"}, "/nonexistent/a.wav", "ffmpeg")
        self.assertNotIn("https_proxy", seen)


if __name__ == "__main__":
    unittest.main()
