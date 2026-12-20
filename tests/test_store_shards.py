"""The store published as country shards (tools/store_shards.py, and the
shard form of tools/db_state.py). Measured on the real store on 11 November
2026: 47 shards, export 29 s, rebuild 29 s, the rebuilt store the same row
for row, and two exports byte-identical."""

import json
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.environ.setdefault("DB_STATE_MIRROR", "off")

import db_state
import merge_sidecar
import store_shards as ss


def make_store(path):
    """A small store with every shape the real one has."""
    conn = sqlite3.connect(path)
    conn.executescript("""
        CREATE TABLE bills (bill_id INTEGER PRIMARY KEY, title TEXT);
        CREATE TABLE items (ref TEXT, body TEXT);
        CREATE INDEX items_ref ON items (ref);
        CREATE TABLE stance (ref TEXT PRIMARY KEY, stance INTEGER) WITHOUT ROWID;
        CREATE TABLE amendment_text (cc TEXT, ref TEXT, body TEXT, UNIQUE (cc, ref));
        CREATE INDEX amendment_text_ref ON amendment_text (ref);
        CREATE TABLE it_votes (id INTEGER PRIMARY KEY AUTOINCREMENT, member TEXT, vote TEXT);
        CREATE INDEX it_votes_member ON it_votes (member);
        CREATE TABLE cgo_campaigns (id INTEGER PRIMARY KEY, name TEXT);
        CREATE TABLE ca_speeches (id TEXT PRIMARY KEY, body TEXT);
        CREATE TABLE sp_votes (id INTEGER, member TEXT);
        CREATE TABLE source_runs (source TEXT PRIMARY KEY, last_run TEXT, run_id TEXT);
        PRAGMA user_version = 7;
    """)
    conn.executemany("INSERT INTO bills VALUES (?, ?)", [(i, "Bill %d" % i) for i in range(1, 50)])
    conn.executemany("INSERT INTO items VALUES (?, ?)", [("r%d" % i, "x" * i) for i in range(200)])
    conn.execute("DELETE FROM items WHERE rowid % 7 = 0")            # rowid gaps
    conn.executemany("INSERT INTO stance VALUES (?, ?)", [("s%03d" % i, i % 5 - 2) for i in range(80)])
    rows = [(cc, "a%d" % i, "text %s %d" % (cc, i))
            for cc in ("it", "fr", "uk", "zz", None) for i in range(30)]
    conn.executemany("INSERT INTO amendment_text VALUES (?, ?, ?)", rows)
    conn.executemany("INSERT INTO it_votes (member, vote) VALUES (?, ?)",
                     [("m%d" % (i % 9), "aye") for i in range(60)])
    conn.execute("DELETE FROM it_votes WHERE id > 55")               # the sequence runs ahead
    conn.executemany("INSERT INTO cgo_campaigns VALUES (?, ?)", [(1, "a"), (2, "b")])
    conn.executemany("INSERT INTO ca_speeches VALUES (?, ?)", [("c%d" % i, "s") for i in range(10)])
    conn.executemany("INSERT INTO sp_votes VALUES (?, ?)", [(i, "msp") for i in range(10)])
    conn.execute("INSERT INTO source_runs VALUES ('Sunday pull', '2026-11-09', NULL)")
    conn.commit()
    conn.close()


def sha(path):
    return ss.sha256(path)


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.db = os.path.join(self.dir, "parl-monitor.db")
        make_store(self.db)

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def p(self, *parts):
        return os.path.join(self.dir, *parts)


class ClassificationTests(unittest.TestCase):
    def test_tables_go_to_their_country_or_group(self):
        self.assertEqual(ss.table_shard("it_votes"), "it")
        self.assertEqual(ss.table_shard("ca_speeches"), "ca")
        self.assertEqual(ss.table_shard("uss_bills"), "uss")
        self.assertEqual(ss.table_shard("sp_votes"), "uk")
        self.assertEqual(ss.table_shard("upr_recommendations"), "un")
        self.assertEqual(ss.table_shard("source_runs"), "runs")

    def test_the_uk_campaign_tables_and_unprefixed_tables_are_core(self):
        for name in ("cgo_campaigns", "cgo_member_state", "bills", "stance", "member_interest",
                     "gov_docs"):
            self.assertEqual(ss.table_shard(name), ss.CORE, name)

    def test_cc_values(self):
        self.assertEqual(ss.cc_shard("fr"), "fr")
        self.assertEqual(ss.cc_shard("uk"), "uk")
        self.assertEqual(ss.cc_shard(None), ss.CORE)
        self.assertEqual(ss.cc_shard("chc"), ss.CORE)


