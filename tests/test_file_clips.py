"""Clips cut from a video attached to a James Bot message (src/file_clips.py), 3 December 2026."""

import datetime
import importlib.util
import json
import os
import sqlite3
import tempfile
import unittest

from src import file_clips as fc
from src import livewatch as lw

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

    def test_australia_and_its_states_are_played_as_broadcast(self):
        src = fc.sources()
        with tempfile.TemporaryDirectory() as tmp:
            req = fc.request({"text": "clip this from the House of Representatives, Australia",
                              "files": [video(tmp, "a.mp4"), video(tmp, "b.mp4")]}, store(), today=TODAY, src=src)
            self.assertEqual((req["country"], req["settings"]["edits"]), ("au", "playback"))
            self.assertFalse(req["settings"]["logo"])
            self.assertEqual(len(req["paths"]), 2)                # back to back
            # the states under fair dealing since 5 December 2026 (Chris), still as broadcast
            req = fc.request({"text": "clip this from the Parliament of Victoria", "files": [video(tmp)]}, store(),
                             today=TODAY, src=src)
            self.assertEqual((req["country"], req["settings"]["edits"]), ("au-states", "playback"))
            self.assertFalse(req["settings"]["logo"])

    def test_belgium_and_any_needs_agreement_parliament_need_permission_first(self):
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

    def test_the_european_parliament_needs_the_full_items_link(self):
        src = fc.sources()
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError) as e:
                fc.request({"text": "clip this from the European Parliament", "files": [video(tmp)]}, store(),
                           today=TODAY, src=src)
            self.assertIn("link to the full video", str(e.exception))
            req = fc.request({"text": "European Parliament, 26 November: "
                                      "<https://multimedia.europarl.europa.eu/en/video/x_I290001|EP Live>",
                              "files": [video(tmp)]}, store(), today=TODAY, src=src)
        self.assertEqual(req["country"], "eu")
        self.assertEqual(req["link"], "https://multimedia.europarl.europa.eu/en/video/x_I290001")
        self.assertEqual(req["date"], "2026-11-26")              # a named day dates the credit
        lc = live_clip()
        self.assertEqual(lc.credit_text(req["settings"]["credit"], {"date": req["date"], "from_file": True}),
                         "© European Union, 2026 – Source: European Parliament")

    def test_a_province_is_its_own_parliament_under_its_own_terms(self):
        src = fc.sources()
        with tempfile.TemporaryDirectory() as tmp:
            req = fc.request({"text": "clip this from the Assemblée nationale du Québec", "files": [video(tmp)]},
                             store(), today=TODAY, src=src)
            self.assertEqual((req["country"], req["settings"]["edits"]), ("ca-qc", "trim-only"))
            self.assertFalse(req["settings"]["logo"])
            req = fc.request({"text": "Ontario, Queen's Park question period", "files": [video(tmp)]},
                             store(), today=TODAY, src=src)
            self.assertEqual((req["country"], req["settings"]["edits"]), ("ca-on", "full"))
            with self.assertRaises(ValueError) as e:
                fc.request({"text": "clip this from British Columbia", "files": [video(tmp)]}, store(),
                           today=TODAY, src=src)
            self.assertIn("British Columbia", str(e.exception))

    def test_brazil_and_spain_carry_their_rules(self):
        src = fc.sources()
        with tempfile.TemporaryDirectory() as tmp:
            br = fc.request({"text": "Brazil, Câmara dos Deputados", "files": [video(tmp)]}, store(), today=TODAY,
                            src=src)
            es = fc.request({"text": "Spain, Congreso de los Diputados, 2 December", "files": [video(tmp)]},
                            store(), today=TODAY, src=src)
        self.assertFalse(br["settings"]["crop"])                 # the Câmara's watermark stays on screen
        self.assertEqual(br["settings"]["edits"], "full")
        self.assertEqual((es["settings"]["edits"], es["settings"]["logo"]), ("trim-only", False))
        self.assertEqual(live_clip().credit_text(es["settings"]["credit"], {"date": es["date"], "from_file": True}),
                         "Fuente: Congreso de los Diputados, 2 December 2026")

    def test_a_sent_file_without_a_date_never_reads_its_times_as_a_clock(self):
        self.assertEqual(live_clip().credit_text("Video: X {date}", {"start": 3.0, "from_file": True}), "Video: X")

    def test_the_real_sources_file_reads(self):
        src = fc.sources()
        self.assertEqual(src["ca"]["status"], "manual")
        self.assertEqual((src["au"]["status"], src["au"]["edits"]), ("manual", "playback"))
        self.assertEqual((src["au-states"]["status"], src["au-states"]["edits"]), ("manual", "playback"))
        self.assertEqual(src["us"]["status"], "open")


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


    def test_a_new_request_by_name_in_a_clip_thread_goes_to_the_fetched_chambers(self):
        """5 December 2026: "clip Senator Perez on 4 December, Guam Legislature" in a clip thread read as a new
        request of its own, skipped the fetched chambers and went to the Commons reader."""
        lc = live_clip()
        with tempfile.TemporaryDirectory() as tmp:
            lc.LIVE = tmp
            box = os.path.join(tmp, "inbox")
            os.makedirs(box)
            threads = os.path.join(tmp, "threads.json")
            with open(threads, "w") as fh:
                json.dump({"D1/100.0": {"kind": "file", "country": "gb-sct", "name": "Heather Anderson"}}, fh)
            with open(os.path.join(box, "1.json"), "w") as fh:
                json.dump({"channel": "D1", "ts": "300.0", "thread_ts": "100.0",
                           "text": "<@U0CLE85KQEQ> clip Senator Perez on 4 December, Guam Legislature"}, fh)
            cuts, asked = [], []

            def fetched(tag, conn, **kw):
                asked.append(tag["text"])
                return {"kind": "es-youtube", "country": "us-gu", "name": "Perez", "member": {"name": "Perez"},
                        "link": "https://www.youtube.com/watch?v=v&t=10s", "found": "Perez in the Guam Legislature"}

            def cut(req, *a, **k):
                cuts.append(req)
                return {"seconds": 62, "member": req["member"], "local_only": True, "files": {}, "link": req["link"]}
            real = fc.fetched
            fc.fetched = fetched
            try:
                lc.slack_requests({"token": None, "channels": [], "mention_ids": [], "inbox": box, "polls": False},
                                  {}, None, None, store(), send=lambda ch, ts, text: None, cut=cut,
                                  attach=lambda ch, ts, text, paths: True, log=lambda *a: None, threads_path=threads)
            finally:
                fc.fetched = real
        self.assertEqual(len(asked), 1)
        self.assertEqual([c["kind"] for c in cuts], ["es-youtube"])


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

    def test_crop_false_keeps_the_whole_picture_in_every_shape(self):
        import subprocess
        cfg = fc.settings("br", {"status": "manual", "credit": "Vídeo: Câmara dos Deputados", "crop": False,
                                 "logo": True, "language": "en"})
        clip = self.cut(cfg, start_in="0:03", end_in="0:09")
        out = clip["files"]["portrait"]
        # the whole 16:9 picture across the 9:16, over a blurred copy of itself: the top rows are picture,
        # never a black pad (7 December 2026, the mock-up review: the Câmara's 4:5 "black bars")
        top = subprocess.run([self.ff, "-v", "error", "-ss", "2", "-i", out, "-frames:v", "1", "-vf",
                              "crop=iw:40:0:0,scale=1:1", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                             capture_output=True).stdout
        self.assertGreater(top[0], 30)

    def _top_row(self, out):
        import subprocess
        return subprocess.run([self.ff, "-v", "error", "-ss", "2", "-i", out, "-frames:v", "1", "-vf",
                               "crop=iw:40:0:0,scale=1:1", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                              capture_output=True).stdout[0]

    def test_trim_only_and_as_broadcast_fill_the_shape_unless_crop_is_false(self):
        # Chris, 5 December 2026: "Holyrood isn't cropping correctly" -> every shape filled with picture
        for edits in ("trim-only", "playback"):
            cfg = fc.settings("gb-sct", {"status": "manual", "credit": "Contains information licensed under the "
                                         "Scottish Parliament Copyright Licence", "edits": edits, "logo": False,
                                         "language": "en"})
            clip = self.cut(cfg, start_in="0:03", end_in="0:09", shapes=["portrait"])
            self.assertGreater(self._top_row(clip["files"]["portrait"]), 30, edits)
        # Australia (Chris's rule): as broadcast, the whole picture, over its own blur rather than black
        cfg = fc.settings("au", {"status": "manual", "edits": "playback", "crop": False, "language": "en"})
        clip = self.cut(cfg, start_in="0:03", end_in="0:09", shapes=["portrait"])
        self.assertGreater(self._top_row(clip["files"]["portrait"]), 30)

    def test_a_kept_source_mark_goes_into_the_narrow_shapes(self):
        # Mexico (4 December 2026): filled like the others, the Canal's mark copied into the top right
        cfg = fc.settings("mx", {"status": "manual", "credit": "Fuente: Canal del Congreso", "logo": True,
                                 "keep_mark": [64, 866, 336, 120], "language": "en"})
        self.assertEqual(cfg["keep_mark"], [64, 866, 336, 120])
        self.assertTrue(cfg["crop"])
        clip = self.cut(cfg, start_in="0:03", end_in="0:09", shapes=["portrait", "square"])
        self.assertTrue(os.path.exists(clip["files"]["portrait"]))

    def _seconds(self, path):
        import re, subprocess
        err = subprocess.run([self.ff, "-i", path], capture_output=True, text=True).stderr
        h, m, sec = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err).groups()
        return int(h) * 3600 + int(m) * 60 + float(sec)

    def test_hazteoir_style_ends_on_its_orange_card(self):
        # Spain (4 December 2026): HazteOir's style, its orange name plate and a 2-second closing card
        cfg = fc.settings("es-cl", {"status": "needs-agreement", "credit": "Fuente: Cortes de Castilla y León",
                                    "logo": True, "language": "es", "brand": "hazteoir"})
        self.assertEqual(cfg["brand"], "hazteoir")
        plain = self.cut(fc.settings("es-cl", {"status": "needs-agreement", "credit": "Fuente: x", "logo": True,
                                               "language": "es"}),
                         start_in="0:03", end_in="0:09", shapes=["portrait"])
        p0 = self._seconds(plain["files"]["portrait"])
        clip = self.cut(cfg, start_in="0:03", end_in="0:09", shapes=["portrait", "square"])
        self.assertEqual(clip["brand"], "hazteoir")
        self.assertAlmostEqual(self._seconds(clip["files"]["portrait"]) - p0, 2.0, delta=0.3)
        self.assertTrue(os.path.exists(clip["files"]["square"]))

    def test_a_source_with_burned_in_subtitles_has_them_blurred(self):
        # Murcia (4 December 2026): its live subtitles would sit under ours
        cfg = fc.settings("es-mu", {"status": "needs-agreement", "credit": "Fuente: x", "logo": True,
                                    "language": "es", "brand": "hazteoir", "blur": [[560, 925, 800, 140]]})
        self.assertEqual(cfg["blur"], [[560, 925, 800, 140]])
        clip = self.cut(cfg, start_in="0:03", end_in="0:09", shapes=["portrait", "landscape"])
        self.assertTrue(os.path.exists(clip["files"]["portrait"]))
        self.assertTrue(os.path.exists(clip["files"]["landscape"]))

    def test_scotland_ends_on_the_parliaments_own_card(self):
        # Scotland (4 December 2026): trim-only, and its terms require its end card on the clip
        import yaml
        entry = yaml.safe_load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                                 "config", "clip-sources.yaml")))["gb-sct"]
        cfg = fc.settings("gb-sct", entry)
        self.assertEqual(cfg["edits"], "trim-only")
        self.assertEqual(cfg["end_card"]["seconds"], 3.0)
        self.assertEqual(cfg["end_card"]["images"]["portrait"], cfg["end_card"]["images"]["square"])
        plain = self.cut(dict(cfg, end_card=None), start_in="0:03", end_in="0:09", shapes=["portrait"])
        p0 = self._seconds(plain["files"]["portrait"])
        clip = self.cut(cfg, start_in="0:03", end_in="0:09", shapes=["portrait", "landscape", "vertical"])
        for k in ("portrait", "landscape", "vertical"):
            self.assertAlmostEqual(self._seconds(clip["files"][k]) - p0, 3.0, delta=0.3, msg=k)

    def test_end_card_required_alone_adds_nothing(self):
        self.assertIsNone(fc.settings("gb-sct", {"end_card": "required"})["end_card"])

    def test_in_citizengo_style_overrides_the_chamber(self):
        req = fc.with_brand({"settings": {"brand": "hazteoir"}}, "clip Rubén Martínez Alpañez, in CitizenGO style")
        self.assertEqual(req["settings"]["brand"], "citizengo")
        self.assertEqual(fc.with_brand({"settings": {"brand": "hazteoir"}}, "clip him")["settings"]["brand"],
                         "hazteoir")

    def test_burned_in_black_borders_are_found(self):
        import subprocess
        boxed = os.path.join(self.tmp, "boxed.mp4")
        subprocess.run([self.ff, "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=1280x544:r=25:d=6",
                        "-vf", "pad=1280:720:0:88:black", "-pix_fmt", "yuv420p", boxed], check=True)
        self.assertEqual(lw.borders(self.ff, boxed, 1.0, 4.0), "crop=1280:544:0:88")
        full = os.path.join(self.tmp, "full.mp4")
        subprocess.run([self.ff, "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=1280x720:r=25:d=6",
                        "-pix_fmt", "yuv420p", full], check=True)
        self.assertEqual(lw.borders(self.ff, full, 1.0, 4.0), "")

    def test_playback_adds_nothing_to_the_picture(self):
        cfg = fc.settings("au", {"status": "manual", "edits": "playback", "logo": False,
                                 "credit": "Video: Parliament of Australia (ParlView)",
                                 "post_credit": "Video: Parliament of Australia (ParlView), played as broadcast."})
        clip = self.cut(cfg, start_in="0:03", end_in="0:09")
        self.assertTrue(clip["playback"])
        self.assertFalse(clip["trim_only"])
        wdir = os.path.join(self.tmp, "%s-file-ca" % datetime.datetime.now(live_clip().london()).date().isoformat(),
                            "windows")
        self.assertFalse([f for f in os.listdir(wdir) if f.endswith(".ass")])   # no captions, credit or plate
        from src import slack_clips as slc
        text = slc.answer(dict(clip, post_credit=cfg["post_credit"]), "", ["portrait"])
        self.assertIn("played as broadcast, nothing added", text)
        self.assertIn("Parliament of Australia (ParlView), played as broadcast.", text)

    def test_several_files_play_back_to_back(self):
        import shutil
        from tests.test_av_sync import source
        second = os.path.join(self.tmp, "second.mp4")
        source(second, 12)
        cfg = fc.settings("au", {"status": "manual", "edits": "playback", "logo": False})
        clip = self.cut(cfg, paths=[self.path, second], whole=True)
        self.assertEqual(clip["parts"], 2)
        self.assertTrue(os.path.exists(clip["files"]["portrait"]))
        with self.assertRaises(ValueError):
            self.cut(fc.settings("fr", SRC["fr"]), paths=[self.path, second])
        shutil.os.remove(second)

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


