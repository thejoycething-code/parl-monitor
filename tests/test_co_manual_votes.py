"""Colombia: manual votes named in a Cámara acta's text (tools/co_manual_votes.py).

The announcements are from Gaceta 1211 of 2024 and 464 of 2026 (redjurista.com
text layer, read 15 December 2026)."""

import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db  # noqa: E402
from tools import co_manual_votes as man  # noqa: E402

IMPEDIMENTOS = """Subsecretario General, Raúl Enrique Ávila
Hernández:
Se cierra el registro, el resultado de la votación
es el siguiente:
Por el SÍ: 1 voto manual de la Representante Irma
Luz Herrera y 11 votos electrónicos, para un total de
12 votos por el SÍ.
Por el NO: han votado manualmente los
Representantes:
Catherine Juvinao
Luis Alberto Albán
=== page 21 ===
Gaceta del Congreso  1211 Miércoles, 28 de agosto de 2024 Página 21
Heráclito Landínez
Astrid Sánchez.
Para un total de 4 votos manuales por el NO,
72 votos electrónicos para un total por el NO de 76
votos.
Han sido negados los impedimentos, señor
Presidente.
"""

PONENCIA = """Se cierra el registro y el resultado es el siguiente...
Subsecretario General, Raúl Enrique Ávila
Hernández:
Por el SÍ han votado manualmente los
siguientes Representantes:
Julio César Triana Quintero
Libardo Cruz Casado.
Se retira el voto manual de Libardo Cruz, porque
lo hizo de manera electrónica.
Olga Lucía Velásquez, se retira el voto manual
de Olga Lucía Velásquez, porque lo hizo de manera
electrónica.
Leyla Rincón.
Para un total de 2 votos manuales por el SÍ. Y 83
votos digitales, para un total de 85 votos por el SÍ.
Cero votos manuales por el NO y 0 votos
digitales.
Y ha sido aprobado el informe de ponencia,
Presidente.
"""

# The Secretary's sum is wrong (19 + 79 is 98, not 108): never used.
MISADDED = """El resultado de la votación es el siguiente.
Por el Sí han votado manualmente los
siguientes Representantes:
Juan Camilo Londoño Barrera.
Para un total de 1 votos manuales por el Sí, 79
votos electrónicos para un total de 108 votos por el
Sí
Por el No 0 votos manuales 0 votos electrónicos.
Ha sido aprobado el título y la pregunta del
proyecto de ley, señor Presidente.
"""

MEMBERS = ["HERRERA RODRIGUEZ IRMA LUZ", "JUVINAO CLAVIJO CATHERINE", "ALBAN URBANO LUIS ALBERTO",
           "LANDINEZ SUAREZ HERACLITO", "SANCHEZ MONTES DE OCA ASTRID", "TRIANA QUINTERO JULIO CESAR",
           "CRUZ CASADO LIBARDO", "VELASQUEZ OLGA LUCIA", "RINCON TRUJILLO LEYLA MARLENY",
           "ESCAF TIJERINO AGMETH JOSE", "ESCAF TUERINO AGMETH JOSE", "LOPEZ SALAZAR KAREN JULIANA",
           "LOPEZ TENORIO JULIAN DAVID", "SANCHEZ PINTO ERIKA TATIANA"]


def key(name):
    return "camara/" + man.fold(name)


def store():
    conn = db.init_db(db.connect(":memory:"))
    for n in MEMBERS:
        conn.execute("INSERT INTO co_members (member_key, chamber, name, source) VALUES (?,?,?,?)",
                     (key(n), "camara", n, "test"))

    def register(ordinal, totals, status, dkey, votes):
        conn.execute("INSERT INTO co_registers (register_key, gaceta_key, ordinal, totals, rows, manual, status, "
                     "division_key) VALUES (?,?,?,?,?,?,?,?)",
                     ("2024/1211#{0}".format(ordinal), "2024/1211", ordinal, json.dumps(totals), "[]", 0, status,
                      dkey))
        if dkey:
            conn.execute("INSERT INTO co_divisions (division_key, chamber, date, question, yes, no) "
                         "VALUES (?,?,?,?,?,?)", (dkey, "camara", "2024-08-28", "q", 0, 0))
            conn.executemany("INSERT INTO co_votes (division_key, member_key, position) VALUES (?,?,?)",
                             [(dkey, key(n), p) for n, p in votes])

    register(1, {"yes": [11, 13.25], "no": [72, 86.75]}, "stored", "d1", [("SANCHEZ PINTO ERIKA TATIANA", "no")])
    register(2, {"yes": [90, 100.0]}, "gap", None, [])
    register(3, {"yes": [83, 100.0], "no": [0, 0]}, "stored", "d3", [("CRUZ CASADO LIBARDO", "yes")])
    # The escaf misspelling has fewer votes: the stored spelling stands for both.
    conn.execute("INSERT INTO co_votes (division_key, member_key, position) VALUES ('d0', ?, 'yes')",
                 (key("ESCAF TIJERINO AGMETH JOSE"),))
    return conn


