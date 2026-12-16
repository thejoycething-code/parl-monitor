"""The speaker in the centre of every cropped shape (src/speakercrop.py; Chris, 5 December 2026)."""

import json
import os
import unittest

from src import livewatch as lw
from src import speakercrop as sp

HERE = os.path.dirname(os.path.abspath(__file__))
# The faces Apple's Vision found, 2 a second, in the wide shot of the UK's speech at the Security Council
# (10282nd meeting, 3 December 2026): the speaker in green at the left (x 0.2), lips moving; the United
# States' representative reading (x 0.71), lips still; an aide at the far left now and then.
WIDE = json.load(open(os.path.join(HERE, "fixtures", "un-sc-uk-wide-shot-faces.json")))


def face(x, mouth, w=0.1):
    return {"x": x, "w": w, "mouth": mouth}


class ChoosingTheSpeaker(unittest.TestCase):

    def test_the_un_wide_shot_centres_the_speaker_not_the_empty_seats(self):
        x = sp.speaker_x(WIDE, 0.45)
        self.assertLess(abs(x - 0.2), 0.05)
        self.assertEqual(sp.left_edge(x, 864), 0)            # the crop as far left as the frame goes

    def test_moving_lips_beat_a_larger_still_face(self):
        frames = [[face(0.3, m, 0.08), face(0.7, 0.02, 0.14)] for m in (0.01, 0.09, 0.03, 0.11, 0.02, 0.08)]
        self.assertAlmostEqual(sp.speaker_x(frames, 0.45), 0.3)

    def test_a_close_shot_is_centred_on_the_middle_face_not_a_hand_over_a_mouth(self):
        # Baroness Prentis at 0.51, asking; her neighbour at 0.87, hand on her chin (measured, 16 December 2026)
        frames = [[{"x": 0.51, "w": 0.133, "mouth": 0.035 + 0.012 * (i % 2)}, {"x": 0.87, "w": 0.123, "mouth": 0.06 + 0.064 * (i % 2)},
                   {"x": 0.60, "w": 0.06, "mouth": 0.027}] for i in range(17)]
        self.assertAlmostEqual(sp.speaker_x(frames, 0.45), 0.51, places=2)
        two = [[dict(f[0], x=0.3), dict(f[1], x=0.7)] for f in frames]       # no one in the middle: the lips decide
        self.assertAlmostEqual(sp.speaker_x(two, 0.45), 0.7, places=2)

    def test_the_crop_switches_on_the_cuts_own_frame(self):
        size = sp.THUMB_W * sp.THUMB_H
        raw = bytes([10]) * size * 246 + bytes([200]) * size * 60        # the cut is frame 246 (9.84 s), sampled as 10.0
        self.assertEqual(sp.exact_cuts(raw, [0.0, 10.0]), [0.0, 9.82])
        self.assertEqual(sp.exact_cuts(bytes([10]) * size * 300, [10.0]), [10.0])     # no cut seen: as sampled

    def test_an_opening_with_no_face_shows_the_whole_room(self):
        face = [{"x": 0.5, "w": 0.1, "mouth": 0.1}]
        self.assertEqual(sp.opening([[]] * 22 + [face] * 20, [0, 22]), 5.5)
        self.assertEqual(sp.opening([face] * 8 + [[]] * 8, [0, 8]), 0.0)
        self.assertEqual(sp.opening([[]] * 8, [0]), 0.0)
        self.assertEqual(sp.open_wide("crop=1", 1080, 1350, 0.0, "x"), "crop=1")
        self.assertIn("enable='lt(t,5.50)'", sp.open_wide("crop=1", 1080, 1350, 5.5, "x"))

    def test_unsure_holds_the_faces_it_can_or_takes_the_largest(self):
        close = [[face(0.4, 0.02), face(0.55, 0.02)]] * 6
        self.assertAlmostEqual(sp.speaker_x(close, 0.45), 0.475)
        apart = [[face(0.1, 0.02, 0.06), face(0.8, 0.02, 0.12)]] * 6
        self.assertAlmostEqual(sp.speaker_x(apart, 0.45), 0.8)

    def test_no_face_no_answer(self):
        self.assertIsNone(sp.speaker_x([[], []], 0.45))

    def test_faces_followed_across_frames(self):
        ts = sp.tracks([[face(0.2, 0.05), face(0.7, 0.01)], [face(0.21, 0.07), face(0.71, 0.01)], [face(0.7, 0.0)]])
        self.assertEqual(sorted(len(t["x"]) for t in ts), [2, 3])


class Plan(unittest.TestCase):

    def test_one_centre_a_shot_changing_only_at_cuts(self):
        frames = [[face(0.2, m)] for m in (0.02, 0.08) * 4] + [[face(0.5, m, 0.13)] for m in (0.02, 0.1) * 4]
        self.assertEqual(sp.plan(frames, [0, 8], 0.45), [(0.0, 0.2), (2.0, 0.5)])

    def test_a_short_shot_keeps_its_neighbours_centre(self):
        frames = ([[face(0.2, m)] for m in (0.02, 0.08) * 4] + [[face(0.9, 0.05)]] * 2
                  + [[face(0.2, m)] for m in (0.02, 0.08) * 4])
        self.assertEqual(sp.plan(frames, [0, 8, 10], 0.45), [(0.0, 0.2)])

    def test_a_shot_without_faces_keeps_the_last_centre_and_none_at_all_is_the_centre(self):
        frames = [[face(0.7, m)] for m in (0.02, 0.08) * 4] + [[]] * 8
        self.assertEqual(sp.plan(frames, [0, 8], 0.45), [(0.0, 0.7)])
        self.assertEqual(sp.plan([[]] * 8, [0], 0.45), [(0.0, 0.5)])


