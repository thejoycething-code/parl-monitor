"""The Chilean Senate's archived vote pages (tools/cl_senate_wayback.py)."""

import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import cl_rollcalls as clr  # noqa: E402
import cl_senate_wayback as w  # noqa: E402
from src import cl_store, db, filter as filt  # noqa: E402

TICK = '<img src="/appsenado/imag/visto.gif">'
ROW = ("<tr align=\"left\"><td>{0}</td><td>{1}</td><td>{2}</td><td>{3}</td><td>{4}</td></tr>")
PAGE = ("<strong>Sesi&oacute;n:</strong> 108 / 368 Martes 3 de Noviembre de 2020 a las 20:26 <br>"
        "<strong>Tema:</strong> Proyecto de ley sobre aborto (Boletines Nos 14.015-25 y 13.657-07)."
        "<table><tr><th>Senador</th><th>Si</th></tr>"
        + ROW.format("Aravena A., Carmen Gloria", TICK, " ", " ", " ")
        + ROW.format("Nadie N., Pedro", " ", TICK, " ", " ")
        + ROW.format("Ausente A., Juan", " ", " ", " ", " ") + "</table>")
MANDATE = {"member_key": "S-1219", "source_id": "1219", "name": "Carmen Gloria Aravena Acuña",
           "given": "Carmen Gloria", "surname1": "Aravena", "surname2": "Acuña",
           "start": "2018-03-11", "end": "2026-03-10"}


class ParseTests(unittest.TestCase):
    def test_a_page(self):
        v = w.parse_page(PAGE)
        self.assertEqual((v["date"], v["session"]), ("2020-11-03", "108/368"))
        self.assertEqual(v["boletines"], ["14015-25", "13657-07"])
        self.assertEqual(v["positions"], [{"name": "Aravena A., Carmen Gloria", "position": "Si"},
                                          {"name": "Nadie N., Pedro", "position": "No"}])

    def test_an_empty_capture_is_no_vote(self):
        self.assertIsNone(w.parse_page("<strong>Tema:</strong> <table></table>"))

    def test_the_senates_own_series_is_not_a_bill(self):
        self.assertEqual(w.boletines("acuerdo (Boletín N° S 1.892-12)"), [])
        self.assertEqual(w.boletines("ley N° 20.958-01"), [])

    def test_the_index(self):
        got = w.parse_cdx("20150101000000 http://x/?ac=detalleVotacion&votaid=3517\n"
                          "20160101000000 http://x/?ac=detalleVotacion&votaid=3517\n"
                          "20160101000000 http://x/?ac=detalleVotacion&votaid=670890\n")
        self.assertEqual([t for t, _ in got[3517]], ["20160101000000", "20150101000000"])
        self.assertEqual(list(got), [3517])


class NameTests(unittest.TestCase):
    ALLENDE = {"member_key": "S-985", "given": "María Isabel", "surname1": "Allende",
               "surname2": "Bussi"}

    def test_a_second_given_name_is_enough_when_only_one_fits(self):
        self.assertEqual(w.resolve([self.ALLENDE], "Allende B., Isabel")["member_key"], "S-985")
        self.assertIsNone(w.resolve([self.ALLENDE], "Allende C., Isabel"))
        self.assertIsNone(w.resolve([self.ALLENDE], "Allende B., Andrés"))
        self.assertIsNone(w.resolve([self.ALLENDE, dict(self.ALLENDE, member_key="S-1")],
                                    "Allende B., Isabel"))


class RelinkTests(unittest.TestCase):
    def test_a_printed_name_goes_to_its_senator_unless_the_vote_holds_them(self):
        conn = cl_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))
        clr.store_member(conn, {"member_key": "S-?aravena a., carmen gloria",
                                "name": "Aravena A., Carmen Gloria"}, "senado", "2026-01-01")
        clr.store_member(conn, {"member_key": "S-?nadie n., pedro", "name": "Nadie N., Pedro"},
                         "senado", "2026-01-01")
        for key, keys in (("senado-1", ["S-?aravena a., carmen gloria", "S-?nadie n., pedro"]),
                          ("senado-2", ["S-?aravena a., carmen gloria", "S-1219"])):
            conn.execute("INSERT INTO cl_divisions (division_key, chamber, date) "
                         "VALUES (?, 'senado', '2025-05-06')", (key,))
            for k in keys:
                conn.execute("INSERT INTO cl_votes (division_key, member_key, position) "
                             "VALUES (?,?,'Si')", (key, k))
        self.assertEqual(w.relink(conn, [MANDATE], {}), (1, 1, ["Nadie N., Pedro"]))
        self.assertEqual(sorted(conn.execute("SELECT division_key, member_key FROM cl_votes")), [
            ("senado-1", "S-1219"), ("senado-1", "S-?nadie n., pedro"),
            ("senado-2", "S-1219"), ("senado-2", "S-?aravena a., carmen gloria")])


