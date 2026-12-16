"""James Bot choosing a stretch himself (src/clip_judge.py), 16 December 2026."""

import datetime
import json
import os
import tempfile
import types
import unittest

from src import clip_judge as cj
from src import heard
from src import slack_clips as sc
from tests.test_slack_clips import UK, live_clip

GUID = "1b2c3d4e-0000-4000-8000-1234567890ab"
ASK = "<@U0CLE85KQEQ> please clip the strongest exchange from Monday's session, with captions: <%s|parliamentlive.tv/...>" % UK


def sitting(n=40, words=10, pace=0.5):
    """n sentences of `words` words, five seconds each."""
    return [(round((i * words + j) * pace, 2), "w%d%s" % (i, "." if j == words - 1 else "")) for i in range(n)
            for j in range(words)]


def pick(a, b, **kw):
    return dict({"first": a, "last": b, "speakers": "Penny Hobman", "why": "A plain answer."}, **kw)


class Choosing(unittest.TestCase):
    def test_sentences_carry_our_times(self):
        s = cj.sentences(sitting(2))
        self.assertEqual([(x[0], x[1]) for x in s], [(0.0, 5.0), (5.0, 10.1)])
        self.assertEqual(cj.sentences([]), [])

    def test_bad_numbers_lengths_and_repeats_are_refused(self):
        s = cj.sentences(sitting())
        got = cj.checked({"choices": [pick(0, 99), pick(-1, 9), pick(9, 3), pick("1", 9), pick(True, 9), pick(0, 1),
                                      pick(0, 39), pick(10, 20), pick(12, 22), pick(25, 35, why="Good — clear.")]}, s)
        self.assertEqual([(x["start"], x["end"]) for x in got], [(50.0, 105.0), (125.0, 180.0)])
        self.assertEqual(got[1]["why"], "Good , clear")
        self.assertEqual(cj.checked(None, s), [])

    def test_a_failed_call_is_tried_once_more_and_no_fit_is_said(self):
        calls = []

        def flaky(_text):
            calls.append(1)
            if len(calls) == 1:
                raise RuntimeError("busy")
            return {"choices": [pick(10, 20)]}
        self.assertEqual(len(cj.choose(ASK, sitting(), answer=flaky, log=lambda *_a: None)), 1)
        self.assertEqual(len(calls), 2)
        with self.assertRaisesRegex(cj.Nothing, "start and end times"):
            cj.choose(ASK, sitting(), answer=lambda _t: {"choices": []}, log=lambda *_a: None)

    def test_claude_has_no_tools_and_no_key(self):
        seen = {}

        def runner(cmd, **kw):
            seen.update(kw, cmd=cmd)
            return types.SimpleNamespace(returncode=0, stderr="", stdout=json.dumps(
                {"is_error": False, "result": "", "structured_output": {"choices": []}}))
        old = os.environ.get("ANTHROPIC_API_KEY")
        os.environ["ANTHROPIC_API_KEY"] = "x"
        try:
            self.assertEqual(cj.ask_claude("hello", runner=runner), {"choices": []})
        finally:
            os.environ.pop("ANTHROPIC_API_KEY")
            if old is not None:
                os.environ["ANTHROPIC_API_KEY"] = old
        self.assertNotIn("ANTHROPIC_API_KEY", seen["env"])
        self.assertEqual(seen["cmd"][seen["cmd"].index("--tools") + 1], "")
        self.assertIn("--restricted", seen["cmd"])


