"""src/us_relay.py: pages of US-only legislature sites through a GitHub runner (11 December 2026)."""

import json
import os
import tempfile
import unittest

import yaml

from src import us_relay as ur

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LISTED = {"malegislature.gov"}
LIST = "https://malegislature.gov/Events/Sessions/List/a/b"


class Refused(OSError):
    code = 403


class OnTheRunner(unittest.TestCase):
    def test_only_listed_https_hosts(self):
        self.assertTrue(ur.allowed(LIST, LISTED))
        for url in ("http://malegislature.gov/", "https://evil.example/", "https://malegislature.gov.evil.example/",
                    "https://malegislature.gov@evil.example/", "file:///etc/passwd"):
            self.assertFalse(ur.allowed(url, LISTED), url)
        self.assertLessEqual({"malegislature.gov", "video.legislature.ne.gov"}, ur.hosts())
        self.assertEqual({"5b73e41adb3b9.streamlock.net", "insession.idaho.gov", "webservices.ncleg.gov"}, ur.hosts(media=True))

    def test_follows_listed_links_from_the_seeds_only(self):
        pages = {LIST: '<a href="/D/1">x</a><a href="/D/1">x</a><a href="https://evil.example/D/2">y</a><a href="/z">',
                 "https://malegislature.gov/D/1": '<a href="/D/9">'}
        with tempfile.TemporaryDirectory() as tmp:
            ur.run([LIST], r"/D/\d+$", tmp, listed=LISTED, get=pages.__getitem__, pause=0)
            self.assertEqual(pages, ur.read(tmp))

    def test_a_refusal_stops_the_host_and_is_not_half_an_answer(self):
        asked = []

        def get(url):
            asked.append(url)
            raise Refused("HTTP Error 403")
        with tempfile.TemporaryDirectory() as tmp:
            ur.run([LIST, LIST + "2"], "", tmp, listed=LISTED, get=get, pause=0)
            self.assertEqual([LIST], asked)
            with self.assertRaises(OSError):
                ur.read(tmp)


    def test_an_optional_page_that_does_not_exist(self):
        one, two = "https://www.house.texas.gov/a", "https://www.house.texas.gov/b"
        with tempfile.TemporaryDirectory() as tmp:
            def index(error):
                with open(os.path.join(tmp, "000"), "w") as fh:
                    fh.write("[]")
                with open(os.path.join(tmp, "index.json"), "w") as fh:
                    json.dump({one: {"file": "000"}, two: {"error": error}}, fh)
            index("HTTP Error 400: Bad Request")
            self.assertEqual({one: "[]", two: ""}, ur.read(tmp, optional=[two]))
            with self.assertRaises(OSError):
                ur.read(tmp)
            index("HTTP Error 403: Forbidden")
            with self.assertRaises(OSError):
                ur.read(tmp, optional=[two])

    def test_a_slow_page_is_asked_twice(self):
        answers = [OSError("The read operation timed out"), "late"]

        def get(url):
            got = answers.pop(0)
            if isinstance(got, Exception):
                raise got
            return got
        with tempfile.TemporaryDirectory() as tmp:
            ur.run([LIST], "", tmp, listed=LISTED, get=get, pause=0)
            self.assertEqual({LIST: "late"}, ur.read(tmp))


