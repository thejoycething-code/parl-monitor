"""src/store_delta.py: a job's change in its own copy, merged into the latest store.

Each test builds a small "published" store, copies it twice (the job's copy
and the latest store, which other writers change meanwhile), runs begin() on
the job's copy, changes both, exports, applies, and checks the latest store
holds both sides' work.
"""

import os
import shutil
import sqlite3
import tempfile
import unittest

from src import store_delta as sd
from src import vote_intern


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.pub = os.path.join(self.tmp, "pub.db")
        conn = sqlite3.connect(self.pub)
        self.schema(conn)
        conn.commit()
        conn.close()
        self.mine_path = os.path.join(self.tmp, "mine.db")
        self.theirs_path = os.path.join(self.tmp, "theirs.db")
        shutil.copy(self.pub, self.mine_path)
        shutil.copy(self.pub, self.theirs_path)
        self.mine = sqlite3.connect(self.mine_path)
        self.theirs = sqlite3.connect(self.theirs_path)
        self.addCleanup(self.mine.close)
        self.addCleanup(self.theirs.close)
        sd.begin(self.mine, base="pub")
        self.logs = []

    def schema(self, conn):
        conn.executescript("""
            CREATE TABLE speeches (speech_id TEXT PRIMARY KEY, text TEXT, areas TEXT);
            CREATE TABLE progress (cc TEXT, kind TEXT, period TEXT, status TEXT,
                                   PRIMARY KEY (cc, kind, period)) WITHOUT ROWID;
            CREATE TABLE log_lines (at TEXT, line TEXT);
            CREATE TABLE members (id INTEGER PRIMARY KEY, name TEXT);
            INSERT INTO speeches VALUES ('s1', 'one', '[]'), ('s2', 'two', '[]');
            INSERT INTO progress VALUES ('br', 'speeches', '2019', 'partial');
            INSERT INTO log_lines VALUES ('d1', 'first'), ('d1', 'dup'), ('d1', 'dup');
            INSERT INTO members VALUES (1, 'Ana'), (2, 'Bea');
        """)

    def merge(self):
        stage = os.path.join(self.tmp, "stage-{0}.db".format(len(self.logs)))
        self.mine.commit()
        self.theirs.commit()
        summary = sd.export(self.mine, stage, job="test")
        self.logs.append(summary)
        return sd.apply(self.theirs, stage, log=self.logs.append), stage

    def rows(self, sql):
        return self.theirs.execute(sql).fetchall()


