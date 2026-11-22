"""The social cut (Christopher, 2026-09-08): sequence file, caption cards, crop, timing, ASS."""

import os
import re
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import socialcut as sc  # noqa: E402

SEQ = """# Sequence: surrogacy, 7 Sept

## Shivani Raja MP
party: Conservative · Leicester East
> A child cannot consent to a surrogacy arrangement.
> They cannot understand the promises adults have made.

## Jonathan Hinder MP
party: Labour · Pendle and Clitheroe
crop: left
> Pregnant women are not factories. Babies are not goods to be ordered.

## Nobody Here
party: none
"""


class SequenceTests(unittest.TestCase):
    def test_entries_in_file_order_with_party_crop_and_joined_passage(self):
        entries = sc.parse_sequence(SEQ)
        self.assertEqual([e["name"] for e in entries], ["Shivani Raja MP", "Jonathan Hinder MP"])   # the entry with no passage is dropped
        self.assertEqual(entries[0]["party"], "Conservative · Leicester East")
        self.assertEqual(entries[0]["crop"], "centre")
        self.assertEqual(entries[1]["crop"], "left")
        self.assertEqual(entries[0]["passage"], "A child cannot consent to a surrogacy arrangement. They cannot understand the promises adults have made.")

    def test_slug(self):
        self.assertEqual(sc.slug("Dr Neil Shastri-Hurst MP"), "dr-neil-shastri-hurst-mp")


class CaptionTests(unittest.TestCase):
    def test_vertical_captions_keep_to_four_words_a_line(self):
        text = "Pregnant women are not factories, and babies are not goods to be ordered."
        for card in sc.chunk_caption(text):
            for line in card:
                self.assertLessEqual(len(line.split()), 4, line)

    def test_short_sentence_is_one_card_of_one_or_two_lines(self):
        cards = sc.chunk_caption("Pregnant women are not factories.")
        self.assertEqual(len(cards), 1)
        self.assertLessEqual(len(cards[0]), 2)
        self.assertEqual(" ".join(cards[0]), "Pregnant women are not factories.")

    def test_cards_never_exceed_two_lines_of_thirty_characters(self):
        text = ("We must also speak for the child who cannot speak for his or herself, and protect the woman "
                "who carries and gives birth to that child. Compensation for genuine expenses of carrying a baby is one thing.")
        cards = sc.chunk_caption(text)
        for card in cards:
            self.assertLessEqual(len(card), 2, card)
            for line in card:
                self.assertLessEqual(len(line), 30, line)
        self.assertEqual(" ".join(" ".join(c) for c in cards), text)     # nothing lost, nothing reordered

    def test_gilberts_sentence_makes_two_line_cards_not_three(self):
        cards = sc.chunk_caption("50% of responses to the Law Commission’s consultation called for a total ban on surrogacy in the UK. I fully support that ban.")
        for card in cards:
            self.assertLessEqual(len(card), 2, card)
            for line in card:
                self.assertLessEqual(len(line), 30, line)
        self.assertEqual(" ".join(cards[-1]), "I fully support that ban.")

    def test_a_long_sentence_breaks_at_its_clauses(self):
        cards = sc.chunk_caption("We must also speak for the child who cannot speak for his or herself, and protect the woman who carries and gives birth to that child.")
        texts = [" ".join(c) for c in cards]
        self.assertTrue(any(t.endswith("herself,") for t in texts), texts)      # a card ends where the comma is
        for card in cards:
            self.assertLessEqual(len(card), 2, card)

    def test_no_card_is_left_holding_two_orphaned_words(self):
        for text in ("Compensation for genuine expenses of carrying a baby is one thing.",
                     "and protect the woman who carries and gives birth to that child.",
                     "which I believe should never be reduced to questions around contract and individual choice or intention."):
            cards = sc.chunk_caption(text)
            self.assertGreater(len(cards), 1)
            for card in cards:
                self.assertGreaterEqual(len(" ".join(card)), 20, (text, card))

    def test_a_card_never_crosses_a_sentence_boundary(self):
        cards = sc.chunk_caption("A child cannot consent. They cannot understand the promises adults have made.")
        self.assertEqual(" ".join(cards[0]), "A child cannot consent.")

    def test_card_times_follow_the_transcript_by_position(self):
        words = [("a", 0.0, 0.2), ("child", 0.2, 0.5), ("cannot", 0.5, 0.9), ("consent.", 0.9, 1.4),
                 ("they", 1.8, 2.0), ("cannot", 2.0, 2.3), ("understand.", 2.3, 2.9)]
        passage = "A child cannot consent. They cannot understand."
        cards = [["A child cannot consent."], ["They cannot understand."]]
        times = sc.card_times(words, cards, passage)
        self.assertEqual(times[0], (0.0, 1.4))
        self.assertEqual(times[1], (1.8, 2.9))


