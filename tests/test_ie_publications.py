"""Ireland's edition shows its government publications (Chris, 20 October
2026: "Show the Irish draft bills and press releases in the edition"):
tools/ie_monitor.publications_blocks over gov_docs, placed before Reference
by src/monitor_countdown.assemble(extra=...)."""

import json
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db  # noqa: E402
import ie_monitor  # noqa: E402


def row(conn, doc_id, title, doc_type, published, areas, source, body=None):
    conn.execute(
        "INSERT INTO gov_docs (cc, doc_id, title, doc_type, body, published, closing_date, url, areas, "
        "matched_terms, tier, first_seen, last_seen, source) VALUES ('ie', ?, ?, ?, ?, ?, NULL, ?, ?, ?, 1, ?, ?, ?)",
        (doc_id, title, doc_type, body, published, "https://example.ie/" + doc_id, json.dumps(areas),
         json.dumps(["term"]), published, published, source))


class IrishPublications(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.conn = db.connect(os.path.join(self.tmp.name, "t.db"))
        db.init_db(self.conn)
        self.conn.row_factory = sqlite3.Row
        row(self.conn, "pls:assisted", "General Scheme of the Assisted Dying Bill 2026", "bill_draft",
            "2026-10-15", [2], "pls", body="Joint Committee on Health")
        row(self.conn, "dete:release", "Minister announces Pregnancy Loss Leave", "press_release",
            "2026-10-16", [1], "dete", body="Department of Enterprise, Tourism and Employment")
        row(self.conn, "dete:old", "An older release", "press_release", "2026-08-01", [1], "dete")
        row(self.conn, "dete:offground", "Trade figures", "press_release", "2026-10-16", [], "dete")
        self.conn.commit()

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def test_draft_bills_and_press_releases_shown(self):
        (block,) = ie_monitor.publications_blocks(self.conn, "2026-10-20")
        self.assertIn("## Government publications", block)
        self.assertIn("General Scheme of the Assisted Dying Bill 2026", block)
        self.assertIn("bill draft", block)
        self.assertIn("Minister announces Pregnancy Loss Leave", block)
        self.assertIn("press release", block)
        self.assertNotIn("An older release", block)      # outside the fortnight
        self.assertNotIn("Trade figures", block)         # not on our ground

    def test_nothing_on_our_ground_no_block(self):
        self.conn.execute("DELETE FROM gov_docs")
        self.assertEqual(ie_monitor.publications_blocks(self.conn, "2026-10-20"), (None,))

    def test_assemble_places_extra_before_reference(self):
        from src import monitor_countdown as mc
        from src.editions import ie as ie_edition
        cdn = {"line": "", "big": [], "rows": [], "wl": {}}
        text = mc.assemble("# Ireland\n\n## Coverage\n\n- x\n", cdn, "2026-10-20", ie_edition.COUNTRY,
                           extra=("## Government publications\n\n- one\n",), board=False)
        self.assertLess(text.index("## Government publications"), text.index("## Reference"))


if __name__ == "__main__":
    unittest.main()
