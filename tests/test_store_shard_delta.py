"""Delta shards (tools/store_shards.py, 19 December 2026): a changed shard
published as its base plus one delta must rebuild to exactly the new shard."""

import os
import shutil
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)

import store_shards as ss  # noqa: E402
from tests.test_store_shards import make_store  # noqa: E402


class DeltaTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.db = os.path.join(self.dir, "parl-monitor.db")
        make_store(self.db)
        self.base = ss.export(self.db, self.p("base"))

    def p(self, *parts):
        return os.path.join(self.dir, *parts)

    def change(self, sql, params=()):
        conn = sqlite3.connect(self.db)
        conn.execute(sql, params)
        conn.commit()
        conn.close()

    def roundtrip(self, shard):
        new = ss.export(self.db, self.p("new"), only={shard})[shard]
        delta = self.p(shard + ".delta.db")
        self.assertTrue(ss.make_delta(self.base[shard], new, delta))
        self.assertTrue(ss.prove_delta(shard, self.base[shard], delta, ss.sha256(new),
                                       self.dir))
        copy = self.p(shard + ".copy.db")
        shutil.copyfile(self.base[shard], copy)
        ss.apply_delta(copy, delta)
        self.assertTrue(ss.same_content(copy, new))
        return delta

    def test_inserts_updates_and_deletes_come_back(self):
        self.change("INSERT INTO it_votes (member, vote) VALUES ('m99', 'no')")
        self.change("UPDATE it_votes SET vote='no' WHERE id=3")
        self.change("DELETE FROM it_votes WHERE id=4")
        self.roundtrip("it")

    def test_a_cc_split_table_and_rowid_tables_in_core(self):
        self.change("INSERT INTO amendment_text VALUES ('zz', 'new', 'body')")
        self.change("UPDATE items SET body='changed' WHERE rowid=5")
        self.change("UPDATE bills SET title=NULL WHERE bill_id=2")
        self.roundtrip(ss.CORE)

    def test_a_delta_is_small(self):
        self.change("UPDATE it_votes SET vote='no' WHERE id=3")
        delta = self.roundtrip("it")
        conn = sqlite3.connect(delta)
        n = conn.execute("SELECT ins FROM _delta_tables").fetchall()
        rows = conn.execute("SELECT COUNT(*) FROM " + n[0][0]).fetchone()[0]
        conn.close()
        self.assertEqual(rows, 1)

    def test_a_schema_change_is_refused(self):
        self.change("CREATE INDEX it_votes_vote ON it_votes (vote)")
        new = ss.export(self.db, self.p("new"), only={"it"})["it"]
        self.assertFalse(ss.make_delta(self.base["it"], new, self.p("d.db")))

    def test_a_changed_without_rowid_table_goes_by_its_key(self):
        self.change("UPDATE stance SET stance=9 WHERE ref='s001'")
        self.change("DELETE FROM stance WHERE ref='s002'")
        self.change("INSERT INTO stance VALUES ('t1', 1)")
        self.roundtrip(ss.CORE)

    def test_triggers_do_not_fire_while_a_delta_goes_in(self):
        from src import vote_intern as vi
        spec = vi.Spec("fr_votes", [("division_key", True), ("member_key", True),
                                    ("position", True), ("grp", True)],
                       pk=["division_key", "member_key"])
        conn = sqlite3.connect(self.db)
        vi.ensure(conn, spec)
        conn.executemany("INSERT INTO fr_votes VALUES (?, ?, ?, ?)",
                         [("d%d" % (i % 4), "m%d" % i, "aye", "RN") for i in range(20)])
        conn.commit()
        conn.close()
        self.base = ss.export(self.db, self.p("base2"))
        self.change("INSERT INTO fr_votes VALUES ('d9', 'm1', 'no', 'LFI')")
        self.roundtrip("fr")

    def test_a_wrong_proof_fails(self):
        self.change("UPDATE it_votes SET vote='no' WHERE id=3")
        new = ss.export(self.db, self.p("new"), only={"it"})["it"]
        delta = self.p("d.db")
        self.assertTrue(ss.make_delta(self.base["it"], new, delta))
        self.assertFalse(ss.prove_delta("it", self.base["it"], delta, "0" * 64, self.dir))


if __name__ == "__main__":
    unittest.main()


from unittest import mock  # noqa: E402

