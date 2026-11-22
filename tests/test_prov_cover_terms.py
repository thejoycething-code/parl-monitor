"""Hansard-cover rosters keyed by seat and dated to the covers seen
(src/prov_store.py store_cover_members, see_on_cover, cover_members_on;
22 November 2026). No network.

The faults: the Northwest Territories stored R.J. Simpson twice ("R.J." and
"RJ."), Nunavut Janet Brewster twice (with and without "Pitsiulaaq"), and
every cover term was undated, so members who left (Daniel Qavvik in Hudson
Bay, Steven Myers and Mark McLane in Prince Edward Island) kept open terms
beside the members who replaced them.
"""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, prov_store as ps  # noqa: E402


def member(key, given, surname, riding, party=None):
    return {"key": key, "name": given + " " + surname, "given": given, "surname": surname,
            "riding": riding, "party": party}


def terms(conn, prov, key):
    return [tuple(r) for r in conn.execute(
        "SELECT legislature, riding, start, end FROM prov_member_terms WHERE prov=? AND member_key=? "
        "AND source='hansard-cover' ORDER BY legislature, start", (prov, key))]


class SeeOnCoverTests(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(db.connect(":memory:"))

    def test_a_new_term_is_the_day_seen_then_widens(self):
        for d in ("2026-03-02", "2026-02-10", "2026-05-20"):
            ps.see_on_cover(self.conn, "nt", "a", 20, None, "Yellowknife North", d)
        self.assertEqual(terms(self.conn, "nt", "a"), [(20, "Yellowknife North", "2026-02-10", "2026-05-20")])

    def test_an_undated_term_keeps_its_open_start_and_takes_an_end(self):
        ps.replace_terms(self.conn, "nt", "a", [{"legislature": 20, "riding": "Yellowknife North",
                                                 "start": None, "end": None}], "hansard-cover", legislature=20)
        ps.see_on_cover(self.conn, "nt", "a", 20, None, "Yellowknife North", "2026-11-06")
        self.assertEqual(terms(self.conn, "nt", "a"), [(20, "Yellowknife North", None, "2026-11-06")])


class StoreCoverMembersTests(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(db.connect(":memory:"))

    def test_a_second_printing_of_one_members_name_takes_the_seats_key(self):
        ps.store_cover_members(self.conn, "nt", [member("r-j-simpson", "R.J.", "Simpson", "Hay River North")],
                               20, "2026-10-01", current=False)
        cover = [member("rj-simpson", "RJ.", "Simpson", "Hay River North"),
                 member("rocky-simpson", "Rocky", "Simpson", "Hay River South")]
        ps.store_cover_members(self.conn, "nt", cover, 20, "2026-11-06", current=True)
        # the day's votes are resolved from these dicts: they name the stored key
        self.assertEqual([m["key"] for m in cover], ["r-j-simpson", "rocky-simpson"])
        keys = [r[0] for r in self.conn.execute("SELECT member_key FROM prov_members WHERE prov='nt' "
                                                "ORDER BY member_key")]
        self.assertEqual(keys, ["r-j-simpson", "rocky-simpson"])
        self.assertEqual(terms(self.conn, "nt", "r-j-simpson"),
                         [(20, "Hay River North", "2026-10-01", "2026-11-06")])
        # the stored spelling is kept, not the second printing's
        self.assertEqual(self.conn.execute("SELECT given FROM prov_members WHERE member_key='r-j-simpson'")
                         .fetchone()[0], "R.J.")

    def test_a_successor_in_the_seat_is_a_new_member_and_the_one_who_left_stops_at_his_last_cover(self):
        ps.store_cover_members(self.conn, "nu", [member("daniel-qavvik", "Daniel", "Qavvik", "Hudson Bay")],
                               7, "2025-11-20", current=True)
        ps.store_cover_members(self.conn, "nu", [member("jason-iqaluq", "Jason", "Iqaluq", "Hudson Bay")],
                               7, "2026-11-05", current=True)
        self.assertEqual(terms(self.conn, "nu", "daniel-qavvik"), [(7, "Hudson Bay", "2025-11-20", "2025-11-20")])
        self.assertEqual(terms(self.conn, "nu", "jason-iqaluq"), [(7, "Hudson Bay", "2026-11-05", "2026-11-05")])
        sitting = [r[0] for r in self.conn.execute("SELECT member_key FROM prov_members WHERE sitting=1")]
        self.assertEqual(sitting, ["jason-iqaluq"])
        self.assertEqual([r[0] for r in ps.cover_members_on(self.conn, "nu", 7, "2026-11-06")], ["jason-iqaluq"])

    def test_the_party_is_stored_only_when_asked(self):
        ps.store_cover_members(self.conn, "pe", [member("zack-bell", "Zack", "Bell", "Charlottetown-Winsloe", "PC")],
                               67, "2026-04-08", current=True, party=True)
        ps.store_cover_members(self.conn, "nt", [member("a-b", "A", "B", "Frame Lake", "X")],
                               20, "2026-04-08", current=True)
        parties = dict(self.conn.execute("SELECT prov, party FROM prov_member_terms"))
        self.assertEqual(parties, {"pe": "PC", "nt": None})


class MergeExistingSecondKeysTests(unittest.TestCase):
    def test_the_stored_brewster_pair_folds_into_one_member_with_her_votes(self):
        conn = db.init_db(db.connect(":memory:"))
        for key, given in (("janet-brewster", "Janet"), ("janet-pitsiulaaq-brewster", "Janet Pitsiulaaq")):
            ps.upsert_member(conn, "nu", key, name=given + " Brewster", given=given, surname="Brewster")
            ps.replace_terms(conn, "nu", key, [{"legislature": 7, "riding": "Iqaluit-Sinaa"}],
                             "hansard-cover", legislature=7)
        conn.execute("INSERT INTO prov_votes (division_key, ordinal, raw_label, member_key, position) VALUES "
                     "('nu-7-1-2026-03-01-1', 1, 'Ms. Brewster', 'janet-brewster', 'Yea')")
        done = ps.merge_split_members(conn, "nu", log=lambda *a: None)
        self.assertEqual(done, [("janet-brewster", ["janet-pitsiulaaq-brewster"])])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM prov_members WHERE prov='nu'").fetchone()[0], 1)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM prov_member_terms WHERE prov='nu'").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