class DraftTests(unittest.TestCase):
    QUOTES = """# Quotes: Surrogacy (2026-09-07)

*Whole sentences...*

## Jim Shannon (DUP, Strangford)

> Commercial surrogacy is illegal in the UK but permitted abroad.

— [Hansard](https://example)

> A second quote that must not be used.

## Rebecca Smith (Con, South West Devon)

> The legal process provides important protections.

## Nobody Quoted (Lab, Nowhere)
"""

    def test_draft_takes_first_quote_per_confirmed_speaker_in_speaking_order_and_parses_back(self):
        text = sc.draft_sequence(self.QUOTES, "Surrogacy", "2026-09-07")
        entries = sc.parse_sequence(text)
        self.assertEqual([e["name"] for e in entries], ["Jim Shannon MP", "Rebecca Smith MP"])
        self.assertEqual(entries[0]["party"], "DUP · Strangford")
        self.assertEqual(entries[1]["party"], "Conservative · South West Devon")
        self.assertEqual(entries[0]["passage"], "Commercial surrogacy is illegal in the UK but permitted abroad.")
        self.assertIn("DRAFT", text)

    def test_draft_with_nothing_confirmed_says_what_to_do(self):
        text = sc.draft_sequence("# Quotes\n", "X", "2026-01-01")
        self.assertEqual(sc.parse_sequence(text), [])
        self.assertIn("checklist.md", text)


class GeometryTests(unittest.TestCase):
    def test_crop_anchors_and_pixel_centres(self):
        self.assertEqual(sc.crop_x("centre"), 656)
        self.assertEqual(sc.crop_x("left"), 464)
        self.assertEqual(sc.crop_x("right"), 848)
        self.assertEqual(sc.crop_x("810"), 506)
        self.assertEqual(sc.crop_x("0"), 0)             # clamped to the frame
        self.assertEqual(sc.crop_x("1900"), 1920 - 608)
        self.assertEqual(sc.crop_x("nonsense"), 656)

    def test_cut_bounds_hard_in_between_touching_words_and_a_tail(self):
        words = [("but", 13.66, 13.74), ("pregnant", 13.74, 13.98), ("women", 13.98, 14.2), ("ordered.", 19.0, 19.5)]
        start, end = sc.cut_bounds(words, 1, 3)
        self.assertAlmostEqual(start, 13.74, places=2)          # midpoint of a gap of zero is the boundary itself
        self.assertAlmostEqual(end, 19.5 + sc.TAIL, places=2)
        start2, _ = sc.cut_bounds([("parliament.", 10.6, 10.62)] + words[1:], 1, 3)
        self.assertAlmostEqual(start2, 13.69, places=2)         # a real gap before: a hair early


class TrackTests(unittest.TestCase):
    def test_every_caption_is_centred_on_the_same_point_and_plates_carry_brand_colours(self):
        items = [{"name": "Shivani Raja MP", "party": "Conservative · Leicester East", "duration": 6.8,
                  "cards": [(["A child cannot consent to", "a surrogacy arrangement."], 0.4, 3.2), (["They cannot understand the", "promises adults have made."], 3.7, 6.4)]},
                 {"name": "Jim Shannon MP", "party": "DUP · Strangford", "duration": 7.5, "cards": [(["Paying a woman for carrying", "a baby is quite another."], 3.9, 7.0)]}]
        ass = sc.ass_track(items)
        captions = [l for l in ass.splitlines() if ",Caption," in l]
        self.assertEqual(len(captions), 3)
        for l in captions:
            self.assertIn("\\pos(540,1600)", l)
        self.assertEqual(captions[2].split(",")[1], "0:00:10.60")          # second item's card starts at 6.8 + 3.9 - 0.1
        self.assertIn("\\1c&HF48542&", ass)                              # principal blue plate
        self.assertIn("\\1c&H5C5752&", ass)                              # Dark Gray strip (brand Q3 2026)
        self.assertEqual(ass.count(",Name,"), 2)
        self.assertEqual(sc.FONT, "Roboto")                             # bundled in docs/fonts
        self.assertIn("Style: Caption,Roboto,", ass)
        caption_style = [l for l in ass.splitlines() if l.startswith("Style: Caption,")][0].split(",")
        self.assertEqual(caption_style[15], "1")                         # outline, no box (chosen 7 Oct 2026)
        self.assertEqual(caption_style[5], "&H00000000&")                # thin black outline
        self.assertEqual(caption_style[17], "0")                         # no shadow
        self.assertLessEqual(float(caption_style[16]), 3.5)              # thin

    def test_colours(self):
        self.assertEqual(sc.ass_colour("#4285F4"), "&H00F48542&")
        self.assertEqual(sc.override_colour("#202124"), "&H242120&")


