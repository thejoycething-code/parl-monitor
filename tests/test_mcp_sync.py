"""tools/mcp_sync.py: which 5CA sheets, profiles and editions go to the MCP,
how store columns are typed, and (with a disposable Postgres) a whole sync.

The sync test runs only when PM_SYNC_TEST_DSN names a database that
mcp_server/sql/setup.sql has been applied to and that may be emptied: it
drops every copied table the little store below does not have. Nothing in CI
sets it; it was run against a local Postgres 16 when the sync was written.
"""
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import mcp_sync  # noqa: E402


def touch(directory, name, text="", mtime=None):
    path = os.path.join(directory, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    if mtime is not None:
        os.utime(path, (mtime, mtime))
    return path


class SheetNameTests(unittest.TestCase):
    def test_uk_commons_and_peers(self):
        self.assertEqual(mcp_sync.sheet_of("5ca-abortion-2026-10-20"),
                         ("uk:commons:abortion", "uk", "commons", "abortion", "2026-10-20"))
        self.assertEqual(mcp_sync.sheet_of("5ca-assisted-dying-peers-2026-10-20"),
                         ("uk:lords:assisted-dying", "uk", "lords", "assisted-dying", "2026-10-20"))

    def test_other_countries_name_the_chamber_first(self):
        self.assertEqual(mcp_sync.sheet_of("ca-5ca-senate-abortion"),
                         ("ca:senate-abortion", "ca", "senate", "abortion", None))
        self.assertEqual(mcp_sync.sheet_of("au-5ca-house-gender-2026-09-01"),
                         ("au:house-gender", "au", "house", "gender", "2026-09-01"))

    def test_devolved_sheets_have_one_chamber(self):
        self.assertEqual(mcp_sync.sheet_of("sp-5ca-assisted-dying")[2:4], ("holyrood", "assisted-dying"))
        self.assertEqual(mcp_sync.sheet_of("ni-5ca-abortion")[2], "assembly")
        self.assertEqual(mcp_sync.sheet_of("sd-5ca-abortion")[2], "senedd")

    def test_anything_else_is_not_a_sheet(self):
        self.assertIsNone(mcp_sync.sheet_of("notes"))


class LatestSheetTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def test_newest_uk_set_only(self):
        touch(self.dir, "5ca-abortion-2026-10-13.csv")
        touch(self.dir, "5ca-abortion-2026-10-20.csv")
        touch(self.dir, "5ca-prostitution-2026-09-01.csv")   # a retired name
        touch(self.dir, "5ca-abortion-peers-2026-10-06.csv")  # peers keep their own date
        got = mcp_sync.latest_sheets(self.dir)
        self.assertEqual(sorted(os.path.basename(v[0]) for v in got.values()),
                         ["5ca-abortion-2026-10-20.csv", "5ca-abortion-peers-2026-10-06.csv"])

    def test_undated_file_beats_dated_copies(self):
        touch(self.dir, "ca-5ca-house-abortion-2026-10-01.csv", mtime=2_000_000_000)
        touch(self.dir, "ca-5ca-house-abortion.csv", mtime=1_000_000_000)
        got = mcp_sync.latest_sheets(self.dir)
        self.assertEqual([os.path.basename(v[0]) for v in got.values()], ["ca-5ca-house-abortion.csv"])

    def test_evaluations_are_not_sheets(self):
        touch(self.dir, "5ca-evaluate-tia-2026-10-20.csv")
        self.assertEqual(mcp_sync.latest_sheets(self.dir), {})

    def test_footer_lines_are_not_members(self):
        touch(self.dir, "ca-5ca-senate-assisted-dying.csv",
              "Decision-Maker,++,+,0,-,--,Target (Y/N),Based on,Confidence,Evidence items,Comments\n"
              "Batters (C),1,,,,,,votes,high,4,x\n"
              "Totals - 95 sitting decision-makers (81 former listed, not counted),40,10,20,5,20,,,,,\n"
              "Passed on voice, no member record: 2026-06-04 C-9,,,,,,,,,,\n"
              "Not trusted (tally check failed), not shown: x,,,,,,,,,,\n")
        names = [r[6] for r in mcp_sync.fiveca_rows(self.dir)]
        self.assertEqual(names, ["Batters (C)"])

    def test_the_eu_grid_is_a_sheet_with_its_placement_in_one_column(self):
        # 13 November 2026: briefs/eu-5ca.csv was never synced, so the MCP had no EU sheet.
        touch(self.dir, "eu-5ca.csv",
              "Decision-Maker,Country,Group,Column,Comments,Evidence: x\n"
              "Christine ANDERSON,Germany,ESN,++,,\n"
              "Someone ELSE,France,Renew,-,MIXED RECORD,\n")
        got = mcp_sync.latest_sheets(self.dir)
        self.assertEqual(list(got), ["eu:ep-all-issues"])
        rows = list(mcp_sync.fiveca_rows(self.dir))
        self.assertEqual([(r[1], r[2], r[6], r[7]) for r in rows],
                         [("eu", "ep", "Christine ANDERSON", "++"), ("eu", "ep", "Someone ELSE", "-")])

    def test_rows_carry_placement_and_every_column(self):
        touch(self.dir, "5ca-abortion-2026-10-20.csv",
              "Decision-Maker,++,+,0,-,--,Target (Y/N),Based on,Confidence,Evidence items,Comments\n"
              "Jim Shannon (DUP),x,,,,,N,votes,high,12,Opposed NC1\n"
              ",,,,,,,,,,\n"
              "Someone (Lab),,,,,x,N,votes,high,3,\x00Voted for NC1\n")
        rows = list(mcp_sync.fiveca_rows(self.dir))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0][6:12], ("Jim Shannon (DUP)", "++", "N", "votes", "high", 12))
        self.assertEqual(rows[1][5], 3)          # the row number in the file, blanks counted
        self.assertEqual(rows[1][7], "--")
        self.assertNotIn("\\u0000", rows[1][12])
        self.assertIn('"Comments": "Voted for NC1"', rows[1][12])


