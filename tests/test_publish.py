"""Monday publish chain: secrets handling, Slack/Asana payloads, summary build."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import run_monday
from src import publish


class SummariseTests(unittest.TestCase):
    """The countdown post (Christopher, 15 October 2026)."""

    def _edition(self):
        from src import countdown, digest
        e = digest.Edition(week_commencing="2026-10-19", number=10, mode="normal")
        e.timeline = [
            countdown.Row(date="2026-10-22", where="LORDS", title="Puberty blockers debate",
                          url="https://whatson.parliament.uk/event/cal56747", lead="Baroness Deech",
                          score=3, areas=[3], big=True),
            countdown.Row(date="2026-10-19", where="NI ASSEMBLY", title="Conversion Practices Bill",
                          score=2, areas=[4]),
            countdown.Row(date="2026-10-27", where="DEADLINE", title="Work-based immigration",
                          kind="deadline", score=2, areas=[11]),
        ]
        return e

    def test_post_is_the_countdown_from_the_edition(self):
        summary, acts, deadlines = run_monday.summarise_edition(
            "", "2026-10-19", self._edition(), canvas_url=publish.CANVAS_URL_SLOT,
            tracker_url="https://x/mp-votes.html")
        self.assertTrue(summary.startswith("*On our issues, from Mon 19 Oct* · Edition 10"))
        self.assertIn("*BIG DATE* *Thu 22 Oct* · `LORDS` <https://whatson.parliament.uk/event/cal56747|"
                      "Baroness Deech: Puberty blockers debate>", summary)
        self.assertLess(summary.index("*THIS WEEK*"), summary.index("*FURTHER AFIELD*"))
        self.assertIn("Mon 19 · `NI ASSEMBLY` Conversion Practices Bill", summary)
        self.assertIn("Tue 27 · `DEADLINE` Work-based immigration, evidence closes", summary)
        self.assertIn("<{canvas_url}|Open the edition> · <https://x/mp-votes.html|Vote tracker>", summary)
        self.assertNotIn("★", summary)
        self.assertEqual((acts, deadlines), ([], []))
        self.assertEqual(publish.with_canvas_url(summary, "https://c/1").count("<https://c/1|Open the edition>"), 1)

    def test_markdown_fallback_reads_the_big_dates(self):
        md = ("# Parliamentary Monitor\n### Edition 10 · Monday 19 October 2026\n\n## Big dates\n\n"
              "> **BIG DATE** · **Thursday 22 October** · LORDS · Gender medicine (children)\n")
        summary, _, _ = run_monday.summarise_edition(md, "2026-10-19")
        self.assertIn("Edition 10", summary)
        self.assertIn("*BIG DATE* *Thursday 22 October* · LORDS", summary)

    def test_old_summaries_still_get_the_full_edition_line(self):
        self.assertEqual(publish.with_canvas_url("x", "https://c/1"), "x\n\nFull edition: https://c/1")

    def test_deadlines_come_from_store_within_horizon(self):
        from src import db
        conn = db.init_db(db.connect(":memory:"))
        try:
            for i, (title, deadline, score) in enumerate([
                ("Near thing", "2026-08-20", 2),      # within 21 days
                ("Far thing", "2026-12-01", 2),       # beyond horizon
                ("Sub-digest thing", "2026-08-15", 1),  # score below the bar
            ]):
                conn.execute(
                    "INSERT INTO items (id, captured_at, source_feed, item_type, title, deadline, triage_score) "
                    "VALUES (?, '2026-08-10', 'consultation', 'consultation', ?, ?, ?)",
                    ("t:%d" % i, title, deadline, score))
            conn.commit()
            deadlines = run_monday.deadlines_from_store(conn, "2026-08-10")
            self.assertEqual(deadlines, ["Near thing (closes 2026-08-20)"])
        finally:
            conn.close()


class SlackPublishTests(unittest.TestCase):
    def test_missing_credentials_skip_not_raise(self):
        result = publish.slack_publish_edition({}, "2026-08-10", 2, "body", "summary")
        self.assertIn("skipped", result)

    def test_happy_path_calls_three_apis_in_order(self):
        calls = []

        def transport(url, payload, headers):
            calls.append((url, payload))
            if url.endswith("canvases.create"):
                return {"ok": True, "canvas_id": "F123"}
            return {"ok": True, "ts": "1.2"}

        secrets = {"slack_bot_token": "xoxb-x", "slack_channel_id": "C1", "slack_team_id": "T1"}
        result = publish.slack_publish_edition(secrets, "2026-08-10", 2, "body", "summary",
                                               transport=transport)
        self.assertEqual([u.rsplit("/", 1)[1] for u, _ in calls],
                         ["canvases.create", "canvases.access.set", "chat.postMessage"])
        self.assertEqual(result["canvas_url"], "https://citizengo.slack.com/docs/T1/F123")
        self.assertIn("Full edition: https://citizengo.slack.com/docs/T1/F123",
                      calls[2][1]["text"])

    def test_preview_canvas_is_shared_with_the_one_user_and_linked_from_the_dm(self):
        calls = []

        def transport(url, payload, headers):
            calls.append((url, payload))
            if url.endswith("canvases.create"):
                return {"ok": True, "canvas_id": "F9"}
            return {"ok": True, "ts": "1.3"}

        secrets = {"slack_bot_token": "xoxb-x", "slack_channel_id": "C1", "slack_dm_user_id": "U7", "slack_team_id": "T1"}
        result = publish.slack_preview_canvas(secrets, "PREVIEW: t", "body", "summary", transport=transport)
        self.assertEqual([u.rsplit("/", 1)[1] for u, _ in calls],
                         ["canvases.create", "canvases.access.set", "chat.postMessage"])
        self.assertEqual(calls[1][1]["user_ids"], ["U7"])
        self.assertNotIn("channel_ids", calls[1][1])          # the channel is never granted access
        self.assertEqual(calls[2][1]["channel"], "U7")
        self.assertEqual(result["canvas_url"], "https://citizengo.slack.com/docs/T1/F9")

    def test_preview_without_a_dm_recipient_skips(self):
        self.assertIn("skipped", publish.slack_preview_canvas({"slack_bot_token": "x"}, "t", "b", "s"))

    def test_upload_file_runs_the_three_steps_into_the_thread(self):
        import tempfile
        calls, posted = [], []

        def transport(url, payload, headers):
            calls.append((url.rsplit("/", 1)[1], payload))
            if url.endswith("getUploadURLExternal"):
                return {"ok": True, "upload_url": "https://files.slack.com/up/abc", "file_id": "F42"}
            return {"ok": True}
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as fh:
            fh.write(b"x" * 1000); path = fh.name
        secrets = {"slack_bot_token": "xoxb", "slack_channel_id": "C1"}
        result = publish.slack_upload_file(secrets, path, "Reel", thread_ts="1.2", transport=transport,
                                           poster=lambda url, data: posted.append((url, len(data))))
        self.assertEqual(result, {"file_id": "F42", "bytes": 1000})
        self.assertEqual([c[0] for c in calls], ["files.getUploadURLExternal", "files.completeUploadExternal"])
        self.assertEqual(calls[0][1]["length"], 1000)
        self.assertEqual(posted, [("https://files.slack.com/up/abc", 1000)])
        self.assertEqual(calls[1][1]["channel_id"], "C1"); self.assertEqual(calls[1][1]["thread_ts"], "1.2")
        self.assertEqual(calls[1][1]["files"], [{"id": "F42", "title": "Reel"}])

    def test_upload_file_reports_a_missing_scope_instead_of_raising(self):
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as fh:
            fh.write(b"x"); path = fh.name
        r = publish.slack_upload_file({"slack_bot_token": "x", "slack_channel_id": "C"}, path, "t",
                                      transport=lambda u, p, h: {"ok": False, "error": "missing_scope"}, poster=lambda u, d: None)
        self.assertIn("missing_scope", r["error"])

    def test_api_error_surfaces(self):
        def transport(url, payload, headers):
            return {"ok": False, "error": "missing_scope"}

        secrets = {"slack_bot_token": "x", "slack_channel_id": "C1"}
        result = publish.slack_publish_edition(secrets, "w", 1, "b", "s", transport=transport)
        self.assertIn("missing_scope", result["error"])


class AsanaPublishTests(unittest.TestCase):
    def test_missing_credentials_skip_not_raise(self):
        result = publish.asana_create_reading_task({}, "2026-08-10", "url", [], [])
        self.assertIn("skipped", result)

    def test_task_payload_shape(self):
        captured = {}

        def transport(url, payload, headers):
            captured["url"] = url
            captured["payload"] = payload
            return {"data": {"gid": "42", "permalink_url": "https://app.asana.com/x"}}

        secrets = {"asana_pat": "2/x", "asana_workspace": "826"}
        result = publish.asana_create_reading_task(
            secrets, "2026-08-10", "https://canvas", ["An ACT (Owner: Z)"], ["A deadline"],
            transport=transport)
        data = captured["payload"]["data"]
        self.assertEqual(data["due_on"], "2026-08-10")
        self.assertEqual(data["assignee"], "me")
        self.assertIn("An ACT (Owner: Z)", data["html_notes"])
        self.assertIn("A deadline", data["html_notes"])
        self.assertEqual(result["task_gid"], "42")


if __name__ == "__main__":
    unittest.main()


class SlackDmTests(unittest.TestCase):
    """DM delivery for the weekly UN calls."""

    def test_posts_straight_to_the_user_id(self):
        calls = []

        def transport(url, payload, headers):
            calls.append((url, payload))
            return {"ok": True, "ts": "1.2"}

        result = publish.slack_dm(
            {"slack_bot_token": "xoxb-x", "slack_dm_user_id": "U123"},
            "hello", transport=transport)
        self.assertEqual(result["message_ts"], "1.2")
        # One call, not two: conversations.open needs im:write, which this
        # app does not have (measured 2026-08-17).
        self.assertEqual(len(calls), 1)
        self.assertIn("chat.postMessage", calls[0][0])
        self.assertEqual(calls[0][1]["channel"], "U123")

    def test_missing_recipient_is_skipped_not_raised(self):
        result = publish.slack_dm({"slack_bot_token": "xoxb-x"}, "hello",
                                  transport=lambda *a: {"ok": True})
        self.assertIn("skipped", result)

    def test_error_names_the_scope_fix(self):
        result = publish.slack_dm(
            {"slack_bot_token": "x", "slack_dm_user_id": "U1"}, "hi",
            transport=lambda *a: {"ok": False, "error": "channel_not_found"})
        self.assertIn("im:write", result["error"])


class SecretsTests(unittest.TestCase):
    """config/secrets.yaml is absent on Actions; the Slack credentials arrive
    as environment variables. The first live EU day sweep (18 Sept 2026) had
    its DM reported "skipped" because its caller read the file alone."""

    def _with_env(self, env, path):
        # Every key the loader reads, not only Slack's (9 November 2026): the
        # Mini's ~/runner/env exports CONGRESS_API_KEY and OPENSTATES_API_KEY
        # since 7 November, which failed these tests at the deploy gate and
        # printed both keys into the deploy log.
        saved = {var: os.environ.get(var) for _key, var in publish.ENV_SECRETS}
        for k in saved:
            os.environ.pop(k, None)
        os.environ.update(env)
        try:
            return publish.load_secrets(path)
        finally:
            for k, v in saved.items():
                os.environ.pop(k, None)
                if v is not None:
                    os.environ[k] = v

    def test_env_fills_slack_keys_when_the_file_is_absent(self):
        got = self._with_env({"SLACK_BOT_TOKEN": "xoxb-env", "SLACK_DM_USER_ID": "U1"},
                             "/nonexistent/secrets.yaml")
        self.assertEqual(got, {"slack_bot_token": "xoxb-env", "slack_dm_user_id": "U1"})

    def test_the_file_wins_over_the_environment(self):
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False) as fh:
            fh.write("slack_bot_token: xoxb-file\nanthropic_api_key: k\n")
        try:
            got = self._with_env({"SLACK_BOT_TOKEN": "xoxb-env", "SLACK_DM_USER_ID": "U1"}, fh.name)
        finally:
            os.unlink(fh.name)
        self.assertEqual(got["slack_bot_token"], "xoxb-file")
        self.assertEqual(got["slack_dm_user_id"], "U1", "a key the file lacks still comes from the env")
        self.assertEqual(got["anthropic_api_key"], "k")

    def test_nothing_set_means_an_empty_dict(self):
        self.assertEqual(self._with_env({}, "/nonexistent/secrets.yaml"), {})


class JamesBotAlertTests(unittest.TestCase):
    """One place for alerts (24 November 2026): DMs to Chris go as James Bot when the sender exists."""

    def _sender(self, d, ok=True):
        p = os.path.join(d, "fake_sender.py")
        with open(p, "w") as h:
            h.write("import sys, json\n"
                    "text = sys.stdin.read()\n"
                    "open(sys.argv[0] + '.got', 'w').write(sys.argv[2] + '\\n' + text)\n"
                    "print(json.dumps({'ok': %s, 'ts': '123.456'}))\n"
                    "sys.exit(%d)\n" % ("True" if ok else "False", 0 if ok else 1))
        return p

    def _secrets(self):
        return {"slack_bot_token": "x", "slack_dm_user_id": publish.CHRIS_SLACK_ID}

    def test_sends_as_james_bot_when_the_sender_works(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p = self._sender(d)
            old = os.environ.get("COS_ALERT_SENDER"); os.environ["COS_ALERT_SENDER"] = p
            try:
                got = publish._via_james_bot("Job failed: x", source="alert_failure")
            finally:
                if old is None: os.environ.pop("COS_ALERT_SENDER", None)
                else: os.environ["COS_ALERT_SENDER"] = old
            self.assertEqual(got, {"channel": "james-bot", "message_ts": "123.456"})
            sent = open(p + ".got").read()
            self.assertTrue(sent.startswith("monitor:alert_failure\n"))
            self.assertIn("*Parliamentary Monitor*", sent)
            self.assertIn("Job failed: x", sent)

    def test_falls_back_when_the_sender_fails_or_is_missing(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            for env in (self._sender(d, ok=False), os.path.join(d, "missing.py"), ""):
                old = os.environ.get("COS_ALERT_SENDER"); os.environ["COS_ALERT_SENDER"] = env
                try:
                    self.assertIsNone(publish._via_james_bot("x", source="t"))
                finally:
                    if old is None: os.environ.pop("COS_ALERT_SENDER", None)
                    else: os.environ["COS_ALERT_SENDER"] = old

    def test_never_used_in_tests_without_an_explicit_sender(self):
        old = os.environ.pop("COS_ALERT_SENDER", None)
        try:
            self.assertIsNone(publish._via_james_bot("x", source="t"))
        finally:
            if old is not None: os.environ["COS_ALERT_SENDER"] = old
