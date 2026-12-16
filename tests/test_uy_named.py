"""Uruguay's votes by name, on the two sittings that printed them (16 December 2026)."""
import collections
import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import uy_diario as ud  # noqa: E402
from src import courts, db, uy_named as un  # noqa: E402

TODAY = "2026-12-16"


def fixture(name):
    with open(os.path.join(ROOT, "tests", "fixtures", "uy", name), encoding="utf-8") as fh:
        return fh.read()


ABORTION, EUTHANASIA = fixture("diario-3546-excerpt.txt"), fixture("diario-4422-excerpt.txt")


def sides(roll):
    return collections.Counter((n["party"], n["position"]) for n in roll["names"])


class RollTests(unittest.TestCase):
    def read(self, text, date):
        return un.parse(text, ud.words_to_int, un.term_list(None, date))

    def test_abortion_4_november_2008(self):
        first, article8 = self.read(ABORTION, "2008-11-04")
        self.assertEqual((first["yes"], first["no"], first["status"], len(first["names"])), (49, 48, "agrees", 97))
        self.assertEqual(sides(first), {
            ("Frente Amplio", "Afirmativa"): 49, ("Frente Amplio", "Negativa"): 2, ("Partido Nacional", "Negativa"): 36,
            ("Partido Colorado", "Negativa"): 9, ("Partido Independiente", "Negativa"): 1})
        by = {n["name"]: n for n in first["names"]}
        self.assertEqual([by[n]["position"] for n in ("Víctor Semproni", "Daniel Bianchi", "Eleonora Bianchi")],
                         ["Negativa", "Negativa", "Afirmativa"])
        self.assertIn("Fernando Longo", by)                    # 'LONGO FONSALÍAS'
        self.assertIn("Julio César Fernández", by)             # 'FERNÁNDEZ': Eduardo had left, Peña Fernández answered
        self.assertEqual(first["names"][-1]["name"], "Alberto Perdomo Gamarra")     # the chair, last
        # Called from Z to A; Álvarez López says 'Voto totalmente convencido este artículo', and no side
        self.assertEqual((article8["yes"], article8["no"], article8["status"], article8["unknown"]),
                         (49, 48, "one short", "Afirmativa"))
        blank = [n for n in article8["names"] if not n["position"]]
        self.assertEqual([(n["name"], n["party"]) for n in blank], [("Pablo Álvarez López", "Frente Amplio")])
        self.assertTrue(blank[0]["words"].startswith("Voto totalmente convencido este artículo"))

    def test_euthanasia_5_october_2022(self):
        roll, = self.read(EUTHANASIA, "2022-10-05")
        self.assertEqual((roll["yes"], roll["no"], roll["status"], len(roll["names"])), (57, 39, "agrees", 96))
        self.assertTrue(all(n["name"] and n["party"] for n in roll["names"]))
        self.assertEqual(sides(roll)[("Frente Amplio", "Afirmativa")], 41)
        self.assertEqual(sides(roll)[("Cabildo Abierto", "Negativa")], 11)
        by = {n["name"]: n["position"] for n in roll["names"]}
        self.assertEqual((by["Margarita Libschitz Suárez"], by["Alfonso Lereté"]), ("Afirmativa", "Negativa"))
        self.assertIn("Rodrigo Albernaz Pereira", by)          # the list of those present has 'Albern az'

    def test_a_count_that_does_not_add_up_keeps_no_name(self):
        for gone, status, held in (("SEÑOR AITA (Ubaldo).-", "one short", 95), (None, "does not add up", 0)):
            text = EUTHANASIA.replace("SEÑOR AITA (Ubaldo).-", "Señor Aita:")
            if not gone:
                text = text.replace("SEÑOR ALBERNAZ PEREIRA (Rodrigo).-", "Señor Albernaz:")
            roll, = self.read(text, "2022-10-05")
            self.assertEqual((roll["status"], len(roll["names"])), (status, held))

    def test_an_election_called_by_name_is_not_a_vote(self):
        self.assertEqual(self.read("(Se toma en el siguiente orden:)\nSEÑOR AITA (Ubaldo).- Por el señor Viviano.\n"
                                   "Han votado noventa señores representantes: todos por el señor Viviano.", "2022-03-01"), [])

    def test_answers(self):
        for words, side in (("Afirmativa, y voy a fundar el voto.", "Afirmativa"), ("Neg ativo.", "Negativa"),
                            ("Con convicción mi voto es afirmativo.", "Afirmativa"), ("Pido la palabra.", None),
                            ("Voto convencido.", None)):
            self.assertEqual(un.answer(words), side, words)


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(sqlite3.connect(":memory:"))
        self.tax = courts.load_taxonomy("uy")

    def test_stored_once_beside_the_totals(self):
        for _ in (1, 2):
            ud.store_named(self.conn, 3546, "2008-11-04", ABORTION, self.tax, TODAY, "https://x/3546")
        rows = self.conn.execute("SELECT division_key, section_no, yes, no, status, areas, section_title, "
                                 "question FROM uy_named_divisions").fetchall()
        self.assertEqual([r[:5] for r in rows], [("uy-rep-3546-1", 34, 49, 48, "agrees"),
                                                 ("uy-rep-3546-2", 34, 49, 48, "one short")])
        self.assertEqual(json.loads(rows[0][5]), [1])
        self.assertEqual(rows[0][6], "Defensa del derecho a la salud sexual y reproductiva. (Normas).")   # it runs on
        self.assertIn("discusión particular", rows[0][7])
        self.assertIn("nominal", rows[1][7])
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM uy_named_votes").fetchone()[0], 97 + 97)
        self.assertEqual(self.conn.execute("SELECT rolls FROM uy_named_reads").fetchone()[0], 2)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM uy_diario_votes").fetchone()[0], 0)

    def test_a_worse_reading_never_replaces_names_held(self):
        ud.store_named(self.conn, 4422, "2022-10-05", EUTHANASIA, self.tax, TODAY)
        ud.store_named(self.conn, 4422, "2022-10-05", EUTHANASIA.replace(".- Negativo.", ". Negativo."), self.tax, TODAY)
        self.assertEqual(self.conn.execute("SELECT status FROM uy_named_divisions").fetchone()[0], "agrees")
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM uy_named_votes").fetchone()[0], 96)

    def test_which_diarios_are_read_again(self):
        for diario, date, areas in ((4422, "2022-10-05", "[2]"), (4423, "2022-10-06", "[]")):
            self.conn.execute("INSERT INTO uy_sittings (chamber, diario, date, url) VALUES ('representantes',?,?,'https://x/d')",
                              (diario, date))
            self.conn.execute("INSERT INTO uy_diario_votes (chamber, diario, seq, date, areas) VALUES ('representantes',?,1,?,?)",
                              (diario, date, areas))
        self.assertEqual([r[0] for r in ud.named_pending(self.conn, "2020-02-15", "9999")], [4422])
        self.assertEqual(len(ud.named_pending(self.conn, "2008-10-01", "2008-12-31")), 10)
        ud.store_named(self.conn, 4422, "2022-10-05", EUTHANASIA, self.tax, TODAY)
        self.assertEqual(ud.named_pending(self.conn, "2020-02-15", "9999"), [])


if __name__ == "__main__":
    unittest.main()