if __name__ == "__main__":
    unittest.main()


class ReelLengthTests(unittest.TestCase):
    """Christopher, 2026-09-09: reels above 30s, below 60s, longer for a very good
    speech. The edition's text quotes stay sized in characters; a reel is watched."""

    def setUp(self):
        import re
        self.patterns = [re.compile(r"surrogac|surrogate|motherhood", re.I)]

    def _speech(self, n, on_topic_every=1):
        out = []
        for i in range(n):
            topic = "surrogacy" if i % on_topic_every == 0 else "housing"
            out.append("Sentence number %d concerns %s and the protections that the law provides for women." % (i, topic))
        return " ".join(out)

    def test_a_passage_clears_thirty_seconds(self):
        got = sc.reel_passage(self._speech(20), self.patterns)
        self.assertIsNotNone(got)
        self.assertGreaterEqual(sc.spoken_seconds(got), 30.0)

    def test_a_thin_speech_stops_at_sixty_seconds(self):
        # one on-topic sentence in five: not a "very good speech", so the cap holds
        got = sc.reel_passage(self._speech(40, on_topic_every=5), self.patterns)
        self.assertIsNotNone(got)
        self.assertLessEqual(sc.spoken_seconds(got), sc.REEL_CAP_S + 0.01)

    def test_a_speech_thick_with_our_issue_may_run_past_sixty(self):
        got = sc.reel_passage(self._speech(40), self.patterns, target_s=80.0)
        self.assertGreater(sc.spoken_seconds(got), sc.REEL_CAP_S)
        self.assertLessEqual(sc.spoken_seconds(got), sc.REEL_HARD_CAP_S)

    def test_too_short_to_be_a_reel_returns_none(self):
        self.assertIsNone(sc.reel_passage("Surrogacy matters.", self.patterns))

    def test_off_topic_speech_returns_none(self):
        self.assertIsNone(sc.reel_passage(self._speech(20).replace("surrogacy", "housing"), self.patterns))

    def test_it_refuses_a_passage_that_would_misrepresent_the_member(self):
        # quotes.usable rejects a concession that never turns; the reel must too
        text = "I accept that surrogacy brings joy to many families who have waited years for a child. " * 6
        got = sc.reel_passage(text, self.patterns)
        self.assertIsNone(got)

    def test_real_speech_yields_a_reel_length_passage(self):
        yemm = ("It is a pleasure to serve under your chairmanship this afternoon, Mr Pritchard. "
                "The question before us is not whether intended parents are real parents, nor whether they should "
                "ultimately receive legal recognition; the question is whether the woman who has carried and given "
                "birth to a child should lose her legal status as that child's mother from the moment of birth. "
                "I do not believe that she should. In our society, some things should never be reduced to questions "
                "of contract, individual choice or intention, and motherhood is certainly one of them. "
                "Pregnancy cannot simply be a service provided by one person for another, a woman's body cannot "
                "merely be the means by which someone else's parental intentions are fulfilled and the relationship "
                "created through nine months of pregnancy and childbirth cannot be written off because an agreement "
                "was reached beforehand.")
        got = sc.reel_passage(yemm, self.patterns)
        self.assertIsNotNone(got)
        self.assertGreaterEqual(sc.spoken_seconds(got), 30.0)
        self.assertLessEqual(sc.spoken_seconds(got), sc.REEL_HARD_CAP_S)
        self.assertNotIn("pleasure to serve", got)       # the courtesy opener is stripped


