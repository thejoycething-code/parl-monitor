"""Schema creation tests (handoff section 5)."""

import os
import re
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db


class InitDbTests(unittest.TestCase):
    def setUp(self):
        self.conn = db.connect(":memory:")

    def tearDown(self):
        self.conn.close()

    def _table_names(self):
        rows = self.conn.execute(
            "SELECT name FROM sqlite_master WHERE type IN ('table', 'view') ORDER BY name"
        ).fetchall()
        return {r["name"] for r in rows}

    def test_creates_every_table(self):
        db.init_db(self.conn)
        self.assertEqual(set(db.TABLES), self._table_names())

    def test_init_is_idempotent(self):
        db.init_db(self.conn)
        db.init_db(self.conn)  # must not raise
        self.assertEqual(set(db.TABLES), self._table_names())

    def test_items_has_date_tabled_column(self):
        # Required for PQ deep links (handoff section 4.2 / pilot gap #4).
        db.init_db(self.conn)
        cols = {r["name"] for r in self.conn.execute("PRAGMA table_info(items)")}
        self.assertIn("date_tabled", cols)
        self.assertIn("raw_path", cols)

    def test_bills_board_has_snapshot_and_session_columns(self):
        db.init_db(self.conn)
        cols = {r["name"] for r in self.conn.execute("PRAGMA table_info(bills_board)")}
        self.assertIn("board_snapshot", cols)  # movement marker
        self.assertIn("session_ids", cols)     # prorogation-fall detection
        self.assertIn("closed_edition", cols)  # one-closing-entry guard

    def test_edm_signatures_composite_key(self):
        db.init_db(self.conn)
        self.conn.execute(
            "INSERT INTO edm_signatures (edm_id, edition, count) VALUES (603, '2026-08-03', 6)"
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "INSERT INTO edm_signatures (edm_id, edition, count) VALUES (603, '2026-08-03', 7)"
            )


class EveryTableWrittenIsDeclaredTests(unittest.TestCase):
    """A table the code INSERTs into must be declared somewhere.

    Either in db.TABLES, or with a CREATE TABLE next to the write -- a
    writer that creates its own table is safe, which is why that is allowed
    here rather than failed.

    This found division_whip. tools/annotate_whips.py writes it with no
    CREATE TABLE anywhere in the repo, and src/stance.py reads it, so on a
    store built from the schema alone the write would raise and the whip
    flags would never exist. A free vote read as a whipped one says the
    opposite thing about a member's own position.

    It did NOT find publish_log, correctly: run_monday.py creates that one
    inline before writing. The looking started there, and the assumption
    that it was unprotected turned out to be wrong -- the check is what
    established which of the four were actually at risk.
    """

    WRITE = re.compile(
        r"INSERT\s+(?:OR\s+(?:REPLACE|IGNORE)\s+)?INTO\s+([a-z_][a-z0-9_]*)",
        re.I)

    def test_no_code_writes_to_an_undeclared_table(self):
        import glob
        declared = set(db.TABLES)
        offenders = {}
        # tests/ is excluded: a test legitimately builds a scratch table for
        # its own fixture, and that is not shared state in the store.
        roots = [os.path.join(ROOT, "src"), os.path.join(ROOT, "tools"), ROOT]
        seen = set()
        for root in roots:
            pattern = os.path.join(root, "*.py")
            for path in glob.glob(pattern) + glob.glob(
                    os.path.join(root, "**", "*.py"), recursive=True):
                if path in seen:
                    continue
                seen.add(path)
                if os.sep + "tests" + os.sep in path:
                    continue
                if os.path.basename(path) in DerivedStateSurvivesADeployTests.OUTSIDE_THE_STORE:
                    continue
                # Merges a collect lane's changes into whatever tables they
                # touched, by name, and keeps its own change-capture tables
                # (_delta_*), which db_state.py refuses to publish (14 November 2026).
                if os.path.basename(path) == "store_delta.py":
                    continue
                # Writes shard and delta FILES, every table by name, and its
                # own delta bookkeeping (_sd_*) in a delta file, never the
                # store (19 December 2026).
                if os.path.basename(path) == "store_shards.py":
                    continue
                with open(path, encoding="utf-8") as fh:
                    text = fh.read()
                for table in set(self.WRITE.findall(text)):
                    low = table.lower()
                    if low in declared:
                        continue
                    # SQLite's own tables (sqlite_sequence): reserved names
                    # no schema can declare; tools/store_shards.py carries
                    # AUTOINCREMENT counters across a rebuild.
                    if low.startswith("sqlite_"):
                        continue
                    # Tables created inline by a tool for its own scratch use
                    # are declared by that tool with CREATE TABLE next to the
                    # write; the rule is about SHARED state in the store.
                    if "CREATE TABLE IF NOT EXISTS {0}".format(low) in text \
                            or 'CREATE TABLE IF NOT EXISTS "{0}"'.format(low) in text:
                        continue
                    offenders.setdefault(low, []).append(
                        os.path.relpath(path, ROOT))
        self.assertEqual(offenders, {},
                         "written but not in db.TABLES: {0}".format(offenders))


