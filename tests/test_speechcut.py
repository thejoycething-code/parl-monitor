"""Full speeches as 16:9 clips (Christopher, 2026-09-11): the plan, the trim anchors,
the landscape track. Nothing here touches the network or ffmpeg."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import speechcut as spc, socialcut as sc  # noqa: E402

STATE = {"event_start": "2026-09-07T15:30:00+00:00",
         "speakers": [{"name": "Shivani Raja", "spans": [["2026-09-07T16:41:00+01:00", "2026-09-07T16:48:00+01:00"],
                                                         ["2026-09-07T17:14:01+01:00", "2026-09-07T17:14:44+01:00"]]},
                      {"name": "Dave Robertson", "spans": [["2026-09-07T16:30:00+01:00", "2026-09-07T16:35:00+01:00"]]}]}
LONG = " ".join(["Surrogacy asks a child to live with promises adults made before it was born."] * 20)
SPEECHES = [
    {"name": "Shivani Raja", "party": "Con", "seat": "Leicester East", "confirmed": "", "pass_read": "With us",
     "contributions": [{"at": "16:41:12", "words": 260, "url": "u", "text": LONG},
                       {"at": "17:14:01", "words": 30, "url": "u", "text": "A short intervention that is not a speech."}]},
    {"name": "Dave Robertson", "party": "Lab", "seat": "Lichfield", "confirmed": "no", "pass_read": "Against us",
     "contributions": [{"at": "16:30:00", "words": 735, "url": "u", "text": LONG}]},
]


class SrtTests(unittest.TestCase):

    def test_milliseconds_never_reach_a_thousand(self):
        # Niedersachsen's demo of 7 December 2026: a card ending at 0.9999 s was written "00:00:00,1000"
        out = spc.srt({"cards": [(["Schwerbehindertenvertretungen,"], 0.2, 0.9)]})
        self.assertIn("00:00:00,200 --> 00:00:01,000", out)
        self.assertNotIn(",1000", out)


class PlanTests(unittest.TestCase):
    def test_onside_speeches_are_matched_to_the_nearest_span_and_interventions_skipped(self):
        todo = spc.plan(STATE, SPEECHES, lambda s: s["pass_read"].startswith("With us") and s["confirmed"] != "no")
        self.assertEqual([(s["name"], c["at"]) for s, c, _sp in todo], [("Shivani Raja", "16:41:12")])
        span = todo[0][2]
        self.assertEqual(span, (11 * 60.0, 18 * 60.0))       # 15:30Z is 16:30 London, so 16:41 London is 660s in

    def test_a_speech_with_no_span_near_its_time_is_reported_not_guessed(self):
        state = dict(STATE, speakers=[{"name": "Shivani Raja", "spans": [["2026-09-07T18:00:00+01:00", "2026-09-07T18:05:00+01:00"]]}])
        todo = spc.plan(state, SPEECHES, lambda s: s["name"] == "Shivani Raja")
        self.assertEqual(len(todo), 1)
        self.assertIsNone(todo[0][2])

    def test_only_filters_by_name_with_or_without_mp(self):
        todo = spc.plan(STATE, SPEECHES, lambda s: True, only=["dave robertson"])
        self.assertEqual([s["name"] for s, _c, _sp in todo], ["Dave Robertson"])
        todo = spc.plan(STATE, SPEECHES, lambda s: True, only=["Shivani Raja MP"])
        self.assertEqual([s["name"] for s, _c, _sp in todo], ["Shivani Raja"])


class NumberingAndReportTests(unittest.TestCase):
    """A re-cut of one speaker (12 Sept 2026, Bradley) keeps the clip number from the
    full run and rewrites only that speaker's lines in speeches-cut.md."""

    def test_clip_numbers_come_from_the_wider_plan(self):
        full = spc.plan(STATE, SPEECHES, lambda s: True)
        numbers = spc.clip_numbers(full)
        self.assertEqual(numbers[("Shivani Raja", "16:41:12")], 1)      # speeches.md order, not clock order
        self.assertEqual(numbers[("Dave Robertson", "16:30:00")], 2)

    def test_partial_report_keeps_the_other_speakers_lines(self):
        import tempfile
        d = tempfile.mkdtemp()
        raja, dave = SPEECHES[0], SPEECHES[1]
        spc.write_report(d, [(dave, dave["contributions"][0], (0, 10, 10.0, 0.9, 0.9), "clips/final/speech-01-dave.mp4"),
                             (raja, raja["contributions"][0], (0, 10, 10.0, 0.9, 0.9), "clips/final/speech-02-raja.mp4")])
        spc.write_report(d, [(raja, raja["contributions"][0], (0, 900, 900.0, 0.8, 0.8), "clips/final/speech-02-raja.mp4")], keep_others=True)
        lines = [ln for ln in open(os.path.join(d, "speeches-cut.md")).read().splitlines() if ln.startswith("* ")]
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[0].startswith("* Dave Robertson"))
        self.assertIn("900 s", lines[1])
        self.assertNotIn("10 s", lines[1])


