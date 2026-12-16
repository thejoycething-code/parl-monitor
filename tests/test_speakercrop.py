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

    def test_a_room_shot_is_no_speaker(self):
        self.assertTrue(sp.speaker([[]] * 8, 0.45)["room"])
        crowd = [[face(0.2, 0.02, 0.03), face(0.5, 0.02, 0.03), face(0.8, 0.02, 0.03)]] * 8
        self.assertTrue(sp.speaker(crowd, 0.45)["room"])                    # small faces, none clearly speaking
        self.assertFalse(sp.speaker(WIDE, 0.45)["room"])                    # a wide shot with a clear speaker isn't
        self.assertTrue(sp.speaker(WIDE, 0.45)["sure"])
        passing = [[face(0.5, 0.05)]] + [[]] * 9
        self.assertTrue(sp.speaker(passing, 0.45)["room"])
        two = sp.speaker([[face(0.1, 0.02), face(0.8, 0.02)]] * 6, 0.45)
        self.assertEqual((two["room"], two["sure"]), (False, False))        # two near faces: cropped, and said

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

    def test_a_short_shot_follows_its_own_face_or_keeps_its_neighbours_centre(self):
        long = [[face(0.2, m)] for m in (0.02, 0.08) * 4]
        self.assertEqual(sp.plan(long + [[face(0.9, 0.05)]] * 2 + long, [0, 8, 10], 0.45),
                         [(0.0, 0.2), (2.0, 0.9), (2.5, 0.2)])
        self.assertEqual(sp.plan(long + [[face(0.9, 0.05)]] + long, [0, 8, 9], 0.45), [(0.0, 0.2)])

    def test_a_closer_look_follows_a_pan(self):
        pan = [[face(0.2, m)] for m in (0.02, 0.08) * 8] + [[face(0.7, m)] for m in (0.02, 0.08) * 8]
        got = sp.shots_of(pan, [0], 0.45, pieces=2.0)
        self.assertEqual([(s["start"], s["end"], s["x"]) for s in got], [(0.0, 4.0, 0.2), (4.0, 8.0, 0.7)])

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


def shot(a, b, x=0.5, w=0.1, sure=True, room=False):
    return {"start": a, "end": b, "x": x, "w": w, "sure": sure, "room": room}


class TheWholePicture(unittest.TestCase):

    def test_room_shots_and_failed_crops_show_the_whole_picture_for_their_seconds_only(self):
        shots = [shot(0.0, 5.48, None, sure=False, room=True), shot(5.48, 9.82), shot(9.82, 20.0, 0.7)]
        self.assertEqual(sp.windows(shots), [(0.0, 5.48)])
        self.assertEqual(sp.windows(shots, {2}), [(0.0, 5.48), (9.82, 20.0)])
        self.assertEqual(sp.windows(None), [])
        self.assertEqual(sp.with_whole("crop=1", 1080, 1350, [], "x"), "crop=1")
        self.assertIn("overlay=enable='between(t,0.00,5.47)+between(t,9.82,19.99)'",
                      sp.with_whole("crop=1", 1080, 1350, sp.windows(shots, {2}), "x"))