class RepoFileTests(unittest.TestCase):
    def test_profiles_skip_samples_and_indexes(self):
        d = tempfile.mkdtemp()
        touch(d, "de/aaron-valent-68944.md", "# Aaron Valent\nAfD\n")
        touch(d, "de/index.md", "# index")
        touch(d, "samples/x.md", "# sample")
        self.assertEqual([r[:3] for r in mcp_sync.profile_rows(d)],
                         [("de", "de/aaron-valent-68944.md", "Aaron Valent")])

    def test_profiles_come_from_the_repo_and_the_rendered_folder(self):
        # 13 November 2026: UK, devolved, US, IE and AU profiles are rendered into
        # data/mcp-profiles by tools/mcp_profiles.py, not kept in profiles/.
        repo, built = tempfile.mkdtemp(), tempfile.mkdtemp()
        touch(repo, "de/a-1.md", "# A\n")
        touch(built, "uk/mps-5131.md", "# Jack Abbott\n")
        touch(built, "uk/index.md", "# index")
        rows = [r[:3] for d in (repo, built) for r in mcp_sync.profile_rows(d)]
        self.assertEqual(rows, [("de", "de/a-1.md", "A"), ("uk", "uk/mps-5131.md", "Jack Abbott")])
        self.assertEqual(len(mcp_sync.profile_paths((repo, built))), 3)

    def test_editions_get_their_country_and_date(self):
        d = tempfile.mkdtemp()
        touch(d, "parliamentary-monitor-2026-10-19.md", "uk")
        touch(d, "de-monitor-2026-10-18.md", "de")
        touch(d, "latam/brief.md", "x")
        got = {r[0]: r[1:3] for r in mcp_sync.edition_rows(d)}
        self.assertEqual(got["parliamentary-monitor-2026-10-19.md"], ("uk", "2026-10-19"))
        self.assertEqual(got["de-monitor-2026-10-18.md"], ("de", "2026-10-18"))
        self.assertEqual(got[os.path.join("latam", "brief.md")], (None, None))


