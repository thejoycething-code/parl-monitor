"""Diputados roll calls from Data CP's dataset (tools/ar_datacp.py, 24 December
2026). Fixture: the first 12 rows of votes 4140 and 4141 (27 October 2021)
from the file Data CP emailed on 23 December 2026 (tests/fixtures/ar_datacp/);
two of 4141's ayes are made noes so the two votes' totals differ."""

import csv
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import ar_datacp as D  # noqa: E402
from src import ar_store, db  # noqa: E402

FX = os.path.join(ROOT, "tests", "fixtures", "ar_datacp", "sample.csv")


def quiet(*_a):
    pass


class ReadTests(unittest.TestCase):
    def test_votes_rows_and_totals(self):
        votes = D.read_votes(FX)
        self.assertEqual(sorted(votes), ["4140", "4141"])
        v = votes["4140"]
        self.assertEqual(v["date"], "2021-10-27")
        self.assertEqual(v["counts"], {"ayes": 10, "absent": 2})
        self.assertEqual(len(v["rows"]), 12)
        self.assertEqual(v["url"], "https://votaciones.hcdn.gob.ar/votacion/4140")
        self.assertIn(",", v["rows"][0]["diputado"])

    def test_the_committed_file_reads(self):
        path = os.path.join(ROOT, "data", "ar", "datacp", "votaciones-2021-2024.csv")
        votes = D.read_votes(path)
        self.assertEqual(len(votes), 20)
        self.assertIn("4146", votes)


class RunTests(unittest.TestCase):
    def setUp(self):
        self.conn = ar_store.ensure_schema(db.init_db(db.connect(":memory:")))
        with open(FX, encoding="utf-8") as f:
            for i, r in enumerate(csv.DictReader(f)):
                if r["numero_acta"] != "4140":
                    continue
                self.conn.execute("INSERT INTO ar_members (member_key, chamber, name) VALUES (?,?,?)",
                                  ("dip/T{0}".format(i), "diputados",
                                   "{0}, {1}".format(r["apellido"], r["nombre"]).upper()))
        self.dir = tempfile.mkdtemp()
        shutil.copy(FX, self.dir)

    def tearDown(self):
        shutil.rmtree(self.dir)

    def division(self, key, date, ayes, noes, abst):
        self.conn.execute("INSERT INTO ar_divisions (division_key, chamber, date, ayes, noes, abstentions) "
                          "VALUES (?,?,?,?,?,?)", (key, "diputados", date, ayes, noes, abst))

    def test_new_votes_are_stored_once_with_the_chambers_link(self):
        st = D.run(self.conn, self.dir, "2026-12-24", log=quiet)
        self.assertEqual((st["stored"], st["held"], st["gaps"]), (2, 0, 0))
        row = self.conn.execute("SELECT date, ayes, absent, source_url FROM ar_divisions "
                                "WHERE division_key='dip-acta-datacp-4140'").fetchone()
        self.assertEqual(tuple(row), ("2021-10-27", 10, 2, "https://votaciones.hcdn.gob.ar/votacion/4140"))
        n = self.conn.execute("SELECT count(*) FROM ar_votes WHERE division_key='dip-acta-datacp-4140'")
        self.assertEqual(n.fetchone()[0], 12)
        payload = self.conn.execute("SELECT payload FROM ar_reads WHERE read_key='datacp/4140'").fetchone()[0]
        self.assertIn("Data CP (UBA), CC BY 4.0", payload)
        again = D.run(self.conn, self.dir, "2026-12-25", log=quiet)
        self.assertEqual((again["stored"], again["held"]), (0, 2))

    def test_a_vote_stored_under_its_id_is_held_and_untouched(self):
        self.division("dip-vot-4140", "2021-10-27", 99, 0, 0)
        st = D.run(self.conn, self.dir, "2026-12-24", log=quiet)
        self.assertEqual((st["stored"], st["held"]), (1, 1))
        self.assertEqual(self.conn.execute("SELECT ayes FROM ar_divisions WHERE division_key='dip-vot-4140'")
                         .fetchone()[0], 99)
        self.assertIsNone(self.conn.execute("SELECT 1 FROM ar_divisions "
                                            "WHERE division_key='dip-acta-datacp-4140'").fetchone())

    def test_a_twin_with_the_same_totals_on_the_day_is_held(self):
        self.division("dip-vot-4142", "2021-10-27", 10, 0, None)   # 4140's totals: 10 ayes, 0 noes, none abstained
        st = D.run(self.conn, self.dir, "2026-12-24", log=quiet)
        self.assertEqual((st["stored"], st["held"]), (1, 1))
        keys = {k for (k,) in self.conn.execute("SELECT division_key FROM ar_divisions")}
        self.assertEqual(keys, {"dip-vot-4142", "dip-acta-datacp-4141"})

    def test_the_chambers_time_and_acta_number_are_used(self):
        with open(os.path.join(self.dir, "chamber-times.csv"), "w", encoding="utf-8") as f:
            f.write("numero_acta,time,acta_number,source\n4140,05:52,13,scan\n")
        st = D.run(self.conn, self.dir, "2026-12-24", log=quiet)
        self.assertEqual(st["files"], 1)
        row = self.conn.execute("SELECT time, acta_number FROM ar_divisions "
                                "WHERE division_key='dip-acta-datacp-4140'").fetchone()
        self.assertEqual(tuple(row), ("05:52", 13))

    def test_the_committed_times_name_three_votes(self):
        times = D.chamber_times(os.path.join(ROOT, "data", "ar", "datacp"))
        self.assertEqual(times, {"4140": ("05:52", 13), "4141": ("05:55", 14), "4146": ("08:51", 19)})

    def test_a_vote_stored_short_of_names_is_read_again_when_they_match(self):
        name = self.conn.execute("SELECT name FROM ar_members WHERE member_key='dip/T0'").fetchone()[0]
        self.conn.execute("DELETE FROM ar_members WHERE member_key='dip/T0'")   # the test roster only
        first = D.run(self.conn, self.dir, "2026-12-24", log=quiet)
        self.assertEqual(first["dropped"], 2)   # the same deputy, unmatched in both votes
        before = {k: self.conn.execute("SELECT count(*) FROM ar_votes WHERE division_key=?", (k,)).fetchone()[0]
                  for k in ("dip-acta-datacp-4140", "dip-acta-datacp-4141")}
        self.conn.execute("INSERT INTO ar_members (member_key, chamber, name) VALUES ('dip/T0', 'diputados', ?)",
                          (name,))
        again = D.run(self.conn, self.dir, "2026-12-25", log=quiet)
        self.assertEqual((again["stored"], again["refilled"], again["dropped"]), (0, 2, 0))
        for k, n in before.items():
            self.assertEqual(n, 11)
            self.assertEqual(self.conn.execute("SELECT count(*) FROM ar_votes WHERE division_key=?",
                                               (k,)).fetchone()[0], 12)
        third = D.run(self.conn, self.dir, "2026-12-26", log=quiet)
        self.assertEqual((third["stored"], third["refilled"], third["held"]), (0, 0, 2))

    def test_unmatched_names_are_counted_never_guessed(self):
        st = D.run(self.conn, self.dir, "2026-12-24", log=quiet)
        # 4141's deputies are not in this roster, except any who also voted in 4140.
        n = self.conn.execute("SELECT count(*) FROM ar_votes WHERE division_key='dip-acta-datacp-4141'")
        self.assertEqual(n.fetchone()[0] + st["dropped"], 12)


if __name__ == "__main__":
    unittest.main()
