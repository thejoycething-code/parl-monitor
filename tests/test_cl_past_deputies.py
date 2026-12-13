"""Chile: past deputies' names and parties, from the Cámara's list of every deputy (13 December 2026)."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import cl_rollcalls as c  # noqa: E402
from src import cl_store, db  # noqa: E402

QUIET = {"log": lambda *_: None}


def deputy(did, given, father, mother, sex, *spells):
    return ("<Diputado><Id>{0}</Id><Nombre>{1}</Nombre><Nombre2 /><ApellidoPaterno>{2}</ApellidoPaterno>"
            "<ApellidoMaterno>{3}</ApellidoMaterno><Sexo Valor='1'>{4}</Sexo><Militancias>{5}</Militancias>"
            "</Diputado>").format(did, given, father, mother, sex, "".join(
                "<Militancia><FechaInicio>{0}T00:00:00</FechaInicio><FechaTermino>{1}T23:59:59</FechaTermino>"
                "<Partido><Id>{2}</Id><Nombre>Partido {2}</Nombre><Alias>{2}</Alias></Partido></Militancia>".format(*s)
                for s in spells))


EVERYONE = ('<DiputadosColeccion xmlns="http://opendata.camara.cl/camaradiputados/v1">'
            + deputy(972, "GABRIEL", "BORIC", "FONT", "Masculino", ("2014-03-11", "2018-12-31", "IND"),
                     ("2019-01-01", "2022-03-10", "PCS"))
            + deputy(836, "MARCOS ANDRÉS", "ESPINOSA", "MONARDES", "Masculino", ("2006-03-11", "2022-03-10", "PR"))
            + deputy(5, "NADIE", "QUE", "VOTARA", "Masculino", ("1990-03-11", "1994-03-10", "X"))
            + "</DiputadosColeccion>").encode("utf-8")


class Client:
    def __init__(self, raw=EVERYONE):
        self.raw = raw

    def get_bytes(self, *a, **k):
        return self.raw


class PastDeputies(unittest.TestCase):
    def setUp(self):
        self.conn = conn = db.init_db(db.connect(":memory:"))
        cl_store.ensure_schema(conn)
        for key, name, date in (("D-972", "Ximena Vidal Lázaro", "2021-12-01"),
                                ("D-836", "Marcos Espinosa Monardes", "2014-03-05")):
            c.store_member(conn, {"member_key": key, "name": name}, "camara", "2026-11-16", as_of=date)
        conn.execute("INSERT INTO cl_party_spells VALUES ('D-972','PPD',NULL,'2010-03-11','2014-03-10')")
        for div, date in (("camara-1", "2015-06-01T11:00:00"), ("camara-2", "2018-12-31T18:00:00"),
                          ("camara-3", "2021-12-01T11:00:00"), ("senado-1", "2015-06-01")):
            conn.execute("INSERT INTO cl_divisions (division_key, chamber, date) VALUES (?,?,?)",
                         (div, div.split("-")[0], date))
            conn.execute("INSERT INTO cl_votes VALUES (?,'D-972','Afirmativo',NULL)", (div,))
        conn.execute("INSERT INTO cl_votes VALUES ('camara-1','D-836','En Contra','KEPT')")

    def member(self, key):
        return tuple(self.conn.execute("SELECT name, party, sex, as_of, last_seen FROM cl_members WHERE "
                                       "member_key=?", (key,)).fetchone())

    def test_another_persons_name_is_replaced_and_a_spelling_is_not(self):
        self.assertEqual(c.past_deputies(self.conn, Client(), "2026-12-13", **QUIET), (3, 1, 0))
        self.assertEqual(self.member("D-972"), ("GABRIEL BORIC FONT", "PCS", "Masculino", "2021-12-01", "2026-11-16"))
        self.assertEqual(self.member("D-836")[:3], ("Marcos Espinosa Monardes", "PR", "Masculino"))
        self.assertEqual([r[0] for r in self.conn.execute(
            "SELECT party FROM cl_party_spells WHERE member_key='D-972' ORDER BY start")], ["IND", "PCS"])
        self.assertIsNone(self.conn.execute("SELECT 1 FROM cl_members WHERE member_key='D-5'").fetchone())
        self.assertEqual(c.past_deputies(self.conn, Client(), "2026-12-14", **QUIET), (3, 0, 0))     # once

    def test_the_party_of_the_day(self):
        c.past_deputies(self.conn, Client(), "2026-12-13", **QUIET)
        self.assertEqual(c.fill_parties(self.conn, "2018-01-01", "2026-12-12"), 2)
        self.assertEqual(c.fill_parties(self.conn, "2010-01-01", "2017-12-31"), 1)
        self.assertEqual([tuple(r) for r in self.conn.execute(
            "SELECT division_key, member_key, position, party FROM cl_votes ORDER BY 1, 2")], [
                ("camara-1", "D-836", "En Contra", "KEPT"), ("camara-1", "D-972", "Afirmativo", "IND"),
                ("camara-2", "D-972", "Afirmativo", "IND"), ("camara-3", "D-972", "Afirmativo", "PCS"),
                ("senado-1", "D-972", "Afirmativo", None)])

    def test_a_list_that_is_not_one_changes_nothing(self):
        self.assertEqual(c.past_deputies(self.conn, Client(b"<html/>"), "2026-12-13", **QUIET), (0, 0, 1))
        self.assertEqual(self.member("D-972")[0], "Ximena Vidal Lázaro")


if __name__ == "__main__":
    unittest.main()