class KeyedTests(Base):
    def test_both_sides_work_survives(self):
        self.mine.execute("INSERT INTO speeches VALUES ('s3', 'three', '[\"abortion\"]')")
        self.mine.execute("UPDATE speeches SET areas='[\"x\"]' WHERE speech_id='s1'")
        self.mine.execute("UPDATE progress SET status='done' WHERE period='2019'")
        self.theirs.execute("INSERT INTO speeches VALUES ('t9', 'theirs', '[]')")
        self.theirs.execute("INSERT INTO progress VALUES ('ni', 'votes', '2020', 'done')")
        out, _ = self.merge()
        self.assertEqual(self.rows("SELECT speech_id, areas FROM speeches ORDER BY 1"),
                         [("s1", '["x"]'), ("s2", "[]"), ("s3", '["abortion"]'), ("t9", "[]")])
        self.assertEqual(self.rows("SELECT * FROM progress ORDER BY 1"),
                         [("br", "speeches", "2019", "done"), ("ni", "votes", "2020", "done")])
        self.assertEqual(out["rows"], 3)

    def test_a_column_the_job_left_alone_keeps_another_writers_change(self):
        # 23 December 2026: two El Salvador lanes from one store; the second
        # rewrote rows (areas) and its merge put the first's totals back.
        self.mine.execute("UPDATE speeches SET areas='[\"x\"]' WHERE speech_id='s1'")
        self.mine.execute("UPDATE speeches SET text='two' WHERE speech_id='s2'")  # same value
        self.theirs.execute("UPDATE speeches SET text='ONE', areas='[\"y\"]' WHERE speech_id='s1'")
        self.theirs.execute("UPDATE speeches SET text='TWO' WHERE speech_id='s2'")
        self.merge()
        self.assertEqual(self.rows("SELECT speech_id, text, areas FROM speeches ORDER BY 1"),
                         [("s1", "ONE", '["x"]'), ("s2", "TWO", "[]")])

    def test_a_row_the_job_changed_then_changed_back_is_left_alone(self):
        self.mine.execute("UPDATE speeches SET text='tmp' WHERE speech_id='s1'")
        self.mine.execute("UPDATE speeches SET text='one' WHERE speech_id='s1'")
        self.theirs.execute("UPDATE speeches SET text='theirs' WHERE speech_id='s1'")
        self.merge()
        self.assertEqual(self.rows("SELECT text FROM speeches WHERE speech_id='s1'"), [("theirs",)])

    def test_a_row_the_job_deleted_goes_and_no_other(self):
        self.mine.execute("DELETE FROM speeches WHERE speech_id='s2'")
        self.theirs.execute("INSERT INTO speeches VALUES ('t9', 'theirs', '[]')")
        self.merge()
        self.assertEqual(self.rows("SELECT speech_id FROM speeches ORDER BY 1"),
                         [("s1",), ("t9",)])

    def test_untouched_tables_are_not_touched(self):
        self.theirs.execute("UPDATE members SET name='Ana Maria' WHERE id=1")
        self.mine.execute("INSERT INTO speeches VALUES ('s3', 'x', '[]')")
        out, stage = self.merge()
        self.assertEqual(out["tables"], 1)
        self.assertEqual(self.rows("SELECT name FROM members WHERE id=1"), [("Ana Maria",)])

    def test_a_shared_table_is_named_by_the_countries_that_changed(self):
        """11 December 2026 (store_shards.touched_shards)."""
        self.mine.execute("UPDATE progress SET status='done' WHERE period='2019'")
        self.mine.execute("INSERT INTO progress VALUES ('ni', 'votes', '2020', 'done')")
        self.mine.execute("INSERT INTO speeches VALUES ('s3', 'x', '[]')")
        out, stage = self.merge()
        self.assertEqual([n for n in out["names"] if n != sd.APPLIED],
                         ["progress#br", "progress#ni", "speeches"])
        # Without the store it goes into, the whole table, as before.
        self.assertIn("progress", sd.touched(stage))

    def test_a_shared_table_with_a_new_column_is_named_whole(self):
        self.mine.execute("ALTER TABLE progress ADD COLUMN note TEXT")
        self.mine.execute("UPDATE progress SET note='x' WHERE period='2019'")
        out, _ = self.merge()
        self.assertIn("progress", out["names"])

    def test_a_deleted_row_names_its_country(self):
        self.mine.execute("DELETE FROM progress WHERE cc='br'")
        out, _ = self.merge()
        self.assertIn("progress#br", out["names"])

    def test_applied_once(self):
        self.mine.execute("INSERT INTO log_lines VALUES ('d2', 'new')")
        _, stage = self.merge()
        again = sd.apply(self.theirs, stage, log=self.logs.append)
        self.assertTrue(again["skipped"])
        self.assertEqual(self.rows("SELECT count(*) FROM log_lines WHERE at='d2'"), [(1,)])

    def test_a_column_the_latest_store_gained_meanwhile_is_kept(self):
        self.theirs.execute("ALTER TABLE speeches ADD COLUMN tier INTEGER")
        self.theirs.execute("UPDATE speeches SET tier=2")
        self.mine.execute("UPDATE speeches SET areas='[\"y\"]' WHERE speech_id='s1'")
        self.merge()
        self.assertEqual(self.rows("SELECT areas, tier FROM speeches WHERE speech_id='s1'"),
                         [('["y"]', 2)])

    def test_a_column_the_job_added_is_added(self):
        self.mine.execute("ALTER TABLE speeches ADD COLUMN party TEXT")
        self.mine.execute("UPDATE speeches SET party='PL' WHERE speech_id='s2'")
        self.merge()
        self.assertEqual(self.rows("SELECT speech_id, party FROM speeches ORDER BY 1"),
                         [("s1", None), ("s2", "PL")])

    def test_nothing_changed_is_an_empty_stage(self):
        out, _ = self.merge()
        self.assertEqual(self.logs[0], {"tables": 0, "rows": 0, "deletes": 0})
        self.assertEqual(out["tables"], 0)