class ExportRebuildTests(Base):
    def test_rebuild_gives_back_the_same_store(self):
        paths = ss.export(self.db, self.p("out"))
        self.assertIn("it", paths)
        self.assertIn("runs", paths)
        ss.rebuild(paths, self.p("rebuilt.db"))
        self.assertTrue(ss.same_content(self.db, self.p("rebuilt.db")))
        self.assertEqual(ss.table_rows(self.db), ss.table_rows(self.p("rebuilt.db")))

    def test_rowids_sequences_and_user_version_survive(self):
        ss.rebuild(ss.export(self.db, self.p("out")), self.p("rebuilt.db"))
        a, b = sqlite3.connect(self.db), sqlite3.connect(self.p("rebuilt.db"))
        self.assertEqual(a.execute("SELECT rowid, ref FROM items ORDER BY rowid").fetchall(),
                         b.execute("SELECT rowid, ref FROM items ORDER BY rowid").fetchall())
        self.assertEqual(a.execute("SELECT rowid, cc, ref FROM amendment_text ORDER BY rowid").fetchall(),
                         b.execute("SELECT rowid, cc, ref FROM amendment_text ORDER BY rowid").fetchall())
        self.assertEqual(b.execute("SELECT seq FROM sqlite_sequence WHERE name='it_votes'").fetchone(),
                         (60,))
        self.assertEqual(b.execute("PRAGMA user_version").fetchone(), (7,))
        b.execute("INSERT INTO it_votes (member, vote) VALUES ('new', 'no')")
        self.assertEqual(b.execute("SELECT max(id) FROM it_votes").fetchone(), (61,),
                         "AUTOINCREMENT carries on past the deleted rows")
        names = {r[0] for r in b.execute("SELECT name FROM sqlite_master WHERE type='index' "
                                         "AND sql IS NOT NULL")}
        self.assertEqual(names, {"items_ref", "amendment_text_ref", "it_votes_member"})

    def test_a_shared_cc_table_is_split_by_row(self):
        paths = ss.export(self.db, self.p("out"))
        counts = {s: ss.table_rows(p).get("amendment_text") for s, p in paths.items()}
        self.assertEqual(counts["it"], 30)
        self.assertEqual(counts["fr"], 30)
        self.assertEqual(counts["uk"], 30)
        self.assertEqual(counts[ss.CORE], 60, "zz and NULL rows stay in core")

    def test_two_exports_are_byte_identical(self):
        one = ss.export(self.db, self.p("one"))
        two = ss.export(self.db, self.p("two"))
        self.assertEqual({s: sha(p) for s, p in one.items()}, {s: sha(p) for s, p in two.items()})

    def test_side_by_side_export_matches_one_at_a_time(self):
        old = ss.EXPORT_WORKERS
        self.addCleanup(setattr, ss, "EXPORT_WORKERS", old)
        ss.EXPORT_WORKERS = 1
        one = ss.export(self.db, self.p("one"))
        ss.EXPORT_WORKERS = 4
        many = ss.export(self.db, self.p("many"))
        self.assertGreater(len(one), 1)
        self.assertEqual({s: sha(p) for s, p in one.items()}, {s: sha(p) for s, p in many.items()})

    def test_a_change_to_one_country_changes_only_its_shard(self):
        before = ss.describe(ss.export(self.db, self.p("one")))
        conn = sqlite3.connect(self.db)
        conn.execute("INSERT INTO amendment_text VALUES ('fr', 'new', 'new')")
        conn.execute("INSERT OR REPLACE INTO source_runs VALUES ('fr weekly', '2026-11-11', NULL)")
        conn.commit()
        conn.close()
        after = ss.describe(ss.export(self.db, self.p("two")), before)
        self.assertEqual(ss.changed(after, before), ["fr", "runs"])
        self.assertNotEqual(ss.manifest_id(after), ss.manifest_id(before))
        self.assertEqual(after["it"], before["it"])

    def test_views_and_triggers_round_trip(self):
        """The interned vote tables (src/vote_intern.py): a view, its two
        tables and its triggers all go to the country's shard and come back
        from it, and the view still takes writes after a rebuild."""
        from src import vote_intern as vi
        spec = vi.Spec("fr_votes", [("division_key", True), ("member_key", True),
                                    ("position", True), ("grp", True)],
                       pk=["division_key", "member_key"],
                       indexes={"fr_votes_member": ["member_key"]})
        conn = sqlite3.connect(self.db)
        vi.ensure(conn, spec)
        conn.executemany("INSERT INTO fr_votes VALUES (?, ?, ?, ?)",
                         [("d%d" % (i % 4), "m%d" % i, "aye" if i % 2 else "no", "RN")
                          for i in range(20)])
        conn.execute("CREATE VIEW core_view AS SELECT bill_id FROM bills")
        conn.commit()
        conn.close()
        paths = ss.export(self.db, self.p("out"))
        fr = sqlite3.connect(paths["fr"])
        names = {r[0] for r in fr.execute("SELECT name FROM sqlite_master")}
        fr.close()
        self.assertTrue({"fr_votes", "fr_votes_n", "fr_vote_keys", "fr_votes_ins",
                         "fr_votes_del", "fr_votes_member"} <= names)
        core = sqlite3.connect(paths[ss.CORE])
        self.assertEqual(core.execute("SELECT COUNT(*) FROM core_view").fetchone()[0], 49)
        core.close()
        ss.rebuild(paths, self.p("back.db"))
        self.assertTrue(ss.same_content(self.db, self.p("back.db")))
        back = sqlite3.connect(self.p("back.db"))
        back.execute("INSERT INTO fr_votes VALUES ('d9', 'm1', 'abstain', 'LFI')")
        self.assertEqual(back.execute("SELECT position, grp FROM fr_votes WHERE division_key='d9'")
                         .fetchall(), [("abstain", "LFI")])
        back.close()
        self.assertEqual(ss.describe(ss.export(self.db, self.p("again"))),
                         ss.describe(paths))

    def test_compression_is_deterministic(self):
        a = ss.compress(self.db, self.p("a.gz"))
        b = ss.compress(self.db, self.p("b.gz"))
        self.assertEqual(a, b)
        self.assertEqual(ss.decompress(self.p("a.gz"), self.p("back.db")), sha(self.db))

    def test_same_content_sees_a_changed_row(self):
        shutil.copy(self.db, self.p("copy.db"))
        conn = sqlite3.connect(self.p("copy.db"))
        conn.execute("UPDATE stance SET stance = 2 WHERE ref = 's001'")
        conn.commit()
        conn.close()
        self.assertFalse(ss.same_content(self.db, self.p("copy.db")))


