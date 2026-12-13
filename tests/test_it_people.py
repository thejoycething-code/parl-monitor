"""One Camera deputy, one person (src/it_people.py, 13 December 2026): the
keys of one deputy's mandates are joined, never re-keyed, and profiles and
5CA read the person. No network."""

import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country5ca, db, it_people, member_profiles  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "it")


def store(members, votes):
    """members: (key, name, camera_id, op_person); votes: (key, legislature, n)."""
    conn = db.init_db(db.connect(":memory:"))
    for key, name, cid, op in members:
        conn.execute("INSERT INTO it_members (member_key, chamber, name, camera_id, op_person, "
                     "first_seen, last_seen) VALUES (?,?,?,?,?,?,?)",
                     (key, "camera", name, cid, op, "2026-12-12", "2026-12-12"))
    for key, leg, n in votes:
        for i in range(n):
            dk = "camera-vs{0}_{1:03d}_001".format(leg, i + 1)
            conn.execute("INSERT OR IGNORE INTO it_divisions (division_key, chamber, legislature, "
                         "sitting, number, date) VALUES (?,?,?,?,?,?)",
                         (dk, "camera", leg, i + 1, 1, "{0}-01-0{1}".format(2000 + leg, i + 1)))
            conn.execute("INSERT INTO it_votes (division_key, member_key, position, grp) VALUES (?,?,?,?)",
                         (dk, key, "aye", "PD"))
    conn.commit()
    return conn


def persons(conn):
    return {k: (p, v) for k, p, v in conn.execute(
        "SELECT member_key, person_key, person_via FROM it_members WHERE person_key IS NOT NULL")}


class Linking(unittest.TestCase):
    def test_zan_two_memberships_one_person(self):
        conn = store([("C:591", "Alessandro Zan", None, None), ("C:718", "Alessandro Zan", None, None)],
                     [("C:591", 19, 2), ("C:718", 18, 3)])
        it_people.link(conn, log=lambda *_: None)
        self.assertEqual(persons(conn), {"C:591": ("C:591", "name"), "C:718": ("C:591", "name")})
        # Nothing re-keyed: the votes keep the keys their loaders wrote.
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM it_votes WHERE member_key='C:718'").fetchone()[0], 3)

    def test_relinking_is_stable_and_a_reload_keeps_the_link(self):
        conn = store([("C:591", "Alessandro Zan", None, None), ("C:718", "Alessandro Zan", None, None)],
                     [("C:591", 19, 1), ("C:718", 18, 1)])
        self.assertEqual(it_people.link(conn, log=lambda *_: None)[2], 2)
        self.assertEqual(it_people.link(conn, log=lambda *_: None)[2], 0)

    def test_homonyms_in_one_legislature_link_nothing(self):
        conn = store([("CD:300368", "Mario Pepe", "300368", None), ("CD:38120", "Mario Pepe", "38120", None),
                      ("C:900", "Mario Pepe", None, None)],
                     [("CD:300368", 16, 1), ("CD:38120", 16, 1), ("C:900", 18, 1)])
        it_people.link(conn, log=lambda *_: None)
        self.assertEqual(persons(conn), {})

    def test_same_legislature_never_joined_by_name(self):
        conn = store([("C:1", "Anna Rossi", None, None), ("C:2", "Anna Rossi", None, None)],
                     [("C:1", 19, 1), ("C:2", 19, 1)])
        it_people.link(conn, log=lambda *_: None)
        self.assertEqual(persons(conn), {})

    def test_different_openpolis_persons_are_two_people(self):
        conn = store([("C:1", "Anna Rossi", None, "111"), ("C:2", "Anna Rossi", None, "222")],
                     [("C:1", 19, 1), ("C:2", 18, 1)])
        it_people.link(conn, log=lambda *_: None)
        self.assertEqual(persons(conn), {})

    def test_openpolis_person_joins_different_spellings(self):
        conn = store([("C:207", "Davide Aiello", None, "822250"), ("C:1101", "DAVIDE AIELLO", None, "822250"),
                      ("C:5", "Giovanni Cuperlo", None, "77"), ("C:6", "Gianni Cuperlo", None, "77")],
                     [("C:207", 19, 1), ("C:1101", 18, 1), ("C:5", 19, 1), ("C:6", 18, 1)])
        it_people.link(conn, log=lambda *_: None)
        got = persons(conn)
        self.assertEqual(got["C:1101"], ("C:207", "openpolis"))
        self.assertEqual(got["C:6"], ("C:5", "openpolis"))

    def test_camera_id_joins_and_canonical_is_the_latest_openpolis_key(self):
        conn = store([("CD:305933", "Ivan Scalfarotto", "305933", None),
                      ("C:10", "Ivan Scalfarotto", "305933", None)],
                     [("CD:305933", 16, 1), ("C:10", 18, 1)])
        it_people.link(conn, log=lambda *_: None)
        self.assertEqual(persons(conn)["CD:305933"], ("C:10", "camera_id"))

    def test_subset_only_camera_spelling_against_openpolis(self):
        conn = store([("CD:305837", "Guglielmo Epifani", "305837", None),
                      ("C:726", "Ettore Guglielmo Epifani", None, None),
                      ("C:648", "PAOLO RUSSO", None, None), ("C:539", "Paolo Emilio Russo", None, None)],
                     [("CD:305837", 17, 1), ("C:726", 18, 1), ("C:648", 18, 1), ("C:539", 19, 1)])
        it_people.link(conn, log=lambda *_: None)
        got = persons(conn)
        self.assertEqual(got["CD:305837"], ("C:726", "name_subset"))
        self.assertNotIn("C:648", got)
        self.assertNotIn("C:539", got)

    def test_op_person_from_portrait(self):
        with open(os.path.join(FIX, "camera_voting_vs19_723_001.json"), encoding="utf-8") as fh:
            rec = json.load(fh)
        self.assertEqual(it_people.op_person(rec["members_votes"][0]["membership"]), "822250")
        self.assertIsNone(it_people.op_person({"image": None}))
        from tools import it_rollcalls as rc
        conn = store([("C:207", "Davide Aiello", None, None)], [])
        rc.note_op_persons(conn, rec)
        self.assertEqual(conn.execute("SELECT op_person FROM it_members WHERE member_key='C:207'")
                         .fetchone()[0], "822250")


class Readers(unittest.TestCase):
    def setUp(self):
        self.conn = store([("C:591", "Alessandro Zan", None, None), ("C:718", "Alessandro Zan", None, None)],
                          [("C:591", 19, 2), ("C:718", 18, 3)])
        it_people.link(self.conn, log=lambda *_: None)

    def test_5ca_one_row_per_person(self):
        spec = country5ca.SPECS["it"]
        roster = [r[0] for r in self.conn.execute(spec.roster_sql)]
        self.assertEqual(roster, ["C:591"])
        ids = {r[0] for r in self.conn.execute(spec.positions_sql, ("camera-vs18_001_001",))}
        self.assertEqual(ids, {"C:591"})

    def test_profile_one_person_all_votes(self):
        spec = member_profiles.SPECS["it"]
        self.assertEqual([r[0] for r in self.conn.execute(spec.members)], ["C:591"])
        got = spec.positions(self.conn, "camera-vs18_002_001")
        self.assertEqual([(p["member_id"], p["name"]) for p in got], [("C:591", "Alessandro Zan")])
        parties = [tuple(r) for r in self.conn.execute(spec.vote_parties)]
        self.assertEqual(parties, [("C:591", None, "PD", "2018-01-01", "2019-01-02")])


if __name__ == "__main__":
    unittest.main()
