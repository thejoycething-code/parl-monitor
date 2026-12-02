"""Diputados roll calls from votaciones-ar-datasets (tools/ar_votaciones_ds.py, 28 November 2026)."""

import io
import os
import sys
import unittest
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import ar_argdatos as AD  # noqa: E402
import ar_hcdn_actas as A  # noqa: E402
import ar_rollcalls as arr  # noqa: E402
import ar_votaciones_ds as VDS  # noqa: E402
from src import ar_store, db  # noqa: E402

VOTACIONES = (
    '"id","date","period","meeting","record","title","type","president","affirmativeCount","negativeCount",'
    '"abstentionCount","absentCount","result","recordUrl","detailsUrl","videoUrl"\n'
    '1839,"2016-04-06 15:37:26",134,2,3,"Moción de Orden solicitada por la Diputada BREGMAN, Myriam.",'
    '"Votación Nominal","MONZÓ, Emilio",1,2,1,0,"NEGATIVO",'
    '"https://votaciones.hcdn.gob.ar/proxy/pdf/2016/134OT01_03_R02.pdf","/votacion/1839",\n'
    '1839,"2016-04-06 15:37:26",134,2,3,"Moción de Orden solicitada por la Diputada BREGMAN, Myriam.",'
    '"Votación Nominal","MONZÓ, Emilio",1,2,1,0,"NEGATIVO",'
    '"https://votaciones.hcdn.gob.ar/proxy/pdf/2016/134OT01_03_R02.pdf","/votacion/1839",\n'
    '1900,"2016-05-04 18:10:02",134,5,1,"Expediente 0012-PE-2016. Votación en general.","Votación Nominal",'
    '"MONZÓ, Emilio",1,0,0,0,"AFIRMATIVO","https://votaciones.hcdn.gob.ar/proxy/pdf/2016/x.pdf",'
    '"/votacion/1900",\n')
HEAD = '"date","votingId","legislator","party","region","vote","photoUrl","videoUrl"\n'
VOTOS = HEAD + (
    '"2016-04-06 15:37:26",1839,"ABRAHAM, Alejandro","Frente para la Victoria - PJ","Mendoza","AFIRMATIVO",,\n'
    '"2016-04-06 15:37:26",1839,"NUÑEZ, José Carlos","Unión PRO","Santa Fe","NEGATIVO",,\n'
    '"2016-04-06 15:37:26",1839,"ACERENZA, Samanta","Unión PRO","Buenos Aires","NEGATIVO",,\n'
    '"2016-04-06 15:37:26",1839,"LOPEZ, Maria","X","Salta","ABSTENCION",,\n'
    '"2016-05-04 18:10:02",1900,"ABRAHAM, Alejandro","Frente para la Victoria - PJ","Mendoza","AFIRMATIVO",,\n')


