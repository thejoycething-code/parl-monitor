"""Clips cut from a video attached to a James Bot message (src/file_clips.py), 3 December 2026."""

import datetime
import importlib.util
import json
import os
import sqlite3
import tempfile
import unittest

from src import file_clips as fc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = datetime.date(2026, 12, 3)
SRC = {"ca": {"status": "manual", "credit": "Video: House of Commons of Canada", "logo": True,
              "post_credit": "Video: House of Commons of Canada (excerpt, captioned).", "language": "en"},
       "fr": {"status": "allowed", "edits": "trim-only", "credit": "Archives audiovisuelles", "logo": False},
       "au": {"status": "needs-agreement"},
       "be": {"status": "needs-agreement"}}


def live_clip():
    spec = importlib.util.spec_from_file_location("live_clip", os.path.join(ROOT, "tools", "live_clip.py"))
    lc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lc)
    return lc


def store():
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
        CREATE TABLE ca_members (person_id, name, party, constituency, province, first_seen, last_seen);
        CREATE TABLE ca_senators (person_id, name, affiliation, province, first_seen, last_seen);
        CREATE TABLE ca_speeches (speech_id, sitting_key, date, time, person_id, speaker, party, text);
        INSERT INTO ca_members VALUES ('25467', 'Garnett Genuis', 'Conservative', 'Sherwood Park', 'AB',
                                       '2025-05-01', '2026-12-01');
        INSERT INTO ca_members VALUES ('1', 'Old Member', 'Liberal', 'Gone', 'ON', '2019-01-01', '2021-01-01');
        INSERT INTO ca_senators VALUES ('s1', 'Denise Batters', 'CPC', 'SK', '2025-01-01', '2026-11-30');
        INSERT INTO ca_speeches VALUES ('13753667', '45-1-177', '2026-12-02', '14:20', '25467',
                                        'Garnett Genuis', 'Conservative', 'Mr. Speaker, the bill matters.');
    """)
    return conn


def video(tmp, name="speech.mp4"):
    path = os.path.join(tmp, name)
    open(path, "wb").close()
    return path


class Request(unittest.TestCase):
    def test_canada_by_name_with_the_record_and_its_hansard_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            tag = {"text": "<@U0CLE85KQEQ> clip Garnett Genuis on 2 December, 9:16", "files": [video(tmp)]}
            req = fc.request(tag, store(), today=TODAY, src=SRC)
        self.assertEqual((req["kind"], req["country"], req["name"]), ("file", "ca", "Garnett Genuis"))
        self.assertEqual(req["shapes"], ["vertical"])
        self.assertNotIn("start_in", req)                   # 9:16 is a shape, not a time
        self.assertEqual(req["speech_text"], "Mr. Speaker, the bill matters.")
        self.assertEqual(req["link"], "https://www.ourcommons.ca/documentviewer/en/45-1/house/sitting-177/"
                                      "hansard#Int-13753667")
        self.assertEqual(req["settings"]["edits"], "full")
        self.assertTrue(req["settings"]["logo"])
        self.assertIn("Canada", req["found"])

    def test_a_senator_and_times_into_the_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            req = fc.request({"text": "Canada: Denise Batters from 3:10 to 4:25", "files": [video(tmp)]},
                             store(), today=TODAY, src=SRC)
        self.assertEqual((req["name"], req["start_in"], req["end_in"]), ("Denise Batters", "3:10", "4:25"))
        self.assertEqual(req["member"]["house"], "Senate")

    def test_a_former_member_is_not_matched(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError) as e:
                fc.request({"text": "clip Old Member", "files": [video(tmp)]}, store(), today=TODAY, src=SRC)
        self.assertIn("Which parliament", str(e.exception))

    def test_australia_and_belgium_need_permission_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            for text, country in (("clip Peter Dutton in the House of Representatives, Australia", "Australia"),
                                  ("clip this from La Chambre", "Belgium")):
                with self.assertRaises(ValueError) as e:
                    fc.request({"text": text, "files": [video(tmp)]}, store(), today=TODAY, src=SRC)
                self.assertIn(country, str(e.exception))
                self.assertIn("written permission", str(e.exception))

    def test_a_parliament_without_terms_on_file_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError) as e:
                fc.request({"text": "clip this from the Sejm in Poland", "files": [video(tmp)]}, store(),
                           today=TODAY, src=SRC)
        self.assertIn("Poland", str(e.exception))

    def test_trim_only_terms_carry_through(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = dict(SRC, ca=dict(SRC["ca"], edits="trim-only", logo=False))
            req = fc.request({"text": "Canada, Garnett Genuis", "files": [video(tmp)]}, store(), today=TODAY, src=src)
        self.assertEqual(req["settings"]["edits"], "trim-only")
        self.assertFalse(req["settings"]["logo"])

    def test_no_usable_file_says_so(self):
        with self.assertRaises(ValueError) as e:
            fc.request({"text": "Canada", "files": [], "file_error": "The file is too big."}, store(), src=SRC)
        self.assertEqual(str(e.exception), "The file is too big.")
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                fc.request({"text": "Canada", "files": [video(tmp, "notes.pdf")]}, store(), src=SRC)

    def test_the_real_sources_file_reads(self):
        src = fc.sources()
        self.assertEqual(src["ca"]["status"], "manual")
        self.assertEqual(src["au"]["status"], "needs-agreement")


class SlackRoute(unittest.TestCase):
    def test_an_attached_video_is_cut_from_the_file_and_answered(self):
        lc = live_clip()
        with tempfile.TemporaryDirectory() as tmp:
            lc.LIVE = tmp
            box = os.path.join(tmp, "inbox")
            os.makedirs(box)
            path = video(tmp)
            with open(os.path.join(box, "1.json"), "w") as fh:
                json.dump({"channel": "D1", "ts": "300.0", "text": "<@U0CLE85KQEQ> Canada, Garnett Genuis",
                           "files": [{"path": path, "name": "speech.mp4"}]}, fh)
            with open(os.path.join(box, "2.json"), "w") as fh:
                json.dump({"channel": "D1", "ts": "301.0", "text": "<@U0CLE85KQEQ> clip this",
                           "files": [], "file_error": "I couldn't download the video you attached."}, fh)
            sent, cuts = [], []
            slack = {"token": None, "channels": [], "mention_ids": [], "inbox": box, "polls": False}

            def cut(req, *a, **k):
                cuts.append(req)
                return {"seconds": 62, "member": req["member"], "local_only": True, "files": {}, "link": req["link"]}
            fc_sources = fc.sources
            fc.sources = lambda: SRC
            try:
                done = lc.slack_requests(slack, {}, None, None, store(), send=lambda ch, ts, text: sent.append(text),
                                         cut=cut, attach=lambda ch, ts, text, paths: sent.append(text) or True,
                                         log=lambda *a: None, threads_path=os.path.join(tmp, "threads.json"))
            finally:
                fc.sources = fc_sources
        self.assertEqual(done, [("300.0", "ready"), ("301.0", "help")])
        self.assertEqual((cuts[0]["kind"], cuts[0]["path"]), ("file", path))
        self.assertIn("Found it: Garnett Genuis from the file you sent", sent[0])
        self.assertIn("say so in this thread", sent[1])           # the answer: no page for a sent file
        self.assertNotIn("on the page", sent[1])
        self.assertEqual(sent[2], "I couldn't download the video you attached.")


class Cutting(unittest.TestCase):
    """cut_file on a real (synthetic) video: the speech found by its words, the shapes rendered."""

    def setUp(self):
        from tests.test_av_sync import FF, HAVE_FF, source
        if not HAVE_FF:
            self.skipTest("needs ffmpeg")
        self.ff, self.tmp = FF, tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, "sent.mp4")
        source(self.path, 20)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp)

    def cut(self, settings, **extra):
        from src import alignclip
        lc = live_clip()
        lc.LIVE = self.tmp
        words = [(w, 2.0 + i * 0.5, 2.4 + i * 0.5) for i, w in enumerate(
            "Order. Mr. Speaker the bill matters to families across this country and we will vote for it. "
            "Thank you.".split())]
        real = alignclip.transcribe
        alignclip.transcribe = lambda *a, **k: words
        try:
            req = {"kind": "file", "id": "slack-300", "country": "ca", "path": self.path, "name": "Garnett Genuis",
                   "member": {"id": "25467", "name": "Garnett Genuis", "party": "Conservative", "seat": ""},
                   "topics": [], "shapes": ["portrait"], "clean": False, "whole": True, "link": "https://x/h#Int-1",
                   "date": "2026-12-02", "settings": settings,
                   "speech_text": "Mr. Speaker, the bill matters to families across this country and we will vote "
                                  "for it."}
            req.update(extra)
            return lc.cut_request(req, {}, None, self.ff, None, log=lambda *a: None)
        finally:
            alignclip.transcribe = real

    def test_house_style_for_canada(self):
        clip = self.cut(fc.settings("ca", SRC["ca"]))
        self.assertTrue(os.path.exists(clip["files"]["portrait"]))
        self.assertTrue(clip["local_only"])
        self.assertFalse(clip["trim_only"])
        self.assertAlmostEqual(clip["start"], 2.5, delta=0.6)  # "Mr." onwards, not "Order."
        self.assertEqual(clip["link"], "https://x/h#Int-1")
        ass = open(os.path.join(self.tmp, "%s-file-ca" % datetime.datetime.now(live_clip().london()).date()
                                .isoformat(), "windows", "own-slack-300-portrait.ass")).read()
        self.assertIn("Video: House of Commons of Canada", ass)

    def test_trim_only_keeps_the_picture_whole_with_captions_and_credit(self):
        clip = self.cut(fc.settings("fr", SRC["fr"]), start_in="0:03", end_in="0:09")
        self.assertTrue(clip["trim_only"])
        self.assertAlmostEqual(clip["start"], 3.0)
        self.assertAlmostEqual(clip["seconds"], 6.0, delta=0.2)
        wdir = os.path.join(self.tmp, "%s-file-ca" % datetime.datetime.now(live_clip().london()).date().isoformat(),
                            "windows")
        ass = open(os.path.join(wdir, "own-slack-300-portrait.ass")).read()
        self.assertIn("Archives audiovisuelles", ass)
        self.assertNotIn("Garnett Genuis", ass)                # no name plate under trim-only


if __name__ == "__main__":
    unittest.main()