if __name__ == "__main__":
    unittest.main()


class GapPersistenceTests(unittest.TestCase):
    """A gap must be queryable afterwards, and countable correctly.

    Christopher, 2026-08-29. The Senedd tools wrote gaps to the table, the
    Holyrood tools kept a private copy of the same helper, and the NI tools
    collected gaps in a list and only PRINTED them -- so a run log was the
    only record NI ever left. All three now write through src.db.

    And the write is idempotent per day. It was not: on 2026-08-28 the
    Senedd weekly ran five times against a WAF-blocked host, and 11 real
    gaps became 50 rows, so the table answered "how bad was that day" five
    times worse than the truth.
    """

    def _conn(self):
        conn = db.init_db(db.connect(":memory:"))
        return conn

    def test_a_gap_is_stored_and_printed(self):
        conn = self._conn()
        db.record_gap(conn, "test-feed", "the source did not answer")
        rows = conn.execute("SELECT feed, detail FROM gaps").fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(tuple(rows[0]), ("test-feed", "the source did not answer"))

    def test_the_same_gap_twice_in_a_day_is_one_row(self):
        conn = self._conn()
        for _ in range(4):
            db.record_gap(conn, "test-feed", "identical failure")
        self.assertEqual(
            conn.execute("SELECT COUNT(*) FROM gaps").fetchone()[0], 1)

    def test_a_request_never_sent_is_not_a_gap(self):
        """22 November 2026: a spent request cap or an already-closed host is
        a deferral, not a gap (652 rows in one day from one backfill)."""
        conn = self._conn()
        for detail in (
                "felicitas voters 2007.06.25 (58588) failed: www.parlament.hu not asked: "
                "request cap 6000 reached for this run",
                "x failed: www.example.org not asked: refused 3 request(s) in a row (HTTP 401)",
                "W-API ulesnap failed: https://h/x.cgi: closed earlier in this job (refused 3 "
                "request(s) in a row (HTTP 401))"):
            db.record_gap(conn, "test-feed", detail)
        self.assertEqual(db.record_gaps(conn, "test-feed", [
            "y failed: h not asked: request cap 10 reached for this run", "a real failure"]), 1)
        self.assertEqual([r[0] for r in conn.execute("SELECT detail FROM gaps")], ["a real failure"])

    def test_the_refusals_that_close_a_host_are_still_gaps(self):
        conn = self._conn()
        db.record_gap(conn, "test-feed", "W-API kepviselok failed: HTTP Error 401: Unauthorized")
        db.record_gap(conn, "test-feed", "robots.txt for h not asked: unreachable; host skipped")
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM gaps").fetchone()[0], 2)

    def test_the_same_gap_on_another_day_is_its_own_row(self):
        """Idempotency must not hide a failure that recurs next week."""
        conn = self._conn()
        db.record_gap(conn, "test-feed", "identical failure", edition="2026-08-28")
        db.record_gap(conn, "test-feed", "identical failure", edition="2026-09-04")
        self.assertEqual(
            conn.execute("SELECT COUNT(*) FROM gaps").fetchone()[0], 2)

    def test_a_collected_list_persists_whole(self):
        conn = self._conn()
        n = db.record_gaps(conn, "ni-classify", ["one", "two", "three"])
        self.assertEqual(n, 3)
        self.assertEqual(
            conn.execute("SELECT COUNT(*) FROM gaps").fetchone()[0], 3)

    def test_every_nation_persists_its_gaps(self):
        """NI printed and stored nothing; that is the fault being fixed."""
        import glob
        for tool in ("ni_pull", "ni_divisions", "ni_classify",
                     "sp_pull", "sp_divisions", "sp_committees",
                     "sd_pull", "sd_divisions", "sd_committees", "sd_bills"):
            path = os.path.join(ROOT, "tools", tool + ".py")
            if not os.path.exists(path):
                continue
            with open(path, encoding="utf-8") as fh:
                src = fh.read()
            self.assertTrue(
                "record_gap" in src or "INTO gaps" in src,
                "{0} reports gaps without persisting them".format(tool))

    def test_no_writer_can_duplicate(self):
        import glob
        for path in glob.glob(os.path.join(ROOT, "tools", "*.py")) + \
                [os.path.join(ROOT, "src", "digest.py")]:
            with open(path, encoding="utf-8") as fh:
                src = fh.read()
            self.assertNotIn(
                "INSERT INTO gaps", src,
                "{0}: use INSERT OR IGNORE, the index forbids duplicates"
                .format(os.path.basename(path)))


