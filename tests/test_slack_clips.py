"""Clip requests from Slack (src/slack_clips.py, tools/live_clip.py serve), 1 December 2026."""

import datetime
import importlib.util
import json
import os
import tempfile
import unittest

from src import slack_clips as sc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UK = "https://parliamentlive.tv/Event/Index/1b2c3d4e-0000-4000-8000-1234567890ab"
IE = "https://www.oireachtas.ie/en/oireachtas-tv/video-on-demand/dail/2026-11-26/"


def live_clip():
    spec = importlib.util.spec_from_file_location("live_clip", os.path.join(ROOT, "tools", "live_clip.py"))
    lc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lc)
    return lc


class Parse(unittest.TestCase):
    def test_uk_link_two_times_and_a_name(self):
        req, problem = sc.parse("<@U0CLE85KQEQ> <%s|parliamentlive.tv/...> 1:02:10 to 1:04:30 Danny Kruger please"
                                % UK)
        self.assertIsNone(problem)
        self.assertEqual(req, {"kind": "archive", "link": UK, "start_in": "1:02:10", "end_in": "1:04:30",
                               "name": "Danny Kruger", "shapes": ["portrait"], "clean": False})

    def test_uk_start_in_the_link(self):
        req, _ = sc.parse("<@U0CLE85KQEQ> <%s?in=14:05:10> until 14:07:40" % UK)
        self.assertEqual((req["start_in"], req["end_in"], req["name"]), ("", "14:07:40", ""))

    def test_uk_minutes_and_seconds_stay_offsets(self):
        req, _ = sc.parse("<@U0CLE85KQEQ> %s 2:10 - 3:45" % UK)
        self.assertEqual((req["start_in"], req["end_in"]), ("2:10", "3:45"))

    def test_ireland_clock_times(self):
        req, problem = sc.parse("<@U0CLE85KQEQ> <%s> 12:03 to 12:05:30 Mary Lou McDonald" % IE)
        self.assertIsNone(problem)
        self.assertEqual((req["link"], req["start_in"], req["end_in"], req["name"]),
                         (IE, "12:03:00", "12:05:30", "Mary Lou McDonald"))

    def test_what_is_missing_is_said(self):
        self.assertIn("link", sc.parse("<@U0CLE85KQEQ> clip Danny Kruger please")[1])
        self.assertIn("start and an end", sc.parse("<@U0CLE85KQEQ> %s" % UK)[1])
        self.assertIn("Irish clock times", sc.parse("<@U0CLE85KQEQ> %s 12:03" % IE)[1])


class Mentions(unittest.TestCase):
    def test_first_look_only_marks_then_new_tags_are_read(self):
        pages = [
            {"ok": True, "messages": [{"ts": "100.1", "text": "<@U0CLE85KQEQ> old"}]},
            {"ok": True, "messages": [
                {"ts": "102.0", "text": "<@U0CLE85KQEQ> %s 1:00 to 2:00" % UK, "user": "U1"},
                {"ts": "101.0", "text": "no tag", "user": "U2"},
                {"ts": "103.0", "text": "<@U0CLE85KQEQ> from a bot", "bot_id": "B1"},
            ]},
        ]
        asked = []

        def get(method, params, token):
            asked.append(params)
            return pages.pop(0)

        state = {}
        self.assertEqual(sc.mentions("t", ["C1"], ["U0CLE85KQEQ"], state, get=get), [])
        self.assertEqual(state, {"C1": "100.1"})
        got = sc.mentions("t", ["C1"], ["U0CLE85KQEQ"], state, get=get)
        self.assertEqual([m["ts"] for m in got], ["102.0"])
        self.assertEqual(asked[1]["oldest"], "100.1")
        self.assertEqual(state["C1"], "103.0")

    def test_a_slack_error_is_logged_not_raised(self):
        logged = []
        got = sc.mentions("t", ["C1"], ["U"], {}, get=lambda *a: {"ok": False, "error": "missing_scope"},
                          log=logged.append)
        self.assertEqual(got, [])
        self.assertIn("missing_scope", logged[0])