class StoreSideTests(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "s.db")
        c = sqlite3.connect(self.path)
        c.executescript("""
            CREATE TABLE t (id INTEGER PRIMARY KEY, n INTEGER, x REAL, s TEXT, b BLOB);
            CREATE INDEX t_s ON t (s);
            INSERT INTO t VALUES (1, 5, 1.5, 'a', x'00ff'), (2, 'not a number', 2, 'b' || char(0) || 'c', NULL);
            CREATE TABLE _private (a);
            CREATE TABLE api_spend (a);
            CREATE TABLE looker_campaigns (a);
        """)
        c.commit()
        c.close()
        self.store = mcp_sync.open_store(self.path)

    def test_store_is_read_only(self):
        with self.assertRaises(sqlite3.OperationalError):
            self.store.execute("INSERT INTO t (id) VALUES (3)")

    def test_tables_skip_underscored_and_hidden_names(self):
        # api_spend and looker_campaigns stay in the store but never reach the MCP.
        self.assertEqual(mcp_sync.store_tables(self.store), ["t"])

    def test_interned_votes_reach_the_mcp_as_the_old_table(self):
        """src/vote_intern.py: it_votes is a view over numbers; the MCP gets
        it under its own name, in text, keyed and indexed as before, and
        never sees the number table or the dictionary."""
        from src import vote_intern
        c = sqlite3.connect(self.path)
        vote_intern.ensure(c, vote_intern.IT_VOTES)
        c.execute("INSERT INTO it_votes VALUES ('camera-1', 'C:1', 'aye', 'M5S')")
        c.commit()
        c.close()
        store = mcp_sync.open_store(self.path)
        self.assertEqual(mcp_sync.store_tables(store), ["it_votes", "t"])
        self.assertEqual(mcp_sync.columns(store, "it_votes"), [
            ("division_key", "text", 1), ("member_key", "text", 2),
            ("position", "text", 0), ("grp", "text", 0)])
        self.assertEqual(mcp_sync.indexes(store, "it_votes"),
                         [["division_key", "member_key"], ["member_key"]])
        self.assertEqual(list(store.execute("SELECT * FROM it_votes")),
                         [("camera-1", "C:1", "aye", "M5S")])
        self.assertIn("CREATE VIEW", mcp_sync.create_sql(store, "it_votes"))

    def test_a_column_keeps_its_type_only_when_every_value_fits(self):
        self.assertEqual(mcp_sync.columns(self.store, "t"), [
            ("id", "bigint", 1), ("n", "text", 0), ("x", "double precision", 0),
            ("s", "text", 0), ("b", "bytea", 0)])

    def test_indexes_and_fingerprint(self):
        self.assertEqual(mcp_sync.indexes(self.store, "t"), [["s"]])
        n, fp = mcp_sync.fingerprint(self.store, "t")
        self.assertEqual(n, 2)
        self.assertEqual(fp, mcp_sync.fingerprint(self.store, "t")[1])
        self.assertTrue(fp.startswith("2:"))

    def test_text_values(self):
        self.assertEqual(mcp_sync.text_value("b\x00c"), "bc")
        self.assertEqual(mcp_sync.text_value(b"\x00\xff"), "00ff")
        self.assertEqual(mcp_sync.text_value(7), "7")
        self.assertIsNone(mcp_sync.text_value(None))


class _Copy:
    def __init__(self, out):
        self.out = out

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def write_row(self, row):
        self.out.append(list(row))


class _Cur:
    def __init__(self, pg):
        self.pg = pg

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def copy(self, sql):
        self.pg.sql.append(sql)
        return _Copy(self.pg.rows)

    def execute(self, sql, *a):
        self.pg.sql.append(sql)

    def fetchone(self):
        return None


class _Pg:
    def __init__(self):
        self.sql, self.rows = [], []

    def cursor(self):
        return _Cur(self)


class AppendRowsTests(unittest.TestCase):
    """A table that only grew gets just its new rows (13 November 2026)."""

    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "s.db")
        c = sqlite3.connect(self.path)
        c.executescript("CREATE TABLE v (id INTEGER PRIMARY KEY, s TEXT);"
                        "INSERT INTO v VALUES (1, 'a'), (2, 'b');")
        c.commit()
        self.old = mcp_sync.fingerprint(mcp_sync.open_store(self.path), "v")[1]
        self.c = c

    def test_only_new_rows_are_sent_and_the_fingerprint_matches_a_full_read(self):
        self.c.execute("INSERT INTO v VALUES (3, 'c'), (4, 'd')")
        self.c.commit()
        store = mcp_sync.open_store(self.path)
        cols = mcp_sync.columns(store, "v")
        pg = _Pg()
        got = mcp_sync.append_rows(pg, store, "v", cols, self.old)
        self.assertEqual(got, mcp_sync.fingerprint(store, "v"))
        self.assertEqual(pg.rows, [[3, "c"], [4, "d"]])
        self.assertIn('COPY pm."v"', pg.sql[0])

    def test_a_changed_row_means_a_whole_copy(self):
        self.c.execute("UPDATE v SET s = 'z' WHERE id = 1")
        self.c.execute("INSERT INTO v VALUES (3, 'c')")
        self.c.commit()
        store = mcp_sync.open_store(self.path)
        pg = _Pg()
        self.assertIsNone(mcp_sync.append_rows(pg, store, "v", mcp_sync.columns(store, "v"), self.old))
        self.assertEqual(pg.rows, [])

    def test_a_removed_row_means_a_whole_copy(self):
        self.c.execute("DELETE FROM v WHERE id = 1")
        self.c.execute("INSERT INTO v VALUES (3, 'c'), (4, 'd')")
        self.c.commit()
        store = mcp_sync.open_store(self.path)
        self.assertIsNone(mcp_sync.append_rows(_Pg(), store, "v", mcp_sync.columns(store, "v"), self.old))


