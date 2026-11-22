"""The Today page (A1): routed DMs, the feed files and the page."""

import datetime
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import alerts, publish, today_feed  # noqa: E402

UTC = datetime.timezone.utc


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.sent = []
        self.transport = lambda url, body, auth: self.sent.append(body) or {"ok": True, "ts": "1"}
        self.secrets = {"slack_bot_token": "x", "slack_dm_user_id": publish.CHRIS_SLACK_ID}

    def dm(self, text, **kw):
        with mock.patch.object(today_feed, "FEED_DIR", self.dir):
            return publish.slack_dm(self.secrets, text, transport=self.transport, **kw)

    def test_off_the_mini_every_dm_is_sent(self):
        with mock.patch.dict(os.environ, {"TODAY_PAGE": ""}):
            got = self.dm("hello", source="petition_watch")
        self.assertEqual(len(self.sent), 1)
        self.assertNotIn("today", got)

    def test_on_the_mini_a_routine_dm_goes_to_the_page(self):
        with mock.patch.dict(os.environ, {"TODAY_PAGE": "1"}):
            got = self.dm("*Petition watch*\n- one", source="petition_watch")
        self.assertEqual(self.sent, [])
        self.assertEqual(got["channel"], "today-page")
        with open(got["today"], encoding="utf-8") as handle:
            rec = json.load(handle)
        self.assertEqual(rec["source"], "petition_watch")
        self.assertIn("Petition watch", rec["text"])

    def test_urgent_sources_and_flags_still_dm(self):
        with mock.patch.dict(os.environ, {"TODAY_PAGE": "1"}):
            self.dm("job failed", source="alert_failure")
            self.dm("all clear?", source="health_summary", urgent=True)
        self.assertEqual(len(self.sent), 2)

    def test_a_dm_to_someone_else_is_always_sent(self):
        self.secrets["slack_dm_user_id"] = "UELISA"
        with mock.patch.dict(os.environ, {"TODAY_PAGE": "1"}):
            self.dm("Mexico weekly", source="country_edition")
        self.assertEqual(len(self.sent), 1)

    def test_source_is_the_script_name(self):
        self.assertEqual(today_feed.source_name("tools/opposition_watch.py"), "opposition_watch")
        self.assertEqual(today_feed.source_name("run_alerts.py"), "run_alerts")


class FeedTests(unittest.TestCase):
    def test_load_newest_first_within_the_window_and_prune(self):
        d = tempfile.mkdtemp()
        today = datetime.date(2026, 11, 23)
        today_feed.add("old", "x", datetime.datetime(2026, 10, 1, 9, tzinfo=UTC), d)
        today_feed.add("first", "x", datetime.datetime(2026, 11, 22, 9, tzinfo=UTC), d)
        today_feed.add("second", "y", datetime.datetime(2026, 11, 22, 18, tzinfo=UTC), d)
        got = today_feed.load(d, today=today)
        self.assertEqual([r["text"] for r in got], ["second", "first"])
        self.assertEqual(today_feed.prune(d, today=today), 1)
        self.assertFalse(os.path.exists(os.path.join(d, "2026-10-01")))

    def test_two_messages_in_one_second_get_two_files(self):
        d = tempfile.mkdtemp()
        when = datetime.datetime(2026, 11, 22, 9, tzinfo=UTC)
        a = today_feed.add("one", "x", when, d)
        b = today_feed.add("two", "x", when, d)
        self.assertNotEqual(a, b)


class PageTests(unittest.TestCase):
    def test_page_escapes_and_links_slack_text(self):
        items = [{"id": "a", "at": "2026-11-22T09:00:00+00:00", "source": "petition_watch",
                  "text": "*Petition* <https://petition.parliament.uk/petitions/1|Ban X> <script>"}]
        page = today_feed.render(items, {"attention": ["sunday-pull failed"], "generated_at": "2026-11-23T06:45:00+00:00",
                                          "summary": {"headline": "1 item(s) need attention"}})
        self.assertIn('<a href="https://petition.parliament.uk/petitions/1"', page)
        self.assertNotIn("<script> ", page.split("<script>")[0] + " ")
        self.assertIn("&lt;script&gt;", page)
        self.assertIn("sunday-pull failed", page)
        self.assertIn("Petition watch", page)

    def test_page_without_status_says_so(self):
        self.assertIn("no status read", today_feed.render([], None))


class AlertUrgencyTests(unittest.TestCase):
    today = datetime.date(2026, 11, 23)

    def test_due_within_a_day(self):
        u = lambda **a: alerts.due_within_a_day(a, self.today)   # noqa: E731
        self.assertTrue(u(trigger="stage", date="2026-11-24"))
        self.assertFalse(u(trigger="stage", date="2026-11-27"))
        self.assertTrue(u(trigger="closing", date="1"))
        self.assertFalse(u(trigger="closing", date="7"))
        self.assertTrue(u(trigger="uq", date="2026-11-23"))
        self.assertFalse(u(trigger="moved", date="2026-11-23"))


if __name__ == "__main__":
    unittest.main()
