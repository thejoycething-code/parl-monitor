"""The Monday edition goes to James Bot as a summary with the edition in its thread."""
import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from src import edition_thread  # noqa: E402

EDITION = """# Parliamentary Monitor
### Edition 16 · Monday 30 November 2026

## Do this week

1. Brief [Joint Committee](https://example.org/a) · **Owner:** Chris

## Big dates

> **BIG DATE** · already in the parent

## This week · Mon 30 November to Sun 6 December

| When | Where | What | Issue |
|---|---|---|---|
| **Mon 30 Nov** | COMMONS | [Petition](https://example.org/p), *117,336 signatures.* | Parental rights |

## Reference

### Speakers

- internal pipeline note

### Bills we track, all legislatures

| Bill | Where | Stage |
|---|---|---|
| [Courts Bill](https://example.org/b) | Lords | Report |
"""

SUMMARY = ("*On our issues, from Mon 30 Nov* · Edition 16\n\n*THIS WEEK*\nMon 30 x\n\n"
           "<https://slack/canvas|Open the edition> · <https://v|Vote tracker>")


class ThreadPartsTests(unittest.TestCase):
    def test_sections_become_messages_in_order_without_tables_or_canvas_bits(self):
        parts = edition_thread.thread_parts(EDITION)
        heads = [p.split("\n")[0] for p in parts]
        self.assertEqual(heads, ["*Do this week*",
                                 "*This week · Mon 30 November to Sun 6 December*",
                                 "*Bills we track, all legislatures*"])
        self.assertIn("<https://example.org/p|Petition>", parts[1])
        self.assertIn("_117,336 signatures._", parts[1])
        self.assertNotIn("|---", "".join(parts))
        self.assertNotIn("internal pipeline note", "".join(parts))
        self.assertNotIn("already in the parent", "".join(parts))

    def test_long_sections_split_on_line_boundaries(self):
        body = "\n".join("| 2 Dec | X | item %03d with some padding text to make it long enough | Y |" % i
                         for i in range(200))
        md = "## This week\n\n| When | Where | What | Issue |\n|---|---|---|---|\n" + body + "\n"
        parts = edition_thread.thread_parts(md)
        self.assertGreater(len(parts), 1)
        self.assertTrue(all(len(p) <= edition_thread.MAX_CHARS + 80 for p in parts))
        self.assertTrue(parts[1].startswith("*This week* (continued)"))

    def test_parent_drops_the_canvas_link_and_points_to_the_thread(self):
        text = edition_thread.parent_text(SUMMARY)
        self.assertNotIn("Open the edition", text)
        self.assertNotIn("canvas", text)
        self.assertIn("The full edition is in this thread.", text)
        self.assertIn("<https://v|Vote tracker>", text)


class PublishTests(unittest.TestCase):
    def _runner(self, calls, configured=0, fail_reply=False):
        def runner(args, input="", **kw):
            calls.append((args[2:], input))
            if args[2] == "configured":
                return subprocess.CompletedProcess(args, configured, "", "")
            if "--thread" in args and fail_reply:
                return subprocess.CompletedProcess(args, 1, json.dumps({"ok": False, "error": "x"}), "")
            n = len(calls)
            return subprocess.CompletedProcess(
                args, 0, json.dumps({"ok": True, "ts": "1.%d" % n, "permalink": "https://p/%d" % n}), "")
        return runner

    def test_posts_parent_then_each_part_in_its_thread(self):
        calls = []
        out = edition_thread.publish_edition(SUMMARY, EDITION, channel="C1", sender=__file__,
                                             runner=self._runner(calls))
        posts = [c for c in calls if c[0][0] == "post"]
        self.assertEqual(posts[0][0], ["post", "C1", "--no-joke"])
        self.assertTrue(all(c[0][:4] == ["post", "C1", "--thread", out["message_ts"]] for c in posts[1:]))
        self.assertEqual(out["replies"], 3)
        self.assertNotIn("error", out)

    def test_no_token_is_a_skip_and_posts_nothing(self):
        calls = []
        out = edition_thread.publish_edition(SUMMARY, EDITION, sender=__file__,
                                             runner=self._runner(calls, configured=1))
        self.assertIn("skipped", out)
        self.assertEqual([c for c in calls if c[0][0] == "post"], [])

    def test_missing_sender_is_a_skip(self):
        out = edition_thread.publish_edition(SUMMARY, EDITION, sender="/nope/slack_bot.py")
        self.assertIn("skipped", out)

    def test_failed_reply_keeps_the_parent_ts_and_reports_an_error(self):
        out = edition_thread.publish_edition(SUMMARY, EDITION, sender=__file__,
                                             runner=self._runner([], fail_reply=True))
        self.assertIn("message_ts", out)
        self.assertIn("error", out)


if __name__ == "__main__":
    unittest.main()