class NoKeyTests(Base):
    def test_appends_and_one_match_per_changed_row(self):
        self.mine.execute("INSERT INTO log_lines VALUES ('d2', 'mine')")
        # One of the two identical rows changes: one copy goes, the other stays.
        self.mine.execute("UPDATE log_lines SET line='changed' WHERE rowid="
                          "(SELECT rowid FROM log_lines WHERE line='dup' LIMIT 1)")
        self.mine.execute("DELETE FROM log_lines WHERE line='first'")
        self.theirs.execute("INSERT INTO log_lines VALUES ('d2', 'theirs')")
        self.merge()
        self.assertEqual(sorted(self.rows("SELECT line FROM log_lines")),
                         [("changed",), ("dup",), ("mine",), ("theirs",)])

    def test_the_same_row_from_both_sides_of_a_whole_row_unique_table_is_one(self):
        for conn in (self.mine, self.theirs):
            conn.execute("DELETE FROM log_lines WHERE line='dup'")
            conn.execute("CREATE UNIQUE INDEX log_once ON log_lines (at, line)")
            conn.execute("INSERT INTO log_lines VALUES ('d9', 'both')")
        self.mine.execute("INSERT INTO log_lines VALUES ('d9', 'mine')")
        self.merge()
        self.assertEqual(sorted(self.rows("SELECT line FROM log_lines WHERE at='d9'")),
                         [("both",), ("mine",)])

    def test_a_row_the_job_added_then_removed_leaves_nothing(self):
        self.mine.execute("INSERT INTO log_lines VALUES ('d3', 'brief')")
        self.mine.execute("DELETE FROM log_lines WHERE at='d3'")
        self.merge()
        self.assertEqual(self.rows("SELECT count(*) FROM log_lines"), [(3,)])


class NoKeyCountryTests(Base):
    """A keyless table every country shares (mi_groups, ms_party): its
    changes are named by country, as a keyed one's are (16 December 2026)."""

    def schema(self, conn):
        super().schema(conn)
        conn.executescript("""
            CREATE TABLE groups_all (cc TEXT NOT NULL, member TEXT, grp TEXT);
            INSERT INTO groups_all VALUES ('nl', 'a', 'x'), ('at', 'b', 'y'), ('de', 'c', 'z');
            CREATE TABLE agenda (key TEXT PRIMARY KEY, cc TEXT, body TEXT);
            INSERT INTO agenda VALUES ('k1', 'nl', 'a'), ('k2', 'at', 'b'), ('k3', 'us', 'c');
        """)

    def test_a_table_keyed_without_cc_names_its_countries(self):
        """20 December 2026: regional_agenda made every sweep export every shard."""
        self.mine.execute("UPDATE agenda SET body='z' WHERE key='k1'")
        self.mine.execute("UPDATE agenda SET cc='de' WHERE key='k2'")
        out, _ = self.merge()
        self.assertEqual([n for n in out["names"] if n.startswith("agenda")],
                         ["agenda#at", "agenda#de", "agenda#nl"])
        self.assertEqual(self.rows("SELECT cc FROM agenda WHERE key='k2'"), [("de",)])

    def test_a_deleted_keyed_row_names_the_country_it_had(self):
        self.mine.execute("DELETE FROM agenda WHERE key='k3'")
        out, _ = self.merge()
        self.assertEqual([n for n in out["names"] if n.startswith("agenda")], ["agenda#us"])

    def test_rows_and_deletes_name_their_countries(self):
        self.mine.execute("DELETE FROM groups_all WHERE cc='at'")
        self.mine.execute("INSERT INTO groups_all VALUES ('nl', 'd', 'w')")
        out, stage = self.merge()
        self.assertEqual([n for n in out["names"] if n.startswith("groups_all")],
                         ["groups_all#at", "groups_all#nl"])
        self.assertEqual(sorted(self.rows("SELECT cc, member FROM groups_all")),
                         [("de", "c"), ("nl", "a"), ("nl", "d")])
        self.assertIn("groups_all", sd.touched(stage))

    def test_a_keyless_table_without_cc_is_named_whole(self):
        self.mine.execute("INSERT INTO log_lines VALUES ('d2', 'new')")
        out, _ = self.merge()
        self.assertIn("log_lines", out["names"])