class GapMigrationTests(unittest.TestCase):
    """init_db must open a store that already holds duplicate gaps.

    I put the UNIQUE index in the schema script, having deduplicated my own
    copy first. Every OTHER store still held duplicates, so CREATE UNIQUE
    INDEX threw inside executescript, init_db raised, and every tool that
    opens the store died. Green locally, broken in CI, on the first run.
    """

    def _store_with_duplicates(self, path):
        conn = sqlite3.connect(path)
        conn.execute("CREATE TABLE gaps (edition TEXT, feed TEXT, detail TEXT)")
        for _ in range(5):
            conn.execute("INSERT INTO gaps VALUES ('2026-08-28','sd-bills','403')")
        conn.execute("INSERT INTO gaps VALUES ('2026-08-28','sd-bills','404')")
        conn.commit()
        conn.close()

    def test_init_survives_a_store_full_of_duplicates(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "dup.db")
            self._store_with_duplicates(path)
            conn = db.init_db(db.connect(path))          # must not raise
            rows = conn.execute("SELECT COUNT(*) FROM gaps").fetchone()[0]
            self.assertEqual(rows, 2, "duplicates were not collapsed")

    def test_the_index_exists_afterwards(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "dup.db")
            self._store_with_duplicates(path)
            conn = db.init_db(db.connect(path))
            self.assertTrue(conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='index' "
                "AND name='gaps_once'").fetchone())

    def test_opening_twice_is_safe(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "dup.db")
            self._store_with_duplicates(path)
            db.init_db(db.connect(path))
            conn = db.init_db(db.connect(path))          # must not raise
            self.assertEqual(
                conn.execute("SELECT COUNT(*) FROM gaps").fetchone()[0], 2)

    def test_the_index_is_not_in_the_schema_script(self):
        """Where it was, and why that broke every store but mine."""
        self.assertNotIn("CREATE UNIQUE INDEX IF NOT EXISTS gaps_once", db.SCHEMA)


