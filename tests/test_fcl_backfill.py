"""Find Case Law history (tools/fcl_backfill.py), held until the licence, 22 December 2026."""

import datetime
import os
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import fcl_backfill as fb  # noqa: E402
from src import db, filter as filt  # noqa: E402
from src.ingest import caselaw  # noqa: E402

TAX = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
WL = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
FILLER = "The court heard submissions on the construction of the regulations. " * 30
OURS = ("The claimant holds a gender-critical belief that sex is immutable. " + FILLER +
        "Her gender-critical belief is protected under the Equality Act 2010. " + FILLER)


def judgment(n, day):
    return caselaw.Judgment(title="Party {0} v Other".format(n), url="https://x/{0}".format(n), court="ewca/civ",
                            court_name="Court of Appeal (Civil)", published=datetime.date.fromisoformat(day),
                            ncn="[2020] EWCA Civ {0}".format(n), xml_url="https://x/{0}.xml".format(n))


class FclBackfillTests(unittest.TestCase):
    def test_refuses_without_the_licence(self):
        with mock.patch.dict(os.environ, {"FCL_LICENSED": ""}), mock.patch.object(fb, "HttpClient") as client:
            self.assertEqual(fb.main(["--db", ":memory:"]), 0)
            client.assert_not_called()

    def test_page_url(self):
        self.assertTrue(fb.page_url("ewca/civ", 3).endswith("&page=3"))
        self.assertIn("court=ewca/civ", fb.page_url("ewca/civ", 3))

    def test_walk_reads_the_window_once(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        pages = {1: [judgment(1, "2026-10-01"), judgment(2, "2021-03-01"), judgment(3, "2020-06-01")],
                 2: [judgment(4, "2009-12-01")]}
        texts = {"https://x/2.xml": OURS, "https://x/3.xml": FILLER}
        client = mock.Mock()
        client.get_text.side_effect = lambda url, *a, **k: url
        with mock.patch.object(caselaw, "parse_feed", side_effect=lambda raw, court: pages[int(raw.rsplit("=", 1)[1])]), \
                mock.patch.object(caselaw, "fetch_text", side_effect=lambda c, j: texts[j.xml_url]):
            stats, gaps = {"read": 0, "ours": 0}, []
            fb.walk(conn, client, "ewca/civ", "2010-01-01", "2026-09-06", TAX, WL, "now", gaps, lambda: False, None, stats)
            self.assertEqual((stats["read"], stats["ours"], gaps), (2, 1, []))
            ids = [r[0] for r in conn.execute("SELECT id FROM items WHERE source_feed='judgment'")]
            self.assertEqual(ids, ["judgment:[2020]EWCACiv2"])
            stats = {"read": 0, "ours": 0}
            fb.walk(conn, client, "ewca/civ", "2010-01-01", "2026-09-06", TAX, WL, "now", gaps, lambda: False, None, stats)
            self.assertEqual(stats["read"], 0)


if __name__ == "__main__":
    unittest.main()