class SpeechesParsingTests(unittest.TestCase):
    """A minister's heading carries no (Party, Seat). Requiring it let her section leak
    into the speaker above and her 'Neutral' reading overwrite his confirmed 'yes'
    (Shastri-Hurst, 2026-09-09) -- a confirmed onside speaker dropped in silence."""

    MD = """# Speeches

## Dr Neil Shastri-Hurst (Con, Solihull West and Shirley)

**Pass read:** With us — Stresses protecting child and surrogate mother.  ·  **confirmed: yes**

*17:36:00, 979 words · [Hansard](https://e/1)*

Nobody doubts the love that such parents have for their children.

## Dame Diana Johnson

**Pass read:** Neutral or unclear — Ministerial summary, no clear stance.  ·  **confirmed: no**

*17:46:00, 974 words · [Hansard](https://e/2)*

It is always a pleasure to serve under your chairmanship.
"""

    def test_a_minister_without_party_and_seat_is_her_own_speaker(self):
        sp = sc.parse_speeches(self.MD)
        self.assertEqual([s["name"] for s in sp], ["Dr Neil Shastri-Hurst", "Dame Diana Johnson"])
        self.assertEqual(sp[0]["confirmed"], "yes")
        self.assertEqual(sp[0]["party"], "Con")
        self.assertEqual(sp[1]["confirmed"], "no")
        self.assertEqual(sp[1]["party"], "")
        self.assertIn("Nobody doubts", sp[0]["contributions"][0]["text"])
        self.assertNotIn("pleasure to serve", sp[0]["contributions"][0]["text"])

    def test_the_first_reading_in_a_section_wins(self):
        sp = sc.parse_speeches(self.MD)
        self.assertTrue(sp[0]["pass_read"].startswith("With us"))

    def test_a_blank_checklist_still_yields_the_pass_read(self):
        """Before --apply the line has no 'confirmed:' suffix. It used to parse as no
        reading at all, so nothing could be drafted on the evening of the debate."""
        md = self.MD.replace("  ·  **confirmed: yes**", "").replace("  ·  **confirmed: no**", "")
        sp = sc.parse_speeches(md)
        self.assertTrue(sp[0]["pass_read"].startswith("With us"), sp[0])
        self.assertEqual(sp[0]["confirmed"], "")
        self.assertTrue(sp[1]["pass_read"].startswith("Neutral"))