class ForgetTests(unittest.TestCase):
    def test_a_changed_span_drops_the_part_transcript_with_the_window(self):
        import tempfile
        hd = tempfile.mkdtemp(); tag = "02-dame-karen-bradley-100400"
        for n in ("-window.mp4", "-window.mp4.json", "-window.wav", "-window.words.json", "-part.wav", "-part.words.json", ".ass", ".mp4"):
            open(os.path.join(hd, tag + n), "w").write("x")
        spc.forget(hd, tag)                       # a wider tail margin: the window only
        self.assertCountEqual(os.listdir(hd), [tag + ".ass", tag + ".mp4", tag + "-part.wav", tag + "-part.words.json"])
        spc.forget(hd, tag, part_too=True)        # a different span: the part's transcript too
        self.assertEqual(sorted(os.listdir(hd)), [tag + ".mp4"])


class MergeTests(unittest.TestCase):
    """Bradley's speech, five contributions with interventions between: one clip."""

    def test_consecutive_contributions_within_the_gap_merge_into_one_speech(self):
        placed = [({"at": "10:04:00", "words": 477, "text": "A"}, (2040.0, 2200.0)),
                  ({"at": "10:07:14", "words": 28, "text": "b"}, (2234.0, 2250.0)),
                  ({"at": "10:10:35", "words": 390, "text": "C"}, (2435.0, 2560.0)),
                  ({"at": "12:00:00", "words": 300, "text": "D"}, (9000.0, 9200.0))]
        merged = spc.merge_speech(placed)
        self.assertEqual(len(merged), 2)
        c, span = merged[0]
        self.assertEqual((c["words"], c["merged"], c["text"]), (895, 3, "A b C"))
        self.assertEqual(span, (2040.0, 2560.0))
        self.assertEqual(merged[1][0]["text"], "D")

    def test_plan_merges_and_then_applies_the_word_floor(self):
        state = {"event_start": "2026-09-07T15:30:00+00:00",
                 "speakers": [{"name": "Long Talker", "spans": [["2026-09-07T16:40:00+01:00", "2026-09-07T16:43:00+01:00"],
                                                                ["2026-09-07T16:44:00+01:00", "2026-09-07T16:47:00+01:00"]]}]}
        speeches = [{"name": "Long Talker", "party": "Con", "seat": "S", "confirmed": "yes", "pass_read": "With us",
                     "contributions": [{"at": "16:40:00", "words": 100, "url": "u", "text": "one " * 100},
                                       {"at": "16:44:00", "words": 100, "url": "u", "text": "two " * 100}]}]
        todo = spc.plan(state, speeches, lambda s: True)
        self.assertEqual(len(todo), 1)                     # 100 + 100 words, merged, clears the 120 floor together
        self.assertEqual(todo[0][1]["merged"], 2)
        self.assertEqual(todo[0][2], (600.0, 1020.0))


