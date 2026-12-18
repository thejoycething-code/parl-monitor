"""Peru on the member profiles: inferred links flagged, COM spelt out (18 December 2026)."""
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, member_profiles as mp, pe_store  # noqa: E402


class PeProfileFlagsTests(unittest.TestCase):
    def store(self, links=True):
        conn = db.init_db(db.connect(":memory:"))
        pe_store.ensure_schema(conn)
        if not links:
            conn.execute("DROP TABLE pe_votes_inferred_links")
        conn.row_factory = sqlite3.Row
        for name, mkey, pos in (("HUMBERTO", "m/acuna", "SI"), ("AGUILAR ZAMORA, MANUEL", "m/aguilar", "COM")):
            conn.execute("INSERT INTO pe_votes (division_key, name_raw, member_key, position) "
                         "VALUES ('v1', ?, ?, ?)", (name, mkey, pos))
        return conn

    def test_an_inferred_link_is_flagged_on_its_row(self):
        conn = self.store()
        conn.execute("INSERT INTO pe_votes_inferred_links VALUES ('v1', 'HUMBERTO', 'm/acuna', 'one-absent', "
                     "'2026-12-18')")
        got = {r["member_id"]: r for r in mp.SPECS["pe"].positions(conn, "v1")}
        self.assertTrue(got["m/acuna"]["linked"])
        self.assertFalse(got["m/aguilar"]["linked"])
        self.assertIn("INFERRED", mp.SPECS["pe"].vote_note({"linked": True}))
        self.assertIsNone(mp.SPECS["pe"].vote_note({"linked": False}))

    def test_a_store_without_the_links_table_still_gives_positions(self):
        got = mp.SPECS["pe"].positions(self.store(links=False), "v1")
        self.assertEqual(len(got), 2)
        self.assertFalse(any(r["linked"] for r in got))

    def test_com_is_spelt_out(self):
        self.assertIn("committee", mp.spelt(mp.SPECS["pe"], "COM"))


if __name__ == "__main__":
    unittest.main()
