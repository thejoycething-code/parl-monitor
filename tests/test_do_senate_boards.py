"""The Dominican Senate's broadcast vote board, read senator by senator for
22 July 2026 (acta 0126 and 0127; 5 December 2026, Chris: "Read the vote
board from 22 July 2026"). data/do/senate-boards/2026-07-22.json, loaded by
tools/do_senate_actas.store_board. No network."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, do_store  # noqa: E402
from src import do_senate_actas as sa  # noqa: E402
from tools import do_senate_actas as tool  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "do", "senate")
FP = ["Omar Leonel Fernández Domínguez", "Félix Ramón Bautista Rosario", "Eduard Alexis Espiritusanto Castillo"]


def acta(stem):
    with open(os.path.join(FIX, stem + ".txt"), encoding="utf-8") as fh:
        return sa.parse(fh.read())


class BoardFileTest(unittest.TestCase):
    def test_every_board_but_the_disputed_one_loads(self):
        boards = tool.load_boards()
        days = [k for k in boards if k.startswith("sen/2026-07-22/")]
        self.assertEqual(len(days), 27)
        self.assertNotIn("sen/2026-07-22/127/003", boards)

    def test_each_board_fits_its_acta_box(self):
        """The board's yes count is the acta's on every loaded vote, and no
        listed name is missing from the day's roll calls."""
        boxes = {}
        for stem, num in (("2026-07-22-0126", "126"), ("2026-07-22-0127", "127")):
            a = acta(stem)
            rolled = {sa.member_key(n) for n in a["opening"] + a["late"] + a["final"]}
            for v in a["votes"]:
                boxes[tool.division_key("2026-07-22", num, v["n"])] = (v["yes"], rolled)
        for key, b in tool.load_boards().items():
            yes, rolled = boxes[key]
            self.assertEqual(b["board_yes"], yes, key)
            for p in b["positions"]:
                self.assertIn(sa.member_key(p["name"]), rolled, (key, p["name"]))
                self.assertIn(p["confidence"], ("high", "medium"))


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(db.connect(":memory:"))
        do_store.ensure_schema(self.conn)
        self.today = "2026-12-05"

    def store(self, boards=None, dissent=None, stems=("2026-07-22-0126", "2026-07-22-0127"), sheets=None):
        for stem in stems:
            a = acta(stem)
            if sheets and stem in sheets:
                a["sheets"] = sheets[stem]
            tool.store_acta(self.conn, a, {"uuid": stem, "name": stem, "date": "2026-07-22"}, self.today,
                            dissent if dissent is not None else tool.load_dissent(), boards=boards)

    def row(self, key, name):
        r = self.conn.execute("SELECT position, label FROM do_votes WHERE division_key=? AND member_key=?",
                              (key, tool.senator_key(name))).fetchone()
        return tuple(r) if r else None

    def gaps(self):
        return [g[0] for g in self.conn.execute("SELECT detail FROM gaps")]

    def test_the_penal_code_second_reading_names_its_three_against(self):
        self.store()
        key = "sen/2026-07-22/127/002"
        for name in FP:
            self.assertEqual(self.row(key, name), ("NO", "No (tablero de votación)"))
        self.assertEqual(self.row(key, "Ricardo De Los Santos Polanco"), ("SI", "Sí (tablero de votación)"))
        self.assertEqual(self.gaps(), [])

    def test_a_senator_who_had_not_voted_gets_no_row(self):
        self.store()
        for name in FP:
            self.assertIsNone(self.row("sen/2026-07-22/127/001", name))

    def test_the_vote_where_board_and_acta_disagree_is_left_alone(self):
        self.store()
        n = self.conn.execute("SELECT COUNT(*) FROM do_votes WHERE division_key='sen/2026-07-22/127/003' "
                              "AND label LIKE '%tablero%'").fetchone()[0]
        self.assertEqual(n, 0)

    def test_the_board_confirms_deduced_rows_in_place_and_contradicts_none(self):
        self.store(boards={})
        before = dict(((k, m), (p, l)) for k, m, p, l in self.conn.execute(
            "SELECT division_key, member_key, position, label FROM do_votes"))
        self.store()
        after = dict(((k, m), (p, l)) for k, m, p, l in self.conn.execute(
            "SELECT division_key, member_key, position, label FROM do_votes"))
        self.assertTrue(set(before) <= set(after))              # nothing deleted
        board = {k: v for k, v in after.items() if v[1].endswith("(tablero de votación)")}
        self.assertEqual(len(board), 487)
        confirmed = [k for k in board if k in before]
        self.assertEqual(len(confirmed), 180)
        self.assertEqual([k for k in confirmed if (before[k][0] == "SI") != (board[k][0] == "SI")], [])

    def test_the_sheet_outranks_the_board(self):
        sys.path.insert(0, os.path.join(ROOT, "tests"))
        from test_do_senate_sheets import sheet, text_0127
        t = text_0127() + sheet("002")
        a = sa.parse(t)
        tool.watch_sheets(a, t, b"")
        self.store(stems=("2026-07-22-0127",), sheets={"2026-07-22-0127": a["sheets"]})
        self.assertEqual(self.row("sen/2026-07-22/127/002", FP[0]), ("NO", "No (hoja de votación)"))

    def test_a_contradiction_is_a_gap_and_the_board_row_wins(self):
        key = "sen/2026-07-22/127/002"
        fake = {key: {"positions": [{"name": FP[0], "position": "SI", "confidence": "high"}], "no_vote": []}}
        self.store(stems=("2026-07-22-0127",), boards=fake)
        self.assertEqual(self.row(key, FP[0]), ("SI", "Sí (tablero de votación)"))
        self.assertTrue(any("overwriting" in g for g in self.gaps()))

    def test_a_name_off_the_roll_is_a_gap(self):
        key = "sen/2026-07-22/127/002"
        fake = {key: {"positions": [{"name": "Héctor Elpidio Acosta Restituyo", "position": "SI",
                                     "confidence": "high"}], "no_vote": []}}
        self.store(stems=("2026-07-22-0127",), boards=fake)
        self.assertTrue(any("not on the day's roll calls" in g for g in self.gaps()))

    def test_a_not_voting_senator_the_store_calls_yes_is_a_gap(self):
        key = "sen/2026-07-22/127/001"
        self.store(stems=("2026-07-22-0127",), boards={})
        self.conn.execute("INSERT OR REPLACE INTO do_votes VALUES (?,?,?,?,?,?)",
                          (key, tool.senator_key(FP[0]), FP[0], None, "SI", "Sí (según la prensa)"))
        a = acta("2026-07-22-0127")
        tool.store_board(self.conn, a, key, "2026-07-22", {"positions": [], "no_vote": [FP[0]]}, self.today)
        self.assertTrue(any("had not voted" in g for g in self.gaps()))
        self.assertEqual(self.row(key, FP[0])[0], "SI")       # left for a person; never deleted

    def test_a_board_added_later_reaches_an_acta_read_before(self):
        self.store(boards={})              # read before the board existed
        self.assertNotEqual(self.row("sen/2026-07-22/126/012", FP[2]), ("NO", "No (tablero de votación)"))
        n = tool.apply_boards(self.conn, self.today, tool.load_dissent(), log=lambda *_: None)
        self.assertEqual(n, 2)
        self.assertEqual(self.row("sen/2026-07-22/126/012", FP[2]), ("NO", "No (tablero de votación)"))


if __name__ == "__main__":
    unittest.main()
