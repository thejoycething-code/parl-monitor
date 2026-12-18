import os
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools import do_senate_drop_rows as D  # noqa: E402


class DropRows(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute("CREATE TABLE do_votes (division_key TEXT, member_key TEXT, name TEXT, party TEXT, "
                          "position TEXT, label TEXT, PRIMARY KEY (division_key, member_key))")
        self.conn.execute("CREATE TABLE do_divisions (division_key TEXT PRIMARY KEY, positions INTEGER)")
        self.conn.execute("INSERT INTO do_divisions VALUES (?, 27)", (D.KEY,))
        rows = [(D.KEY, m, m, None, "SI", D.LABEL) for m in D.MEMBERS]
        rows += [(D.KEY, "sen/kept-%d" % i, "Kept %d" % i, None, "SI", D.LABEL) for i in range(D.KEEP)]
        rows += [("sen/2026-07-08/123/002", D.MEMBERS[0], "x", None, "SI", D.LABEL)]
        self.conn.executemany("INSERT INTO do_votes VALUES (?,?,?,?,?,?)", rows)
        self.saved = os.path.join(tempfile.mkdtemp(), "removed.json")

    def count(self, key=D.KEY):
        return self.conn.execute("SELECT COUNT(*) FROM do_votes WHERE division_key=?", (key,)).fetchone()[0]

    def test_deletes_exactly_the_eight_saves_them_and_does_nothing_twice(self):
        self.assertEqual(D.drop(self.conn, self.saved, log=lambda *_: None), 8)
        self.assertEqual(self.count(), 19)
        self.assertEqual(self.count("sen/2026-07-08/123/002"), 1)
        self.assertEqual(self.conn.execute("SELECT positions FROM do_divisions").fetchone()[0], 19)
        with open(self.saved, encoding="utf-8") as fh:
            self.assertEqual(fh.read().count('"member_key"'), 8)
        self.assertEqual(D.drop(self.conn, self.saved, log=lambda *_: None), 0)

    def test_a_store_not_as_expected_loses_nothing(self):
        self.conn.execute("UPDATE do_votes SET label='Sí (hoja de votación)' WHERE member_key=?", (D.MEMBERS[3],))
        self.assertEqual(D.drop(self.conn, self.saved, log=lambda *_: None), 0)
        self.assertEqual(self.count(), 27)
        self.assertFalse(os.path.exists(self.saved))

    def test_dry_run_deletes_nothing(self):
        self.assertEqual(D.drop(self.conn, self.saved, dry_run=True, log=lambda *_: None), 0)
        self.assertEqual(self.count(), 27)


if __name__ == "__main__":
    unittest.main()
