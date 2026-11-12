"""pull_sis --from-raw: rebuild uk_sis from a day's archived SI reads.

The SI API answered 503 on every request from 11 November 2026; the reads of
10 November were still in data/raw. Replaying them must need no network and
keep the same rules as the live run: on our issues (taxonomy) or made under
a board Act, everything else left out.
"""

import gzip
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt  # noqa: E402
from tools import pull_sis  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "si")


def _write(day, feed_slug, payload):
    with gzip.open(os.path.join(day, feed_slug + ".json.gz"), "wb") as handle:
        handle.write(json.dumps(payload).encode("utf-8"))


def _detail(sid, name, acts=()):
    return {"value": {"id": sid, "name": name, "procedure": {"name": "Made negative"},
                      "commonsLayingDate": "2026-10-01T00:00:00", "paperYear": 2026, "paperNumber": 900,
                      "link": "https://www.legislation.gov.uk/uksi/2026/900",
                      "enablingActs": [{"name": a} for a in acts]}}


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.day = os.path.join(self.tmp.name, "2026-11-10")
        os.makedirs(self.day)
        with open(os.path.join(FIX, "bi-made-negative.json"), encoding="utf-8") as handle:
            steps = json.load(handle)
        # Mixed-case ids, as the API's are; the archive's slugs are lower case.
        _write(self.day, "si_detail-abcdef12", _detail("AbCdEf12", "The Abortion (Amendment) Regulations 2026"))
        _write(self.day, "si_steps-abcdef12", steps)
        _write(self.day, "si_detail-zzzz9999", _detail("ZzZz9999", "The Road Vehicles Lighting Regulations 2026"))
        _write(self.day, "si_steps-zzzz9999", steps)
        _write(self.day, "si_detail-nosteps1", _detail("NoSteps1", "The Abortion (Fees) Regulations 2026"))
        self.conn = db.init_db(db.connect(os.path.join(self.tmp.name, "t.db")))
        self.tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
        self.wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def test_replays_ours_and_leaves_out_the_rest(self):
        got = pull_sis.replay(self.conn, self.day, self.tax, self.wl, today="2026-11-12", log=lambda *_: None)
        self.assertEqual((got["stored"], got["skipped"], got["failed"]), (1, 1, 1))
        rows = self.conn.execute("SELECT id, reason, paper, laid, text_link FROM uk_sis").fetchall()
        self.assertEqual([tuple(r) for r in rows], [("AbCdEf12", "taxonomy", "SI 2026/900", "2026-10-01",
                                 "https://www.legislation.gov.uk/uksi/2026/900")])

    def test_archive_client_never_fetches(self):
        client = pull_sis.ArchiveClient(self.day)
        with self.assertRaises(pull_sis.FetchError):
            client.get_json("https://example.invalid/x", "si", "detail-missing")
        self.assertEqual(client.get_json("u", "si", "detail-AbCdEf12")["value"]["id"], "AbCdEf12")

    def test_latest_archived_day_skips_today_and_days_without_reads(self):
        raw = self.tmp.name
        os.makedirs(os.path.join(raw, "2026-11-11"))
        _write(os.path.join(raw, "2026-11-11"), "si_act-some-act", [])
        os.makedirs(os.path.join(raw, "2026-11-12"))
        _write(os.path.join(raw, "2026-11-12"), "si_detail-x", _detail("X", "Abortion"))
        self.assertEqual(pull_sis.latest_archived_day(raw, before="2026-11-12"), self.day)
        self.assertIsNone(pull_sis.latest_archived_day(os.path.join(raw, "missing")))


if __name__ == "__main__":
    unittest.main()