class Reply(unittest.TestCase):
    def test_answers_as_james_bot_through_his_sender(self):
        calls = []

        class Proc:
            returncode, stdout, stderr = 0, '{"ok": true, "ts": "1.2"}\n', ""

        def runner(cmd, **kw):
            calls.append((cmd, kw["input"]))
            return Proc()

        with tempfile.NamedTemporaryFile(suffix=".py") as fake:
            self.assertTrue(sc.reply("C1", "102.0", "hello", runner=runner, sender=fake.name))
        self.assertEqual(calls[0][0][2:], ["clip-reply", "C1", "102.0"])
        self.assertEqual(calls[0][1], "hello")

    def test_an_older_sender_without_clip_reply_falls_back_to_post(self):
        calls = []

        class Proc:
            def __init__(self, ok):
                self.returncode, self.stdout, self.stderr = (0, '{"ok": true}\n', "") if ok else (2, "", "usage")

        def runner(cmd, **kw):
            calls.append(cmd[2:])
            return Proc(cmd[2] == "post")

        with tempfile.NamedTemporaryFile(suffix=".py") as fake:
            self.assertTrue(sc.reply("C1", "102.0", "hello", runner=runner, sender=fake.name))
        self.assertEqual(calls, [["clip-reply", "C1", "102.0"], ["post", "C1", "--thread", "102.0", "--no-joke"]])

    def test_no_sender_and_no_token_sends_nothing(self):
        self.assertFalse(sc.reply("C1", "1.0", "x", sender="/nonexistent/slack_bot.py"))

    def test_the_answer_names_the_member_and_links_the_page(self):
        text = sc.answer({"member": {"name": "Danny Kruger", "party": "Reform UK", "house": "Commons"},
                          "seconds": 95, "link": UK, "x_text": "Quote"}, "https://site/debate-packs/today.html")
        self.assertIn("Your clip is ready: Reform UK MP Danny Kruger (1:35, 4:5, with captions and our logo).", text)
        self.assertIn("https://site/debate-packs/today.html", text)
        self.assertIn("> Quote", text)