class Locating(unittest.TestCase):
    SAID = ("Do you accept that some parents will be criminalised by the Bill and will be prosecuted under it if it becomes "
            "law? First, my hope is that very few prosecutions will result from the Bill when it becomes an Act, because "
            "the numbers will be small. But, yes, should parents commit a criminal offence they face prosecution.")
    HEARD = SAID.replace("First,", "Well firstly").replace("the Bill", "this bill").replace("will result", "result")

    def words(self, before=600):
        return [(i * 0.4, w) for i, w in enumerate(["filler"] * before + self.HEARD.split() + ["after"] * 300)]

    def test_the_transcripts_words_are_found_where_they_are_heard(self):
        a, b = cj.locate(self.SAID, self.words())
        self.assertAlmostEqual(a, 240.0, delta=2)
        self.assertAlmostEqual(b, 240 + 0.4 * len(self.HEARD.split()), delta=3)
        self.assertIsNone(cj.locate(self.SAID, [(i, "filler") for i in range(500)]))
        self.assertIsNone(cj.locate(self.SAID, []))

    def test_an_exchange_he_picked_is_cut_where_it_is_heard_or_not_at_all(self):
        lc = live_clip()
        req = {"kind": "archive", "link": UK, "speech_text": self.SAID, "start_in": "0:00:01", "end_in": "0:00:09",
               "estimated": True}
        got = lc.placed(req, {}, words=lambda k: self.words())
        self.assertEqual(got["start_in"][:5], "0:03:"[:5])
        with self.assertRaises(lc.NotFound):
            lc.placed(req, {}, words=lambda k: [(0, "other")], log=lambda *a: None)
        named = {k: v for k, v in req.items() if k != "estimated"}
        self.assertEqual(lc.placed(named, {}, words=lambda k: None), named)      # not heard: as before, no wait