class NiCommitteeRegisterTests(unittest.TestCase):
    """The NI committee register, added 2026-08-29.

    Wales held 19 committees and Scotland harvests 6,965 committee
    contributions; Northern Ireland held none, so the store could not answer
    which NI committees exist. organisations.asmx had never been called.
    """

    FIXTURES = os.path.join(ROOT, "tests", "fixtures")

    def _fx(self, name):
        import json
        with open(os.path.join(self.FIXTURES, name), encoding="utf-8") as fh:
            return json.load(fh)

    def test_the_statutory_committees_are_the_ones_that_matter(self):
        from src.ingest import niassembly
        rows = niassembly.parse_committees(
            self._fx("ni_committees_statutory.json"), "Statutory")
        names = [n for _i, n, _a, _k in rows]
        self.assertEqual(len(rows), 9)
        for want in ("Committee for Health", "Committee for Education",
                     "Committee for Justice"):
            self.assertIn(want, names)

    def test_a_single_committee_is_not_collapsed_away(self):
        """The API returns a bare object rather than a list of one, which
        bites anything that indexes straight in."""
        from src.ingest import niassembly
        rows = niassembly.parse_committees(self._fx("ni_committees_one.json"),
                                           "Statutory")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][:3], ("10", "Committee for Health", "HEA"))

    def test_all_four_kinds_are_read(self):
        """A register that silently omits three of its four kinds is worse
        than no register."""
        from src.ingest import niassembly
        self.assertEqual(set(niassembly.COMMITTEE_KINDS),
                         {"Statutory", "Standing", "AdHoc", "Other"})

    def test_the_kind_is_stored_so_procedural_ones_can_be_told_apart(self):
        conn = db.init_db(db.connect(":memory:"))
        cols = {r[1] for r in conn.execute("PRAGMA table_info(ni_committees)")}
        self.assertIn("kind", cols)
        self.assertIn("abbreviation", cols)

    def test_the_weekly_runs_it(self):
        path = os.path.join(ROOT, ".github", "workflows", "ni-weekly.yml")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("tools/ni_committees.py", text)
        self.assertIn("committees", text.split("for f in pull")[1][:60])


class HolyroodCommitteeRegisterTests(unittest.TestCase):
    """Scotland harvested 6,965 committee contributions while holding no
    list of its own committees -- the exact mirror of Northern Ireland,
    which had the list and none of the contributions. Both are now
    registers, so all three nations answer the same question."""

    FIXTURES = os.path.join(ROOT, "tests", "fixtures")

    def _fx(self):
        import json
        with open(os.path.join(self.FIXTURES, "sp_committees.json"),
                  encoding="utf-8") as fh:
            return json.load(fh)

    def test_only_the_committees_still_sitting_are_kept(self):
        """/Committees returns all 169 the Parliament has ever had. A
        register listing 169 when 16 are sitting answers the wrong
        question."""
        from src.ingest import holyrood
        current = holyrood.parse_committees(self._fx())
        every = holyrood.parse_committees(self._fx(), current_only=False)
        self.assertLess(len(current), len(every))
        for _cid, _n, _s, _f, until in current:
            self.assertIsNone(until, "a closed committee is in the register")

    def test_the_history_is_still_reachable(self):
        from src.ingest import holyrood
        every = holyrood.parse_committees(self._fx(), current_only=False)
        self.assertTrue(any(u for _c, _n, _s, _f, u in every))

    def test_all_three_nations_have_a_register_table(self):
        conn = db.init_db(db.connect(":memory:"))
        for table in ("sd_committees", "sp_committees", "ni_committees"):
            cols = {r[1] for r in conn.execute(
                "PRAGMA table_info(%s)" % table)}
            self.assertIn("name", cols, table)
            self.assertIn("committee_id", cols, table)