class FakeRelease:
    """The release, as a folder: uploads land in it, downloads come from it."""

    def __init__(self, root):
        self.root = root
        os.makedirs(root, exist_ok=True)
        self.uploads, self.deleted = [], []

    def records(self, tok=None):
        return [{"name": n, "id": i, "state": "uploaded",
                 "size": os.path.getsize(os.path.join(self.root, n)),
                 "digest": ss.sha256(os.path.join(self.root, n))}
                for i, n in enumerate(sorted(os.listdir(self.root)))]

    def assets(self, tok=None):
        return [(r["name"], r["id"]) for r in self.records()]

    def by_name(self):
        return {r["name"]: dict(r, url="x") for r in self.records()}

    def upload(self, path, name, tok, content_type=None):
        shutil.copy(path, os.path.join(self.root, name))
        self.uploads.append(name)

    def delete(self, name, tok=None):
        target = os.path.join(self.root, name)
        if os.path.exists(target):
            os.remove(target)
            self.deleted.append(name)

    def fetch(self, asset, dest, tok):
        shutil.copy(os.path.join(self.root, asset["name"]), dest)
        return True

    def swap(self, upload, api_tok=None, log=print, asset=None, prev=None, verify=None,
             held=None, ours=None):
        upload()
        return verify() is not False