class BigTableTests(unittest.TestCase):
    """22 November 2026: a big copy comes in key order, with a BRIN index on
    the key's first column and no primary key."""

    def setUp(self):
        from src import vote_intern
        self.path = os.path.join(tempfile.mkdtemp(), "s.db")
        c = sqlite3.connect(self.path)
        vote_intern.ensure(c, vote_intern.IT_VOTES)
        # Dictionary ids in insertion order: camera-2 gets its id first, so
        # key order (by id) puts camera-2 before camera-1.
        c.executemany("INSERT INTO it_votes VALUES (?, ?, ?, ?)", [
            ("camera-2", "C:9", "no", "PD"), ("camera-1", "C:1", "aye", None),
            ("camera-2", "C:1", "aye", "M5S"), ("camera-1", "C:9", "no", "PD")])
        c.executescript("""
            CREATE TABLE hv (vote_ts TEXT, member_id TEXT, position TEXT,
                             PRIMARY KEY (vote_ts, member_id));
            INSERT INTO hv VALUES ('b', '2', 'x'), ('a', '9', 'y'), ('a', '1', 'z');
        """)
        c.commit()
        c.close()
        self.store = mcp_sync.open_store(self.path)

    def test_interned_rows_come_from_the_numbers_in_key_order(self):
        cols = mcp_sync.columns(self.store, "it_votes")
        sql = mcp_sync.key_order_select(self.store, "it_votes", cols, mcp_sync.pk_of(cols))
        self.assertIn('FROM "it_votes_n" v', sql)
        got = list(self.store.execute(sql))
        self.assertEqual(sorted(got, key=repr), sorted(self.store.execute("SELECT * FROM it_votes"), key=repr))
        self.assertEqual([r[0] for r in got], ["camera-2", "camera-2", "camera-1", "camera-1"])
        self.assertIn(("camera-1", "C:1", "aye", None), got)

    def test_a_plain_table_is_ordered_by_its_key(self):
        cols = mcp_sync.columns(self.store, "hv")
        sql = mcp_sync.key_order_select(self.store, "hv", cols, mcp_sync.pk_of(cols))
        self.assertEqual(list(self.store.execute(sql)),
                         [("a", "1", "z"), ("a", "9", "y"), ("b", "2", "x")])

    def test_whole_copy_reads_in_key_order_only_when_big(self):
        cols = mcp_sync.columns(self.store, "hv")
        pg = _Pg()
        self.assertEqual(mcp_sync.copy_table(pg, self.store, "hv", cols, big=True), 3)
        self.assertEqual(pg.rows[0], ["a", "1", "z"])
        pg = _Pg()
        mcp_sync.copy_table(pg, self.store, "hv", cols)
        self.assertEqual(pg.rows[0], ["b", "2", "x"])

    def test_big_finish_has_brin_and_no_primary_key(self):
        cols = mcp_sync.columns(self.store, "it_votes")
        idx = mcp_sync.indexes(self.store, "it_votes")
        pg = _Pg()
        mcp_sync.finish_table(pg, "it_votes", cols, idx, "2611220600", big=True)
        sql = "\n".join(pg.sql)
        self.assertNotIn("PRIMARY KEY", sql)
        self.assertIn('USING brin ("division_key") WITH (pages_per_range = 32)', sql)
        self.assertIn('("member_key")', sql)          # the member index stays
        self.assertNotIn('("division_key", "member_key")', sql)
        pg = _Pg()
        mcp_sync.finish_table(pg, "it_votes", cols, idx, "2611220600")
        self.assertIn("ADD PRIMARY KEY", "\n".join(pg.sql))