class TheCheck(unittest.TestCase):

    def frames(self, x, w=0.3, seconds=4):
        return [[{"x": x, "w": w}]] * (seconds * sp.CHECK_FPS)

    def test_start_middle_and_end_must_all_be_centred(self):
        s = shot(0.0, 4.0, w=0.135)                                         # 0.3 of a 0.45 crop
        self.assertTrue(sp.shot_centred(s, self.frames(0.55), 0.45))
        self.assertFalse(sp.shot_centred(s, self.frames(0.9), 0.45))
        drifts = self.frames(0.5, seconds=3) + self.frames(0.85, seconds=1)
        self.assertFalse(sp.shot_centred(s, drifts, 0.45))

    def test_a_small_face_behind_is_not_the_speaker(self):
        s = shot(0.0, 4.0, w=0.135)
        self.assertFalse(sp.shot_centred(s, self.frames(0.5, w=0.05), 0.45))            # never seen
        behind = [[{"x": 0.9, "w": 0.06}]] * 10 + self.frames(0.5, seconds=2)           # head down at first
        self.assertTrue(sp.shot_centred(s, behind, 0.45))

    def test_the_note_never_silent(self):
        self.assertEqual(sp.note([shot(0, 4)]), "")
        self.assertIn("couldn't run", sp.note(None))
        said = sp.note([shot(0, 5.48, None, sure=False, room=True), shot(5.48, 9.82), shot(9.82, 70.0, sure=False)], {1})
        self.assertTrue(said.startswith("Framing unchecked: 0:00 to 0:06 (no clear speaker in shot"))
        self.assertIn("0:05 to 0:10 (the speaker's face wouldn't stay", said)
        self.assertIn("0:09 to 1:10 (several faces", said)

    def framed(self, results, spec=None, closer=None):
        real = (sp.look, sp.check)
        cuts, looks = [], []
        sp.look = lambda *a, **k: (looks.append(k.get("closer", False)), closer if k.get("closer") else [shot(0, 4, 0.2)])[1]
        sp.check = lambda *a, **k: results.pop(0)
        try:
            geo, said = sp.framed("ffmpeg", "p.mp4", "o.mp4", cuts.append, 608, (1080, 1920), spec, log=lambda *_a: None)
        finally:
            sp.look, sp.check = real
        self.assertEqual(geo, cuts[-1])
        return cuts, said, looks

    def test_a_centred_cut_is_made_once(self):
        cuts, said, _l = self.framed([set()])
        self.assertEqual((len(cuts), said), (1, ""))
        self.assertIn("crop=608:1080:80:0", cuts[0])

    def test_a_failed_crop_is_looked_at_closer_then_shown_whole_and_said(self):
        cuts, said, looks = self.framed([{0}, set()], closer=[shot(0, 4, 0.6)])
        self.assertEqual((len(cuts), said, looks), (2, "", [False, True]))
        self.assertIn("crop=608:1080:848:0", cuts[1])
        cuts, said, _l = self.framed([{0}, {0}], closer=[shot(0, 4, 0.6)])
        self.assertEqual(len(cuts), 3)
        self.assertIn("between(t,0.00,3.99)", cuts[2])
        self.assertIn("Framing unchecked: 0:00 to 0:04", said)

    def test_a_named_position_stands_but_is_checked(self):
        cuts, said, _l = self.framed([{0}], spec="left")
        self.assertEqual(len(cuts), 1)
        self.assertIn("crop=608:1080:464:0", cuts[0])
        self.assertIn("Framing unchecked", said)
        self.assertNotIn("whole picture", said)

    def test_off_the_mac_the_centre_and_the_note(self):
        self.assertIsNone(sp.helper())                          # SPEAKERCROP=off in tests (conftest)
        cuts = []
        _geo, said = sp.framed("ffmpeg", "nothing.mp4", "o.mp4", cuts.append, 608, (1080, 1920), log=lambda *_a: None)
        self.assertIn("crop=608:1080:656:0", cuts[0])
        self.assertIn("couldn't run", said)


class TheRender(unittest.TestCase):

    def render(self, checks, closer):
        import importlib.util
        import tempfile
        spec = importlib.util.spec_from_file_location("live_clip_sc", os.path.join(HERE, "..", "tools", "live_clip.py"))
        lc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(lc)
        cmds = []
        lc.run = lambda cmd, timeout=None: cmds.append(cmd)
        lc.has_videotoolbox = lambda ff: False
        real = (sp.look, sp.check)
        sp.look = lambda *a, **k: closer if k.get("closer") else [shot(0, 3, 0.2), shot(3, 6)]
        sp.check = lambda ff, path, shots, share, log=print: checks(path, shots)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                src = os.path.join(tmp, "w.mp4")
                open(src, "wb").close()
                clip = {"id": "own-1", "start": 100.0, "end": 106.0, "passage": "Hello there"}
                files = lc.render(tmp, clip, {"name": "A B", "party": ""}, {"edits": "full"}, "ffmpeg",
                                  [("Hello", 100.5, 101.0), ("there", 101.1, 101.6)], [(90.0, 120.0, src)],
                                  log=lambda *_a: None)
        finally:
            sp.look, sp.check = real
        return [" ".join(c) for c in cmds if "[vportrait]" in " ".join(c)], files["framing"]

    def test_a_centred_clip_is_cut_once_with_no_note(self):
        renders, said = self.render(lambda path, shots: set(), None)
        self.assertEqual((len(renders), said), (1, ""))
        self.assertIn("crop=864:1080:'if(lt(t,3.00),0,528)':0", renders[0])

    def test_a_failed_shape_is_cut_again_and_said(self):
        renders, said = self.render(lambda path, shots: {1} if path.endswith("-vertical.mp4") else set(),
                                    [shot(0, 3, 0.3), shot(3, 6, 0.6)])
        self.assertEqual(len(renders), 3)                       # as planned, after the closer look, then whole
        self.assertIn("[overtical_wide]overlay=enable='between(t,3.00,5.99)'", renders[2])
        self.assertNotIn("[oportrait_wide]", renders[2])        # the shapes that passed stay cropped
        self.assertIn("Framing unchecked: 0:03 to 0:06", said)


class Said(unittest.TestCase):

    def test_the_reply_says_it(self):
        from src import slack_clips as sc
        clip = {"seconds": 65, "framing": "Framing unchecked: 0:00 to 0:05 (no clear speaker in shot)"}
        self.assertIn("\nFraming unchecked: 0:00 to 0:05", sc.answer(clip, "https://x"))
        self.assertNotIn("Framing", sc.answer({"seconds": 65}, "https://x"))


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
