"""Fetch timing per host (src/http.py fetch_note/fetch_report,
tools/fetch_stats.py; 16 December 2026): where a collector's time goes, on
the wire or waiting on purpose, for planning daily sweeps."""

import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import urllib.error

from src import http
from tests.test_http import FakeResponse, ScriptedOpener, make_client

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import fetch_stats  # noqa: E402


class Clean(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        saved = dict(http._FETCH)
        http._FETCH.clear()
        self.addCleanup(lambda: (http._FETCH.clear(), http._FETCH.update(saved)))


class ClientCountsTests(Clean):
    def test_requests_bytes_and_retries_are_counted_per_host(self):
        err = urllib.error.HTTPError("https://a.example/x", 503, "busy", {}, None)
        opener = ScriptedOpener([FakeResponse("hello"), err, FakeResponse("again!")])
        client, _ = make_client(self.tmp, opener)
        client.get_text("https://a.example/1", "feed", "one")
        client.get_text("https://a.example/2", "feed", "two")
        t = http.fetch_totals()["a.example"]
        self.assertEqual(t["requests"], 3)
        self.assertEqual(t["bytes"], len("hello") + len("again!"))
        self.assertEqual(t["retries"], 1)
        self.assertEqual(t["errors"], 0)
        self.assertGreaterEqual(t["wait_s"], 0.0)

    def test_a_request_that_gives_up_counts_as_failed(self):
        err = urllib.error.HTTPError("https://b.example/x", 404, "gone", {}, None)
        client, _ = make_client(self.tmp, ScriptedOpener([err]))
        with self.assertRaises(http.FetchError):
            client.get_text("https://b.example/x", "feed", "x")
        self.assertEqual(http.fetch_totals()["b.example"]["errors"], 1)


class ReportTests(Clean):
    def test_lines_and_json_record(self):
        http.fetch_note("slow.example", requests=10, nbytes=2_000_000, net=30.0, wait=90.0)
        http.fetch_note("fast.example", requests=2, nbytes=1000, net=1.0, not_modified=1)
        out = io.StringIO()
        path = os.path.join(self.tmp, "logs", "fetch.jsonl")
        http.fetch_report(env={http.FETCH_STATS_ENV: path, "MINI_JOB": "nl-weekly"}, out=out)
        text = out.getvalue().splitlines()
        self.assertTrue(text[0].startswith("[fetch] 12 request(s) to 2 host(s)"))
        self.assertIn("slow.example", text[1])          # busiest first
        self.assertIn("1 unchanged (304)", text[2])
        rec = json.loads(open(path).read())
        self.assertEqual(rec["job"], "nl-weekly")
        self.assertEqual(rec["hosts"]["slow.example"]["wait_s"], 90.0)

    def test_off_without_the_setting(self):
        http.fetch_note("a.example", requests=1)
        out = io.StringIO()
        http.fetch_report(env={}, out=out)
        self.assertEqual(out.getvalue(), "")

    def test_nothing_fetched_writes_nothing(self):
        path = os.path.join(self.tmp, "fetch.jsonl")
        http.fetch_report(env={http.FETCH_STATS_ENV: path}, out=io.StringIO())
        self.assertFalse(os.path.exists(path))

    def test_summary_by_job_and_host_and_trim(self):
        path = os.path.join(self.tmp, "fetch.jsonl")
        recs = [
            {"at": "2026-12-15T03:00:00Z", "job": "nl-weekly",
             "hosts": {"a": {"requests": 5, "bytes": 10, "net_s": 60, "wait_s": 600}}},
            {"at": "2026-12-16T03:00:00Z", "job": "nl-weekly",
             "hosts": {"a": {"requests": 1, "bytes": 1, "net_s": 6, "wait_s": 0},
                       "b": {"requests": 1, "bytes": 1, "net_s": 6, "wait_s": 0}}},
            {"at": "2026-11-01T03:00:00Z", "job": "old", "hosts": {"a": {"requests": 1}}},
        ]
        with open(path, "w") as fh:
            for r in recs:
                fh.write(json.dumps(r) + "\n")
        by_job = fetch_stats.summarise(fetch_stats.read(path, "2026-12-01"))
        self.assertEqual(by_job["nl-weekly"]["requests"], 7)
        self.assertEqual(by_job["nl-weekly"]["runs"], 2)
        by_host = fetch_stats.summarise(fetch_stats.read(path, "2026-12-01"), by="host")
        self.assertEqual(by_host["a"]["wait_s"], 600)
        self.assertIn("min waiting", fetch_stats.lines(by_host)[1])
        import datetime
        kept = fetch_stats.trim(path, 30, now=datetime.datetime(2026, 12, 16))
        self.assertEqual(kept, 2)


if __name__ == "__main__":
    unittest.main()