class ArrayFormTests(unittest.TestCase):
    """15 December 2026: big vote tables as one row of arrays per division,
    read back through a view with the old columns, order and types."""

    def setUp(self):
        from src import vote_intern
        self.path = os.path.join(tempfile.mkdtemp(), "s.db")
        c = sqlite3.connect(self.path)
        vote_intern.ensure(c, vote_intern.IT_VOTES)
        c.executemany("INSERT INTO it_votes VALUES (?, ?, ?, ?)", [
            ("camera-2", "C:9", "no", "PD"), ("camera-1", "C:1", "aye", None),
            ("camera-2", "C:1", "aye", "M5S"), ("camera-1", "C:9", "no", "PD")])
        c.executescript("""
            CREATE TABLE ch (division_key TEXT, person_number INTEGER, share REAL, position TEXT,
                             PRIMARY KEY (division_key, person_number));
            INSERT INTO ch VALUES ('d1', 7, 0.5, 'yes'), ('d1', 12, NULL, 'no'), ('d2', 7, 1.25, 'yes');
            CREATE TABLE one (id INTEGER PRIMARY KEY, s TEXT);
        """)
        c.commit()
        c.close()
        self.store = mcp_sync.open_store(self.path)

    def test_eligible_only_when_big_with_a_compound_key(self):
        cols = mcp_sync.columns(self.store, "it_votes")
        self.assertTrue(mcp_sync.array_eligible("it_votes", cols, mcp_sync.BIG_ROWS))
        self.assertFalse(mcp_sync.array_eligible("it_votes", cols, mcp_sync.BIG_ROWS - 1))
        self.assertFalse(mcp_sync.array_eligible("one", mcp_sync.columns(self.store, "one"),
                                                 mcp_sync.BIG_ROWS))

    def test_one_row_per_division_and_a_view_in_the_old_shape(self):
        cols = mcp_sync.columns(self.store, "ch")
        pg = _Pg()
        self.assertEqual(mcp_sync.copy_array_table(pg, self.store, "ch", cols), 3)
        # Two divisions: two array rows; then the dictionary.
        # Numbers stay numbers; text points into the dictionary.
        self.assertEqual(pg.rows[:2], [["d1", [7, 12], [0.5, None], [1, 2]], ["d2", [7], [1.25], [1]]])
        self.assertIn([1, "yes"], pg.rows)
        sql = "\n".join(pg.sql)
        self.assertIn('CREATE VIEW pm."ch" AS SELECT d."division_key" AS "division_key", '
                      'u."person_number" AS "person_number", u."share" AS "share", '
                      'k3.k AS "position"', sql)
        self.assertIn('"person_number" bigint[]', sql)
        self.assertIn('LEFT JOIN pm."ch__keys" k3', sql)