class TrimTests(unittest.TestCase):
    def words(self, text, t0=30.0, per=0.35):
        out, t = [], t0
        for w in text.split():
            out.append((w, t, t + per)); t += per + 0.05
        return out

    def test_trim_anchors_on_first_and_last_hansard_words(self):
        text = " ".join("word%d" % i for i in range(120))
        words = [("noise", 0.0, 0.3), ("before", 0.4, 0.7)] + self.words(text, 30.0) + [("after", 999.0, 999.3)]
        start, end, r1, r2 = spc.trim_bounds(words, text, file_start=0.0, span=(0.0, 1000.0))
        self.assertAlmostEqual(start, 30.0 - 0.05, places=2)
        last_end = words[-2][2]
        self.assertAlmostEqual(end, last_end + spc.TAIL, places=2)
        self.assertGreater(r1, 0.9); self.assertGreater(r2, 0.9)

    def test_an_unspoken_hansard_opening_starts_at_the_pause_before_the_speaker(self):
        """Mullan, 11 Sept 2026: Hansard's first sentence was never said; the clip must
        begin where he did, after the pause, not 67 s earlier in the previous speech."""
        text = " ".join("target%d" % i for i in range(150))          # Hansard, 150 words
        spoken = " ".join("target%d" % i for i in range(25, 150))    # he skipped the first 25
        prev = self.words("the previous member runs on to the end of a long sentence " * 4, t0=0.0)
        gap_start = prev[-1][2] + 2.0                                 # the Speaker calls him
        words = prev + self.words(spoken, t0=gap_start)
        notes = []
        start, end, r1, r2 = spc.trim_bounds(words, text, file_start=0.0, span=(5.0, 200.0), log=notes.append)
        self.assertAlmostEqual(start, gap_start - 0.05, places=2)
        self.assertIsNotNone(r1)
        self.assertTrue(notes and "Hansard word 25" in notes[0], notes)

    def test_an_unspoken_hansard_close_ends_at_the_pause_before_the_next_speaker(self):
        """The mirror case: Hansard's last 25 words were tidied in; the member trailed
        off 25 words early and the next member rose after a pause."""
        text = " ".join("target%d" % i for i in range(150))
        spoken = " ".join("target%d" % i for i in range(0, 125))     # the last 25 never said
        words = self.words(spoken, t0=30.0)
        nxt = self.words("the next member rises and speaks about something else entirely " * 3, t0=words[-1][2] + 2.0)
        words = words + nxt
        notes = []
        start, end, r1, r2 = spc.trim_bounds(words, text, file_start=0.0, span=(0.0, 400.0), log=notes.append)
        self.assertAlmostEqual(start, 30.0 - 0.05, places=2)
        last_spoken_end = self.words(spoken, t0=30.0)[-1][2]
        self.assertAlmostEqual(end, last_spoken_end + spc.TAIL, places=2)
        self.assertIsNotNone(r2)
        self.assertTrue(notes and "Hansard word -25" in notes[0], notes)

    def test_unplaceable_ends_fall_back_to_the_hansard_span(self):
        words = self.words("completely different words here " * 30)
        text = " ".join("target%d" % i for i in range(100))
        notes = []
        start, end, r1, r2 = spc.trim_bounds(words, text, file_start=100.0, span=(125.0, 400.0), log=notes.append)
        self.assertEqual((start, end), (25.0, 300.0))
        self.assertIsNone(r1); self.assertIsNone(r2)
        self.assertTrue(notes and "Hansard time" in notes[0])


class TrackTests(unittest.TestCase):
    def test_landscape_track_is_1920x1080_with_the_caption_low_centre(self):
        item = {"name": "Shivani Raja MP", "party": "Conservative · Leicester East", "duration": 40.0,
                "cards": [(["Surrogacy asks a child to live", "with promises adults made"], 1.0, 4.0)]}
        ass = spc.ass_landscape(item)
        self.assertIn("PlayResX: 1920", ass); self.assertIn("PlayResY: 1080", ass)
        self.assertIn("pos(960,985)", ass)
        self.assertIn("Shivani Raja MP", ass)
        # the vertical track is unchanged by the refactor
        v = sc.ass_track([item])
        self.assertIn("PlayResX: 1080", v); self.assertIn("pos(540,1600)", v); self.assertIn("pos(60,1290)", v)

    def test_srt_has_one_cue_per_card(self):
        item = {"name": "X", "party": "", "duration": 10.0, "cards": [(["a", "b"], 0.0, 2.0), (["c"], 2.5, 4.0)]}
        s = spc.srt(item)
        self.assertIn("1\n00:00:00,000 --> 00:00:02,000\na\nb", s)
        self.assertIn("2\n00:00:02,500 --> 00:00:04,000\nc", s)

    def test_caption_cards_fit_the_wider_frame(self):
        cards = sc.chunk_caption(LONG, max_chars=spc.CAPTION_MAX_CHARS)
        self.assertTrue(all(len(l) <= spc.CAPTION_MAX_CHARS for c in cards for l in c), cards[:3])


if __name__ == "__main__":
    unittest.main()


