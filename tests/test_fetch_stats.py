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


class ConditionalTests(Clean):
    """src/http_validators.py: repeats measured everywhere, conditional
    requests only for the hosts listed."""

    def client(self, outcomes, hosts):
        from src import http_validators
        path = os.path.join(self.tmp, "v.db")
        http_validators._open[path] = http_validators.Validators(path, hosts=hosts)
        self.addCleanup(http_validators._open.pop, path, None)
        os.environ[http_validators.ENV] = path
        self.addCleanup(os.environ.pop, http_validators.ENV, None)
        opener = ScriptedOpener(outcomes)
        client, _ = make_client(self.tmp, opener)
        return client, opener

    def reply(self, body, etag='"v1"'):
        r = FakeResponse(body)
        r.headers = {"ETag": etag} if etag else {}
        return r

    def test_repeats_are_counted_without_conditional_requests(self):
        client, opener = self.client([self.reply("same"), self.reply("same")], hosts=())
        client.get_text("https://a.example/p", "f", "p")
        client.get_text("https://a.example/p", "f", "p")
        t = http.fetch_totals()["a.example"]
        self.assertEqual((t["repeats"], t["offers"], t["requests"]), (1, 2, 2))
        self.assertNotIn("If-none-match", opener.requests[1].headers)

    def test_a_listed_host_gets_a_conditional_request_and_a_304_serves_the_kept_body(self):
        not_mod = urllib.error.HTTPError("https://b.example/p", 304, "Not Modified",
                                         {"ETag": '"v1"'}, None)
        client, opener = self.client([self.reply("page one"), not_mod, self.reply("page two", '"v2"')],
                                     hosts=("b.example",))
        self.assertEqual(client.get_text("https://b.example/p", "f", "p"), "page one")
        self.assertEqual(client.get_text("https://b.example/p", "f", "p"), "page one")
        self.assertEqual(opener.requests[1].headers.get("If-none-match"), '"v1"')
        self.assertEqual(client.get_text("https://b.example/p", "f", "p"), "page two")
        t = http.fetch_totals()["b.example"]
        self.assertEqual(t["not_modified"], 1)
        self.assertEqual(t["repeats"], 0)          # a 304 is not a re-download

    def test_candidates_need_repeats_and_validators(self):
        by_host = {"yes.example": {"requests": 100, "repeats": 60, "repeat_bytes": 5e6,
                                   "offers": 100, "net_s": 120},
                   "no-validators.example": {"requests": 100, "repeats": 90, "repeat_bytes": 9e6,
                                             "offers": 0, "net_s": 300},
                   "fresh.example": {"requests": 100, "repeats": 5, "repeat_bytes": 1e5,
                                     "offers": 100, "net_s": 60}}
        self.assertEqual([c[0] for c in fetch_stats.conditional_candidates(by_host)],
                         ["yes.example"])


if __name__ == "__main__":
    unittest.main()