class OnTheMini(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.calls = []

    def gh(self, conclusion="success"):
        def gh(args):
            self.calls.append(args)
            if args[1] == "list":
                token = next(a for a in self.calls[0] if a.startswith("token=")).split("=")[1]
                return json.dumps([{"databaseId": 1, "displayTitle": "US relay other", "status": "completed",
                                    "conclusion": "failure"},
                                   {"databaseId": 7, "displayTitle": "US relay " + token, "status": "completed",
                                    "conclusion": conclusion}])
            if args[1] == "download":
                self.assertEqual("7", args[2])
                out = args[args.index("-D") + 1]
                for name, text in (("index.json", json.dumps({LIST: {"file": "000"}})), ("000", "hello")):
                    with open(os.path.join(out, name), "w") as fh:
                        fh.write(text)
            return ""
        return gh

    def test_one_run_then_kept(self):
        for _ in range(2):
            self.assertEqual({LIST: "hello"}, ur.fetch([LIST], gh=self.gh(), cache=self.tmp.name, sleep=lambda s: None))
        self.assertEqual(["run", "list", "download"], [c[1] for c in self.calls])

    def test_a_failed_run(self):
        with self.assertRaises(OSError):
            ur.fetch([LIST], gh=self.gh("failure"), cache=self.tmp.name, sleep=lambda s: None)
        self.assertEqual([], os.listdir(self.tmp.name))

    def test_an_unlisted_host_is_never_dispatched(self):
        with self.assertRaises(ValueError):
            ur.fetch(["https://example.org/"], gh=self.gh(), cache=self.tmp.name)
        self.assertEqual([], self.calls)


MEDIA = "https://5b73e41adb3b9.streamlock.net/archive/_definst_/2026/S/x.mp4/playlist.m3u8"


class Recordings(unittest.TestCase):
    def test_only_marked_hosts(self):
        self.assertTrue(ur.carries(MEDIA))
        self.assertFalse(ur.carries("https://malegislature.gov/x.mp4"))
        for call in (lambda: ur.sound("https://malegislature.gov/x", "o"), lambda: ur.cut("https://x.org/", 1, 2, "o"),
                     lambda: ur.run_media("sound", "https://malegislature.gov/x", "", "", "o")):
            with self.assertRaises(ValueError):
                call()

    def test_a_cut_of_an_hour_at_most(self):
        with tempfile.TemporaryDirectory() as tmp:
            for lo, hi in (("5", "4"), ("-1", "4"), ("0", "3700"), ("nan", "4")):
                with self.assertRaises(ValueError):
                    ur.run_media("cut", MEDIA, lo, hi, tmp)

    def test_the_lane_cuts_it_on_the_runner(self):
        from unittest import mock
        from src import be_video
        with mock.patch.object(ur, "_ask") as ask:
            be_video.fetch_stretch(MEDIA, 10, 70.5, "out.mp4", "ffmpeg")
        self.assertEqual({"mode": "cut", "urls": MEDIA, "lo": "10.000", "hi": "70.500"}, ask.call_args[0][0])

    def test_the_hearer_hears_the_runners_sound(self):
        from unittest import mock
        from src import heard
        with mock.patch.object(ur, "sound", return_value="/t/source.ogg") as sound, \
                mock.patch.object(heard.subprocess, "run") as run:
            heard._audio({"url": MEDIA}, "/t/a.wav", "ffmpeg")
        sound.assert_called_once()
        self.assertIn("/t/source.ogg", run.call_args[0][0])
        self.assertNotIn("-user_agent", run.call_args[0][0])


class SoundOnly(unittest.TestCase):
    """North Carolina's House keeps MP3s: the cut is given a picture."""

    def test_a_cut_of_an_mp3_shows_its_waveform(self):
        ran = []
        with tempfile.TemporaryDirectory() as tmp:
            ur.run_media("cut", "https://webservices.ncleg.gov/ViewDocSiteFile/120237", "10", "40", tmp,
                         sh=lambda cmd, **kw: ran.append(cmd))
        self.assertIn("showwaves", " ".join(ran[0]))
        self.assertEqual("30.000", ran[0][ran[0].index("-t") + 1])
        self.assertFalse(ur.sound_only("https://insession.idaho.gov/x.mp4"))


class TheWorkflow(unittest.TestCase):
    def test_small_and_read_only(self):
        with open(os.path.join(ROOT, ".github", "workflows", ur.WORKFLOW), encoding="utf-8") as fh:
            text = fh.read()
        doc = yaml.safe_load(text)
        self.assertEqual({"contents": "read"}, doc["permissions"])
        self.assertLessEqual(doc["jobs"]["fetch"]["timeout-minutes"], 25)
        self.assertNotIn("${{ secrets", text)
        for step in doc["jobs"]["fetch"]["steps"]:      # the inputs reach the shell as environment only
            self.assertNotIn("inputs.", step.get("run", ""))


if __name__ == "__main__":
    unittest.main()