class TailAfterHeadTests(unittest.TestCase):
    def test_the_tail_is_searched_only_after_the_head(self):
        from src import speechcut as spc
        closing = "and that is why I will not give way and I will vote against this Bill today because it is not safe for the people I represent"
        opening = "I have struggled with this vote perhaps more than any other in Parliament since I was elected to this House to speak for my constituents"
        middle = "the committee heard evidence from many witnesses about palliative care and about coercion and about capacity"
        # the same closing is heard BEFORE the speech (a previous speaker) and again at its true end
        seq = (closing + " " + opening + " " + middle + " " + closing).split()
        words = [(w, 1.0 * i, 1.0 * i + 0.8) for i, w in enumerate(seq)]
        text = " ".join([opening, middle, closing])
        start, end, r1, r2 = spc.trim_bounds(words, text, 0.0, (0.0, len(seq)))
        self.assertIsNotNone(r1); self.assertIsNotNone(r2)
        self.assertGreater(end, start)
        self.assertGreater(end, words[len(seq) - 3][1])           # the SECOND closing, at the true end


class BrandCaptionTests(unittest.TestCase):
    def test_horizontal_captions_keep_to_ten_words_a_line(self):
        text = ("When a newborn is handed over not because of a tragedy, but because that separation "
                "was arranged before the child was even conceived, that child has become a commodity.")
        for card in sc.chunk_caption(text, max_chars=spc.CAPTION_MAX_CHARS, max_words=spc.CAPTION_MAX_WORDS):
            self.assertLessEqual(len(card), 2)
            for line in card:
                self.assertLessEqual(len(line.split()), 10, line)


class SpokenTextTests(unittest.TestCase):
    """17 Nov 2026: Turley's wind-up carried the Deputy Speaker's narrative and four
    new clauses under her name; the tail was never heard and the clip ran 29 minutes."""

    def test_the_text_stops_where_hansards_narrative_starts(self):
        t = ("We are introducing a financial penalty— Debate interrupted (Programme Order, 13 July). "
             "The Deputy Speaker put forthwith the Question already proposed from the Chair. New Clause 10 ...—(Anna Turley.) "
             "Brought up, and added to the Bill.")
        self.assertEqual(spc.spoken_text(t), "We are introducing a financial penalty—")
        self.assertEqual(spc.spoken_text("Brought up, and read the First time."), "Brought up, and read the First time.")  # nothing before it: kept
        self.assertEqual(spc.spoken_text("An ordinary speech."), "An ordinary speech.")
        self.assertEqual(spc.spoken_text(None), "")


class HeadLeadTests(unittest.TestCase):
    """17 Nov 2026: Turley's reply carried Timecode 15:09:50 but was spoken at 15:06:18;
    the head was never in the window and the clip began 3.5 minutes late."""

    def test_an_unheard_head_widens_the_fetch_backward_and_the_clip_starts_on_it(self):
        import json
        import tempfile
        from unittest import mock
        from src import alignment, alignclip, hlsfetch
        tmp = tempfile.mkdtemp()
        head = " ".join("w%d" % i for i in range(130))   # longer than late_head reaches
        body = " ".join("b%d" % i for i in range(200))
        text = head + " " + body
        state = {"event_start": "2026-11-17T11:34:12+00:00", "manifest": "m",
                 "speakers": [{"name": "Anna Turley", "spans": [["2026-11-17T15:09:50+00:00", "2026-11-17T15:22:00+00:00"]]}]}
        json.dump(state, open(os.path.join(tmp, "pack.json"), "w"))
        open(os.path.join(tmp, "speeches.md"), "w").write(
            "# S\n\n## Anna Turley\n\n**Pass read:** With us — x  ·  **confirmed: yes**\n\n"
            "*15:09:50, 330 words · clock (timecode) · [Hansard](https://e/1)*\n\n" + text + "\n")
        span0 = spc.sitting_seconds(state, "2026-11-17T15:09:50+00:00")
        spoken_at = span0 - 212.0                            # 15:06:18
        fetched = []

        def fetch(manifest, a, b, out, ff, height=None, margin=0, log=None):
            fetched.append((a, b))
            open(out, "w").close()
            return a - margin, 1e6

        def transcribe(media, wav, ff, model_size=None, words_json=None, log=None):
            if media.endswith("-window.mp4"):
                fs = json.load(open(media + ".json"))["file_start"]
                if fs > spoken_at:                             # the head is before this window
                    words = [(w, 30 + i * 0.4, 30.3 + i * 0.4) for i, w in enumerate(body.split())]
                else:
                    words = [(w, spoken_at - fs + i * 0.4, spoken_at - fs + i * 0.4 + 0.3) for i, w in enumerate(text.split())]
            else:
                words = [(w, i * 0.4, i * 0.4 + 0.3) for i, w in enumerate(text.split())]
            if words_json:
                json.dump(words, open(words_json, "w"))
            return words
        with mock.patch.object(alignment, "check", lambda *a, **k: None), \
                mock.patch.object(hlsfetch, "fetch_window", fetch), mock.patch.object(alignclip, "transcribe", transcribe), \
                mock.patch.object(sc, "_run", lambda cmd: None), mock.patch.object(sc, "_dur", lambda ff, p: 100.0), \
                mock.patch.object(spc.shutil, "copy", lambda a, b: None), mock.patch.object(sc, "copy_fonts", lambda d: None):
            rows = spc.build(tmp, "ff", log=lambda *_a: None)
        start, end, dur, r1, r2 = rows[0][2]
        self.assertGreater(len(fetched), 1)                  # widened
        self.assertLess(fetched[-1][0], spoken_at)           # the last fetch reaches back past the spoken head
        self.assertIsNotNone(r1)                             # the head was heard, not Hansard time
        file_start = fetched[-1][0] - spc.MARGIN_S
        self.assertAlmostEqual(file_start + start, spoken_at, delta=1.0)