class SchemaTests(Base):
    def test_new_table_with_indexes_and_a_view(self):
        self.mine.executescript("""
            CREATE TABLE br_speeches (speech_id TEXT PRIMARY KEY, text TEXT);
            CREATE INDEX br_speeches_text ON br_speeches (text);
            CREATE VIEW br_speech_ids AS SELECT speech_id FROM br_speeches;
            INSERT INTO br_speeches VALUES ('b1', 'oi');
            CREATE INDEX speeches_areas ON speeches (areas);
        """)
        self.merge()
        self.assertEqual(self.rows("SELECT * FROM br_speech_ids"), [("b1",)])
        names = {r[0] for r in self.rows("SELECT name FROM sqlite_master")}
        self.assertTrue({"br_speeches_text", "speeches_areas"} <= names)
        self.assertFalse([n for n in names if n.startswith("_delta") and n != sd.APPLIED])

    def test_new_table_another_writer_created_too_merges_by_key(self):
        ddl = "CREATE TABLE br_speeches (speech_id TEXT PRIMARY KEY, text TEXT)"
        self.mine.execute(ddl)
        self.mine.execute("INSERT INTO br_speeches VALUES ('b1', 'mine'), ('b2', 'mine')")
        self.theirs.execute(ddl)
        self.theirs.execute("INSERT INTO br_speeches VALUES ('b2', 'theirs'), ('b3', 'theirs')")
        self.merge()
        self.assertEqual(self.rows("SELECT * FROM br_speeches ORDER BY 1"),
                         [("b1", "mine"), ("b2", "mine"), ("b3", "theirs")])

    def test_an_empty_new_table_keyed_otherwise_here_is_left_alone(self):
        # 18 December 2026: a lane's copy made un_delegates empty with one key;
        # its own job published it with another meanwhile.
        self.mine.execute("CREATE TABLE un_delegates (session INTEGER, heading TEXT, seq INTEGER, "
                          "name TEXT, PRIMARY KEY (session, heading, seq))")
        self.theirs.execute("CREATE TABLE un_delegates (session INTEGER, symbol TEXT, seq INTEGER, "
                            "name TEXT, PRIMARY KEY (symbol, seq))")
        self.theirs.execute("INSERT INTO un_delegates VALUES (65, 'L.619', 1, 'A')")
        self.mine.execute("INSERT INTO log_lines VALUES ('d2', 'new')")
        self.merge()
        self.assertEqual(self.rows("SELECT name FROM un_delegates"), [("A",)])
        self.assertIn(("new",), self.rows("SELECT line FROM log_lines"))

    def test_a_rebuilt_table_replaces_whole(self):
        self.mine.executescript("""
            DROP TABLE members;
            CREATE TABLE members (id INTEGER PRIMARY KEY, name TEXT, party TEXT);
            INSERT INTO members VALUES (1, 'Ana', 'X');
        """)
        self.merge()
        self.assertEqual(self.rows("SELECT * FROM members"), [(1, "Ana", "X")])

    def test_a_table_rebuilt_empty_keeps_the_rows_here(self):
        self.mine.executescript("""
            DROP TABLE members;
            CREATE TABLE members (id INTEGER PRIMARY KEY, name TEXT, party TEXT);
        """)
        self.merge()
        self.assertTrue(self.rows("SELECT count(*) FROM members")[0][0] > 0)
        self.assertIn("  members: rebuilt empty by the job, kept here", self.logs)

    def test_a_dropped_table_is_kept(self):
        self.mine.execute("DROP TABLE log_lines")
        self.merge()
        self.assertEqual(self.rows("SELECT count(*) FROM log_lines"), [(3,)])
        self.assertIn("  log_lines: dropped in the job's copy; kept here", self.logs)


