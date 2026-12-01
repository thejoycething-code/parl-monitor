"""Clip requests from Slack (src/slack_clips.py, tools/live_clip.py serve), 1 December 2026."""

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
                               "name": "Danny Kruger"})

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
        self.assertEqual(calls[0][0][2:], ["post", "C1", "--thread", "102.0", "--no-joke"])
        self.assertEqual(calls[0][1], "hello")

    def test_no_sender_and_no_token_sends_nothing(self):
        self.assertFalse(sc.reply("C1", "1.0", "x", sender="/nonexistent/slack_bot.py"))

    def test_the_answer_names_the_member_and_links_the_page(self):
        text = sc.answer({"member": {"name": "Danny Kruger", "party": "Reform UK", "house": "Commons"},
                          "seconds": 95, "link": UK, "x_text": "Quote"}, "https://site/debate-packs/today.html")
        self.assertIn("Your clip is ready: Reform UK MP Danny Kruger (1:35).", text)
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
            done = lc.slack_requests(slack, {}, None, None, None, get=lambda *a: msgs,
                                     send=lambda ch, ts, text: sent.append((ts, text)), cut=cut, log=lambda *a: None)
            self.assertEqual(done, [("101.0", "ready"), ("102.0", "help"), ("103.0", "failed")])
            self.assertEqual(cut_reqs[0]["id"], "slack-1010")
            self.assertEqual(cut_reqs[0]["name"], "Danny Kruger")
            self.assertEqual([t for t, _ in sent], ["101.0", "101.0", "102.0", "103.0", "103.0"])
            self.assertTrue(sent[1][1].startswith("Your clip is ready"))
            self.assertIn("couldn't find a Parliament TV", sent[2][1])
            self.assertIn("no start time", sent[4][1])
            self.assertEqual(json.load(open(lc.SLACK_STATE)), {"C1": "103.0"})

    def test_config_points_at_james_bot_in_campaigns(self):
        cfg = live_clip().settings("slack")
        self.assertIn("U0CLE85KQEQ", cfg["mention_ids"])
        self.assertIn("C9RH217PZ", cfg["channels"])


if __name__ == "__main__":
    unittest.main()