class ReelDraftTests(unittest.TestCase):
    """--draft writes reel-length passages from speeches.md; with a blank checklist the
    pass read stands in and the file says PROVISIONAL (the Friday task, 2026-09-11)."""

    SENTS = ["Surrogacy asks a child to live with promises that adults made before that child was born.",
             "Commercial surrogacy treats the birth of a child as the delivery of a service under contract.",
             "In every surrogacy arrangement there is a woman whose body carries the risk and a child who bears the consequences.",
             "The law on surrogacy should begin from the interests of the child, not the wishes of the adults.",
             "We have seen surrogacy agencies abroad advertise to couples here with prices printed beside the photographs.",
             "No reform of surrogacy law should weaken the position of the woman who gives birth.",
             "Surrogacy is not a technical question of paperwork; it is a question of what we owe to children.",
             "Parliament should be honest that surrogacy creates a market wherever payment is allowed.",
             "The child in a surrogacy arrangement has no voice in this Chamber unless we lend ours.",
             "Surrogacy law reform must not become a route to importing commercial practice by the back door.",
             "Those who defend surrogacy on the ground of choice rarely speak of the choices the child never had.",
             "A surrogacy contract enforceable at birth would make a mother's change of heart a breach of contract.",
             "Surrogacy deserves scrutiny that this House has so far declined to give it.",
             "The women recruited into surrogacy overseas are almost always poorer than those who commission them."]

    def md(self, confirmed_suffix):
        return ("# Speeches\n\n## Shivani Raja (Con, Leicester East)\n\n"
                "**Pass read:** With us — Protects the child.%s\n\n"
                "*16:40:00, 300 words · [Hansard](https://e/1)*\n\n%s\n\n"
                "## Rachel Taylor (Lab, North Warwickshire)\n\n"
                "**Pass read:** Against us — Wants reform.%s\n\n"
                "*16:50:00, 300 words · [Hansard](https://e/2)*\n\n%s\n"
                % (confirmed_suffix[0], " ".join(self.SENTS), confirmed_suffix[1], " ".join(self.SENTS)))

    PATTERNS = [re.compile(r"surrogac", re.I)]

    def test_blank_checklist_drafts_from_the_pass_read_and_says_provisional(self):
        text = sc.draft_reel_sequence(self.md(("", "")), "Surrogacy", "2026-09-07", self.PATTERNS)
        entries = sc.parse_sequence(text)
        self.assertEqual([e["name"] for e in entries], ["Shivani Raja MP"])
        self.assertIn(sc.PROVISIONAL_LINE, text)
        self.assertIn("Rachel Taylor", text)          # listed at the foot, not dropped in silence
        secs = sc.spoken_seconds(entries[0]["passage"])
        self.assertTrue(sc.REEL_FLOOR_S <= secs <= sc.REEL_HARD_CAP_S, secs)

    def test_confirmed_checklist_is_not_provisional(self):
        text = sc.draft_reel_sequence(self.md(("  ·  **confirmed: yes**", "  ·  **confirmed: no**")),
                                      "Surrogacy", "2026-09-07", self.PATTERNS)
        self.assertEqual([e["name"] for e in sc.parse_sequence(text)], ["Shivani Raja MP"])
        self.assertNotIn(sc.PROVISIONAL_LINE, text)

    def test_a_checklist_no_beats_a_with_us_pass_read(self):
        md = self.md(("  ·  **confirmed: no**", "")).replace("Against us — Wants reform.", "With us — Sounds like ours.")
        text = sc.draft_reel_sequence(md, "Surrogacy", "2026-09-07", self.PATTERNS)
        self.assertEqual([e["name"] for e in sc.parse_sequence(text)], ["Rachel Taylor MP"])
        self.assertIn(sc.PROVISIONAL_LINE, text)


    def test_speakers_beyond_the_limit_are_listed_with_their_passage_not_dropped(self):
        md = self.md(("  ·  **confirmed: yes**", "  ·  **confirmed: yes**"))
        md += ("\n## Ashley Dalton (Lab, West Lancashire)\n\n**Pass read:** With us — Ours.  ·  **confirmed: yes**\n\n"
               "*17:00:00, 300 words · [Hansard](https://e/3)*\n\n%s\n" % " ".join(self.SENTS))
        text = sc.draft_reel_sequence(md, "Surrogacy", "2026-09-07", self.PATTERNS, limit=2)
        self.assertEqual(len(sc.parse_sequence(text)), 2)
        self.assertIn("Ashley Dalton", text)
        self.assertIn("reel passage available, beyond the draft's first 2", text)
        foot = text[text.index("<!-- not proposed:"):]
        self.assertIn("surrogacy", foot.lower())                   # the passage itself is there to lift


class CardTimingTests(unittest.TestCase):
    """Cards are timed by aligning their own words. Spreading them by token fraction
    assumed an even speaking pace and put two cards of the published 54-second cut
    0.77s and 0.99s from the words they caption (measured 2026-09-09)."""

    WORDS = [("compensation", 0.3, 0.9), ("for", 0.9, 1.1), ("genuine", 1.1, 1.5), ("expenses", 1.5, 2.0),
             # a long pause here is what defeats interpolation
             ("of", 5.0, 5.2), ("carrying", 5.2, 5.6), ("a", 5.6, 5.7), ("baby", 5.7, 6.0),
             ("is", 6.0, 6.2), ("one", 6.2, 6.4), ("thing.", 6.4, 6.9)]

    def test_a_card_after_a_pause_is_timed_to_its_words_not_to_the_average_pace(self):
        cards = [["Compensation for genuine expenses"], ["of carrying a baby is one thing."]]
        times = sc.card_times(self.WORDS, cards, "Compensation for genuine expenses of carrying a baby is one thing.")
        self.assertAlmostEqual(times[0][0], 0.3, places=1)
        self.assertAlmostEqual(times[1][0], 5.0, places=1)     # after the pause, not interpolated into it

    def test_cards_never_run_backwards(self):
        cards = [["one thing."], ["Compensation for genuine expenses"]]      # deliberately out of order
        times = sc.card_times(self.WORDS, cards, "one thing. Compensation for genuine expenses")
        self.assertGreaterEqual(times[1][0], times[0][0])

    def test_an_unrecognisable_card_still_gets_a_time(self):
        cards = [["Zzz qqq xyzzy plugh frobnitz"]]
        times = sc.card_times(self.WORDS, cards, "Zzz qqq xyzzy plugh frobnitz")
        self.assertEqual(len(times), 1)
        self.assertIsNotNone(times[0][0])