class VotacionesDsTests(unittest.TestCase):
    def setUp(self):
        self.conn = ar_store.ensure_schema(db.init_db(db.connect(":memory:")))
        for key, name in (("dip/HCDN1", "ABRAHAM, ALEJANDRO"), ("dip/HCDN2", "NUEZ, JOSE CARLOS"),
                          ("dip/HCDN3", "ACERENZA, SAMANTA MARIA CELESTE"), ("dip/HCDN4", "LOPEZ, MARIA"),
                          ("dip/HCDN5", "LOPEZ, MARIA")):
            self.conn.execute("INSERT INTO ar_members (member_key, chamber, name) VALUES (?,?,?)",
                              (key, "diputados", name))

    def store(self, held=None):
        with redirect_stdout(io.StringIO()):
            return VDS.store_year(self.conn, 2016, VDS.parse_votaciones(VOTACIONES), VDS.parse_votos(VOTOS),
                                  A.roster_index(self.conn), held or {}, "2026-11-28",
                                  arr.load_terms(), arr.empty_watchlist())

    def test_a_year_is_stored_once_per_vote_with_names_matched(self):
        self.assertEqual(self.store(), (2, 0, 4, 1))
        d = tuple(self.conn.execute(
            "SELECT chamber, date, time, ayes, noes, source_url FROM ar_divisions "
            "WHERE division_key='dip-vot-1839'").fetchone())
        self.assertEqual(d, ("diputados", "2016-04-06", "15:37", 1, 2,
                             "https://votaciones.hcdn.gob.ar/proxy/pdf/2016/134OT01_03_R02.pdf"))
        votes = sorted(tuple(r) for r in self.conn.execute(
            "SELECT member_key, position FROM ar_votes WHERE division_key='dip-vot-1839'"))
        # The lost Ñ ('NUEZ') and the shorter given names match; two LOPEZ, MARIA: dropped.
        self.assertEqual(votes, [("dip/HCDN1", "AFIRMATIVO"), ("dip/HCDN2", "NEGATIVO"),
                                 ("dip/HCDN3", "NEGATIVO")])
        exp = self.conn.execute("SELECT exp_keys FROM ar_divisions WHERE division_key='dip-vot-1900'").fetchone()[0]
        self.assertIn("dip/12-PE-2016", exp)
        read = self.conn.execute("SELECT payload FROM ar_reads WHERE read_key='vds-year/2016'").fetchone()[0]
        self.assertIn("MIT", read)

    def test_a_vote_another_route_holds_is_not_doubled(self):
        self.conn.execute("INSERT INTO ar_divisions (division_key, chamber, date, time, first_seen, last_seen) "
                          "VALUES ('dip-acta-1', 'diputados', '2016-04-06', '15:39', 'x', 'x')")
        held = VDS.held_times(self.conn)
        self.assertEqual(self.store(held)[:2], (1, 1))
        self.assertIsNone(self.conn.execute("SELECT 1 FROM ar_divisions WHERE division_key='dip-vot-1839'").fetchone())
        self.assertTrue(VDS.already_held({"2016-05-04": [VDS._minutes("2016-05-04", "21:11")]},
                                         "2016-05-04 18:10:02"))      # a UTC reading, three hours out
        self.assertFalse(VDS.already_held(held, "2016-04-06 16:00:00"))

    def test_years_read_once(self):
        self.assertEqual(VDS.years_to_read(self.conn, 2018), [2018, 2019])
        self.store()
        self.assertEqual(VDS.years_to_read(self.conn, 2016), [2017, 2018, 2019])

    def test_lost_letters_match_in_argdatos_too(self):
        roster = A.roster_index(self.conn)
        self.assertEqual(AD.match_name("Nuñez, José Carlos", roster), "dip/HCDN2")
        self.assertIsNone(AD.match_name("Lopez, Maria", roster))

    def test_initials_missing_first_names_and_terms(self):
        rows = (("dip/HCDN6", "BALDASSI, HECTOR W.", "2021-12-10", "2025-12-09"),
                ("dip/HCDN7", "TAILHADE, RODOLFO", "2023-12-10", "2027-12-09"),
                ("dip/HCDN8", "ALONSO, LAURA", "2013-12-10", "2017-12-09"),
                ("dip/HCDN9", "ALONSO, LAURA V.", "2017-12-10", "2021-12-09"))
        for key, name, a, b in rows:
            self.conn.execute("INSERT INTO ar_members (member_key, chamber, name, term_start, term_end) "
                              "VALUES (?,?,?,?,?)", (key, "diputados", name, a, b))
        roster, terms = A.roster_index(self.conn), AD.terms_index(self.conn)
        self.assertEqual(AD.match_name("BALDASSI, Héctor Walter", roster), "dip/HCDN6")
        self.assertEqual(AD.match_name("TAILHADE, Luis Rodolfo", roster), "dip/HCDN7")
        self.assertIsNone(AD.match_name("ALONSO, Laura Valeria", roster))           # two fit, no date
        self.assertEqual(AD.match_name("ALONSO, Laura Valeria", roster, "2016-05-04", terms), "dip/HCDN8")
        self.assertEqual(AD.match_name("ALONSO, Laura Valeria", roster, "2018-05-04", terms), "dip/HCDN9")
        self.assertIsNone(AD.match_name("ALONSO, Laura Valeria", roster, "2010-05-04", terms))
        self.assertIsNone(AD.match_name("BALDASSI, Juan", roster))
        self.assertIsNone(AD.match_name("LEGISLADOR, A DESIGNAR", roster))

    def test_nicknames_and_former_deputies_from_the_dataset_list(self):
        self.conn.execute("INSERT INTO ar_members (member_key, chamber, name) VALUES "
                          "('dip/HCDN2359','diputados','BAHILLO, JUAN JOSE'), "
                          "('dip/HCDN0972','diputados','AGUIRRE, HILDA')")
        roster = A.roster_index(self.conn)
        self.assertEqual(AD.match_name("BAHILLO, Juanjo", roster), "dip/HCDN2359")
        deputies = (',legislador_id,id_hcdn,legislador,Afirmativos,Negativos,Abstenciones,Ausencias,Total,url_hcdn\n'
                    '1,1643,1685,"ZAMORA, Claudia",66,13,1,88,168,u\n'
                    '2,1,77,"AGUIRRE DE SORIA, Hilda Clelia",1,1,1,1,4,u\n'
                    '3,2,162,"xx BORRAR, Manuel Isauro",1,1,1,1,4,u\n'
                    '4,3,99,"LEGISLADOR, A DESIGNAR",1,1,1,1,4,u\n'
                    '5,4,98,"NUÑEZ, José Carlos",1,1,1,1,4,u\n'
                    '6,5,97,"PEREZ, Ana",1,1,1,1,4,u\n')
        wanted = {A._name_key(n) for n in ("ZAMORA, Claudia", "AGUIRRE DE SORIA, Hilda Clelia",
                                           "xx BORRAR, Manuel Isauro", "LEGISLADOR, A DESIGNAR",
                                           "NUÑEZ, José Carlos")}
        added = VDS.add_former(self.conn, deputies, roster, "2026-12-02", wanted)
        self.assertEqual(added, ["ZAMORA, Claudia"])     # PEREZ casts no vote this year
        self.assertEqual(AD.match_name("ZAMORA, Claudia", roster), "dip/VOT1685")
        self.assertEqual(self.conn.execute("SELECT name FROM ar_members WHERE member_key='dip/VOT1685'").fetchone()[0],
                         "ZAMORA, CLAUDIA")

    def test_a_better_matcher_reads_every_year_again(self):
        self.conn.execute("INSERT INTO ar_reads VALUES ('vds-year/2019','vds-year','{\"matcher\": 2}','x')")
        self.assertEqual(VDS.years_to_read(self.conn, 2019), [2019])
        self.assertEqual(VDS.MATCHER, AD.MATCHER)

    def test_the_weekly_runs_it_on_the_mini_only(self):
        job = open(os.path.join(ROOT, "jobs", "ar-weekly.sh"), encoding="utf-8").read()
        self.assertIn("python3 tools/ar_votaciones_ds.py", job)
        self.assertNotIn("hcdn", VDS.BASE)


if __name__ == "__main__":
    unittest.main()