@unittest.skipUnless(os.environ.get("PM_SYNC_TEST_DSN"), "PM_SYNC_TEST_DSN not set")
class ArrayFormPostgresTests(ArrayFormTests):
    def test_the_view_reads_exactly_the_store(self):
        import psycopg
        with psycopg.connect(os.environ["PM_SYNC_TEST_DSN"]) as pg:
            for table in ("it_votes", "ch"):
                cols = mcp_sync.columns(self.store, table)
                mcp_sync.copy_array_table(pg, self.store, table, cols)
                pg.commit()
                got = pg.execute("SELECT * FROM pm.{0}".format(mcp_sync.q(table))).fetchall()
                want = list(self.store.execute("SELECT * FROM {0}".format(mcp_sync.q(table))))
                self.assertEqual(sorted(got, key=repr), sorted(want, key=repr))
                self.assertIn(table, mcp_sync.array_tables(pg))
            # A filter on a number column (15 December: a cast over the shared
            # dictionary failed on the first string it met).
            self.assertEqual(pg.execute("SELECT position FROM pm.ch WHERE person_number = 12").fetchall(),
                             [("no",)])
            self.assertEqual(pg.execute("SELECT count(*) FROM pm.it_votes WHERE member_key = 'C:1'").fetchone()[0], 2)
            # pm.lookup gives what a WHERE on the view gives, from the arrays.
            mcp_sync.lookup_refresh(pg)
            for table, col, val in (("it_votes", "member_key", "C:1"), ("ch", "person_number", "12"),
                                    ("ch", "position", "no"), ("it_votes", "member_key", "absent")):
                cast = "integer" if col == "person_number" else "text"
                want = pg.execute("SELECT * FROM pm.{0} WHERE {1} = CAST(%s AS {2})".format(
                    mcp_sync.q(table), mcp_sync.q(col), cast), (val,)).fetchall()
                got = pg.execute("SELECT * FROM pm.lookup(null::pm.{0}, %s, %s)".format(
                    mcp_sync.q(table)), (col, val)).fetchall()
                self.assertEqual(sorted(got, key=repr), sorted(want, key=repr), (table, col, val))
            with self.assertRaises(Exception):
                pg.execute("SELECT * FROM pm.lookup(null::pm.ch, 'nope', '1')")
            pg.rollback()
            # Copied again (the store changed): swapped in cleanly over the view.
            mcp_sync.copy_array_table(pg, self.store, "ch", mcp_sync.columns(self.store, "ch"))
            pg.commit()
            # Back to a plain table: the view and its arrays go.
            cols = mcp_sync.columns(self.store, "ch")
            mcp_sync.copy_table(pg, self.store, "ch", cols)
            mcp_sync.finish_table(pg, "ch", cols, [], "t")
            pg.commit()
            self.assertNotIn("ch", mcp_sync.array_tables(pg))
            self.assertIsNone(pg.execute("SELECT to_regclass('pm.ch__arr')").fetchone()[0])
            self.assertEqual(pg.execute("SELECT count(*) FROM pm.ch").fetchone()[0], 3)
            with pg.cursor() as cur:
                mcp_sync.drop_rel(cur, "ch")
                mcp_sync.drop_rel(cur, "it_votes")


@unittest.skipUnless(os.environ.get("PM_SYNC_TEST_DSN"), "PM_SYNC_TEST_DSN not set")
class WholeSyncTests(unittest.TestCase):
    """A disposable database with setup.sql applied (see the module notes)."""

    def test_copy_then_skip_then_replace(self):
        import psycopg
        dsn = os.environ["PM_SYNC_TEST_DSN"]
        tmp = tempfile.mkdtemp()
        store = os.path.join(tmp, "s.db")
        c = sqlite3.connect(store)
        c.executescript("""
            CREATE TABLE members (id INTEGER PRIMARY KEY, name TEXT);
            INSERT INTO members VALUES (1, 'Jim Shannon'), (2, 'O''Brien');
            CREATE TABLE dup (k INTEGER PRIMARY KEY, v);
        """)
        c.commit()
        c.close()
        saved = (mcp_sync.FIVECA_DIR, mcp_sync.PROFILES_DIR, mcp_sync.EDITIONS_DIR, mcp_sync.FILE_SETS)
        mcp_sync.FILE_SETS = ()
        with psycopg.connect(dsn) as pg:      # start from an empty copy
            for (name,) in pg.execute("select name from pm._tables").fetchall():
                pg.execute("drop table if exists pm.{0}".format(mcp_sync.q(name)))
            pg.execute("delete from pm._tables")
        try:
            self.assertEqual(mcp_sync.sync(dsn, store), (2, 0))
            self.assertEqual(mcp_sync.sync(dsn, store), (0, 2))
            c = sqlite3.connect(store)
            c.execute("INSERT INTO members VALUES (3, 'New')")
            c.commit()
            c.close()
            self.assertEqual(mcp_sync.sync(dsn, store), (1, 1))
            with psycopg.connect(dsn) as pg:
                self.assertEqual(pg.execute("select count(*) from pm.members").fetchone()[0], 3)
                # The MCP reads through pm_sql as pm_reader: the swapped-in table
                # must be readable by it, and the sync's own role must not call it.
                self.assertTrue(pg.execute(
                    "select has_table_privilege('pm_reader', 'pm.members', 'select')").fetchone()[0])
                self.assertFalse(pg.execute(
                    "select has_function_privilege('pm_sync', 'public.pm_sql(text, int)', 'execute')").fetchone()[0])
                self.assertEqual(pg.execute(
                    "select count(*) from pg_tables where schemaname = 'pm' and tablename like '%__load'"
                ).fetchone()[0], 0)
        finally:
            (mcp_sync.FIVECA_DIR, mcp_sync.PROFILES_DIR, mcp_sync.EDITIONS_DIR, mcp_sync.FILE_SETS) = saved


if __name__ == "__main__":
    unittest.main()