class ShardPublishTests(Base):
    def setUp(self):
        super().setUp()
        self.rel = FakeRelease(self.p("release"))
        self.paths = {"DB": self.db, "SIDECAR": self.db + ".json",
                      "PULLED": self.p(".store-pulled")}

    def push(self, env="1"):
        rel = self.rel
        with mock.patch.multiple(db_state, have_gh=lambda: False, token=lambda: "t",
                                 check_lineage=lambda: True, stamp_heartbeat=lambda: None,
                                 vacuum_store=lambda *a, **k: True,
                                 _asset_records=rel.records, _assets=rel.assets,
                                 _upload_file=rel.upload, _delete_asset=rel.delete,
                                 swap_in_asset=rel.swap, **self.paths), \
             mock.patch.dict(os.environ, {"DB_STATE_SHARDS": env}), \
             mock.patch.object(db_state.sys, "argv", ["db_state.py", "--push"]), \
             mock.patch("builtins.print"):
            return db_state.push()

    def pull_into(self, other_db):
        rel = self.rel
        pulled = other_db + ".pulled"
        side = db_state.read_sidecar(self.paths["SIDECAR"])
        with mock.patch.multiple(db_state, have_gh=lambda: False, _fetch_asset=rel.fetch):
            rc = db_state.pull_shards(side, "t", db=other_db, pulled=pulled, log=lambda *a: None,
                                      assets=rel.by_name())
        return rc, side, pulled

    def test_first_push_uploads_every_shard_then_the_manifest(self):
        self.assertEqual(self.push(), 0)
        side = db_state.read_sidecar(self.paths["SIDECAR"])
        self.assertEqual(side["form"], "shards")
        self.assertEqual(side["sha256"], ss.manifest_id(side["shards"]))
        self.assertEqual(side["store_sha"], sha(self.db))
        self.assertEqual(self.rel.uploads[-1], db_state.MANIFEST_ASSET)
        self.assertEqual(sorted(self.rel.uploads[:-1]),
                         sorted(m["asset"] for m in side["shards"].values()))
        held = open(self.paths["PULLED"]).read().split()
        self.assertEqual(held, [side["manifest_sha256"], side["sha256"]])
        self.assertEqual(db_state.read_local(self.db), {side["sha256"]: sha(self.db)})
        self.assertFalse(os.path.exists(self.db + ".shards"))

    def test_second_push_uploads_only_what_changed_and_prunes(self):
        self.push()
        first = db_state.read_sidecar(self.paths["SIDECAR"])
        conn = sqlite3.connect(self.db)
        conn.execute("INSERT INTO it_votes (member, vote) VALUES ('z', 'no')")
        conn.commit()
        conn.close()
        self.rel.uploads.clear()
        self.assertEqual(self.push(), 0)
        side = db_state.read_sidecar(self.paths["SIDECAR"])
        self.assertEqual(self.rel.uploads, [side["shards"]["it"]["asset"], db_state.MANIFEST_ASSET])
        self.assertEqual(self.rel.deleted, [], "the previous publish's shards stay one round")
        conn = sqlite3.connect(self.db)
        conn.execute("INSERT INTO it_votes (member, vote) VALUES ('y', 'no')")
        conn.commit()
        conn.close()
        self.push()
        self.assertEqual(self.rel.deleted, [first["shards"]["it"]["asset"]])

    def test_an_unchanged_store_uploads_only_the_manifest(self):
        self.push()
        self.rel.uploads.clear()
        self.push()
        self.assertEqual(self.rel.uploads, [db_state.MANIFEST_ASSET])

    def test_the_form_sticks_until_switched_back(self):
        self.push("1")
        side = db_state.read_sidecar(self.paths["SIDECAR"])
        self.assertTrue(db_state.shards_wanted(side, environ={}))
        self.assertFalse(db_state.shards_wanted(side, environ={"DB_STATE_SHARDS": "0"}))
        self.assertFalse(db_state.shards_wanted({"sha256": "x"}, environ={}))

    def test_pull_rebuilds_and_records_the_store(self):
        self.push()
        other = self.p("other.db")
        rc, side, pulled = self.pull_into(other)
        self.assertEqual(rc, 0)
        self.assertTrue(ss.same_content(self.db, other))
        self.assertEqual(open(pulled).read().split(), [side["manifest_sha256"], side["sha256"]])
        self.assertEqual(db_state.read_local(other)[side["sha256"]], sha(other))
        self.assertFalse(os.path.exists(other + ".shards-in"))
        self.assertTrue(db_state.already_current(db=other, sidecar=self.paths["SIDECAR"],
                                                 pulled=pulled, log=lambda *a: None))

    def test_second_pull_downloads_only_the_changed_shards(self):
        """13 November 2026: the shards of the last pull stay in a cache."""
        self.push()
        other = self.p("other.db")
        fetched = []
        rel = self.rel

        def counting(asset, dest, tok):
            fetched.append(asset["name"])
            return rel.fetch(asset, dest, tok)

        def pull():
            side = db_state.read_sidecar(self.paths["SIDECAR"])
            with mock.patch.multiple(db_state, have_gh=lambda: False, _fetch_asset=counting):
                return db_state.pull_shards(side, "t", db=other, pulled=other + ".pulled",
                                            log=lambda *a: None, assets=rel.by_name()), side
        rc, first = pull()
        self.assertEqual(rc, 0)
        self.assertEqual(len(fetched), len(first["shards"]))
        conn = sqlite3.connect(self.db)
        conn.execute("INSERT INTO it_votes (member, vote) VALUES ('z', 'no')")
        conn.commit()
        conn.close()
        self.push()
        fetched.clear()
        rc, side = pull()
        self.assertEqual(rc, 0)
        self.assertEqual(fetched, [side["shards"]["it"]["asset"]])
        self.assertTrue(ss.same_content(self.db, other))
        cache = db_state.shard_cache_dir(other)
        self.assertEqual(sorted(os.listdir(cache)),
                         sorted(m["asset"] for m in side["shards"].values()))

    def save_push(self, names):
        tables = self.p("save-tables.json")
        with open(tables, "w") as h:
            json.dump(names, h)
        exported = []
        real = ss.export

        def spy(db, out, log=None, only=None):
            got = real(db, out, log=log, only=only)
            exported.append(sorted(got))
            return got
        with mock.patch.dict(os.environ, {"SAVE_TABLES": tables}), \
                mock.patch.object(ss, "export", spy):
            rc = self.push()
        return rc, exported

    def test_a_save_exports_only_the_shards_it_touched(self):
        """14 November 2026: a save re-exported all 48 shards for one
        country's change."""
        self.push()
        conn = sqlite3.connect(self.db)
        conn.execute("INSERT INTO it_votes (member, vote) VALUES ('z', 'no')")
        conn.commit()
        conn.close()
        self.rel.uploads.clear()
        rc, exported = self.save_push(["it_votes", "_delta_applied"])
        self.assertEqual(rc, 0)
        self.assertEqual(exported, [["it", "runs"]])
        side = db_state.read_sidecar(self.paths["SIDECAR"])
        self.assertEqual(self.rel.uploads, [side["shards"]["it"]["asset"], db_state.MANIFEST_ASSET])
        other = self.p("other.db")
        rc, side, _pulled = self.pull_into(other)
        self.assertEqual(rc, 0)
        self.assertTrue(ss.same_content(self.db, other))

    def test_a_split_table_touches_every_shard_it_spans(self):
        self.push()
        layout = ss.shard_tables(self.db)
        got = ss.touched_shards(layout, ["amendment_text"])
        self.assertEqual(got, {"it", "fr", "uk", "core", "runs"})
        self.assertEqual(ss.touched_shards(layout, ["xx_view_only"]), {"core", "runs"})

    def test_one_countrys_rows_of_a_split_table_touch_its_shard_alone(self):
        self.push()
        layout = ss.shard_tables(self.db)
        self.assertEqual(ss.touched_shards(layout, ["amendment_text#it"]), {"it", "runs"})
        self.assertEqual(ss.touched_shards(layout, ["amendment_text#"]), {"core", "runs"})
        self.assertEqual(ss.touched_shards(layout, ["amendment_text#zz"]), {"core", "runs"})
        self.assertEqual(ss.touched_shards(layout, ["amendment_text#it", "amendment_text"]),
                         {"it", "fr", "uk", "core", "runs"})

    def test_a_save_of_one_countrys_rows_exports_its_shard_and_loses_nothing(self):
        """11 December 2026: the Netherlands' amendment texts re-exported 21
        countries' shards."""
        self.push()
        conn = sqlite3.connect(self.db)
        conn.execute("INSERT INTO amendment_text VALUES ('it', 'a new one', 'text')")
        conn.commit()
        conn.close()
        rc, exported = self.save_push(["amendment_text#it", "_delta_applied"])
        self.assertEqual(rc, 0)
        self.assertEqual(exported, [["it", "runs"]])
        other = self.p("other.db")
        rc, _side, _pulled = self.pull_into(other)
        self.assertEqual(rc, 0)
        self.assertTrue(ss.same_content(self.db, other))

    def test_an_untouched_shard_that_changed_means_a_full_export(self):
        self.push()
        conn = sqlite3.connect(self.db)
        conn.execute("INSERT INTO bills VALUES (999, 'not from the merge')")
        conn.execute("INSERT INTO it_votes (member, vote) VALUES ('z', 'no')")
        conn.commit()
        conn.close()
        rc, exported = self.save_push(["it_votes"])
        self.assertEqual(rc, 0)
        self.assertEqual(len(exported), 2)
        self.assertIn("core", exported[1])
        other = self.p("other.db")
        rc, _side, _pulled = self.pull_into(other)
        self.assertEqual(rc, 0)
        self.assertTrue(ss.same_content(self.db, other))

    def test_a_store_not_pulled_as_the_published_one_exports_all(self):
        self.push()
        with open(self.paths["PULLED"], "a") as h:
            h.write("something-else\n")
        rc, exported = self.save_push(["it_votes"])
        self.assertEqual(rc, 0)
        self.assertEqual(len(exported), 1)
        self.assertIn("core", exported[0])

    def test_a_pull_whose_counts_disagree_leaves_the_store_alone(self):
        self.push()
        side = db_state.read_sidecar(self.paths["SIDECAR"])
        side["tables"]["bills"] += 1
        json.dump(side, open(self.paths["SIDECAR"], "w"))
        other = self.p("other.db")
        open(other, "w").write("old store")
        rc, _side, _pulled = self.pull_into(other)
        self.assertEqual(rc, 1)
        self.assertEqual(open(other).read(), "old store")

    def test_a_corrupt_shard_is_refused(self):
        self.push()
        side = db_state.read_sidecar(self.paths["SIDECAR"])
        with open(os.path.join(self.rel.root, side["shards"]["core"]["asset"]), "ab") as fh:
            fh.write(b"junk")
        other = self.p("other.db")
        open(other, "w").write("old store")
        rc, _side, _pulled = self.pull_into(other)
        self.assertEqual(rc, 1)
        self.assertEqual(open(other).read(), "old store")

    def test_a_missing_shard_asks_for_a_git_pull(self):
        self.push()
        side = db_state.read_sidecar(self.paths["SIDECAR"])
        os.remove(os.path.join(self.rel.root, side["shards"]["it"]["asset"]))
        lines = []
        with mock.patch.multiple(db_state, have_gh=lambda: False):
            rc = db_state.pull_shards(side, "t", db=self.p("x.db"), pulled=self.p("x.pulled"),
                                      log=lines.append, assets=self.rel.by_name())
        self.assertEqual(rc, 1)
        self.assertIn("git pull", lines[-1])

    def test_the_mirror_checks_the_publishers_file_in_shard_form(self):
        self.push()
        side = db_state.read_sidecar(self.paths["SIDECAR"])
        other = self.p("m.db")
        mirror = self.db

        def run(cmd, **kw):
            if cmd[0] == "rsync":
                shutil.copy(mirror, cmd[-1])
            return mock.Mock(returncode=0, stderr="")
        ok = db_state.pull_from_mirror("mini:x", db=other, sidecar=self.paths["SIDECAR"],
                                       pulled=self.p("m.pulled"), log=lambda *a: None, run=run)
        self.assertTrue(ok)
        self.assertEqual(open(self.p("m.pulled")).read().split()[-1], side["sha256"])
        self.assertEqual(db_state.read_local(other)[side["sha256"]], side["store_sha"])


