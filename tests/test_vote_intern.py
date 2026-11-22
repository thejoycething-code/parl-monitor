"""Vote tables stored as numbers, read as text (src/vote_intern.py,
tools/votes_intern.py; 12 November 2026)."""

import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, it_store, vote_intern as vi
import votes_intern

SPEC = vi.IT_VOTES
OLD = """CREATE TABLE it_votes (
    division_key TEXT NOT NULL, member_key TEXT NOT NULL, position TEXT, grp TEXT,
    PRIMARY KEY (division_key, member_key)) WITHOUT ROWID"""
ROWS = [("camera-%d" % (i % 7), "C:%d" % i, ("aye", "no", "abstain", None)[i % 4],
         ("M5S", "PD", None)[i % 3]) for i in range(120)]


def old_store(path=":memory:"):
    conn = sqlite3.connect(path, isolation_level=None)
    conn.execute(OLD)
    conn.execute("CREATE INDEX it_votes_member ON it_votes (member_key)")
    conn.executemany("INSERT INTO it_votes VALUES (?, ?, ?, ?)", ROWS)
    return conn


def everything(conn):
    return conn.execute("SELECT * FROM it_votes ORDER BY division_key, member_key").fetchall()


class MigrateTests(unittest.TestCase):
    def test_rows_read_exactly_as_before(self):
        conn = old_store()
        want = everything(conn)
        n, done = vi.migrate(conn, SPEC, log=lambda *_: None)
        self.assertEqual((n, done), (120, True))
        self.assertTrue(vi.is_interned(conn, SPEC))
        self.assertEqual(everything(conn), want)
        cols = [r[1] for r in conn.execute("PRAGMA table_info(it_votes)")]
        self.assertEqual(cols, ["division_key", "member_key", "position", "grp"])
        # Every string once; numbers in the table.
        keys = conn.execute("SELECT COUNT(*), COUNT(DISTINCT k) FROM it_vote_keys").fetchone()
        self.assertEqual(keys[0], keys[1])
        self.assertEqual(conn.execute("SELECT typeof(member_key) FROM it_votes_n LIMIT 1")
                         .fetchone(), ("integer",))
        self.assertIsNone(conn.execute("SELECT 1 FROM sqlite_master WHERE name='it_votes__old'")
                          .fetchone())

    def test_second_run_does_nothing(self):
        conn = old_store()
        vi.migrate(conn, SPEC, log=lambda *_: None)
        self.assertEqual(vi.migrate(conn, SPEC, log=lambda *_: None), (0, False))

    def test_a_failure_leaves_the_table_as_it_was(self):
        conn = old_store()
        want = everything(conn)
        real = vi._digest
        calls = []

        def broken(rows):
            calls.append(1)
            n, h = real(rows)
            return (n, h) if len(calls) == 1 else (n, "0" * 64)
        vi._digest = broken
        try:
            with self.assertRaises(ValueError):
                vi.migrate(conn, SPEC, log=lambda *_: None)
        finally:
            vi._digest = real
        self.assertEqual(vi.kind(conn, "it_votes"), "table")
        self.assertIsNone(vi.kind(conn, "it_votes_n"))
        self.assertEqual(everything(conn), want)

    def test_wrong_columns_are_refused(self):
        conn = sqlite3.connect(":memory:", isolation_level=None)
        conn.execute("CREATE TABLE it_votes (division_key, member_key, position)")
        with self.assertRaises(ValueError):
            vi.migrate(conn, SPEC, log=lambda *_: None)