class SurrogateTests(Base):
    def schema(self, conn):
        super().schema(conn)
        conn.executescript("""
            CREATE TABLE keys (id INTEGER PRIMARY KEY, k TEXT NOT NULL UNIQUE);
            INSERT INTO keys VALUES (1, 'aye'), (2, 'no');
        """)

    def test_disjoint_new_ids_merge(self):
        self.mine.execute("INSERT INTO keys VALUES (3, 'abstain')")
        self.merge()
        self.assertEqual(self.rows("SELECT * FROM keys ORDER BY 1"),
                         [(1, "aye"), (2, "no"), (3, "abstain")])

    def test_both_gave_the_same_new_id_is_a_conflict_and_nothing_changes(self):
        self.mine.execute("INSERT INTO keys VALUES (3, 'abstain')")
        self.mine.execute("INSERT INTO speeches VALUES ('s9', 'x', '[]')")
        self.theirs.execute("INSERT INTO keys VALUES (3, 'absent')")
        with self.assertRaises(sd.Conflict):
            self.merge()
        self.assertEqual(self.rows("SELECT count(*) FROM speeches WHERE speech_id='s9'"), [(0,)])
        self.assertEqual(self.rows("SELECT k FROM keys WHERE id=3"), [("absent",)])

    def test_same_string_under_another_id_is_a_conflict(self):
        self.mine.execute("INSERT INTO keys VALUES (3, 'abstain')")
        self.theirs.execute("INSERT INTO keys VALUES (4, 'abstain')")
        with self.assertRaises(sd.Conflict):
            self.merge()

    def test_the_jobs_own_rename_is_not_a_conflict(self):
        self.mine.execute("UPDATE keys SET k='yes' WHERE id=1")
        self.merge()
        self.assertEqual(self.rows("SELECT k FROM keys WHERE id=1"), [("yes",)])


class WriteFormsTests(Base):
    """Every way a collector writes a row it already has, under capture.
    14 November 2026, the first trial on the Mini: the capture triggers used
    INSERT OR IGNORE, which SQLite overrides with the outer statement's
    conflict rule, so every upsert (ni_divisions, br_rollcalls, br speeches,
    ...) died with "UNIQUE constraint failed: _delta_N_key"."""

    def schema(self, conn):
        super().schema(conn)
        conn.executescript("""
            CREATE TABLE keys (id INTEGER PRIMARY KEY, k TEXT NOT NULL UNIQUE);
            INSERT INTO keys VALUES (1, 'aye'), (2, 'no');
        """)

    def test_upserts_and_conflict_clauses_on_rows_already_touched(self):
        m = self.mine
        for text in ("a", "b", "c"):   # the same row, again and again
            m.execute("INSERT INTO speeches VALUES ('s1', ?, '[]') "
                      "ON CONFLICT(speech_id) DO UPDATE SET text=excluded.text", (text,))
        m.execute("INSERT INTO speeches VALUES ('s3', 'new', '[]') "
                  "ON CONFLICT(speech_id) DO UPDATE SET text=excluded.text")
        m.execute("INSERT INTO speeches VALUES ('s3', 'new2', '[]') "
                  "ON CONFLICT(speech_id) DO UPDATE SET text=excluded.text")
        m.execute("INSERT OR REPLACE INTO speeches VALUES ('s2', 'r1', '[]')")
        m.execute("INSERT OR REPLACE INTO speeches VALUES ('s2', 'r2', '[]')")
        for rule in ("ABORT", "FAIL", "ROLLBACK", "REPLACE", "IGNORE"):
            m.execute("UPDATE OR {0} progress SET status=? WHERE cc='br'".format(rule), (rule,))
        m.execute("INSERT INTO progress VALUES ('br', 'speeches', '2019', 'done') "
                  "ON CONFLICT(cc, kind, period) DO UPDATE SET status=excluded.status")
        m.execute("UPDATE OR ABORT keys SET k='yes' WHERE id=1")
        m.execute("UPDATE OR ABORT keys SET k='yea' WHERE id=1")
        m.execute("INSERT INTO keys VALUES (2, 'nay') ON CONFLICT(id) DO UPDATE SET k=excluded.k")
        self.theirs.execute("INSERT INTO speeches VALUES ('t1', 'theirs', '[]')")
        self.merge()
        self.assertEqual(self.rows("SELECT speech_id, text FROM speeches ORDER BY 1"),
                         [("s1", "c"), ("s2", "r2"), ("s3", "new2"), ("t1", "theirs")])
        self.assertEqual(self.rows("SELECT status FROM progress"), [("done",)])
        self.assertEqual(self.rows("SELECT * FROM keys ORDER BY 1"), [(1, "yea"), (2, "nay")])