class SpeakerSpanTests(unittest.TestCase):
    """Reels are located inside the speaker's own Hansard span, which is what removes
    the need to download the whole sitting. EVERY span must be searched: Jonathan
    Hinder spoke twice on 7 Sept and the passage wanted was in his second, shorter
    contribution, so a longest-span-only search reported it 'not heard' (2026-09-10)."""

    STATE = {"event_start": "2026-09-07T15:30:00+00:00", "speakers": [
        {"name": "Jonathan Hinder", "spans": [["2026-09-07T16:22:00+00:00", "2026-09-07T16:23:53+00:00"],
                                              ["2026-09-07T16:24:14+00:00", "2026-09-07T16:26:00+00:00"]]},
        {"name": "Shivani Raja", "spans": [["2026-09-07T15:55:00+00:00", "2026-09-07T15:58:00+00:00"]]},
        {"name": "No Spans", "spans": []},
    ]}

    def test_every_span_is_returned_longest_first(self):
        got = sc.speaker_spans(self.STATE, "Jonathan Hinder MP")
        self.assertEqual(len(got), 2)
        self.assertGreater(got[0][1] - got[0][0], got[1][1] - got[1][0])
        self.assertAlmostEqual(got[0][0], 3120.0, places=0)
        self.assertAlmostEqual(got[1][0], 3254.0, places=0)

    def test_the_mp_suffix_and_case_do_not_matter(self):
        self.assertEqual(sc.speaker_spans(self.STATE, "shivani raja"),
                         sc.speaker_spans(self.STATE, "Shivani Raja MP"))

    def test_an_unknown_name_gives_nothing_rather_than_a_guess(self):
        self.assertEqual(sc.speaker_spans(self.STATE, "Someone Else MP"), [])
        self.assertIsNone(sc.speaker_span(self.STATE, "Someone Else MP"))

    def test_a_speaker_with_no_spans_gives_nothing(self):
        self.assertEqual(sc.speaker_spans(self.STATE, "No Spans"), [])

    def test_a_state_without_an_event_start_cannot_place_anything(self):
        self.assertEqual(sc.speaker_spans({"speakers": self.STATE["speakers"]}, "Shivani Raja"), [])

    def test_a_malformed_span_is_skipped_not_fatal(self):
        state = {"event_start": "2026-09-07T15:30:00+00:00",
                 "speakers": [{"name": "X", "spans": [["not-a-time", "also-not"],
                                                      ["2026-09-07T15:40:00+00:00", "2026-09-07T15:41:00+00:00"]]}]}
        got = sc.speaker_spans(state, "X")
        self.assertEqual(len(got), 1)
        self.assertAlmostEqual(got[0][0], 600.0, places=0)


class ExactCardTimingTests(unittest.TestCase):
    """When the transcript is the passage word for word -- the normal case, because the
    passage IS the words as heard -- each card owns the next N words exactly. Two
    cleverer attempts were measurably worse: token-fraction spreading put cards 0.77s
    and 0.99s off, and per-card alignment put one Yemm card 0.61s early and the next
    0.61s late (2026-09-10)."""

    WORDS = [("there", 0.0, 0.2), ("are", 0.2, 0.4), ("things", 0.4, 0.8),
             ("in", 3.0, 3.1), ("our", 3.1, 3.3), ("society", 3.3, 3.9)]

    def test_each_card_owns_its_own_words(self):
        cards = [["there are things"], ["in our society"]]
        times = sc.card_times(self.WORDS, cards, "there are things in our society")
        self.assertEqual(times[0], (0.0, 0.8))
        self.assertEqual(times[1], (3.0, 3.9))      # after the pause, exactly

    def test_a_pause_inside_a_card_is_not_smoothed_away(self):
        times = sc.card_times(self.WORDS, [["there are things in our society"]],
                              "there are things in our society")
        self.assertEqual(times, [(0.0, 3.9)])

    def test_a_mismatched_transcript_falls_back_and_still_returns_a_time_per_card(self):
        words = self.WORDS[:4]                      # the transcriber lost two words
        cards = [["there are things"], ["in our society"]]
        times = sc.card_times(words, cards, "there are things in our society")
        self.assertEqual(len(times), 2)
        self.assertLessEqual(times[0][0], times[1][0])

    def test_no_words_at_all_is_survivable(self):
        self.assertEqual(sc.card_times([], [["anything"]], "anything"), [(0.0, 0.0)])


