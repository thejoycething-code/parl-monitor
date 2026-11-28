"""The live clip's pure parts (src/livewatch.py)."""
import datetime
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import livewatch as lw  # noqa: E402

UTC = datetime.timezone.utc
MEMBERS = [
    {"id": 1, "name": "Jim Shannon", "party": "DUP", "seat": "Strangford"},
    {"id": 2, "name": "Danny Kruger", "party": "Reform UK", "seat": "East Wiltshire"},
    {"id": 3, "name": "Kim Leadbeater", "party": "Labour", "seat": "Spen Valley"},
    {"id": 4, "name": "Kim Johnson", "party": "Labour", "seat": "Liverpool Riverside"},
]


def spoken(text, start=0.0, pace=0.4):
    out, t = [], start
    for w in text.split():
        out.append((w, t, t + pace * 0.9))
        t += pace
    return out


class ChunkTests(unittest.TestCase):
    def test_first_chunk_is_one_chunk_behind_live(self):
        now = datetime.datetime(2026, 12, 1, 12, 0, 0, tzinfo=UTC)
        a, b = lw.next_chunk(None, now)
        self.assertEqual(b, now - datetime.timedelta(seconds=lw.LAG_S))
        self.assertEqual((b - a).total_seconds(), lw.CHUNK_S)

    def test_chunks_follow_on_and_wait_when_too_short(self):
        now = datetime.datetime(2026, 12, 1, 12, 0, 0, tzinfo=UTC)
        last = now - datetime.timedelta(seconds=lw.LAG_S + 5)
        self.assertIsNone(lw.next_chunk(last, now))
        last = now - datetime.timedelta(seconds=lw.LAG_S + 200)
        a, b = lw.next_chunk(last, now)
        self.assertEqual(a, last)
        self.assertEqual((b - a).total_seconds(), lw.CHUNK_S)

    def test_overlapping_words_are_dropped(self):
        t = [("a", 10.0, 10.3), ("b", 10.4, 10.7)]
        got = lw.append_words(t, [("b", 10.4, 10.7), ("c", 11.0, 11.2)])
        self.assertEqual([w for w, _a, _b in got], ["a", "b", "c"])


class SpeakerTests(unittest.TestCase):
    def test_called_by_name(self):
        self.assertEqual(lw.match_member(["Jim", "Shannon."], MEMBERS)["id"], 1)

    def test_called_by_seat(self):
        got = lw.match_member("the hon. Member for Spen Valley.".split(), MEMBERS)
        self.assertEqual(got["id"], 3)

    def test_whisper_misspelling_still_matches(self):
        self.assertEqual(lw.match_member(["Danny", "Kruga."], MEMBERS)["id"], 2)

    def test_first_name_alone_is_refused(self):
        # "Kim" fits two members: no name plate rather than a wrong one
        self.assertIsNone(lw.match_member(["Kim."], MEMBERS))

    def test_turns_split_at_the_chairs_calls(self):
        words = spoken("Order. I call Jim Shannon. Thank you Madam Deputy Speaker. "
                       "I call Danny Kruger. I rise to speak.")
        calls = lw.chair_calls(words, MEMBERS)
        self.assertEqual([m["id"] for _i, m in calls], [1, 2])
        ts = lw.turns(words, calls)
        named = [t for t in ts if t["member"]]
        self.assertEqual(lw.text_of(words, named[0]["start_i"], named[0]["end_i"]),
                         "Thank you Madam Deputy Speaker.")
        self.assertTrue(named[0]["closed"])
        self.assertFalse(named[1]["closed"])
        self.assertIsNone(ts[0]["member"])          # "Order." before the first call