class BlackBorders(unittest.TestCase):
    """lw.parse_cropdetect: only a steady crop well inside the frame counts as burned-in borders."""
    HEAD = "Stream #0:0: Video: h264 (High), yuv420p, 1280x720 [SAR 1:1 DAR 16:9], 25 fps\n"

    def report(self, *crops):
        return self.HEAD + "".join("[Parsed_cropdetect_1] x1:0 crop=%s\n" % c for c in crops)

    def test_letterboxed_footage(self):
        self.assertEqual(lw.parse_cropdetect(self.report(*["1280:544:0:88"] * 9 + ["1280:720:0:0"])),
                         "crop=1280:544:0:88")

    def test_pillarboxed_footage(self):
        self.assertEqual(lw.parse_cropdetect(self.report(*["960:720:160:0"] * 5)), "crop=960:720:160:0")

    def test_a_full_picture_is_left_alone(self):
        self.assertEqual(lw.parse_cropdetect(self.report(*["1280:720:0:0"] * 5)), "")
        self.assertEqual(lw.parse_cropdetect(self.report(*["1264:712:8:4"] * 5)), "")      # a thin edge only

    def test_dark_scenes_and_flicker_are_not_borders(self):
        self.assertEqual(lw.parse_cropdetect(self.report(*["320:180:480:270"] * 5)), "")    # mostly black
        self.assertEqual(lw.parse_cropdetect(self.report("1280:544:0:88", "1280:720:0:0", "1280:600:0:60")), "")
        self.assertEqual(lw.parse_cropdetect(""), "")