class ProbeCacheTests(unittest.TestCase):
    """A probe cached for another window is refetched, not trusted (2026-09-11)."""

    def test_a_probe_for_the_wrong_window_is_stale(self):
        import json, tempfile
        d = tempfile.mkdtemp()
        meta = os.path.join(d, "x-probe0.mp4.meta.json")
        json.dump({"file_start": 6255.36}, open(meta, "w"))
        self.assertTrue(sc.probe_is_stale(meta, 5351.0))       # fifteen minutes off
        self.assertFalse(sc.probe_is_stale(meta, 6250.0))      # a segment boundary away
        self.assertTrue(sc.probe_is_stale(os.path.join(d, "missing.json"), 0.0))


class FetchRetryTests(unittest.TestCase):
    def test_a_truncated_read_is_retried_and_the_second_body_returned(self):
        import http.client, io
        from src import hlsfetch
        calls = []
        class Handle(io.BytesIO):
            def __enter__(self): return self
            def __exit__(self, *a): return False
        def opener(req, timeout):
            calls.append(req.full_url)
            if len(calls) == 1:
                raise http.client.IncompleteRead(b"half")
            return Handle(b"whole segment")
        # The backoff is asserted, not slept (20 October 2026: 1.5 s of
        # real wall time for nothing the test reads).
        with mock.patch("time.sleep") as slept:
            got = hlsfetch._get("https://x/seg.ts", opener=opener)
        self.assertEqual(got, b"whole segment")
        self.assertEqual(len(calls), 2)
        self.assertEqual([c.args for c in slept.call_args_list], [(1.5,)])

    def test_it_gives_up_after_the_retries(self):
        import http.client
        from src import hlsfetch
        def opener(req, timeout):
            raise http.client.IncompleteRead(b"")
        with mock.patch("time.sleep") as slept, self.assertRaises(http.client.IncompleteRead):
            hlsfetch._get("https://x/seg.ts", retries=2, opener=opener)
        self.assertEqual([c.args for c in slept.call_args_list], [(1.5,), (3.0,)])


class CaptionOverlapTests(unittest.TestCase):
    def test_a_card_never_shows_under_the_next_one(self):
        cards = [(["first card"], 1.0, 3.0), (["second card"], 2.3, 4.0), (["third"], 3.9, 5.0)]   # word timings overlap
        doc = sc.ass_document([{"name": "A B", "party": "P", "duration": 6.0, "cards": cards}],
                              "Helvetica", (1080, 1920), (540, 1600), 60, 1300, 60)
        caps = []
        for line in doc.splitlines():
            if line.startswith("Dialogue: 2,"):
                f = line.split(",")
                caps.append((sc._ts_seconds(f[1]) if hasattr(sc, "_ts_seconds") else _secs(f[1]),
                             sc._ts_seconds(f[2]) if hasattr(sc, "_ts_seconds") else _secs(f[2])))
        for (a1, b1), (a2, b2) in zip(caps, caps[1:]):
            self.assertLessEqual(b1, a2 + 1e-6, (b1, a2))
            self.assertGreater(b1, a1)


def _secs(ts):
    h, m, s = ts.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


