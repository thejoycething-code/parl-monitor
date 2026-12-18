"""src/pe_votes_corrections.py: listed positions put right from the sheet."""

import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, pe_store, pe_votes_corrections as fixes  # noqa: E402

K = "congreso/v"


def row(change, was, now, key, name="", bancada="F"):
    return dict(division_key=K, change=change, was=was, now=now, member_key=key, bancada=bancada, name_raw=name)


class CorrectionTests(unittest.TestCase):
    def setUp(self):
        self.conn = pe_store.ensure_schema(db.init_db(db.connect(":memory:")))
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO pe_divisions (division_key, chamber, date, yes, no, abstain, no_answer, counts_match) "
                          "VALUES (?,'congreso','2011-12-01',2,0,NULL,2,1)", (K,))
        self.conn.executemany("INSERT INTO pe_votes (division_key, name_raw, member_key, position) VALUES (?,?,?,?)",
                              [(K, "A", "m/a", "SI"), (K, "B", "m/b", "SI"), (K, "C?", None, "SI"), (K, "P", "m/p", "PRES")])
        self.before = self.votes()

    def votes(self):
        return [tuple(r) for r in self.conn.execute(
            "SELECT name_raw, member_key, position FROM pe_votes ORDER BY 1")]

    def run_list(self, *rows, **kw):
        with mock.patch.object(fixes, "wanted", return_value={K: list(rows)}):
            return fixes.apply(self.conn, "2026-12-15", **kw)

    def test_a_vote_is_put_right_and_back(self):
        listed = (row("position", "SI", "SR", "m/b"), row("add", "", "SR", "m/d", "D"), row("link", "", "SI", "m/c", "C?"))
        self.assertEqual(self.run_list(*listed, dry_run=True)[:2], (3, 1))
        self.assertEqual(self.votes(), self.before)
        self.assertEqual(self.run_list(*listed), (3, 1, []))
        self.assertEqual(self.votes(), [("A", "m/a", "SI"), ("B", "m/b", "SR"), ("C?", "m/c", "SI"), ("D", "m/d", "SR"),
                                        ("P", "m/p", "PRES")])
        self.assertEqual([tuple(r) for r in self.conn.execute(
            "SELECT name_raw, change, was, now FROM pe_votes_corrections ORDER BY 1")],
            [("B", "position", "SI", "SR"), ("C?", "link", "SI", "SI"), ("D", "add", None, "SR")])
        self.assertEqual(self.run_list(*listed)[2], [(K, "already corrected")])
        self.assertEqual(fixes.restore(self.conn), 3)
        self.assertEqual(self.votes(), self.before)

    def test_totals_that_would_not_agree_change_nothing(self):
        self.assertEqual(self.run_list(row("position", "SI", "SR", "m/b")),
                         (0, 0, [(K, "would not give the printed totals")]))
        self.assertEqual(self.votes(), self.before)

    def test_a_vote_not_as_listed_is_left(self):
        for bad in (row("position", "NO", "SR", "m/b"), row("add", "", "SR", "m/a", "A2"), row("link", "", "SI", "m/a", "A"),
                    row("position", "SI", "SR", "m/nobody")):
            self.assertEqual(self.run_list(row("add", "", "SR", "m/d", "D"), bad), (0, 0, [(K, "not as listed")]))
            self.assertEqual(self.votes(), self.before)

    def test_sheets_read_by_eye_are_stored_whole_and_taken_back(self):
        for key in fixes.sheets():
            self.conn.execute("INSERT INTO pe_divisions (division_key, chamber, date, yes, counts_match) "
                              "VALUES (?,'congreso','2011-12-01',9,0)", (key,))
        self.assertEqual(fixes.store_sheets(self.conn, "2026-12-15", dry_run=True), (172, []))
        self.assertEqual(self.votes(), self.before)
        self.assertEqual(fixes.store_sheets(self.conn, "2026-12-15"), (172, []))
        self.assertEqual(tuple(self.conn.execute(
            "SELECT yes, no, time, counts_match FROM pe_divisions WHERE division_key LIKE '%-0000-p13'").fetchone()),
            (81, 4, "16:23", 1))
        self.assertEqual(tuple(self.conn.execute(
            "SELECT yes, no_answer, absent, on_leave, time FROM pe_divisions WHERE division_key LIKE '%-08702'").fetchone()),
            (92, 2, 26, 9, "10:46"))
        self.assertEqual(tuple(self.conn.execute(
            "SELECT yes, no, abstain, no_answer, absent, on_leave FROM pe_divisions WHERE division_key LIKE '%-1355-p9'").fetchone()),
            (34, 71, 1, 1, 8, 14))
        self.assertEqual(tuple(self.conn.execute(          # its totals count the chair among the absent
            "SELECT yes, no, abstain, no_answer, absent, on_leave FROM pe_divisions "
            "WHERE division_key='congreso/sicr-2021-03-19-1830-p18'").fetchone()), (93, 0, 1, 0, 27, 9))
        self.assertEqual(len(self.votes()), len(self.before) + 520 + 17 * 130 + 389 + 121 + 259 + 650 + 908 + 2204 + 520 + 3372 + 1819 + 2830 + 1399 + 650 + 130 + 520 + 390 + 389 + 390 + 260 + 130 + 130 + 260 + 240 + 390 + 240 + 130 + 129 + 129 + 260 + 258)
        self.assertEqual(fixes.store_sheets(self.conn, "2026-12-15")[0], 0)
        self.assertEqual(fixes.restore_sheets(self.conn), 172)
        self.assertEqual(self.votes(), self.before)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM pe_divisions WHERE yes=9 AND counts_match=0 "
                                           "AND time IS NULL").fetchone()[0], 172)

    def test_a_sheet_that_misses_a_printed_total_is_not_stored(self):
        for key, rows in fixes.sheets().items():
            self.assertIsNotNone(fixes._sheet(key, rows))
            self.assertIsNone(fixes._sheet(key, rows[1:]))
            i = next(i for i, r in enumerate(rows) if r[3] in ("SI", "NO"))     # one vote had no yes at all
            other = "NO" if rows[i][3] == "SI" else "SI"
            self.assertIsNone(fixes._sheet(key, rows[:i] + [rows[i][:3] + (other,)] + rows[i + 1:]))

    def test_the_list_itself(self):
        listed = fixes.wanted()
        self.assertEqual((sum(map(len, listed.values())), len(listed)), (20, 14))
        for rows in listed.values():
            for r in rows:
                self.assertIn(r["change"], ("position", "add", "link"))
                self.assertTrue(r["member_key"].startswith("congreso/20"))
                self.assertEqual(bool(r["name_raw"]), r["change"] != "position")


if __name__ == "__main__":
    unittest.main()
