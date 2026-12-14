"""Newly reviewed division facts applied to stored votes
(tools/prov_apply_reviewed.py): Yukon's five votes one name short of, or one
under, the Journals' count, settled from the Hansard poll."""

import importlib.util
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "prov_apply_reviewed", os.path.join(ROOT, "tools", "prov_apply_reviewed.py"))
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

YEAS = ["Pasloski", "Dixon", "Moorcroft", "Elias", "Cathers", "White", "Taylor", "Nixon", "Tredger", "Kent",
        "McLeod", "Silver", "Istchenko"]
OWED = "* one member's vote unknown, the printed names trusted: Yea: 13 name(s) read, 14 printed"


class ApplyReviewed(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(db.connect(":memory:"))
        for name in YEAS + ["Graham"]:
            key = "doug-graham" if name == "Graham" else name.lower()
            self.conn.execute("INSERT INTO prov_members (member_key, prov, name, given, surname) "
                              "VALUES (?, 'yt', ?, 'X', ?)", (key, "X " + name, name))
            self.conn.execute("INSERT INTO prov_member_terms (prov, member_key, legislature, party, riding) "
                              "VALUES ('yt', ?, 33, 'P', ?)", (key, name))

    def division(self, key, labels, yeas=14, date="2016-04-20", url="https://example.test/j.pdf#No.257"):
        self.conn.execute(
            "INSERT INTO prov_divisions (division_key, prov, legislature, session, date, seq, kind, yeas, nays, "
            "source_url, positions_ok, tally_note) VALUES (?, 'yt', 33, 1, ?, '2', 'recorded', ?, 0, ?, 1, ?)",
            (key, date, yeas, url, OWED))
        self.conn.execute("INSERT INTO prov_sittings (sitting_key, prov, date, record_url, status) "
                          "VALUES (?, 'yt', ?, ?, 'gap')", (key[:-2], date, url))
        for k, label in enumerate(labels, 1):
            self.conn.execute("INSERT INTO prov_votes (division_key, position, ordinal, raw_label, member_key, how) "
                              "VALUES (?, 'Yea', ?, ?, ?, 'as read')", (key, k, label, label.lower()))
        self.conn.commit()          # stored votes are committed rows: a dry run rolls back only its own work

    def row(self, key):
        return tuple(self.conn.execute("SELECT yeas, positions_ok, tally_note, (SELECT count(*) FROM prov_votes v "
                                 "WHERE v.division_key=d.division_key) FROM prov_divisions d WHERE division_key=?",
                                 (key,)).fetchone())

    def run_tool(self, **kw):
        return tool.run(self.conn, "yt", log=lambda *_: None, **kw)

    def test_the_member_the_hansard_names_is_added(self):
        key = "yt-33-1-2016-04-20-2"
        self.division(key, YEAS)
        self.assertEqual(self.run_tool(), 1)
        yeas, ok, note, n = self.row(key)
        self.assertEqual((yeas, ok, n), (14, 1, 14))
        self.assertFalse(note.startswith("*"))
        self.assertEqual(self.conn.execute("SELECT raw_label, member_key FROM prov_votes WHERE ordinal=14").fetchone()[:],
                         ("[not printed]", "doug-graham"))
        self.assertEqual(self.conn.execute("SELECT count(*) FROM prov_votes WHERE how='as read'").fetchone()[0], 13)
        self.assertEqual(self.conn.execute("SELECT status FROM prov_sittings").fetchone()[0], "ok")
        self.assertEqual(self.run_tool(), 0)                      # nothing left to settle

    def test_a_vote_that_still_fails_is_left_as_it_was(self):
        key = "yt-33-1-2016-04-20-2"
        self.division(key, YEAS[:-1])                             # two short: the one addition is not enough
        self.assertEqual(self.run_tool(), 0)
        self.assertEqual(self.row(key), (14, 1, OWED, 12))
        self.assertEqual(self.conn.execute("SELECT status FROM prov_sittings").fetchone()[0], "gap")

    ROLL = ["Silver", "McPhee", "Pillai", "McLean", "Frost", "Gallina", "Adel", "Mostyn", "Streicker", "Hutton",
            "Hassard", "Kent", "McLeod", "Van Bibber", "Cathers", "White"]

    def throne_speech(self, yeas=None):
        """12 January 2017: no name and no total read from the Journals."""
        for name in self.ROLL:
            key = {"McLean": "jeanie-mclean"}.get(name, name.lower().replace(" ", "-"))
            self.conn.execute("INSERT OR IGNORE INTO prov_members (member_key, prov, name, given, surname) "
                              "VALUES (?, 'yt', ?, 'X', ?)", (key, "X " + name, name))
            self.conn.execute("INSERT INTO prov_member_terms (prov, member_key, legislature, party, riding) "
                              "VALUES ('yt', ?, 34, 'P', ?)", (key, name))
        key = "yt-34-2-2017-01-12-1"
        self.division(key, [], yeas=yeas, date="2017-01-12")
        self.conn.execute("UPDATE prov_divisions SET legislature=34, session=2, nays=NULL, positions_ok=0, "
                          "tally_note='no NAY list after the YEA list; no printed totals'")
        return key

    def test_a_vote_with_nothing_from_the_journals_is_taken_from_the_hansard_roll(self):
        key = self.throne_speech()
        self.assertEqual(self.run_tool(), 1)
        yeas, ok, note, n = self.row(key)
        self.assertEqual((yeas, ok, n), (16, 1, 16))
        self.assertIn("from the Hansard poll alone", note)
        self.assertFalse(note.startswith("*"))
        self.assertEqual(self.conn.execute("SELECT count(DISTINCT member_key) FROM prov_votes").fetchone()[0], 16)
        self.assertEqual(self.conn.execute("SELECT member_key FROM prov_votes WHERE raw_label='Dendys'").fetchone()[0],
                         "jeanie-mclean")

    def test_a_roll_never_replaces_what_the_record_gives(self):
        key = self.throne_speech(yeas=15)                          # the record states a total of its own
        self.assertEqual(self.run_tool(), 0)
        self.assertEqual(self.row(key)[0::3], (15, 0))

    def test_no_reviewed_fact_and_a_dry_run_change_nothing(self):
        self.division("yt-33-1-2016-04-20-2", YEAS)
        self.division("yt-33-1-2016-04-21-2", YEAS, date="2016-04-21", url="https://example.test/j.pdf#No.258")
        self.assertEqual(self.run_tool(dry_run=True), 1)
        for key in ("yt-33-1-2016-04-20-2", "yt-33-1-2016-04-21-2"):
            self.assertEqual(self.row(key), (14, 1, OWED, 13))


if __name__ == "__main__":
    unittest.main()