class ReviewFindingTests(ShardPublishTests):
    """Findings from the review of PR #604."""

    def test_a_heartbeat_row_added_at_push_does_not_fail_the_next_pull(self):
        def beat():
            conn = sqlite3.connect(self.db)
            conn.execute("INSERT OR REPLACE INTO source_runs VALUES ('a new job', '2026-11-12', NULL)")
            conn.commit()
            conn.close()
        rel = self.rel
        with mock.patch.multiple(db_state, have_gh=lambda: False, token=lambda: "t",
                                 check_lineage=lambda: True, stamp_heartbeat=beat,
                                 vacuum_store=lambda *a, **k: True,
                                 _asset_records=rel.records, _assets=rel.assets,
                                 _upload_file=rel.upload, _delete_asset=rel.delete,
                                 swap_in_asset=rel.swap, **self.paths), \
             mock.patch.dict(os.environ, {"DB_STATE_SHARDS": "1"}), \
             mock.patch.object(db_state.sys, "argv", ["db_state.py", "--push"]), \
             mock.patch("builtins.print"):
            self.assertEqual(db_state.push(), 0)
        self.assertEqual(db_state.read_sidecar(self.paths["SIDECAR"])["tables"]["source_runs"], 2)
        self.assertEqual(self.pull_into(self.p("other.db"))[0], 0)

    def test_a_mirror_pull_holds_the_manifest_sha(self):
        self.push()
        side = db_state.read_sidecar(self.paths["SIDECAR"])

        def run(cmd, **kw):
            if cmd[0] == "rsync":
                shutil.copy(self.db, cmd[-1])
            return mock.Mock(returncode=0, stderr="")
        db_state.pull_from_mirror("mini:x", db=self.p("m.db"), sidecar=self.paths["SIDECAR"],
                                  pulled=self.p("m.pulled"), log=lambda *a: None, run=run)
        held = open(self.p("m.pulled")).read().split()
        self.assertEqual(held, [side["manifest_sha256"], side["sha256"]])
        with mock.patch("builtins.print"):
            self.assertTrue(db_state.live_asset_is_ours(
                held, [{"name": db_state.MANIFEST_ASSET, "digest": side["manifest_sha256"]}]))

    def test_an_unchanged_republish_is_recorded_by_a_current_copy(self):
        self.push()
        os.makedirs(self.p("reader"))
        other = self.p("reader", "other.db")          # its own folder: its own .store-local.json
        _rc, first, pulled = self.pull_into(other)
        import time
        time.sleep(1.1)                               # a manifest records its second
        self.push()                                   # nothing changed: same id, new manifest
        side = db_state.read_sidecar(self.paths["SIDECAR"])
        self.assertEqual(side["sha256"], first["sha256"])
        self.assertNotEqual(side["manifest_sha256"], first["manifest_sha256"])
        self.assertTrue(db_state.already_current(db=other, sidecar=self.paths["SIDECAR"],
                                                 pulled=pulled, log=lambda *a: None))
        held = open(pulled).read().split()
        self.assertEqual(held[-2:], [side["manifest_sha256"], side["sha256"]])
        with mock.patch("builtins.print"):
            self.assertTrue(db_state.live_asset_is_ours(
                held, [{"name": db_state.MANIFEST_ASSET, "digest": side["manifest_sha256"]}]))

    def test_gh_uploads_under_the_asset_name_not_the_file_name(self):
        path = self.p("core.db.gz")
        open(path, "wb").write(b"x")
        seen = []

        def run(cmd, **kw):
            seen.append(os.path.basename(cmd[4]))
            self.assertTrue(os.path.exists(cmd[4]))
            return mock.Mock(returncode=0, stderr="")
        with mock.patch.object(db_state, "have_gh", lambda: True), \
             mock.patch.object(db_state.subprocess, "run", run):
            db_state._upload_file(path, "store-core-abc.db.gz", None)
        self.assertEqual(seen, ["store-core-abc.db.gz"])
        self.assertFalse(os.path.exists(self.p("upload", "store-core-abc.db.gz")))
        self.assertTrue(os.path.exists(path))

    def test_paths_with_uri_characters_export_and_rebuild(self):
        odd = self.p("a#b?c d")
        os.makedirs(odd)
        db = os.path.join(odd, "store.db")
        shutil.copy(self.db, db)
        paths = ss.export(db, os.path.join(odd, "out"))
        ss.rebuild(paths, os.path.join(odd, "re.db"))
        self.assertTrue(ss.same_content(db, os.path.join(odd, "re.db")))


class ShardAwareGuardTests(unittest.TestCase):
    def test_a_manifest_part_way_through_refuses_a_push(self):
        with mock.patch("builtins.print"):
            self.assertFalse(db_state.live_asset_is_ours(
                ["a"], [{"name": db_state.MANIFEST_PREV, "digest": "a"}]))

    def test_the_newer_of_manifest_and_gz_is_live(self):
        assets = [{"name": db_state.GZ_ASSET, "digest": "g", "created_at": "2026-11-01T00:00:00Z"},
                  {"name": db_state.MANIFEST_ASSET, "digest": "m", "created_at": "2026-11-12T00:00:00Z"}]
        self.assertEqual(db_state.live_store(assets)["digest"], "m")
        self.assertEqual(merge_sidecar.live_digest(
            [dict(a, digest="sha256:" + a["digest"]) for a in assets]), "m")

    def test_the_merge_driver_knows_a_shard_sidecar(self):
        self.assertTrue(merge_sidecar.names({"sha256": "id", "manifest_sha256": "m"}, "m"))


if __name__ == "__main__":
    unittest.main()
