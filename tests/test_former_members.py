"""The party of speakers the rosters do not cover (src/former_members.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import db, former_members as fm  # noqa: E402


class FormerMembersTests(unittest.TestCase):
    def test_a_word_broken_in_two(self):
        for name, date, found in (("Luis Manuel He nríquez Beato", "2020-12-03", True),
                                  ("José Horac io Rodríguez", "2020-11-18", True),
                                  ("Jesús Bi envenido Ogando Gil", "2021-12-16", True),
                                  ("Luis Antonio Varga s Ramírez participó en el debate y", "2021-07-21", True),
                                  ("Luis Manuel He nríquez Beato", "2010-12-03", False),
                                  ("Máximo", "2022-08-24", False)):
            self.assertEqual(fm.split(name, date, "do") is not None, found, name)

    def test_bolivias_substitutes(self):
        known = fm.load("bo")
        for name, date, party in (("Villarroel Salvatierra Caleb", "2025-10-01", "Creemos"),
                                  ("Rodríguez Amurrio Juan Gonzalo", "2023-12-08", "Comunidad Ciudadana"),
                                  ("Gabriel Corvera Sittyc", "2026-09-09", "Unidad"),
                                  ("Lissa Amanda Claros Lora", "2024-10-10", "Comunidad Ciudadana"),
                                  ("Lissa Amanda Claros Lora", "2026-02-05", "Alianza Libre"),     # moved between terms
                                  ("Rodrigo Paz Pereira", "2026-02-05", None),                     # the President
                                  ("Gimber Zeballos Lijeron", "2026-04-08", None)):
            self.assertEqual(fm.party_of(name, date, known), party, name)

    def test_every_list_reads(self):
        for cc in ("bo", "do", "ec", "gt", "hn", "uy"):
            rows = fm.load(cc)
            self.assertGreater(len(rows), 100, cc)
            for start, end, words, party in rows:
                self.assertRegex(start, r"^\d{4}-\d\d-\d\d$")
                self.assertLess(start, end)
                self.assertTrue(len(words) and party)
        self.assertEqual(fm.load("xx"), [])

    def test_who_fits(self):
        hn = fm.load("hn")
        self.assertEqual(fm.party_of("José Celín Discua Elvir", "2012-07-20", hn), "PARTIDO NACIONAL DE HONDURAS")
        self.assertIsNone(fm.party_of("José Celín Discua Elvir", "2023-07-20", hn))      # no list of that term
        self.assertIsNone(fm.party_of("Discua", "2012-07-20", hn))                       # one word names nobody
        two = [("2020-01-01", "2024-01-01", fm.key("Ana Ruiz Pérez"), "A"), ("2020-01-01", "2024-01-01", fm.key("Ana Ruiz Gil"), "B")]
        self.assertIsNone(fm.party_of("Ana Ruiz", "2021-01-01", two))
        self.assertEqual(fm.party_of("Ana Ruíz Gil", "2021-01-01", two), "B")

    def test_a_scans_slip(self):
        ec = fm.load("ec")
        for name, date, party in (("Maita Zapata Áivcni", "2022-06-01", "Pachakutik"), ("Gudiño Mena Zobe,ida", "2014-05-06", "Alianza PAIS"),
                                  ("Samaniego Maigua Fré^nklin", "2018-05-31", "Revolución Ciudadana"),
                                  ("Cárdenas Espinoza Pablo Carlos", "2017-06-08", None),     # not Juan Jorge Cárdenas Espinoza
                                  ("Carrión", "2017-09-07", None), ("Lopez Reyes Betty Olilia", "2025-01-07", None)):
            self.assertEqual(fm.misread(name, date, ec), party, name)
        self.assertEqual(fm.party_of("Moncayo Paco Rosendo", "2010-09-09", ec), "Movimiento Municipalista")

    def test_the_fathers_surname_comes_first(self):
        for name, date, party in (("Cordero Fernando", "2010-01-05", "Alianza PAIS"), ("Aguirre Fernando", "2010-01-05", "Partido Sociedad Patriótica"),
                                  ("Cordero Fernando", "2020-01-05", None), ("Cordero", "2010-01-05", None)):
            self.assertEqual(fm.surname_first(name, date, "ec"), party, name)

    def test_perus_members_without_a_group(self):
        pe = fm.load("pe")
        for name, date, party in (("CHÁVEZ COSSÍO DE OCAMPO", "2006-06-27", "Cambio 90-Nueva Mayoría"), ("Carlos Alberto Torres Caro", "2006-11-22", "Unión por el Perú"),
                                  ("Rafael Valencia-Dongo Cárdenas", "2004-09-30", "Unidad Nacional"), ("George Edward Malaga Trillo", "2026-06-12", "Partido Morado"),
                                  ("Carlos Alberto Torres Caro", "2016-11-22", None)):
            self.assertEqual(fm.party_of(name, date, pe), party, name)

    def test_ecuadors_substitutes(self):
        ec = fm.load("ec")
        for name, date, party in (("Miranda Idrovo Jorge Ernesto", "2024-05-16", "Revolución Ciudadana"), ("Cárdenas Espinoza Juan Carlos", "2017-06-08", "Alianza PAIS"),
                                  ("Cárdenas Espinoza Juan Carlos", "2018-03-12", "Revolución Ciudadana"),
                                  ("Parra Villacis Jonathan Emanuel", "2024-07-23", "Acción Democrática Nacional"), ("Parra Villacis Jonathan Emanuel", "2025-04-30", "Independiente")):
            self.assertEqual(fm.party_of(name, date, ec), party, name)

    def test_fill_leaves_a_printed_party_alone(self):
        conn = db.init_db(db.connect(":memory:"))
        for sid, speaker, party, role in (("1", "José Celín Discua Elvir", None, "member"), ("2", "José Celín Discua Elvir", "X", "member"),
                                          ("3", "José Celín Discua Elvir", None, "guest"), ("4", "Nadie Conocido", None, "member")):
            conn.execute("INSERT INTO hn_speeches (speech_id, speaker, party, role, date) VALUES (?,?,?,?,'2012-07-20')",
                         (sid, speaker, party, role))
        self.assertEqual(fm.fill(conn, "hn"), 1)
        self.assertEqual([r[0] for r in conn.execute("SELECT party FROM hn_speeches ORDER BY speech_id")],
                         ["PARTIDO NACIONAL DE HONDURAS", "X", None, None])

    def test_the_tool_fills_every_country(self):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
        import speech_parties
        conn = db.init_db(db.connect(":memory:"))
        for cc, speaker, date in (("hn", "José Celín Discua Elvir", "2012-07-20"), ("pa", "Zulay Rodríguez Lu", "2021-02-18")):
            conn.execute("INSERT INTO {0}_speeches (speech_id, speaker, role, date) VALUES ('1',?,'member',?)".format(cc), (speaker, date))
        got = speech_parties.run(conn)
        self.assertEqual({cc for cc, n in got.items() if n}, {"hn", "pa"})
        self.assertEqual(sum(speech_parties.run(conn).values()), 0)                      # nothing left the second time

    def test_chiles_senators_by_the_vote_they_are_joined_to(self):
        conn = db.init_db(db.connect(":memory:"))
        for sid, speaker, person, date in (("1", "Harboe", "S-?harboe b., felipe", "2019-07-03"), ("2", "Harboe", None, "2019-07-03"),
                                           ("3", "Edwards", "S-?edwards s., rojo", "2023-01-04"), ("4", "Edwards", "S-?edwards s., rojo", "2023-12-15"),
                                           ("5", "Edwards", "S-?edwards s., rojo", "2025-01-27")):
            conn.execute("INSERT INTO cl_speeches (speech_id, speaker, person_id, role, date) VALUES (?,?,?,'member',?)", (sid, speaker, person, date))
        self.assertEqual(fm.fill(conn, "cl"), 3)
        self.assertEqual([r[0] for r in conn.execute("SELECT party FROM cl_speeches ORDER BY speech_id")],
                         ["Partido Por la Democracia", None, "Partido republicano de chile", None, "Partido social cristiano"])

    def test_ecuadors_split_of_january_2018(self):
        ec = fm.load("ec")
        who = "Aguiñaga Vallejo Marcela Paola"                 # elected for Alianza PAIS, left with Correa
        self.assertEqual(fm.party_of(who, "2017-11-01", ec), "Alianza PAIS")
        self.assertEqual(fm.party_of(who, "2019-11-01", ec), "Revolución Ciudadana")
        self.assertEqual(fm.party_of("Bustamante Ponce Fernando Xavier", "2010-08-03", ec), "Alianza PAIS")


class SurnameOnlyTests(unittest.TestCase):
    """Uruguay's Diarios of 2008 print most speakers by surname alone (16 December 2026)."""

    def party(self, name, date="2008-12-01", day=()):
        return fm.surname_only(name, date, "uy", day=day)

    def test_the_one_member_of_the_legislature(self):
        for name, party in (("Castro", "Frente Amplio"), ("Lorenzo", "Partido Nacional"), ("Roballo", "Frente Amplio"),
                            ("Iturralde Viñas", "Partido Nacional"), ("Machado", "Partido Colorado"),
                            ("Doti Genta", "Partido Nacional"), ("Posada", "Partido Independiente"),
                            ("Gallo Imperiale", "Frente Amplio")):              # not Luis Gallo Cantera
            self.assertEqual(self.party(name), party, name)

    def test_a_name_two_could_bear_stays_blank(self):
        self.assertIsNone(self.party("Bianchi"))        # Daniel (Colorado) and Eleonora (Frente Amplio) both sat
        self.assertIsNone(self.party("Pintos"))         # Alicia Pintos sat that week: not Daniel García Pintos
        self.assertIsNone(self.party("Gallo"))          # two of one party are still two
        self.assertIsNone(self.party("Pérez Brito"))    # four named Pérez on the list

    def test_the_days_vote_by_name_gives_every_surname(self):
        day = [("Darío Pérez Brito", "Frente Amplio"), ("Esteban Pérez", "Frente Amplio"), ("Daniel Bianchi", "Partido Colorado")]
        self.assertEqual(self.party("Pérez Brito", day=day), "Frente Amplio")
        self.assertIsNone(self.party("Bianchi", day=day))       # one surname is asked of the whole legislature

    def test_only_while_the_record_printed_surnames(self):
        self.assertIsNone(self.party("Hugo Cámara Abella", "2023-07-11"))
        self.assertIsNone(self.party("Castro", "2016-05-01"))

    def test_stored_speeches_are_filled(self):
        import sqlite3
        from src import db
        conn = db.init_db(sqlite3.connect(":memory:"))
        for n, (name, party) in enumerate((("Castro", None), ("Bianchi", None), ("Pérez Brito", None), ("Machado", "As printed"))):
            conn.execute("INSERT INTO uy_speeches (speech_id, date, speaker, party, role) VALUES (?,'2008-11-04',?,?,'member')",
                         (str(n), name, party))
        conn.execute("INSERT INTO uy_named_divisions (division_key, chamber, diario, date) VALUES ('k','representantes',3546,'2008-11-04')")
        conn.execute("INSERT INTO uy_named_votes (division_key, seq, name, party) VALUES ('k',1,'Darío Pérez Brito','Frente Amplio')")
        self.assertEqual(fm.fill(conn, "uy"), 2)
        self.assertEqual([r[0] for r in conn.execute("SELECT party FROM uy_speeches ORDER BY speech_id")],
                         ["Frente Amplio", None, "Frente Amplio", "As printed"])


if __name__ == "__main__":
    unittest.main()