class OneIdTests(unittest.TestCase):
    def test_a_senator_with_two_ids_is_read_under_the_senates(self):
        row = {k: {"value": v} for k, v in (("sen", "1264"), ("start", "2026-03-11"),
                                            ("given", "Andrés"), ("s1", "Longton"), ("s2", "Herrera"))}
        doc = {"results": {"bindings": [row]}}
        self.assertEqual(w.parse_mandates(doc)[0]["member_key"], "S-1512")
        self.assertEqual(clr.parse_bcn_senators(doc)[0]["member_key"], "S-1512")

    def test_votes_under_the_other_id_move_unless_the_vote_holds_both(self):
        conn = cl_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))
        for k in ("S-1264", "S-1512"):
            clr.store_member(conn, {"member_key": k, "name": "Andrés Longton Herrera"}, "senado",
                             "2026-11-19")
        for div, k in (("d1", "S-1264"), ("d1", "S-1512"), ("d2", "S-1264")):
            conn.execute("INSERT INTO cl_votes (division_key, member_key, position) "
                         "VALUES (?,?,'Si')", (div, k))
        self.assertEqual(cl_store.one_senate_id(conn), 1)
        self.assertEqual(cl_store.one_senate_id(conn), 0)
        self.assertEqual(sorted(tuple(r) for r in conn.execute(
            "SELECT division_key, member_key FROM cl_votes")),
            [("d1", "S-1264"), ("d1", "S-1512"), ("d2", "S-1512")])


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.conn = cl_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))
        self.tax = filt.load_taxonomy(clr.taxonomy_path(), country="cl")

    def store(self):
        return w.store_page(self.conn, 8050, w.parse_page(PAGE), [MANDATE],
                            {"1219": [{"party": "RN", "start": "2018-01-01", "end": None}]},
                            self.tax, "2026-12-11")

    def test_a_vote_its_senators_and_a_name_not_guessed(self):
        status, ours, lost = self.store()
        self.assertEqual((status, ours, lost), ("ok", True, ["Nadie N., Pedro"]))
        self.assertEqual(self.conn.execute(
            "SELECT yes, no, abstain, paired, boletin FROM cl_divisions").fetchall(),
            [(1, 1, 0, 0, "14015-25")])
        self.assertEqual(sorted(self.conn.execute(
            "SELECT member_key, position, party FROM cl_votes").fetchall()),
            [("S-1219", "Si", "RN"), ("S-?nadie n., pedro", "No", None)])
        self.assertEqual(self.conn.execute("SELECT last_seen FROM cl_members WHERE "
                                           "member_key='S-1219'").fetchone()[0], "2020-11-03")

    def test_a_sitting_senators_row_is_untouched(self):
        clr.store_member(self.conn, MANDATE, "senado", "2026-12-01")
        self.store()
        self.assertEqual(self.conn.execute("SELECT last_seen FROM cl_members WHERE "
                                           "member_key='S-1219'").fetchone()[0], "2026-12-01")

    def test_a_vote_is_held_once_whichever_source_came_first(self):
        live = {"session": "108/368", "date": "2020-11-03", "text": "x", "yes": 1, "no": 1,
                "abstain": 0, "paired": 0, "quorum": None, "kind": None, "stage": None,
                "positions": []}
        self.store()
        got = clr.store_senate_votes(self.conn, self.tax, "14015-25", [live],
                                     clr.SenatorIndex([]), "2026-12-11", set())
        self.assertEqual(got, (0, 0))
        self.conn.execute("DELETE FROM cl_divisions")
        clr.store_senate_votes(self.conn, self.tax, "14015-25", [live], clr.SenatorIndex([]),
                               "2026-12-11", set())
        self.assertEqual(self.store()[0], "held")


if __name__ == "__main__":
    unittest.main()