class Serve(unittest.TestCase):
    def test_tags_are_cut_and_answered_in_the_thread(self):
        lc = live_clip()
        with tempfile.TemporaryDirectory() as tmp:
            lc.LIVE = tmp
            lc.SLACK_STATE = os.path.join(tmp, "slack-requests.json")
            lc.publish = lambda *a: False
            with open(lc.SLACK_STATE, "w") as fh:
                json.dump({"C1": "100.0"}, fh)
            msgs = {"ok": True, "messages": [
                {"ts": "101.0", "text": "<@U0CLE85KQEQ> %s 1:00 to 2:00 Danny Kruger" % UK, "user": "U1"},
                {"ts": "102.0", "text": "<@U0CLE85KQEQ> cut the bit where he talks", "user": "U1"},
                {"ts": "103.0", "text": "<@U0CLE85KQEQ> %s 5:00 to 6:00" % UK, "user": "U1"},
            ]}
            sent, cut_reqs = [], []

            def cut(req, cfg, yt, ff, conn):
                cut_reqs.append(req)
                if req["start_in"] == "5:00":
                    raise ValueError("Parliament TV gave no start time for that recording.")
                return {"member": {"name": "Danny Kruger", "party": "Reform UK", "house": "Commons"},
                        "seconds": 60, "link": UK}

            slack = {"token": "t", "channels": ["C1"], "mention_ids": ["U0CLE85KQEQ"]}
            def find(text):
                raise ValueError("I couldn't tell whose speech you mean.")

            done = lc.slack_requests(slack, {}, None, None, None, get=lambda *a: msgs,
                                     send=lambda ch, ts, text: sent.append((ts, text)), cut=cut, find=find,
                                     attach=lambda *a: False, log=lambda *a: None,
                                     people=lambda link, conn: [{"id": 1, "name": "Danny Kruger"}])
            self.assertEqual(done, [("101.0", "ready"), ("102.0", "help"), ("103.0", "failed")])
            self.assertEqual(cut_reqs[0]["id"], "slack-1010")
            self.assertEqual(cut_reqs[0]["name"], "Danny Kruger")
            self.assertEqual([t for t, _ in sent], ["101.0", "101.0", "102.0", "102.0", "103.0", "103.0"])
            self.assertTrue(sent[1][1].startswith("Your clip is ready"))
            self.assertEqual(sent[2][1], "Looking for it now.")
            self.assertIn("whose speech", sent[3][1])
            self.assertIn("no start time", sent[5][1])
            self.assertEqual(json.load(open(lc.SLACK_STATE)), {"C1": "103.0"})

    def test_config_points_at_james_bot_wherever_he_is_tagged(self):
        cfg = live_clip().settings("slack")
        self.assertIn("U0CLE85KQEQ", cfg["mention_ids"])
        self.assertTrue(cfg["inbox"])
        self.assertEqual(cfg["channels"], [])

    def test_tags_from_james_bots_inbox_are_answered_in_their_thread(self):
        lc = live_clip()
        with tempfile.TemporaryDirectory() as tmp:
            lc.LIVE = tmp
            lc.publish = lambda *a: False
            box = os.path.join(tmp, "inbox")
            os.makedirs(box)
            for name, tag in (("2.json", {"channel": "C7", "ts": "205.0", "thread_ts": "200.0", "user": "U1",
                                          "text": "<@U0CLE85KQEQ> <%s> 1:00 to 2:00" % UK}),
                              ("1.json", {"channel": "D1", "ts": "190.0", "text": "%s 3:00 to 4:00" % UK})):
                with open(os.path.join(box, name), "w") as fh:
                    json.dump(tag, fh)
            with open(os.path.join(box, "bad.json"), "w") as fh:
                fh.write("{")
            sent = []
            slack = {"token": None, "channels": [], "mention_ids": ["U0CLE85KQEQ"], "inbox": box, "polls": False}
            done = lc.slack_requests(slack, {}, None, None, None, send=lambda ch, ts, text: sent.append((ch, ts)),
                                     cut=lambda *a: {"seconds": 60, "link": UK}, log=lambda *a: None)
            self.assertEqual(done, [("190.0", "ready"), ("205.0", "ready")])
            self.assertEqual(sent, [("D1", "190.0"), ("D1", "190.0"), ("C7", "200.0"), ("C7", "200.0")])
            self.assertEqual(os.listdir(box), [])
            self.assertEqual(lc.slack_requests(slack, {}, None, None, None, send=None, cut=None, log=print), [])

    def test_a_new_speech_by_name_in_an_old_clip_thread_is_a_new_request(self):
        from src import file_clips as fc
        lc = live_clip()
        with tempfile.TemporaryDirectory() as tmp:
            lc.LIVE = tmp
            lc.publish = lambda *a: False
            threads = os.path.join(tmp, "threads.json")
            lc.remember_request("D1/100.0", {"link": UK, "start": 60, "end": 120}, path=threads)
            box = os.path.join(tmp, "inbox")
            os.makedirs(box)
            with open(os.path.join(box, "1.json"), "w") as fh:
                json.dump({"channel": "D1", "ts": "105.0", "thread_ts": "100.0", "user": "U1",
                           "text": "<@U0CLE85KQEQ> clip Łukasz Mejza on 19 November, Sejm"}, fh)
            asked, cuts, sent = [], [], []
            saved = fc.fetched
            fc.fetched = lambda tag, conn, **kw: asked.append(tag["ts"]) or {
                "kind": "pl-sejm", "hls": "x", "found": "Found it: Łukasz Mejza"}
            try:
                slack = {"token": None, "channels": [], "mention_ids": ["U0CLE85KQEQ"], "inbox": box, "polls": False}
                done = lc.slack_requests(slack, {}, None, None, None, send=lambda ch, ts, text: sent.append(text),
                                         cut=lambda req, *a, **k: cuts.append(req["kind"]) or {"seconds": 60, "link": UK},
                                         log=lambda *a: None, threads_path=threads)
            finally:
                fc.fetched = saved
            self.assertEqual(done, [("105.0", "ready")])
            self.assertEqual((asked, cuts), (["105.0"], ["pl-sejm"]))       # fetched once, cut as a new request
            self.assertFalse([t for t in sent if t.startswith("In this thread I can")])


