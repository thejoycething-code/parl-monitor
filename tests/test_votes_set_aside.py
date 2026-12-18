"""src/votes_set_aside.py: duplicate vote rows are moved, never deleted."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ch_store, cl_store, co_store, db, pe_store, votes_set_aside as vsa  # noqa: E402

TODAY = "2026-12-11"


def rows(conn, sql, args=()):
    return [tuple(r) for r in conn.execute(sql, args)]


class Base(unittest.TestCase):
    store = None

    def setUp(self):
        self.conn = self.store.ensure_schema(db.init_db(db.connect(":memory:")))
        self.addCleanup(self.conn.close)


class BernTests(Base):
    store = ch_store

    def vote(self, key, url, seen, yes=10, canton="be"):
        self.conn.execute(
            "INSERT INTO ch_canton_divisions (vote_key, canton, date, subject, result, yes, no, "
            "abstain, url, first_seen) VALUES (?,?,'2026-09-01','Ziff. 1','Annahme',?,2,0,?,?)",
            (key, canton, yes, url, seen))

    def setUp(self):
        super().setUp()
        self.vote("be/v/b", "u1", "2026-10-17")          # the first stored stays
        self.vote("be/v/a", "u1", "2026-10-21")
        self.vote("be/v/c", "u1", "2026-10-24")
        self.vote("be/v/d", "u2", "2026-10-17")
        self.vote("be/v/e", "u2", "2026-10-21", yes=11)  # another tally: not the same vote
        self.vote("be/v/f", None, "2026-10-17")
        self.vote("be/v/g", None, "2026-10-21")          # no address to know it by
        self.vote("bl/v/1", "u1", "2026-10-21", canton="bl")

    def test_repeats_move_whole_and_come_back(self):
        before = rows(self.conn, "SELECT * FROM ch_canton_divisions ORDER BY 1")
        st = vsa.move(self.conn, "be", TODAY)
        self.assertEqual((st["before"], st["after"], st["moved"]), (8, 6, 2))
        self.assertEqual(rows(self.conn, "SELECT vote_key, subject, yes, kept, set_aside_on FROM "
                                         "ch_canton_divisions_set_aside ORDER BY 1"),
                         [("be/v/a", "Ziff. 1", 10, "be/v/b", TODAY),
                          ("be/v/c", "Ziff. 1", 10, "be/v/b", TODAY)])
        self.assertEqual(vsa.move(self.conn, "be", TODAY)["moved"], 0)
        self.assertEqual(vsa.restore(self.conn, "be"), (2, 0))
        self.assertEqual(rows(self.conn, "SELECT * FROM ch_canton_divisions ORDER BY 1"), before)
        self.assertEqual(rows(self.conn, "SELECT * FROM ch_canton_divisions_set_aside"), [])

    def test_a_repeat_holding_members_positions_stays(self):
        self.conn.execute("INSERT INTO ch_canton_votes (vote_key, member, position) "
                          "VALUES ('be/v/a', 'X', 'Ja')")
        self.assertEqual([k for k, _, _ in vsa.find_be(self.conn)], [("be/v/c",)])

    def test_more_than_approved_moves_none(self):
        st = vsa.move(self.conn, "be", TODAY, cap=1)
        self.assertTrue(st["over"])
        self.assertEqual((st["found"], st["moved"], st["after"]), (2, 0, 8))

    def test_rows_already_aside_count_against_the_cap(self):
        vsa.move(self.conn, "be", TODAY, cap=2)
        self.vote("be/v/h", "u2", "2026-10-28")
        self.assertTrue(vsa.move(self.conn, "be", TODAY, cap=2)["over"])

    def test_a_dry_run_moves_none(self):
        self.assertEqual(vsa.move(self.conn, "be", TODAY, dry_run=True)["after"], 8)

    def test_a_column_it_does_not_carry_stops_it(self):
        self.conn.execute("ALTER TABLE ch_canton_divisions ADD COLUMN novel TEXT")
        with self.assertRaises(vsa.Unknown):
            vsa.move(self.conn, "be", TODAY)

    def test_the_kept_row_is_the_one_the_weekly_updates(self):
        from tools import ch_cantons
        vsa.move(self.conn, "be", TODAY)
        self.assertEqual(ch_cantons.keep_bern_keys(self.conn, [{"url": "u1", "key": "new"}])[0]["key"],
                         "be/v/b")


class ColombiaTests(Base):
    store = co_store

    def setUp(self):
        super().setUp()
        with open(vsa.CO_LIST, encoding="utf-8") as fh:
            self.listed = [line.rstrip("\n").split("\t") for line in fh]
        for div, member, pos, _why, kept in self.listed:
            for m in filter(None, (member, kept)):
                self.conn.execute("INSERT OR IGNORE INTO co_votes VALUES (?,?,?)", (div, m, pos))
        self.conn.execute("INSERT INTO co_votes VALUES ('d', 'senado/otro', 'yes')")

    def test_the_list_is_what_was_approved(self):
        self.assertEqual(len(self.listed), vsa.APPROVED["co"])
        self.assertEqual(len({(r[0], r[1]) for r in self.listed}), 122)
        self.assertFalse({(r[0], r[1]) for r in self.listed} & {(r[0], r[4]) for r in self.listed})

    def test_the_listed_rows_move_and_come_back(self):
        before = rows(self.conn, "SELECT * FROM co_votes ORDER BY 1, 2")
        st = vsa.move(self.conn, "co", TODAY)
        self.assertEqual((st["moved"], st["after"]), (122, st["before"] - 122))
        self.assertEqual(vsa.move(self.conn, "co", TODAY)["moved"], 0)
        self.assertEqual(vsa.restore(self.conn, "co"), (122, 0))
        self.assertEqual(rows(self.conn, "SELECT * FROM co_votes ORDER BY 1, 2"), before)

    def test_a_row_no_longer_as_listed_stays(self):
        div, member, _pos, _why, kept = next(r for r in self.listed if r[4])
        self.conn.execute("DELETE FROM co_votes WHERE division_key=? AND member_key=?", (div, kept))
        self.assertNotIn((div, member), [k for k, _, _ in vsa.find_co(self.conn)])


class PeruTests(Base):
    store = pe_store

    def setUp(self):
        super().setUp()
        for key, name in (("m1", "Azurín Loayza, Alfredo"), ("m2", "Alvaron de la Cruz, Edgar Adrián"),
                          ("m3", "Zea Choquechambi, Oscar"), ("m4", "Valer Pinto, Héctor")):
            self.conn.execute("INSERT INTO pe_members (member_key, chamber, name) VALUES (?, 'congreso', ?)", (key, name))
        self.conn.executemany(
            "INSERT INTO pe_votes (division_key, name_raw, member_key, bancada, position) "
            "VALUES ('d', ?, ?, ?, ?)", [
                ("sP AZURÍN LOAYZA, ALFREDO", "m1", None, "SI"),
                ("AZURÍN LOAYZA, ALFREDO", "m1", "SP", "SI"),
                ("ALVARÓN DE LA CRUZ,", "m2", "PCO", "NO"),           # the column cut it
                ("ALVARÓN DE LA CRUZ, ÉDGAR", "m2", "PCO", "NO"),
                ("ZEA CHOQUECHAMBI, OSCAR", "m3", "SP", "SI"),
                ("sP ZEA CHOQUECHAMBI, OSCAR", "m3", None, "NO"),      # the positions differ
                ("VALER PINTO, HÉCTOR", "m4", "SP", "SI"),
                ("TORRES SALINAS, ROSIO", "m4", None, "SI"),           # not their name
                ("UNKNOWN, A", None, None, "SI"), ("UNKNOWN, B", None, None, "SI")])

    def test_the_listed_rows_move_and_come_back(self):
        with open(vsa.PE_LIST, encoding="utf-8") as fh:
            listed = [line.rstrip("\n").split("\t") for line in fh]
        self.assertEqual((len(listed), len({r[0] for r in listed}), vsa.APPROVED["perow"]), (72, 50, 72))
        self.assertEqual([sum(r[3] == k for r in listed) for k in ("repeat", "ink", "heading")], [52, 19, 1])
        for n, (div, raw, pos, kind, kept) in enumerate(listed):
            self.conn.execute("INSERT INTO pe_votes (division_key, name_raw, position) VALUES (?,?,?)", (div, raw, pos))
            if kept:
                self.conn.execute("INSERT INTO pe_votes (division_key, name_raw, member_key, position) "
                                  "VALUES (?,?,?,?)", (div, kept, "m{0}".format(n), pos))
        repeat = [r for r in listed if r[3] == "repeat"]
        self.conn.execute("UPDATE pe_votes SET position='X' WHERE division_key=? AND name_raw=?", (repeat[0][0], repeat[0][4]))
        self.conn.execute("UPDATE pe_votes SET member_key='m' WHERE division_key=? AND name_raw=?", tuple(repeat[1][:2]))
        before = rows(self.conn, "SELECT * FROM pe_votes ORDER BY 1, 2")
        self.assertEqual(vsa.move(self.conn, "perow", TODAY)["moved"], 70)      # the two no longer as listed stay
        self.assertEqual(len(rows(self.conn, "SELECT * FROM pe_votes")), len(before) - 70)
        self.assertEqual(vsa.move(self.conn, "pe", TODAY, dry_run=True)["aside"], 0)
        self.assertEqual(vsa.restore(self.conn, "pe"), (0, 0))
        self.assertEqual(vsa.restore(self.conn, "perow"), (70, 0))
        self.assertEqual(rows(self.conn, "SELECT * FROM pe_votes ORDER BY 1, 2"), before)

    def test_only_the_same_member_at_the_same_position_moves(self):
        st = vsa.move(self.conn, "pe", TODAY)
        self.assertEqual(st["moved"], 2)
        self.assertEqual(rows(self.conn, "SELECT name_raw, member_key, position, kept FROM "
                                         "pe_votes_set_aside ORDER BY 1"),
                         [("ALVARÓN DE LA CRUZ,", "m2", "NO", "ALVARÓN DE LA CRUZ, ÉDGAR"),
                          ("sP AZURÍN LOAYZA, ALFREDO", "m1", "SI", "AZURÍN LOAYZA, ALFREDO")])
        self.assertEqual(vsa.restore(self.conn, "pe"), (2, 0))
        self.assertEqual(st["before"], len(rows(self.conn, "SELECT * FROM pe_votes")))

    def test_a_row_whose_key_is_taken_stays_aside(self):
        vsa.move(self.conn, "pe", TODAY)
        self.conn.execute("INSERT INTO pe_votes (division_key, name_raw, position) "
                          "VALUES ('d', 'ALVARÓN DE LA CRUZ,', 'SI')")
        self.assertEqual(vsa.restore(self.conn, "pe"), (1, 1))


class PeruRecordTests(Base):
    store = pe_store

    def record(self, key, time, match, votes=0, date="2017-03-08", seen="2026-12-10", url="u"):
        self.conn.execute("INSERT INTO pe_divisions (division_key, chamber, date, time, source_url, yes, "
                          "counts_match, last_seen) VALUES (?,'congreso',?,?,?,5,?,?)", (key, date, time, url, match, seen))
        self.conn.executemany("INSERT INTO pe_votes (division_key, name_raw, position) VALUES (?,?,'SI')",
                              [(key, "M%d" % i) for i in range(votes)])

    def test_only_the_totals_only_copy_moves_and_it_comes_back(self):
        now = "2026-12-13"
        self.record("old", "10:11", 0)
        self.record("new", "10:11", 1, 3, seen=now)
        self.record("old-votes", "10:20", 0, 1)                 # holds a member's vote
        self.record("new-votes", "10:20", 1, 3, seen=now)
        self.record("alone", "10:30", 0)
        self.record("old-18", "10:11", 0, date="2018-03-08")     # not 2017
        self.record("new-18", "10:11", 1, 3, date="2018-03-08", seen=now)
        self.record("old-two", "10:40", 0)                      # two to choose from
        self.record("new-a", "10:40", 1, 3, seen=now)
        self.record("new-b", "10:40", 1, 3, seen=now)
        self.record("elsewhere", "10:30", 1, 3, seen=now, url="v")
        before = rows(self.conn, "SELECT * FROM pe_divisions ORDER BY 1")
        votes = rows(self.conn, "SELECT * FROM pe_votes ORDER BY 1, 2")
        self.assertEqual(vsa.move(self.conn, "pediv", TODAY)["moved"], 1)
        self.assertEqual(rows(self.conn, "SELECT division_key, yes, kept FROM pe_divisions_set_aside"),
                         [("old", 5, "new")])
        self.assertEqual(rows(self.conn, "SELECT * FROM pe_votes ORDER BY 1, 2"), votes)
        self.assertEqual(vsa.restore(self.conn, "pediv"), (1, 0))
        self.assertEqual(rows(self.conn, "SELECT * FROM pe_divisions ORDER BY 1"), before)
        self.assertEqual(vsa.APPROVED["pediv"], 49)

    def test_a_whole_copy_moves_with_its_votes_and_both_come_back(self):
        (key, kept, _), = vsa.WHOLE_COPIES
        self.record(key, "15:17", 1, 3, date="2011-11-03", seen="2026-12-15")
        self.record(kept, "15:17", 1, 3, date="2011-11-03", seen="2026-12-13")
        self.record("other", "15:20", 1, 3, date="2011-11-03", seen="2026-12-13")
        self.conn.execute("INSERT INTO pe_votes_set_aside (division_key, name_raw, position, reason, set_aside_on) "
                          "VALUES ('dup', 'X', 'SI', 'a duplicate row', '2026-12-11')")
        before = rows(self.conn, "SELECT * FROM pe_divisions ORDER BY 1")
        votes = rows(self.conn, "SELECT * FROM pe_votes ORDER BY 1, 2")
        st = vsa.move(self.conn, "pediv", TODAY)
        self.assertEqual(st["moved"], 1)
        self.assertEqual(rows(self.conn, "SELECT division_key FROM pe_divisions_set_aside"), [(key,)])
        self.assertEqual(rows(self.conn, "SELECT COUNT(*) FROM pe_votes WHERE division_key=?", (key,)), [(0,)])
        self.assertEqual(rows(self.conn, "SELECT COUNT(*) FROM pe_votes_set_aside WHERE reason=?", (vsa.WHOLE,)), [(3,)])
        self.assertEqual(vsa.move(self.conn, "pe", TODAY, dry_run=True)["aside"], 1)   # not against Peru's rows
        self.assertEqual(vsa.restore(self.conn, "pe"), (1, 0))         # the duplicate row only
        self.conn.execute("DELETE FROM pe_votes WHERE division_key='dup'")
        self.assertEqual(vsa.restore(self.conn, "pediv"), (1, 0))
        self.assertEqual(rows(self.conn, "SELECT * FROM pe_divisions ORDER BY 1"), before)
        self.assertEqual(rows(self.conn, "SELECT * FROM pe_votes ORDER BY 1, 2"), votes)

    def test_a_copy_whose_votes_differ_stays(self):
        (key, kept, _), = vsa.WHOLE_COPIES
        self.record(key, "15:17", 1, 3, date="2011-11-03")
        self.record(kept, "15:17", 1, 3, date="2011-11-03")
        self.conn.execute("UPDATE pe_votes SET position='NO' WHERE division_key=? AND name_raw='M1'", (key,))
        self.assertEqual(vsa.move(self.conn, "pediv", TODAY)["found"], 0)

    def test_the_five_named_move_only_while_they_hold_no_vote(self):
        now = "2026-12-15"
        (gone, kept, _), (votes, kept2, _), (lone, _, _), (page, kept4, _), (dated, kept5, _) = vsa.NAMED
        self.record(gone, "10:54", 0, date="2017-06-28", seen=now)
        self.record(kept, "10:54", 1, 3, date="2017-06-28", seen=now)
        self.record(votes, "12:57", 0, 1, date="2017-06-28", seen=now)     # a member's vote: stays
        self.record(kept2, "12:57", 1, 3, date="2017-06-28", seen=now)
        self.record(lone, "20:31", 0, date="2017-06-15", seen=now)         # its copy is gone: stays
        self.record(page, "17:47", 0, date="2017-06-15", seen=now)
        self.record(kept4, "17:48", 1, 3, date="2017-06-15", seen=now)      # another minute: stays
        self.record(dated, "15:17", 0, date="2011-11-03", seen=now)
        self.record(kept5, "15:17", 1, 3, date="2011-11-09", seen=now)
        self.assertEqual(vsa.move(self.conn, "pediv", TODAY)["moved"], 2)
        self.assertEqual(rows(self.conn, "SELECT division_key, kept FROM pe_divisions_set_aside ORDER BY 1"),
                         sorted([(gone, kept), (dated, kept5)]))
        self.assertEqual(vsa.restore(self.conn, "pediv"), (2, 0))


    def test_the_seventeen_by_page_move_only_while_their_copy_agrees(self):
        (gone, kept), (votes, kept2), (wrong, kept3), (other, kept4) = vsa.PAGES[:4]
        self.record(gone, None, 0, date="2011-10-06")
        self.record(kept, "20:50", 1, 3, date="2011-10-06")                   # another minute is fine
        self.record(votes, None, 0, 1, date="2011-10-20")                     # a member's vote: stays
        self.record(kept2, "16:59", 1, 3, date="2011-10-20")
        self.record(wrong, None, 0, date="2011-12-14")
        self.record(kept3, "17:14", 1, 3, date="2011-12-14")
        self.conn.execute("UPDATE pe_divisions SET yes=6 WHERE division_key=?", (kept3,))   # totals differ: stays
        self.record(other, None, 0, date="2015-10-01")
        self.record(kept4, "16:06", 1, 3, date="2015-10-01", url="v")         # another scan: stays
        before = rows(self.conn, "SELECT * FROM pe_divisions ORDER BY 1")
        self.assertEqual(vsa.move(self.conn, "pediv", TODAY)["moved"], 1)
        self.assertEqual(rows(self.conn, "SELECT division_key, kept FROM pe_divisions_set_aside"), [(gone, kept)])
        self.assertEqual(vsa.restore(self.conn, "pediv"), (1, 0))
        self.assertEqual(rows(self.conn, "SELECT * FROM pe_divisions ORDER BY 1"), before)
        self.assertEqual(len(vsa.PAGES), 17)


    def test_the_four_by_sheet_move_only_while_their_copy_agrees(self):
        (gone, kept), (votes, kept2), (other, kept3), (dup, kept4) = vsa.SHEETS
        self.record(gone, "18:12", 0, date="2018-03-15")
        self.record(kept, None, 1, 3, date="2018-03-15")
        self.conn.execute("UPDATE pe_divisions SET yes=NULL, subject='EXONERACION DE SEGUNDA VOTACION' "
                          "WHERE division_key=?", (gone,))
        self.conn.execute("UPDATE pe_divisions SET yes=90, subject='Ásunio: EXONERACIÓN DE SEGUNDA VOTACIÓN' "
                          "WHERE division_key=?", (kept,))
        self.record(votes, "18:42", 0, 1, date="2018-03-15")                 # a member's vote: stays
        self.record(kept2, "18:92", 1, 3, date="2018-03-15")
        self.record(other, "18:59", 0, date="2018-03-15")
        self.record(kept3, "18:59", 1, 3, date="2018-03-15")
        self.conn.execute("UPDATE pe_divisions SET subject='PROY. 1684' WHERE division_key=?", (other,))
        self.conn.execute("UPDATE pe_divisions SET subject='PROY. 2223' WHERE division_key=?", (kept3,))  # another subject: stays
        self.record(dup, None, 0, date="2024-10-17")
        self.record(kept4, "23:02", 1, 3, date="2024-10-17")                 # same totals (5)
        before = rows(self.conn, "SELECT * FROM pe_divisions ORDER BY 1")
        self.assertEqual(vsa.move(self.conn, "pediv", TODAY)["moved"], 2)
        self.assertEqual(rows(self.conn, "SELECT division_key, kept FROM pe_divisions_set_aside ORDER BY 1"),
                         sorted([(gone, kept), (dup, kept4)]))
        self.assertEqual(vsa.restore(self.conn, "pediv"), (2, 0))
        self.assertEqual(rows(self.conn, "SELECT * FROM pe_divisions ORDER BY 1"), before)


class ChileTests(Base):
    store = cl_store

    def setUp(self):
        super().setUp()
        for key, name, seen in (
                ("S-1512", "Andrés Longton Herrera", "2026-10-11"), ("S-1264", "Andrés Longton Herrera", "2026-11-19"),
                ("S-?longton h., andres", "Longton H., Andrés", "2026-04-01"),
                ("S-1502", "Miguel Becker Alvear", "2026-10-11"),
                ("S-?becker a., miguel angel", "Becker A., Miguel Ángel", "2026-04-01"),
                ("S-?galilea v., rodrigo", "Galilea V., Rodrigo", "2026-04-01")):
            self.conn.execute("INSERT INTO cl_members (member_key, chamber, name, first_seen) "
                              "VALUES (?, 'senado', ?, ?)", (key, name, seen))
        for div, key, pos in (("d1", "S-1512", "Si"), ("d1", "S-1264", "Si"), ("d1", "S-?longton h., andres", "Si"),
                              ("d1", "S-1502", "Si"), ("d1", "S-?becker a., miguel angel", "No"),
                              ("d1", "S-?galilea v., rodrigo", "Si"), ("d2", "S-1264", "Si"),
                              ("d2", "S-?becker a., miguel angel", "Si"), ("d3", "S-1502", "Si"),
                              ("d3", "S-?becker a., miguel angel", "Si")):
            self.conn.execute("INSERT INTO cl_votes (division_key, member_key, position) VALUES (?,?,?)", (div, key, pos))

    def test_one_row_a_senator_a_vote(self):
        st = vsa.move(self.conn, "cl", TODAY)
        self.assertEqual((st["before"], st["after"]), (10, 7))
        self.assertEqual(rows(self.conn, "SELECT division_key, member_key FROM cl_votes_set_aside ORDER BY 1, 2"),
                         [("d1", "S-1264"), ("d1", "S-?longton h., andres"), ("d3", "S-?becker a., miguel angel")])
        self.assertEqual(vsa.restore(self.conn, "cl"), (3, 0))
        self.assertEqual(len(rows(self.conn, "SELECT * FROM cl_votes")), 10)


class DeclaredTests(unittest.TestCase):
    def test_the_side_tables_are_declared(self):
        for t in vsa.TABLES:
            self.assertIn(t, db.TABLES)


class PrinceEdwardIslandTests(unittest.TestCase):
    """A page-split division's old half, moved with its members' votes and bills."""

    def setUp(self):
        from src import prov_store as ps
        self.conn = db.init_db(db.connect(":memory:"))
        ps.ensure_schema(self.conn)
        self.addCleanup(self.conn.close)
        for seq, yeas, nays, ok, note in ((1, 2, 1, 1, "t"), (2, 2, 0, 0, vsa.LEFTOVER + "pe-65-3-2018-06-07-1"),
                                          (3, 1, 0, 0, vsa.LEFTOVER + "pe-65-3-2018-06-07-9")):
            ps.store_division(self.conn, {
                "division_key": "pe-65-3-2018-06-07-{0}".format(seq), "prov": "pe", "legislature": 65, "session": 3,
                "date": "2018-06-07", "seq": seq, "kind": "recorded", "yeas": yeas, "nays": nays,
                "bill_key": "pe-65-3/114", "positions_ok": ok, "tally_note": note,
                "votes": [{"position": "Yea", "ordinal": i, "raw_label": l, "member_key": l}
                          for i, l in enumerate("AB"[:yeas], 1)]})

    def everything(self):
        return [rows(self.conn, "SELECT * FROM {0} ORDER BY 1, 2, 3".format(t))
                for t in ("prov_divisions", "prov_votes", "prov_division_bills")]

    def test_moved_whole_and_back(self):
        was = self.everything()
        st = vsa.move(self.conn, "ca", TODAY)
        # Not no. 3: the full vote it names is not stored.
        self.assertEqual((st["found"], st["moved"], st["aside"]), (1, 1, 1))
        self.assertEqual(rows(self.conn, "SELECT division_key, kept FROM prov_divisions_set_aside"),
                         [("pe-65-3-2018-06-07-2", "pe-65-3-2018-06-07-1")])
        self.assertEqual(rows(self.conn, "SELECT raw_label FROM prov_votes_set_aside ORDER BY ordinal"), [("A",), ("B",)])
        self.assertEqual(len(rows(self.conn, "SELECT 1 FROM prov_division_bills_set_aside")), 1)
        for t in ("prov_divisions", "prov_votes", "prov_division_bills"):
            self.assertEqual(rows(self.conn, "SELECT 1 FROM {0} WHERE division_key='pe-65-3-2018-06-07-2'".format(t)), [])
        self.assertEqual(vsa.restore(self.conn, "ca"), (1, 0))
        self.assertEqual(self.everything(), was)
        self.assertEqual(rows(self.conn, "SELECT 1 FROM prov_votes_set_aside"), [])

    def test_over_the_cap_nothing_moves(self):
        was = self.everything()
        self.assertTrue(vsa.move(self.conn, "ca", TODAY, cap=0)["over"])
        self.assertEqual(self.everything(), was)


if __name__ == "__main__":
    unittest.main()