class AnnouncementTest(unittest.TestCase):
    def test_names_counts_and_a_page_break(self):
        (ann,) = man.announcements(IMPEDIMENTOS)
        self.assertEqual(ann["yes"], (["Irma Luz Herrera"], 11, 12))
        self.assertEqual(ann["no"][0], ["Catherine Juvinao", "Luis Alberto Albán", "Heráclito Landínez",
                                        "Astrid Sánchez"])
        self.assertEqual(ann["no"][1:], (72, 76))

    def test_withdrawn_names_and_a_side_with_no_heading(self):
        (ann,) = man.announcements(PONENCIA)
        self.assertEqual(ann["yes"], (["Julio César Triana Quintero", "Leyla Rincón"], 83, 85))
        self.assertEqual(ann["no"], ([], 0, 0))

    def test_a_misadded_announcement_is_not_used(self):
        (ann,) = man.announcements(MISADDED)
        self.assertIsNone(ann["yes"])


class AddTest(unittest.TestCase):
    def test_added_to_the_register_whose_totals_are_the_electronic_counts(self):
        conn = store()
        done, added, left = man.apply_issue(conn, "2024/1211", IMPEDIMENTOS + PONENCIA, "2026-12-15",
                                            log=lambda *a: None)
        self.assertEqual((done, added, left), (2, 7, 0))
        d1 = dict(conn.execute("SELECT member_key, position FROM co_votes WHERE division_key='d1'"))
        self.assertEqual(d1[key("JUVINAO CLAVIJO CATHERINE")], "no")
        self.assertEqual(d1[key("HERRERA RODRIGUEZ IRMA LUZ")], "yes")
        self.assertEqual(tuple(conn.execute("SELECT yes, no FROM co_divisions WHERE division_key='d1'").fetchone()),
                         (1, 5))
        d3 = dict(conn.execute("SELECT member_key, position FROM co_votes WHERE division_key='d3'"))
        self.assertEqual(set(d3), {key("CRUZ CASADO LIBARDO"), key("TRIANA QUINTERO JULIO CESAR"),
                                   key("RINCON TRUJILLO LEYLA MARLENY")})
        note = conn.execute("SELECT note FROM co_registers WHERE register_key='2024/1211#1'").fetchone()[0]
        self.assertIn(man.MARK, note)
        # Done once: the issue is no longer owed, and a second pass adds nothing.
        man.close_issue(conn, "2024/1211")
        self.assertEqual(man.owed(conn), [])
        self.assertEqual(man.apply_issue(conn, "2024/1211", IMPEDIMENTOS, "2026-12-15", log=lambda *a: None),
                         (0, 0, 0))

    def test_members(self):
        people = man.members(store())
        self.assertEqual(people.find("Agmeth Escaf"), key("ESCAF TIJERINO AGMETH JOSE"))
        self.assertIsNone(people.find("Julián López"))       # Karen Juliana or Julián David
        self.assertEqual(people.find("Olga Lucía Velásquez"), key("VELASQUEZ OLGA LUCIA"))


SMALL = """
Se cierra el registro, el resultado de la votación es el siguiente:
Por el SÍ: 1 voto manual de la Representante Irma Luz Herrera y 2 votos electrónicos,
para un total de 3 votos por el SÍ.
Por el NO: 1 voto manual de la Representante Catherine Juvinao y 1 voto electrónico,
para un total de 2 votos por el NO.
Ha sido aprobado.
"""