class MonotoneCardTimingTests(unittest.TestCase):
    """One alignment for all cards; a stray early match cannot drag earlier cards back (2026-09-11)."""

    def test_a_long_speech_with_mishearings_keeps_every_card_near_its_words(self):
        n = 300
        hansard = ["w%03d" % i for i in range(n)]
        heard = []
        t = 0.0
        for i, w in enumerate(hansard):
            word = "xx" if i % 9 == 0 else w                    # one word in nine misheard
            heard.append((word, t, t + 0.35)); t += 0.4
            if i % 40 == 0:
                heard.append(("um", t, t + 0.2)); t += 0.25     # an insertion now and then
        cards = [hansard[i:i + 6] for i in range(0, n, 6)]
        times = sc.card_times(heard, cards, " ".join(hansard))
        self.assertEqual(len(times), len(cards))
        for k, (a, b) in enumerate(times):
            true_start = 0.4 * (6 * k) + 0.25 * ((6 * k) // 40 + 1)
            self.assertLess(abs(a - true_start), 1.5, (k, a, true_start))
            self.assertGreaterEqual(b, a)
        self.assertTrue(all(times[i][0] <= times[i + 1][0] for i in range(len(times) - 1)))
        gaps = [times[i + 1][0] - times[i][1] for i in range(len(times) - 1)]
        self.assertLess(max(gaps), 2.0)


class WholeDebateOffsetTests(unittest.TestCase):
    STATE = {"date": "2026-10-12", "event_start": "2026-10-12T16:29:38+01:00"}

    def test_recorded_offset_wins(self):
        st = dict(self.STATE, whole_debate={"file": "00-whole-debate-1650-1842.mp4", "offset": 1217.0})
        self.assertEqual(sc.whole_debate_offset(st, "00-whole-debate-1650-1842.mp4"), 1217.0)

    def test_falls_back_to_the_file_name_less_the_pad(self):
        # 16:50:00 less five seconds of pad, from 16:29:38
        self.assertAlmostEqual(sc.whole_debate_offset(self.STATE, "00-whole-debate-1650-1842.mp4"), 1217.0)

    def test_a_record_for_another_file_is_ignored(self):
        st = dict(self.STATE, whole_debate={"file": "00-whole-debate-1630-1700.mp4", "offset": 17.0})
        self.assertAlmostEqual(sc.whole_debate_offset(st, "00-whole-debate-1650-1842.mp4"), 1217.0)

    def test_a_file_from_the_start_needs_no_shift(self):
        self.assertEqual(sc.whole_debate_offset(self.STATE, "00-whole-debate-1628-1805.mp4"), 0.0)

    def test_no_event_start_means_no_shift(self):
        self.assertEqual(sc.whole_debate_offset({"date": "2026-10-12"}, "00-whole-debate-1650-1842.mp4"), 0.0)


class LocateShiftTests(unittest.TestCase):
    """22 Nov 2026: Turley's passage was spoken 31 s before her span's Hansard start;
    the probe began 5 s before it and heard only the second half."""

    STATE = {"event_start": "2026-11-17T11:34:12+00:00",
             "speakers": [{"name": "Anna Turley", "spans": [["2026-11-17T17:59:22+00:00", "2026-11-17T18:01:00+00:00"]]}],
             "alignment": {"ok": True, "anchors": [{"offset_s": -31.5}, {"offset_s": -25.2}]}}

    def test_the_measured_offset_is_the_mean_of_a_passing_check(self):
        from src import socialcut as sc
        self.assertAlmostEqual(sc.measured_offset(self.STATE), -28.35)
        self.assertEqual(sc.measured_offset(dict(self.STATE, alignment={"ok": False, "anchors": [{"offset_s": -90}]})), 0.0)
        self.assertEqual(sc.measured_offset({}), 0.0)

    def test_the_probe_is_shifted_and_led_so_the_whole_passage_is_heard(self):
        import json as _json
        import tempfile as _tf
        from unittest import mock
        from src import socialcut as sc, hlsfetch, alignclip
        tmp = _tf.mkdtemp()
        os.makedirs(os.path.join(tmp, "clips", "hd"))
        passage = "I am actually very proud of the modern slavery amendments in this Bill"
        asked = []

        def fetch(manifest, lo, hi, out, ff, height=None, margin=0, log=None):
            asked.append((lo, hi))
            open(out, "w").close()
            return lo, 1000

        spoken_at = 23078.6                                   # sitting seconds, as heard

        def transcribe(media, wav, ff, model_size=None, words_json=None, log=None):
            lo = asked[-1][0]
            words = [(w, spoken_at - lo + i * 0.4, spoken_at - lo + i * 0.4 + 0.3) for i, w in enumerate(passage.split())]
            _json.dump(words, open(words_json, "w"))
            return words
        with mock.patch.object(hlsfetch, "fetch_window", fetch), mock.patch.object(alignclip, "transcribe", transcribe):
            got = sc.locate_passage(tmp, self.STATE, {"name": "Anna Turley MP", "passage": passage}, None, "m", log=lambda *_a: None)
        span_start = 23110.0                                  # 17:59:22 against 11:34:12 UTC
        self.assertAlmostEqual(asked[0][0], span_start - 28.35 - sc.PROBE_LEAD_S, places=1)
        self.assertLess(asked[0][0], spoken_at)
        self.assertIsNotNone(got)
        self.assertAlmostEqual(got[0], spoken_at, places=1)