class EdgeStartTests(unittest.TestCase):
    """22 Nov 2026: Turley's reply was spoken 9 s before the widened window began;
    the late-opening fallback matched her second sentence at the window's front."""

    def test_a_start_at_the_windows_front_widens_back_again(self):
        import json
        import tempfile
        from unittest import mock
        from src import alignment, alignclip, hlsfetch
        tmp = tempfile.mkdtemp()
        text = " ".join("w%d" % i for i in range(1000))   # ends well inside the span: only the head is under test
        state = {"event_start": "2026-11-17T11:34:12+00:00", "manifest": "m",
                 "speakers": [{"name": "Anna Turley", "spans": [["2026-11-17T15:09:50+00:00", "2026-11-17T15:22:00+00:00"]]}]}
        json.dump(state, open(os.path.join(tmp, "pack.json"), "w"))
        open(os.path.join(tmp, "speeches.md"), "w").write(
            "# S\n\n## Anna Turley\n\n**Pass read:** With us — x  ·  **confirmed: yes**\n\n"
            "*15:09:50, 1000 words · clock (timecode) · [Hansard](https://e/1)*\n\n" + text + "\n")
        span0 = spc.sitting_seconds(state, "2026-11-17T15:09:50+00:00")
        spoken_at = span0 - 150.0 - spc.MARGIN_S - 9.0        # 9 s before the 150 s lead's window
        fetched = []

        def fetch(manifest, a, b, out, ff, height=None, margin=0, log=None):
            fetched.append(a)
            open(out, "w").close()
            return a - margin, 1e6

        def transcribe(media, wav, ff, model_size=None, words_json=None, log=None):
            all_words = [(w, spoken_at + i * 0.4, spoken_at + i * 0.4 + 0.3) for i, w in enumerate(text.split())]
            if media.endswith("-window.mp4"):
                fs = json.load(open(media + ".json"))["file_start"]
                words = [(w, a - fs, b - fs) for w, a, b in all_words if a >= fs]
            else:
                words = [(w, a - spoken_at, b - spoken_at) for w, a, b in all_words]
            if words_json:
                json.dump(words, open(words_json, "w"))
            return words
        with mock.patch.object(alignment, "check", lambda *a, **k: None), \
                mock.patch.object(hlsfetch, "fetch_window", fetch), mock.patch.object(alignclip, "transcribe", transcribe), \
                mock.patch.object(sc, "_run", lambda cmd: None), mock.patch.object(sc, "_dur", lambda ff, p: 100.0), \
                mock.patch.object(spc.shutil, "copy", lambda a, b: None), mock.patch.object(sc, "copy_fonts", lambda d: None):
            rows = spc.build(tmp, "ff", log=lambda *_a: None)
        start = rows[0][2][0]
        self.assertEqual(len(fetched), 3)                     # lead 0, 150, then 420
        self.assertAlmostEqual(fetched[-1] - spc.MARGIN_S + start, spoken_at, delta=1.0)