class DerivedStateSurvivesADeployTests(unittest.TestCase):
    """A table a TOOL creates exists only where that tool has run.

    2026-08-29. tools/sp_score.py made sp_scored with CREATE TABLE IF NOT
    EXISTS. I ran it, wrote 386 rows, reported them -- and the next deploy
    pulled the CI store, which had never heard of the table, and published
    that back over the top. The rows were written and gone inside the hour.

    Two rules follow, and both are checked here: every table the pipeline
    depends on is created by the SCHEMA, and every tool that writes derived
    state is run by a workflow. State that only exists where a human ran
    something is not published state.
    """

    def test_the_scored_table_is_in_the_schema(self):
        conn = db.init_db(db.connect(":memory:"))
        self.assertTrue(conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' "
            "AND name='sp_scored'").fetchone())
        self.assertIn("sp_scored", db.TABLES)

    # Four tools created their own tables before this rule existed. They have
    # not been bitten because each is created in the same JOB that reads it --
    # the fragility is real but latent, and rewriting them was not part of
    # what was asked. They are named so a FIFTH cannot appear quietly.
    LEGACY_SELF_CREATORS = {"load_looker_campaigns.py",
                            "log_campaign_performance.py",
                            "make_briefs.py"}
    # Not a self-creator: it rebuilds tables that already exist, from their
    # own stored CREATE TABLE, and leaves no new table behind (12 October 2026).
    REBUILDERS = {"store_compact.py",
                  # Exports the store into shard files and rebuilds it from
                  # them, each table from its own stored CREATE TABLE; no
                  # table exists after that did not exist before (11 November 2026).
                  "store_shards.py"}
    # Writes to another database, never the store: the MCP connector's
    # Postgres copy in schema `pm` (#375; 23 October 2026: Chris, "Fix them
    # here and now"). Its tables are Postgres's, not db.TABLES'.
    OUTSIDE_THE_STORE = {"mcp_sync.py"}

    def test_no_new_tool_creates_its_own_table(self):
        """The schema is the single source. A tool that creates a table
        hides it from every machine that has not run that tool -- which is
        how 386 scored votes were written, reported and lost in an hour."""
        import glob
        import re
        offenders = []
        for path in glob.glob(os.path.join(ROOT, "tools", "*.py")):
            name = os.path.basename(path)
            if name in self.LEGACY_SELF_CREATORS or name in self.REBUILDERS \
                    or name in self.OUTSIDE_THE_STORE:
                continue
            with open(path, encoding="utf-8") as fh:
                src = fh.read()
            if re.search(r"CREATE TABLE", src, re.I):
                offenders.append(name)
        self.assertEqual(offenders, [],
                         "these create tables outside the schema: {0}".format(offenders))

    def test_every_derived_state_tool_is_run_by_a_workflow(self):
        import glob
        wf = ""
        for path in glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml")):
            with open(path, encoding="utf-8") as fh:
                wf += fh.read()
        for tool in ("sp_score.py", "pull_devolved_profiles.py",
                     "ni_committees.py", "backfill_pq_links.py"):
            self.assertIn(tool, wf,
                          "{0} writes state no workflow ever produces".format(tool))


class EuSchemaOwnsTheJudgeColumnsTests(unittest.TestCase):
    def test_every_triaged_eu_table_has_the_columns_from_init(self):
        import sqlite3
        conn = sqlite3.connect(":memory:")
        db.init_db(conn)
        for table in db.EU_TRIAGED:
            cols = {r[1] for r in conn.execute("PRAGMA table_info({0})".format(table))}
            self.assertTrue({"triage_score", "why_it_matters"} <= cols, table)
        cols = {r[1] for r in conn.execute("PRAGMA table_info(eu_divisions)")}
        self.assertIn("inherited_from", cols)

    def test_the_schema_list_matches_the_judge_map(self):
        import importlib.util, os
        spec = importlib.util.spec_from_file_location("eu_triage", os.path.join(ROOT, "tools", "eu_triage.py"))
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        self.assertEqual(set(db.EU_TRIAGED), set(mod.SOURCES))
