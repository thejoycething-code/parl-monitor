"""tools/ca_senate.py: the Senate's recorded votes."""

import importlib.util
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ca_store, db  # noqa: E402
from src.http import FetchError  # noqa: E402


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cs = _load("ca_senate")


class RefusingClient:
    def get_text(self, url, feed, slug, **kw):
        raise FetchError(url, feed, slug, 4, OSError("[Errno 54] Connection reset by peer"))


class UnreadableListTests(unittest.TestCase):
    """8 December 2026: sencanada.ca reset the connection on the vote list four
    times and the traceback failed the whole Canada weekly."""

    def test_an_unreadable_list_is_a_gap_not_a_crash(self):
        conn = ca_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))
        logged = []
        got = cs.pull(conn, RefusingClient(), "2026-12-08", session="45-1",
                      tax={}, wl={}, log=logged.append)
        self.assertEqual(got, (0, 0, 0, 1))
        rows = conn.execute("SELECT detail FROM gaps WHERE feed=?", (cs.FEED,)).fetchall()
        self.assertEqual(len(rows), 1)
        self.assertIn("vote list unreadable", rows[0][0])
        self.assertTrue(any("[gap]" in line for line in logged))


if __name__ == "__main__":
    unittest.main()