class InTheLane(unittest.TestCase):
    def run_tag(self, judge, text=ASK, find=None):
        lc = live_clip()
        sent, cuts = [], []
        with tempfile.TemporaryDirectory() as tmp:
            lc.LIVE, lc.publish = tmp, lambda *a: False
            threads = os.path.join(tmp, "threads.json")

            def no_one(_text):
                raise lc.NoSpeaker("I couldn't tell whose speech you mean.")
            done = lc.slack_requests(
                {"token": None}, {}, None, None, None, tags=[{"channel": "C1", "ts": "1.0", "text": text}],
                send=lambda ch, ts, t: sent.append(t), find=find or no_one, judge=judge, threads_path=threads,
                cut=lambda req, *a, **k: cuts.append(req) or {"seconds": 60, "link": UK, "x_text": "A member:"},
                attach=lambda *a: False, log=lambda *a: None)
        return done, sent, cuts

    def test_a_link_with_no_speaker_is_judged_and_the_reply_says_so(self):
        picks = cj.checked({"choices": [pick(10, 20), pick(25, 35)]}, cj.sentences(sitting()))
        done, sent, cuts = self.run_tag(lambda tag, **kw: cj.request(UK, tag["text"], picks, "“The Bill”"))
        self.assertEqual(done, [("1.0", "ready")])
        self.assertEqual((cuts[0]["start_in"], cuts[0]["end_in"], cuts[0]["name"]), ("0:00:10", "0:02:25", ""))
        self.assertIn("I chose this one: A plain answer", sent[-1])
        self.assertIn("Penny Hobman", sent[-1])
        self.assertIn("0:02:05 to 0:03:01", sent[-1])
        self.assertNotIn("Text for X", sent[-1])

    def test_a_sitting_not_heard_yet_is_queued(self):
        def judge(tag, **kw):
            raise heard.Queued("Queued: transcribing it first.")
        done, sent, cuts = self.run_tag(judge)
        self.assertEqual((done, cuts), ([("1.0", "queued")], []))
        self.assertEqual(sent[-1], "Queued: transcribing it first.")

    def test_no_link_keeps_the_old_answer(self):
        lc = live_clip()
        self.assertIsNone(lc.describe_judged({"text": "clip the best speech"}, client=object()))
        done, sent, _ = self.run_tag(lambda tag, **kw: None, text="clip the best speech yesterday")
        self.assertEqual(done, [("1.0", "help")])
        self.assertIn("whose speech", sent[-1])

    def test_hears_a_finished_sitting_and_refuses_a_live_one(self):
        lc = live_clip()
        lc.tools = lambda: ("yt", "ff")
        lc._page = lambda _c: lambda _u: ('<li class="logouter"><span data-time="2026-12-14T16:18:21Z"></span>'
                                          "<p>Subject: The Bill</p></li>")
        start = datetime.datetime(2026, 12, 14, 16, 18, tzinfo=datetime.timezone.utc)
        asked = []

        def ask(key, source, label, tag=None):
            asked.append((key, source["url"], label))
            raise heard.Queued("Queued")
        kw = dict(client=object(), manifest=lambda g, y: ("https://m", start), words=lambda k: None, ask=ask)
        with self.assertRaises(heard.Queued):
            lc.describe_judged({"text": ASK}, live=lambda *a: False, **kw)
        self.assertEqual(asked, [("uk-" + GUID, "https://m", "“The Bill” of 14 December")])
        with self.assertRaisesRegex(ValueError, "still live"):
            lc.describe_judged({"text": ASK}, live=lambda *a: True, **kw)

    def test_a_committee_named_with_its_day_is_found_without_a_link(self):
        from src import committee_clips as comm
        lc, seen = live_clip(), []
        real = comm.find_recording
        comm.find_recording = lambda words, day, *a, **k: seen.append((words, day)) or (GUID, [])
        try:
            got = lc._named_session("Bridget Phillipson at the Joint Committee on the Draft Conversion Practices Bill on "
                                    "Monday", object(), today=datetime.date(2026, 12, 16))
            self.assertIsNone(lc._named_session("clip the best speech on Monday", object(), today=datetime.date(2026, 12, 16)))
        finally:
            comm.find_recording = real
        self.assertEqual((got, seen), (GUID, [("conversion draft practices", "2026-12-14")]))

    def test_another_speaker_asked_for_in_a_clip_thread_is_a_new_request(self):
        prev = {"kind": "archive", "link": UK, "start_in": "1:00", "end_in": "2:00"}
        self.assertEqual(sc.follow_up("<@U0CLE85KQEQ> Bridget Phillipson at the Joint Committee on Monday", prev), (None, None))
        self.assertEqual(sc.follow_up("thank you", prev), (None, sc.FOLLOW_HELP))

    def test_a_name_with_a_committee_link_reads_that_session_only(self):
        lc, seen = live_clip(), {}
        lc.members = lambda conn, house: [{"id": 1, "name": "Bridget Phillipson", "party": "Labour"}] if house == "Commons" else []
        lc._page = lambda _c: lambda _u: ('<li class="logouter"><span data-time="2026-12-14T16:18:21Z"></span>'
                                          "<p>Witness(es): Bridget Phillipson MP</p></li>")

        def committee(member, words, first, last, topics, client, manifest=None, linked=None):
            seen.update(name=member["name"], day=(first, last), guid=linked[0])
            return None
        lc._describe_uk_committee = committee
        with self.assertRaises(lc.NotFound):                # no transcript: the lane then listens to the recording
            lc.describe("clip Bridget Phillipson on parents %s" % UK, None, client=object(), today=datetime.date(2026, 12, 20))
        self.assertEqual(seen, {"name": "Bridget Phillipson", "day": (datetime.date(2026, 12, 14),) * 2, "guid": GUID})

    def test_times_in_reply_replace_his_choice(self):
        picks = cj.checked({"choices": [pick(10, 20)]}, cj.sentences(sitting()))
        prev = cj.request(UK, ASK, picks, "x")
        req, _ = sc.follow_up("<@U0CLE85KQEQ> from 0:02:05 to 0:03:01", prev)
        self.assertEqual((req["start_in"], req["end_in"]), ("0:02:05", "0:03:01"))
        self.assertFalse({"judged", "note", "speech_text", "found"} & set(req))


if __name__ == "__main__":
    unittest.main()