class InternedTests(Base):
    """A vote table stored as numbers merges as text, through each store's view."""

    def schema(self, conn):
        super().schema(conn)
        conn.execute("CREATE TABLE it_votes (division_key TEXT, member_key TEXT, position TEXT, "
                     "grp TEXT, PRIMARY KEY (division_key, member_key))")
        conn.executemany("INSERT INTO it_votes VALUES (?,?,?,?)",
                         [("d1", "m1", "aye", "FI"), ("d1", "m2", "no", "PD")])
        vote_intern.migrate(conn, vote_intern.SPECS["it_votes"])

    def test_both_sides_new_strings_numbered_by_the_latest_store(self):
        self.mine.execute("INSERT INTO it_votes VALUES ('d2', 'm1', 'abstain', 'FI')")
        self.mine.execute("DELETE FROM it_votes WHERE division_key='d1' AND member_key='m2'")
        self.theirs.execute("INSERT INTO it_votes VALUES ('d3', 'm9', 'absent', 'M5S')")
        self.merge()
        self.assertEqual(self.rows("SELECT * FROM it_votes ORDER BY 1, 2"), [
            ("d1", "m1", "aye", "FI"), ("d2", "m1", "abstain", "FI"),
            ("d3", "m9", "absent", "M5S")])
        # Every string once in the latest store's dictionary.
        self.assertEqual(self.rows("SELECT count(*), count(DISTINCT k) FROM it_vote_keys")[0][0],
                         self.rows("SELECT count(DISTINCT k) FROM it_vote_keys")[0][0])


class RealSchemaTests(unittest.TestCase):
    """The store's own schema (src/db.py init_db): capture installs on every
    table, and a change merges."""

    def test_init_db_store(self):
        from src import db
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        pub = os.path.join(tmp, "pub.db")
        conn = db.init_db(db.connect(pub))
        conn.commit()
        conn.close()
        mine_path, theirs_path = os.path.join(tmp, "m.db"), os.path.join(tmp, "t.db")
        shutil.copy(pub, mine_path)
        shutil.copy(pub, theirs_path)
        mine, theirs = sqlite3.connect(mine_path), sqlite3.connect(theirs_path)
        self.addCleanup(mine.close)
        self.addCleanup(theirs.close)
        sd.begin(mine)
        self.assertGreater(len(sd.captured(mine)), 20)
        mine.execute("INSERT OR REPLACE INTO source_runs (source, last_run, run_id) "
                     "VALUES ('History backfill', '2026-11-14', NULL)")
        theirs.execute("INSERT OR REPLACE INTO source_runs (source, last_run, run_id) "
                       "VALUES ('NI weekly', '2026-11-14', NULL)")
        mine.commit()
        theirs.commit()
        stage = os.path.join(tmp, "s.db")
        sd.export(mine, stage)
        sd.apply(theirs, stage, log=lambda *_: None)
        self.assertEqual(sorted(r[0] for r in theirs.execute(
            "SELECT source FROM source_runs WHERE last_run='2026-11-14'")),
            ["History backfill", "NI weekly"])


class CaptureTests(Base):
    def test_capture_objects_never_listed_as_store_tables(self):
        self.assertFalse([n for n in sd.tables(self.mine) if n.startswith("_delta")])

    def test_export_needs_begin(self):
        with self.assertRaises(ValueError):
            sd.export(self.theirs, os.path.join(self.tmp, "x.db"))


if __name__ == "__main__":
    unittest.main()