class CandidateTests(unittest.TestCase):
    SPEECH = ("Thank you. Assisted suicide would put pressure on the most vulnerable people in our country "
              "to end their lives early, and that is why I cannot support this Bill. Disabled people have told "
              "me again and again that they fear assisted suicide will be seen as a duty rather than a choice. "
              "The safeguards in this Bill are not strong enough to protect them from coercion by relatives. "
              "Palliative care across the country is patchy and underfunded, and people should be offered "
              "real care before anyone offers them assisted suicide. I urge every Member to vote against it.")

    def setUp(self):
        self.pats = [re.compile(r"assisted suicide", re.I)]

    def test_open_turn_waits_until_the_passage_settles(self):
        words = spoken("I call Jim Shannon. " + self.SPEECH)
        turn = lw.turns(words, lw.chair_calls(words, MEMBERS))[-1]
        c = lw.candidate(words, turn, self.pats, transcript_end=words[-1][2])
        self.assertIsNotNone(c)
        self.assertIn("assisted suicide", c["passage"].lower())
        late = lw.candidate(words, turn, self.pats, transcript_end=c["end"] + lw.SETTLE_S + 1)
        self.assertTrue(late["ready"])

    def test_off_topic_turn_has_no_clip(self):
        words = spoken("I call Jim Shannon. The bus services in my constituency are a disgrace and I want "
                       "the Minister to meet me to discuss the timetable and the fares as soon as possible.")
        turn = lw.turns(words, lw.chair_calls(words, MEMBERS))[-1]
        self.assertIsNone(lw.candidate(words, turn, self.pats, transcript_end=999))

    def test_clip_id_is_stable_across_listens(self):
        a = lw.clip_id("g", 1000.0, "Assisted suicide would put pressure")
        self.assertEqual(a, lw.clip_id("g", 1010.0, "Assisted suicide would put pressure"))


class PostTests(unittest.TestCase):
    LINK = "https://parliamentlive.tv/Event/Index/x?in=01:02:03"

    def test_post_is_a_factual_report_with_source(self):
        p = lw.post_text(MEMBERS[0], "Commons", "Terminally Ill Adults Bill", "It is wrong.", self.LINK)
        self.assertIn("Jim Shannon (DUP, Strangford)", p)
        self.assertIn(self.LINK, p)
        self.assertIn("parliamentlive.tv", p)
        self.assertEqual(lw.post_problems(p, self.LINK), [])
        self.assertNotIn("—", p)

    def test_money_asks_are_refused(self):
        p = lw.post_text(None, "Commons", "", "Words.", self.LINK) + "\nDonate today to stop it"
        self.assertTrue(lw.post_problems(p, self.LINK))
        self.assertTrue(lw.post_problems("Chip in £5 " + self.LINK, self.LINK))

    def test_long_passage_is_shortened_on_a_word(self):
        p = lw.post_text(None, "Lords", "", "word " * 200, self.LINK)
        self.assertIn("House of Lords", p)
        self.assertIn("word...", p)


class ApprovalTests(unittest.TestCase):
    def test_tick_from_an_approver(self):
        self.assertEqual(lw.decision([{"name": "white_check_mark", "users": ["U1"]}], ["U1"]), "approved")

    def test_tick_from_anyone_else_does_nothing(self):
        self.assertIsNone(lw.decision([{"name": "white_check_mark", "users": ["U9"]}], ["U1"]))

    def test_a_cross_beats_a_tick(self):
        r = [{"name": "white_check_mark", "users": ["U1"]}, {"name": "x", "users": ["U2"]}]
        self.assertEqual(lw.decision(r, ["U1", "U2"]), "dropped")

    def test_name_reply(self):
        msgs = [{"user": "U1", "text": "Live clip ready"}, {"user": "U1", "text": "name: Jim Shannon"},
                {"user": "U9", "text": "name: Somebody Else"}]
        self.assertEqual(lw.named_in_replies(msgs, ["U1"]), "Jim Shannon")


class ConfigTests(unittest.TestCase):
    def test_uk_starts_trim_only(self):
        import yaml
        cfg = yaml.safe_load(open(os.path.join(ROOT, "config", "live-clip.yaml")))
        self.assertEqual(cfg["uk"]["edits"], "trim-only")
        self.assertTrue(cfg["uk"]["approvers"])


if __name__ == "__main__":
    unittest.main()