import db_state  # noqa: E402
from tests.test_store_shards import Base, ShardPublishTests  # noqa: E402


class DeltaPublishTests(Base):
    """A push sends a changed shard as one delta against its base; a pull
    rebuilds the same store from base + delta."""

    _base_push = ShardPublishTests.push
    pull_into = ShardPublishTests.pull_into

    def setUp(self):
        Base.setUp(self)
        from tests.test_store_shards import FakeRelease
        self.rel = FakeRelease(self.p("release"))
        self.paths = {"DB": self.db, "SIDECAR": self.db + ".json",
                      "PULLED": self.p(".store-pulled")}
        for name, value in (("DELTA_MIN_BASE", 0), ("DELTA_MAX_RATIO", 10.0)):
            patcher = mock.patch.object(ss, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.dbs = {}

    def push(self, env="1"):
        with mock.patch.object(db_state, "_release_by_name", lambda tok: self.rel.by_name()), \
             mock.patch.object(db_state, "_fetch_asset", self.rel.fetch):
            return self._base_push(env)

    def vote(self, member):
        conn = sqlite3.connect(self.db)
        conn.execute("INSERT INTO it_votes (member, vote) VALUES (?, 'no')", (member,))
        conn.commit()
        conn.close()

    def pull_elsewhere(self):
        os.makedirs(self.p("elsewhere"), exist_ok=True)
        other = self.p("elsewhere", "other.db")
        rc, side, _pulled = self.pull_into(other)
        return rc, other

    def test_a_changed_shard_goes_up_as_a_delta_and_pulls_back(self):
        self.assertEqual(self.push(), 0)
        first = db_state.read_sidecar(self.paths["SIDECAR"])["shards"]["it"]
        self.vote("z")
        self.rel.uploads.clear()
        self.assertEqual(self.push(), 0)
        it = db_state.read_sidecar(self.paths["SIDECAR"])["shards"]["it"]
        self.assertEqual(it["asset"], first["asset"], "the base stays")
        self.assertEqual(it["base_sha256"], first["sha256"])
        self.assertIn("-delta-", it["delta"]["asset"])
        self.assertIn(it["delta"]["asset"], self.rel.uploads)
        self.assertNotIn(first["asset"], self.rel.uploads)
        rc, other = self.pull_elsewhere()
        self.assertEqual(rc, 0)
        self.assertTrue(ss.same_content(self.db, other))

    def test_each_delta_is_made_from_the_base_and_old_ones_are_pruned(self):
        self.push()
        self.vote("a")
        self.push()
        d1 = db_state.read_sidecar(self.paths["SIDECAR"])["shards"]["it"]["delta"]["asset"]
        self.vote("b")
        self.push()
        self.vote("c")
        self.push()
        side = db_state.read_sidecar(self.paths["SIDECAR"])["shards"]["it"]
        self.assertIn(d1, self.rel.deleted)
        self.assertIn(side["asset"], os.listdir(self.rel.root))
        rc, other = self.pull_elsewhere()
        self.assertEqual(rc, 0)
        self.assertTrue(ss.same_content(self.db, other))

    def test_a_big_delta_makes_a_new_base(self):
        self.push()
        first = db_state.read_sidecar(self.paths["SIDECAR"])["shards"]["it"]
        self.vote("z")
        with mock.patch.object(ss, "DELTA_MAX_RATIO", 0.0):
            self.push()
        it = db_state.read_sidecar(self.paths["SIDECAR"])["shards"]["it"]
        self.assertNotEqual(it["asset"], first["asset"])
        self.assertNotIn("delta", it)

    def test_off_switch(self):
        self.push()
        self.vote("z")
        with mock.patch.dict(os.environ, {"SHARD_DELTAS": "0"}):
            self.push()
        self.assertNotIn("delta", db_state.read_sidecar(self.paths["SIDECAR"])["shards"]["it"])

    def test_a_schema_change_uploads_the_shard_whole(self):
        self.push()
        conn = sqlite3.connect(self.db)
        conn.execute("CREATE INDEX it_votes_vote ON it_votes (vote)")
        conn.commit()
        conn.close()
        self.push()
        self.assertNotIn("delta", db_state.read_sidecar(self.paths["SIDECAR"])["shards"]["it"])
        rc, other = self.pull_elsewhere()
        self.assertEqual(rc, 0)
