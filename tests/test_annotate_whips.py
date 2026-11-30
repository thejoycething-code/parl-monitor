"""tools/annotate_whips.py: Lords whip flags, and fetching only what is missing."""

import gzip
import json
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import annotate_whips as aw  # noqa: E402


def payload(div_id, whipped):
    return {"divisionId": div_id, "isWhipped": whipped, "title": "Bill",
            "date": "2026-03-18T00:00:00", "contents": [], "notContents": []}


class FakeClient:
    """Archives what it serves, as src/http.py does, and records each fetch."""

    def __init__(self, raw_dir, served):
        self.raw_dir, self.served, self.calls = raw_dir, served, []

    def get_json(self, url, feed, slug, timeout=None, archive=True):
        div_id = int(url.rsplit("/", 1)[1])
        self.calls.append(div_id)
        if div_id not in self.served:
            raise RuntimeError("HTTP 404")
        day = os.path.join(self.raw_dir, "2026-11-30")
        os.makedirs(day, exist_ok=True)
        with gzip.open(os.path.join(day, "{0}_{1}.json.gz".format(feed, slug)), "wb") as fh:
            fh.write(json.dumps(self.served[div_id]).encode("utf-8"))
        return self.served[div_id]


class AnnotateWhipsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.raw = os.path.join(self.tmp.name, "raw")
        os.makedirs(os.path.join(self.raw, "2026-11-01"))
        with gzip.open(os.path.join(self.raw, "2026-11-01", "division_ldetail-10.json.gz"), "wb") as fh:
            fh.write(json.dumps(payload(10, True)).encode("utf-8"))
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute("CREATE TABLE mp_events (kind TEXT, ref TEXT)")
        self.conn.execute("CREATE TABLE division_whip (ref_base TEXT PRIMARY KEY, whipped INTEGER)")
        rows = [("vote", "div:l10:aye"), ("vote", "div:l11:no"), ("vote", "div:l12:aye"),
                ("vote", "div:l12:no"), ("vote", "div:l13:both"), ("vote", "div:c99:aye"),
                ("speech", "div:l14:aye")]
        self.conn.executemany("INSERT INTO mp_events VALUES (?, ?)", rows)
        self.conn.execute("INSERT INTO division_whip VALUES ('div:l13', 0)")

    def tearDown(self):
        self.tmp.cleanup()

    def test_missing_skips_archived_flagged_commons_and_non_votes(self):
        self.assertEqual(aw.missing_ids(self.conn, self.raw), [11, 12])

    def test_fetch_missing_fetches_only_those_then_flags_them(self):
        client = FakeClient(self.raw, {11: payload(11, False), 12: payload(12, True)})
        fetched, gaps = aw.fetch_missing(self.conn, self.raw, client, log=lambda *_: None)
        self.assertEqual((fetched, gaps), (2, 0))
        self.assertEqual(client.calls, [11, 12])
        n = aw.annotate(self.conn, self.raw)
        self.assertEqual(n, {True: 2, False: 1})
        flags = dict(self.conn.execute("SELECT ref_base, whipped FROM division_whip"))
        self.assertEqual(flags, {"div:l10": 1, "div:l11": 0, "div:l12": 1, "div:l13": 0})
        self.assertEqual(aw.missing_ids(self.conn, self.raw), [])

    def test_a_failed_fetch_is_a_gap_and_stays_missing(self):
        client = FakeClient(self.raw, {11: payload(11, False)})
        lines = []
        fetched, gaps = aw.fetch_missing(self.conn, self.raw, client, log=lines.append)
        self.assertEqual((fetched, gaps), (1, 1))
        self.assertTrue(any("[gap] Lords division 12" in line for line in lines))
        aw.annotate(self.conn, self.raw)
        self.assertEqual(aw.missing_ids(self.conn, self.raw), [12])

    def test_nothing_missing_fetches_nothing(self):
        client = FakeClient(self.raw, {11: payload(11, False), 12: payload(12, True)})
        aw.fetch_missing(self.conn, self.raw, client, log=lambda *_: None)
        client.calls.clear()
        self.assertEqual(aw.fetch_missing(self.conn, self.raw, client, log=lambda *_: None), (0, 0))
        self.assertEqual(client.calls, [])


if __name__ == "__main__":
    unittest.main()