class Announcements(unittest.TestCase):
    def test_a_post_to_the_whole_channel_is_not_a_request(self):
        tags = [{"channel": "C1", "ts": "1.0", "text": "<!channel> The Parliamentary Monitor is now in Claude. Tag "
                                                        "<@U0CLE85KQEQ|James Bot> with the speaker and debate"},
                {"channel": "C1", "ts": "2.0", "text": "<!here|here> clips: ask <@U0CLE85KQEQ>"},
                {"channel": "C1", "ts": "3.0", "text": "<!everyone> news"},
                {"channel": "C1", "ts": "4.0", "thread_ts": "1.0",
                 "text": "<@U0CLE85KQEQ|James Bot> please clip Garnett Genuis on 4 November 2026"}]
        self.assertEqual(["4.0"], [t["ts"] for t in sc.not_announcements(tags, log=lambda *a: None)])


class AnsweredOnce(unittest.TestCase):
    """Slack hands a mention over again when its message is edited (16 December 2026: two answers to one tag)."""

    def drop(self, box, name, text):
        with open(os.path.join(box, name), "w") as fh:
            json.dump({"channel": "C7", "ts": "216.39", "thread_ts": "200.0", "user": "U1", "text": text}, fh)

    def test_an_edited_tag_is_taken_once_even_after_a_restart_and_a_heard_one_comes_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            box = os.path.join(tmp, "inbox")
            os.makedirs(box)
            slack = {"channels": [], "inbox": box, "polls": False}
            logged = []

            def take():
                lc = live_clip()                            # a fresh process each time
                lc.LIVE = os.path.join(tmp, "live")
                return [t["text"] for t in lc.slack_tags(slack, log=logged.append)]

            self.drop(box, "216-39.json", "first")
            self.assertEqual(take(), ["first"])
            self.drop(box, "216-39.json", "Live demo here: first")
            self.assertEqual(take(), [])
            self.assertIn("edited", logged[-1])
            self.assertEqual(os.listdir(box), [])
            self.drop(box, "heard-21639.json", "first")      # src/heard.py hands it back, its sitting heard
            self.assertEqual(take(), ["first"])

    def test_the_hearers_file_name_is_the_one_let_through(self):
        from src import heard
        with tempfile.TemporaryDirectory() as tmp:
            saved, heard.inbox = heard.inbox, lambda: tmp
            try:
                heard._drop({"channel": "C7", "ts": "216.39", "text": "x"})
            finally:
                heard.inbox = saved
            self.assertTrue(sc.inbox(tmp)[0]["back"])


class SpeakerNames(unittest.TestCase):
    PEOPLE = [{"id": 1, "name": "Bridget Phillipson"}, {"id": 2, "name": "Danny Kruger"},
              {"id": 3, "name": "Alex Barros-Curtis"}]

    def test_live_demo_is_not_a_speaker(self):
        req, _ = sc.parse("Live demo here: <@U0CLE85KQEQ> <%s|parliamentlive.tv/...> 1:55:02 to 1:56:07\n\nYou can also be "
                          "less descriptive and give a name, topic, date etc." % UK)
        self.assertEqual(sc.speaker_named(req["name"], self.PEOPLE), "")

    def test_a_member_is_named_whatever_else_is_capitalised(self):
        for said, name in (("Live Danny Kruger", "Danny Kruger"), ("Phillipson", "Bridget Phillipson"),
                           ("Alex Barros Curtis", "Alex Barros-Curtis"), ("Kay Withers", ""), ("", "")):
            self.assertEqual(sc.speaker_named(said, self.PEOPLE), name)

    def test_the_request_carries_only_a_members_name_and_the_answer_the_speakers(self):
        lc = live_clip()
        with tempfile.TemporaryDirectory() as tmp:
            lc.LIVE, lc.publish, cuts, sent = tmp, lambda *a: False, [], []
            tag = {"channel": "C7", "ts": "216.39", "thread_ts": "200.0",
                   "text": "Live demo here: <@U0CLE85KQEQ> <%s> 1:55:02 to 1:56:07" % UK}
            lc.slack_requests({}, {}, None, None, None, tags=[tag], people=lambda *a: self.PEOPLE,
                              send=lambda ch, ts, text: sent.append(text), attach=lambda *a: False, log=lambda *a: None,
                              cut=lambda req, *a: cuts.append(req) or {
                                  "member": None, "seconds": 65, "link": UK, "x_text": "Her line",
                                  "speaker": {"name": "Bridget Phillipson", "party": "Labour", "house": "Commons"}})
            self.assertEqual((cuts[0]["name"], cuts[0]["said_name"]), ("", "Live"))
            self.assertIn("Your clip is ready: Labour MP Bridget Phillipson (1:05", sent[-1])
            self.assertIn("Her line", sent[-1])


