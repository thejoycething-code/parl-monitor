"""Saves count and hash the store once, not twice (22 December 2026: a full
count was 29 s and a whole-store hash 19 s, each done twice per save under
the writers' lock)."""

import os
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import db_state  # noqa: E402
import store_shards  # noqa: E402


class CountsAfterStampTests(unittest.TestCase):
    def setUp(self):
        fd, self.db = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.addCleanup(os.remove, self.db)
        conn = sqlite3.connect(self.db)
        conn.execute("CREATE TABLE votes (id INTEGER)")
        conn.executemany("INSERT INTO votes VALUES (?)", [(i,) for i in range(5)])
        conn.execute("CREATE TABLE source_runs (source TEXT PRIMARY KEY, last_run TEXT, run_id TEXT)")
        conn.commit()
        conn.close()
        patch = mock.patch.object(db_state, "DB", self.db)
        patch.start()
        self.addCleanup(patch.stop)

    def test_reuses_counts_and_recounts_the_stamped_and_new_tables(self):
        before = {"votes": 5, "source_runs": 0}
        conn = sqlite3.connect(self.db)
        conn.execute("INSERT INTO source_runs VALUES ('x', '2026-12-22', NULL)")
        conn.execute("CREATE TABLE brand_new (id INTEGER)")
        conn.execute("INSERT INTO brand_new VALUES (1)")
        conn.commit()
        conn.close()
        with mock.patch.object(store_shards, "_count", wraps=store_shards._count) as counted:
            got = db_state._counts_after_stamp(store_shards, before)
        self.assertEqual(got, {"votes": 5, "source_runs": 1, "brand_new": 1})
        self.assertEqual(sorted(c.args[1] for c in counted.call_args_list),
                         ["brand_new", "source_runs"])
        self.assertEqual(got, store_shards.table_rows(self.db))

    def test_no_counts_counts_everything(self):
        self.assertEqual(db_state._counts_after_stamp(store_shards, None),
                         store_shards.table_rows(self.db))

    def test_a_write_moves_the_stat(self):
        before = db_state._store_stat()
        conn = sqlite3.connect(self.db)
        conn.execute("INSERT INTO votes VALUES (9)")
        conn.commit()
        conn.close()
        self.assertNotEqual(db_state._store_stat(), before)


if __name__ == "__main__":
    unittest.main()