class Filters(unittest.TestCase):

    def test_a_step_a_shot_in_the_crop(self):
        self.assertEqual(sp.x_expr([(0.0, 0.5)], 864), "528")
        self.assertEqual(sp.x_expr([(0.0, 0.2), (15.5, 0.5), (30.0, 0.9)], 864),
                         "'if(lt(t,15.50),0,if(lt(t,30.00),528,1056))'")
        self.assertIn("crop=864:1080:'if(lt(t,15.50),0,528)':0",
                      lw.frame_filter("portrait", [(0.0, 0.2), (15.5, 0.5)]))
        self.assertIn("crop=608:672:0:0", lw.panel_filter("vertical", [(0.0, 0.1)]))

    def test_the_wider_fallback_fills_the_frame(self):
        chain = sp.wide_fill(1080, 1350, "wportrait")
        self.assertIn("scale=1080:1350:force_original_aspect_ratio=increase", chain)
        self.assertIn("gblur", chain)
        self.assertIn("overlay=(W-w)/2:(H-h)/2", chain)


class TheCheck(unittest.TestCase):

    def test_centred_share(self):
        self.assertEqual(sp.centred_share([[{"x": 0.5}], [{"x": 0.1}], [], [{"x": 0.62}, {"x": 0.9}]]), 2 / 3.0)
        self.assertIsNone(sp.centred_share([[], []]))

    def test_a_named_position_stands_else_the_speaker(self):
        self.assertEqual(sp.crop_x_for("ffmpeg", "p.mp4", "left"), "464")
        self.assertEqual(sp.crop_x_for("ffmpeg", "p.mp4", "810"), "506")
        real = sp.find
        sp.find = lambda *a, **k: [(0.0, 0.2), (4.0, 0.6)]
        try:
            for spec in (None, "centre", "auto"):
                self.assertEqual(sp.crop_x_for("ffmpeg", "p.mp4", spec), "'if(lt(t,4.00),80,848)'")
        finally:
            sp.find = real

    def test_the_check_cuts_again_wider_and_says_so(self):
        real, logs, redone = sp.check_centred, [], []
        try:
            sp.check_centred = lambda ff, out, log=print: False
            self.assertTrue(sp.recheck("ffmpeg", "/x/speech-1-clean.mp4", lambda: redone.append(1), log=logs.append))
            sp.check_centred = lambda ff, out, log=print: True
            self.assertFalse(sp.recheck("ffmpeg", "/x/speech-2-clean.mp4", lambda: redone.append(2), log=logs.append))
        finally:
            sp.check_centred = real
        self.assertEqual(redone, [1])
        self.assertIn("speech-1-clean.mp4", logs[0])

    def test_off_the_mac_no_finder_and_the_centre(self):
        self.assertIsNone(sp.helper())                          # SPEAKERCROP=off in tests (conftest)
        self.assertEqual(sp.find("ffmpeg", ["-i", "nothing.mp4"]), [(0.0, 0.5)])
        self.assertTrue(sp.check_centred("ffmpeg", "nothing.mp4"))


class TheRender(unittest.TestCase):

    def test_a_failed_check_renders_that_shape_again_wider(self):
        import importlib.util
        import tempfile
        spec = importlib.util.spec_from_file_location("live_clip_sc", os.path.join(HERE, "..", "tools", "live_clip.py"))
        lc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(lc)
        cmds, logs = [], []
        lc.run = lambda cmd, timeout=None: cmds.append(cmd)
        lc.has_videotoolbox = lambda ff: False
        real = (sp.find, sp.check_centred)
        sp.find = lambda *a, **k: [(0.0, 0.2), (3.0, 0.5)]
        sp.check_centred = lambda ff, path, log=print: not path.endswith("-vertical.mp4")
        try:
            with tempfile.TemporaryDirectory() as tmp:
                src = os.path.join(tmp, "w.mp4")
                open(src, "wb").close()
                clip = {"id": "own-1", "start": 100.0, "end": 102.0, "passage": "Hello there"}
                lc.render(tmp, clip, {"name": "A B", "party": ""}, {"edits": "full"}, "ffmpeg",
                          [("Hello", 100.5, 101.0), ("there", 101.1, 101.6)], [(90.0, 120.0, src)],
                          log=logs.append)
        finally:
            sp.find, sp.check_centred = real
        renders = [" ".join(c) for c in cmds if "[vportrait]" in c]
        self.assertEqual(len(renders), 2)
        self.assertIn("crop=864:1080:'if(lt(t,3.00),0,528)':0", renders[0])
        self.assertIn("[wvertical_a]", renders[1])               # the vertical shape, wider
        self.assertIn("crop=864:1080:'if(lt(t,3.00),0,528)':0", renders[1])   # the others as they were
        self.assertTrue(any("no face near the centre of vertical" in line for line in logs))


if __name__ == "__main__":
    unittest.main()


class Cuts(unittest.TestCase):

    def test_a_cut_where_the_picture_changes(self):
        import tempfile
        size = sp.THUMB_W * sp.THUMB_H
        with tempfile.TemporaryDirectory() as tmp:
            frames = [bytes([40]) * size, bytes([42]) * size, bytes([200]) * size, bytes([198]) * size]
            open(os.path.join(tmp, sp.THUMBS), "wb").write(b"".join(frames))
            paths = [os.path.join(tmp, "%05d.jpg" % (i + 1)) for i in range(4)]
            self.assertEqual(sp.cut_points(paths), [0, 2])