if __name__ == "__main__":
    unittest.main()


class Engine(unittest.TestCase):
    """The content engine's Cut it requests, cut on the Mini (1 December 2026)."""

    def test_requests_are_cut_attached_or_uploaded_and_failures_marked(self):
        lc = live_clip()
        queue = [
            {"id": "d9-vf0", "kind": "post", "team": "uk", "url": UK, "start": "1:02:10", "end": "1:03:00",
             "speaker": "Danny Kruger"},
            {"id": "clip-uk-x1", "kind": "clip", "team": "uk", "url": UK, "start": "5:00", "end": "6:00",
             "versions": ["reel", "x"]},
            {"id": "d8-vf0", "kind": "post", "team": "uk", "url": UK, "start": "9:00", "end": "9:30"},
        ]
        calls = []

        def node(*a):
            calls.append(a)
            return queue if a[0] == "list" else {"ok": True}

        def cut(req, cfg, yt, ff, conn):
            if req["start_in"] == "9:00":
                raise ValueError("Parliament TV gave no start time for that recording.")
            return {"files": {"vertical": "/v.mp4", "landscape": "/l.mp4", "portrait": "/p.mp4"}}

        done = lc.engine_requests({}, {}, None, None, None, node=node, cut=cut, log=lambda *a: None)
        self.assertEqual(done, [("d9-vf0", "ready"), ("clip-uk-x1", "ready"), ("d8-vf0", "failed")])
        self.assertIn(("attach", "d9-vf0", "/v.mp4", "/v.mp4"), calls)
        self.assertIn(("upload", "clip-uk-x1", "uk", "reel", "/v.mp4"), calls)
        self.assertIn(("upload", "clip-uk-x1", "uk", "x", "/l.mp4", "--last"), calls)
        self.assertEqual(calls[-1][:3], ("mark", "d8-vf0", "failed"))

    def test_key_debate_clips_are_offered_once_with_offsets_into_the_recording(self):
        lc = live_clip()
        with tempfile.TemporaryDirectory() as tmp:
            lc.LIVE = tmp
            lc.ENGINE_SENT = os.path.join(tmp, "engine-suggested.json")
            os.makedirs(os.path.join(tmp, "2026-12-01-lords"))
            state = {"event": "abcd-1234", "event_start": "2026-12-01T14:00:00+00:00", "house": "Lords",
                     "title": "Courts and Tribunals Bill", "clips": {
                         "c1": {"kind": "short", "start": 1796137265.0, "end": 1796137310.0, "files": {"vertical": "x"},
                                "member": {"name": "Baroness Finlay", "party": "Crossbench"}, "passage": "Words."},
                         "full-c1": {"kind": "full", "start": 1796137265.0, "end": 1796137500.0, "files": {"v": "x"}},
                         "c2": {"kind": "short", "start": 1796137400.0, "end": 1796137450.0, "status": "cutting"}}}
            # 2026-12-01 14:00 UTC is 1796133600
            with open(os.path.join(tmp, "2026-12-01-lords", "state.json"), "w") as fh:
                json.dump(state, fh)
            got = lc.engine_clips(["2026-12-01"], live=tmp)
            self.assertEqual(len(got), 1)
            self.assertEqual((got[0]["start"], got[0]["end"], got[0]["team"], got[0]["who"]),
                             ("1:01:05", "1:01:50", "uk", "Baroness Finlay"))
            self.assertEqual(got[0]["url"], "https://parliamentlive.tv/Event/Index/abcd-1234?in=1:01:05")
            sent = []
            n = lc.engine_suggest({}, node=lambda *a: sent.append(json.load(open(a[1]))),
                                  today=datetime.date(2026, 12, 1))
            self.assertEqual((n, len(sent[0])), (1, 1))
            self.assertEqual(lc.engine_suggest({}, node=lambda *a: sent.append(a), today=datetime.date(2026, 12, 1)), 0)