class UnreadTotalsTest(unittest.TestCase):
    def store(self, rows, printed=None):
        conn = store()
        conn.execute("DELETE FROM co_registers")
        conn.execute("INSERT INTO co_gacetas (gaceta_key, year, number, kind) VALUES ('2024/1211', 2024, 1211, "
                     "'camara_acta')")
        conn.execute("INSERT INTO co_registers (register_key, gaceta_key, ordinal, date, time, question, totals, "
                     "rows, manual, status, note) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                     ("2024/1211#1", "2024/1211", 1, "2024-08-28", "10:01:02", "PL.233/24 IMPEDIMENTO",
                      json.dumps(printed or {}), json.dumps(rows), 0, "gap", "totals unreadable: {}"))
        return conn

    def test_stored_on_the_announced_counts_when_the_rows_tally(self):
        conn = self.store([["CRUZ CASADO LIBARDO", "SI"], ["VELASQUEZ OLGA LUCIA", "SI"],
                           ["SANCHEZ PINTO ERIKA TATIANA", "NO"]])
        self.assertEqual(man.owed(conn), ["2024/1211"])
        done, added, left = man.apply_issue(conn, "2024/1211", SMALL, "2026-12-15", log=lambda *a: None)
        self.assertEqual((done, added, left), (1, 2, 0))
        status, dkey = conn.execute("SELECT status, division_key FROM co_registers").fetchone()
        self.assertEqual(status, "stored")
        votes = dict(conn.execute("SELECT member_key, position FROM co_votes WHERE division_key=?", (dkey,)))
        self.assertEqual(votes[key("JUVINAO CLAVIJO CATHERINE")], "no")
        self.assertEqual(tuple(conn.execute("SELECT yes, no FROM co_divisions WHERE division_key=?",
                                            (dkey,)).fetchone()), (3, 2))
        man.close_issue(conn, "2024/1211")
        self.assertEqual(man.owed(conn), [])

    def test_left_when_the_rows_do_not_tally(self):
        conn = self.store([["CRUZ CASADO LIBARDO", "SI"], ["SANCHEZ PINTO ERIKA TATIANA", "NO"]])
        self.assertEqual(man.apply_issue(conn, "2024/1211", SMALL, "2026-12-15", log=lambda *a: None), (0, 0, 0))
        self.assertEqual(conn.execute("SELECT status FROM co_registers").fetchone()[0], "gap")
        man.close_issue(conn, "2024/1211")
        self.assertEqual(man.owed(conn), [])          # read once, not downloaded again

    def test_left_when_a_count_read_disagrees(self):
        conn = self.store([["CRUZ CASADO LIBARDO", "SI"], ["VELASQUEZ OLGA LUCIA", "SI"],
                           ["SANCHEZ PINTO ERIKA TATIANA", "NO"]], printed={"no": [2, 66.67]})
        self.assertEqual(man.apply_issue(conn, "2024/1211", SMALL, "2026-12-15", log=lambda *a: None), (0, 0, 0))


class GacetaHookTest(unittest.TestCase):
    def test_an_archived_text_is_used_when_the_clock_has_run_out_and_nothing_is_downloaded(self):
        from unittest import mock
        from tools import co_gaceta as g

        class Spent:
            seconds = 0

            def exhausted(self):
                return True

            def disclose(self, what, done):
                return " clock out, {0} {1}".format(done, what)
        conn = store()
        with mock.patch.object(g, "archived_text", return_value=IMPEDIMENTOS + PONENCIA), \
                mock.patch.object(g, "read_issue", side_effect=AssertionError("no download")):
            g.manual_votes(conn, object(), "2026-12-15", Spent(), log=lambda *a: None)
        self.assertEqual(man.owed(conn), [])
        with mock.patch.object(g, "archived_text", return_value=None), \
                mock.patch.object(g, "read_issue", side_effect=AssertionError("no download")):
            conn2 = store()
            g.manual_votes(conn2, object(), "2026-12-15", Spent(), log=lambda *a: None)
            self.assertEqual(man.owed(conn2), ["2024/1211"])


if __name__ == "__main__":
    unittest.main()