class WriteThroughViewTests(unittest.TestCase):
    """The writers (tools/it_rollcalls.store_positions) are unchanged."""

    def setUp(self):
        self.conn = sqlite3.connect(":memory:", isolation_level=None)
        vi.ensure(self.conn, SPEC)

    def test_insert_or_replace_keeps_every_other_row(self):
        c = self.conn
        c.executemany("INSERT INTO it_votes VALUES (?, ?, ?, ?)", ROWS)
        ids = dict(c.execute("SELECT k, id FROM it_vote_keys"))
        c.execute("INSERT OR REPLACE INTO it_votes VALUES ('camera-0', 'C:0', 'no', 'PD')")
        # REPLACE applies to the vote row, never renumbers the dictionary.
        after = dict(c.execute("SELECT k, id FROM it_vote_keys"))
        self.assertEqual({k: after[k] for k in ids}, ids)
        self.assertEqual(c.execute("SELECT COUNT(*) FROM it_votes").fetchone()[0], 120)
        self.assertEqual(c.execute("SELECT position, grp FROM it_votes WHERE division_key='camera-0' "
                                   "AND member_key='C:0'").fetchone(), ("no", "PD"))

    def test_plain_insert_of_a_duplicate_fails(self):
        self.conn.execute("INSERT INTO it_votes VALUES ('d', 'm', 'aye', NULL)")
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("INSERT INTO it_votes VALUES ('d', 'm', 'no', NULL)")

    def test_or_ignore_keeps_the_first(self):
        self.conn.execute("INSERT INTO it_votes VALUES ('d', 'm', 'aye', NULL)")
        self.conn.execute("INSERT OR IGNORE INTO it_votes VALUES ('d', 'm', 'no', NULL)")
        self.assertEqual(everything(self.conn), [("d", "m", "aye", None)])

    def test_delete_by_division(self):
        c = self.conn
        c.executemany("INSERT INTO it_votes VALUES (?, ?, ?, ?)", ROWS)
        c.execute("DELETE FROM it_votes WHERE division_key = 'camera-3'")
        left = [r for r in ROWS if r[0] != "camera-3"]
        self.assertEqual(everything(c), sorted(left, key=lambda r: (r[0], r[1])))

    def test_nulls_and_missing_key_columns(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("INSERT INTO it_votes VALUES (NULL, 'm', 'aye', NULL)")
        self.conn.execute("INSERT INTO it_votes (division_key, member_key) VALUES ('d', 'm')")
        self.assertEqual(everything(self.conn), [("d", "m", None, None)])

    def test_update_through_the_view(self):
        self.conn.execute("INSERT INTO it_votes VALUES ('d', 'm', 'aye', NULL)")
        self.conn.execute("INSERT INTO it_votes VALUES ('d', 'm2', 'aye', NULL)")
        self.conn.execute("UPDATE it_votes SET position='no', grp='PD' WHERE member_key='m'")
        self.assertEqual(everything(self.conn), [("d", "m", "no", "PD"), ("d", "m2", "aye", None)])
        # a key change onto an existing row: OR IGNORE keeps both as they were
        self.conn.execute("UPDATE OR IGNORE it_votes SET member_key='m2' WHERE member_key='m'")
        self.assertEqual(everything(self.conn), [("d", "m", "no", "PD"), ("d", "m2", "aye", None)])
        self.conn.execute("UPDATE it_votes SET member_key='m3' WHERE member_key='m'")
        self.assertEqual(everything(self.conn), [("d", "m2", "aye", None), ("d", "m3", "no", "PD")])

    def test_update_trigger_added_to_older_interned_store(self):
        spec = SPEC
        self.conn.execute("DROP TRIGGER IF EXISTS it_votes_upd")
        vi.ensure(self.conn, spec)
        self.conn.execute("INSERT INTO it_votes VALUES ('d', 'm', 'aye', NULL)")
        self.conn.execute("UPDATE it_votes SET position='no'")
        self.assertEqual(everything(self.conn), [("d", "m", "no", None)])

    def test_store_positions_unchanged(self):
        import it_rollcalls
        it_store.ensure_schema(self.conn)
        it_rollcalls.store_positions(self.conn, "senato-1", [("S:1", "aye", "FdI"), ("S:2", "no", "PD")])
        it_rollcalls.store_positions(self.conn, "senato-1", [("S:1", "no", "FdI")])
        self.assertEqual(everything(self.conn), [("senato-1", "S:1", "no", "FdI")])


class SchemaTests(unittest.TestCase):
    def test_new_store_is_interned(self):
        conn = db.connect(":memory:")
        db.init_db(conn)
        for spec in vi.SPECS.values():
            self.assertTrue(vi.is_interned(conn, spec), spec.table)
        db.init_db(conn)                                    # idempotent

    def test_every_spec_matches_its_old_form(self):
        """Each spec's columns, key, kept types and indexes are exactly
        those its store module creates in the old form, so migrate() takes
        the published table as it is."""
        saved = dict(vi.SPECS)
        vi.SPECS.clear()
        try:
            conn = db.connect(":memory:")
            db.init_db(conn)
        finally:
            vi.SPECS.update(saved)
        for name, spec in vi.SPECS.items():
            info = conn.execute("PRAGMA table_info({0})".format(name)).fetchall()
            self.assertEqual([r[1] for r in info], [c for c, _i in spec.columns], name)
            pk = [r[1] for r in sorted((r for r in info if r[5]), key=lambda r: r[5])]
            self.assertEqual(pk, spec.pk, name)
            for c, interned in spec.columns:
                if not interned:
                    self.assertEqual(spec.types[c], {r[1]: r[2] for r in info}[c], name + "." + c)
            idx = {r[1]: [x[2] for x in conn.execute("PRAGMA index_info({0})".format(r[1]))]
                   for r in conn.execute("PRAGMA index_list({0})".format(name)) if r[3] == "c"}
            self.assertEqual(idx, spec.indexes, name)
            self.assertTrue(spec.keys.startswith(name.split("_", 1)[0] + "_"), name)

    def test_kept_integer_column_keeps_its_affinity(self):
        conn = sqlite3.connect(":memory:", isolation_level=None)
        vi.ensure(conn, vi.CH_VOTES)
        conn.execute("INSERT INTO ch_votes VALUES ('d', '4021', 'Ja', 'V', 'ZH')")
        self.assertEqual(conn.execute("SELECT typeof(person_number) FROM ch_votes").fetchone(),
                         ("integer",))

    def test_old_store_keeps_its_table_and_index(self):
        conn = old_store()
        conn.execute("DROP INDEX it_votes_member")
        it_store.ensure_schema(conn)
        self.assertEqual(vi.kind(conn, "it_votes"), "table")
        self.assertIsNotNone(conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='index' AND name='it_votes_member'").fetchone())


class ToolTests(unittest.TestCase):
    def test_dry_run_then_run(self):
        path = os.path.join(tempfile.mkdtemp(), "s.db")
        old_store(path).close()
        out = []
        self.assertEqual(votes_intern.run(path, dry_run=True, log=out.append), 0)
        self.assertEqual(vi.kind(sqlite3.connect(path), "it_votes"), "table")
        self.assertEqual(votes_intern.run(path, log=out.append), 0)
        conn = sqlite3.connect(path)
        self.assertTrue(vi.is_interned(conn, SPEC))
        self.assertEqual(sorted(everything(conn)), sorted(everything(old_store())))
        self.assertTrue(any("1 table(s) converted" in line for line in out))
        out.clear()
        votes_intern.run(path, log=out.append)
        self.assertTrue(any("already interned" in line for line in out))


if __name__ == "__main__":
    unittest.main()