class SlackQueue(unittest.TestCase):
    """James Bot queues clip tags (Chris, 11 December 2026): a tag that has to
    wait is told so at once, and tags are cut one at a time, oldest first."""

    def tag(self, ts):
        return {"channel": "C1", "ts": ts, "thread_ts": "100.0", "text": "clip someone"}

    def lane(self, batches, handled, sent):
        lc = live_clip()
        batches = list(batches)
        return lc.SlackLane({}, {}, None, None, connect=lambda: None,
                            read=lambda: batches.pop(0) if batches else [],
                            handle=lambda tag, conn: handled.append(tag["ts"]),
                            send=lambda ch, ts, text: sent.append((ts, text)), log=lambda *a: None)

    def test_two_tags_at_once_second_is_told_it_waits(self):
        handled, sent = [], []
        lane = self.lane([[self.tag("1.0"), self.tag("2.0")]], handled, sent)
        self.assertEqual(len(lane.intake()), 2)
        # the first starts straight away (its own "Looking for it now"); the second hears it is queued
        self.assertEqual(len(sent), 1)
        self.assertEqual(sent[0][0], "100.0")
        self.assertIn("one clip ahead of yours", sent[0][1])
        self.assertTrue(lane.work_one(None, timeout=0.01))
        self.assertTrue(lane.work_one(None, timeout=0.01))
        self.assertFalse(lane.work_one(None, timeout=0.01))
        self.assertEqual(handled, ["1.0", "2.0"])

    def test_tag_during_a_cut_counts_the_cut_in_progress(self):
        handled, sent = [], []
        lane = self.lane([[self.tag("1.0"), self.tag("2.0")], [self.tag("3.0")]], handled, sent)
        lane.intake()
        lane.busy.set()                    # the worker is cutting 1.0; 2.0 waits
        lane.queue.get_nowait()
        lane.intake()
        self.assertIn("2 clips ahead of yours", sent[-1][1])

    def test_idle_lane_sends_no_queue_note(self):
        handled, sent = [], []
        lane = self.lane([[self.tag("1.0")]], handled, sent)
        lane.intake()
        self.assertEqual(sent, [])

    def test_a_failed_cut_does_not_stop_the_queue(self):
        lc = live_clip()
        done = []

        def handle(tag, conn):
            if tag["ts"] == "1.0":
                raise RuntimeError("ffmpeg")
            done.append(tag["ts"])
        lane = lc.SlackLane({}, {}, None, None, connect=lambda: None,
                            read=lambda: [self.tag("1.0"), self.tag("2.0")], handle=handle,
                            send=lambda *a: None, log=lambda *a: None)
        lane.intake()
        lane.work_one(None, timeout=0.01)
        lane.work_one(None, timeout=0.01)
        self.assertEqual(done, ["2.0"])
        self.assertFalse(lane.busy.is_set())

    def test_threads_drain_the_queue_on_finish(self):
        handled, sent = [], []
        lane = self.lane([[self.tag("1.0"), self.tag("2.0"), self.tag("3.0")]], handled, sent)
        lane.slack = {"intake_seconds": 0.01}
        lane.start()
        import time
        for _ in range(200):
            if len(handled) == 3:
                break
            time.sleep(0.01)
        lane.finish(wait=5)
        self.assertEqual(handled, ["1.0", "2.0", "3.0"])
