"""The 2021-2026 Congress's roster from SPLey's authors, and the linking of
printed SICR vote names to it (tools/pe_congress_roster.py)."""
import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, pe_store  # noqa: E402
import pe_congress_roster as roster  # noqa: E402

ROWS = [  # as SPLey answers (proyecto-ley/lista-con-filtro, perParId 2021)
    {"proyectoLey": "14864/2025-CR", "autores": "Luque Ibarra, Ruth; Bazán Narro, Sigrid Tesoro"},
    {"proyectoLey": "14000/2025-PE", "autores": "Arana Zegarra, Eduardo Melchor"},       # the executive's
    {"proyectoLey": "13000/2025-CR", "autores": "Bustamante Donayre, Carlos Ernesto; Luque Ibarra, Ruth"},
    {"proyectoLey": "12000/2024-CR", "autores": "Acuña Peralta, María Grimaneza; Acuña Peralta, Segundo Héctor"},
    {"proyectoLey": "11000/2024-CR", "autores": "Robles Araujo, Silvana Emperatriz; Lizarzaburu "
                                                "Lizarzaburu, Juan Carlos; Rospigliosi Capurro, Fernando Miguel"},
]


class RosterTests(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(db.connect(":memory:"))
        pe_store.ensure_schema(self.conn)
        names = roster.authors_of(ROWS)
        self.assertNotIn("Arana Zegarra, Eduardo Melchor", names)      # only '-CR' proposals
        self.assertEqual(names["Luque Ibarra, Ruth"], 2)
        roster.store_roster(self.conn, 2021, names, "2026-12-10")
        self.members = roster.roster_index(self.conn, 2021)

    def key(self, name):
        return roster.resolve(self.members, name)

    def test_the_roster(self):
        self.assertEqual(len(self.members), 8)
        self.assertEqual(tuple(self.conn.execute("SELECT chamber, period FROM pe_members LIMIT 1").fetchone()),
                         ("congreso", "2021-2026"))

    def test_printed_names_link_to_exactly_one_member(self):
        self.assertEqual(self.key("LUQUE IBARRA, RUTH"), "congreso/2021-2026/luque-ibarra-ruth")
        # the record prints fewer given names, or cuts the last one to an initial
        self.assertEqual(self.key("BUSTAMANTE DONAYRE, ERNESTO"),
                         "congreso/2021-2026/bustamante-donayre-carlos-ernesto")
        self.assertEqual(self.key("LIZARZABURU LIZARZABURU, JUAN C"),
                         "congreso/2021-2026/lizarzaburu-lizarzaburu-juan-carlos")
        # Tesseract's V for W and T for I, and a bancada code left on the name
        self.assertEqual(self.key("ROBLES ARAUJO, SILWANA EMPERATRIZ"),
                         "congreso/2021-2026/robles-araujo-silvana-emperatriz")
        self.assertEqual(self.key("sP BAZÁN NARRO, SIGRID TESORO"), "congreso/2021-2026/bazan-narro-sigrid-tesoro")
        # a name read with no comma must be the whole name
        self.assertEqual(self.key("ROSPIGLIOSI CAPURRO FERNANDO MIGUEL"),
                         "congreso/2021-2026/rospigliosi-capurro-fernando-miguel")

    def test_specks_at_a_names_ends(self):
        want = "congreso/2021-2026/bazan-narro-sigrid-tesoro"
        for name in (", BAZÁN NARRO, SIGRID", "BAZÁN NARRO, SIGRID CU", "BAZÁN NARRO, SIGRID TESORO ' comía",
                     "BAZÁN NARRO, SIGRID OSI", "- BAZÁN NARRO, SIGRID TESORO"):
            self.assertEqual(self.key(name), want, name)
        self.assertIsNone(self.key("BAZÁN NARRO, ROSA CU"))             # not her given name
        self.assertIsNone(self.key("BAZÁN NARRO, SIGRID ELENA"))        # a whole name, not a speck
        self.assertIsNone(self.key("ACUÑA PERALTA, Zo"))

    def test_unique_or_nothing(self):
        self.assertEqual(self.key("ACUÑA PERALTA, M"), "congreso/2021-2026/acuna-peralta-maria-grimaneza")
        self.assertEqual(self.key("ACUÑA PERALTA, SEGUNDO"), "congreso/2021-2026/acuna-peralta-segundo-hector")
        self.assertIsNone(self.key("ACUÑA PERALTA"))                    # two Acuña Peraltas
        self.assertIsNone(self.key("BUSTAMANTE DONAYRE, LUIS"))         # a given name not his
        self.assertIsNone(self.key("BUSTAMANTE DOMAYRE, ERNESTO"))      # a misread surname
        self.assertIsNone(self.key("ECHAÍZ RAMOS VDA DE NÚÑEZ, GLADYS"))  # not on the roster

    def test_relink_touches_only_unlinked_votes_of_the_period(self):
        c = self.conn
        c.execute("INSERT INTO pe_divisions (division_key, chamber, date, counts_match) "
                  "VALUES ('congreso/1', 'congreso', '2023-10-19', 1)")
        c.execute("INSERT INTO pe_divisions (division_key, chamber, date, counts_match) "
                  "VALUES ('congreso/2', 'congreso', '2019-05-02', 1)")
        for k, n, m in (("congreso/1", "LUQUE IBARRA, RUTH", None), ("congreso/1", "NADIE, NADIE", None),
                        ("congreso/1", "BAZÁN NARRO, SIGRID", "kept/as-is"),
                        ("congreso/2", "LUQUE IBARRA, RUTH", None)):
            c.execute("INSERT INTO pe_votes (division_key, name_raw, member_key, position) VALUES (?,?,?,'SI')",
                      (k, n, m))
        linked, left = roster.relink(c, 2021)
        self.assertEqual((linked, left), (1, {"NADIE, NADIE"}))
        got = dict(((k, n), m) for k, n, m in c.execute("SELECT division_key, name_raw, member_key FROM pe_votes"))
        self.assertEqual(got[("congreso/1", "LUQUE IBARRA, RUTH")], "congreso/2021-2026/luque-ibarra-ruth")
        self.assertEqual(got[("congreso/1", "BAZÁN NARRO, SIGRID")], "kept/as-is")
        self.assertIsNone(got[("congreso/2", "LUQUE IBARRA, RUTH")])    # 2019: another Congress



class AliasTests(unittest.TestCase):
    """Members the vote records print under another name than the register's."""

    def test_each_links_in_its_own_congress(self):
        c = db.init_db(db.connect(":memory:"))
        pe_store.ensure_schema(c)
        roster.store_roster(c, 2011, ["MULDER BEDOYA, CLAUDE MAURICE", "VALLE RAMÍREZ, TITO",
                                      "NÚÑEZ, CAMPOS CARMEN ROSA", "ACUÑA NÚÑEZ, RICHARD FRANK"], "2026-12-13")
        roster.store_roster(c, 2016, ["Mulder Bedoya, Claude Maurice"], "2026-12-13")
        roster.store_roster(c, 2020, ["CÉSPEDES CÁRDENAS, MARÍA TERESA"], "2026-12-13")
        want = {("a", "2015-05-07", "MULDER BEDOYA, MAURICIO"): "2011-2016/mulder-bedoya-claude-maurice",
                ("a", "2015-05-07", "VALLE RAMÍREZ, WILLYAM TITO"): "2011-2016/valle-ramirez-tito",
                ("a", "2015-05-07", "NÚÑEZ DE ACUÑA, CARMEN ROSA"): "2011-2016/nunez-campos-carmen-rosa",
                ("b", "2015-12-03", "NÚÑEZ CAMPOS, CARMEN ROSA"): "2011-2016/nunez-campos-carmen-rosa",
                ("c", "2018-05-03", "MULDER BEDOYA, MAURICIO"): "2016-2019/mulder-bedoya-claude-maurice",
                ("d", "2020-06-04", "CÉSPEDES CÁRDENAS DE VELÁSQUEZ, M"): "2020-2021/cespedes-cardenas-maria-teresa"}
        for k, d, n in want:
            c.execute("INSERT OR IGNORE INTO pe_divisions (division_key, chamber, date, counts_match) "
                      "VALUES (?, 'congreso', ?, 1)", (k, d))
            c.execute("INSERT INTO pe_votes (division_key, name_raw, position) VALUES (?,?,'SI')", (k, n))
        for period in (2011, 2016, 2020):
            self.assertEqual(roster.relink(c, period)[1], set())
        got = {(k, n): m for k, n, m in c.execute("SELECT division_key, name_raw, member_key FROM pe_votes")}
        self.assertEqual(got, {(k, n): "congreso/" + m for (k, _, n), m in want.items()})


    def test_the_ruled_sheets_of_february_2026(self):
        # Surnames and one given name, letters lost; one member each.
        c = db.init_db(db.connect(":memory:"))
        pe_store.ensure_schema(c)
        roster.store_roster(c, 2021, ["BUSTAMANTE DONAYRE, CARLOS ERNESTO", "JERÍ ORÉ, JOSÉ ENRIQUE",
                                      "ECHAÍZ DE NÚÑEZ IZAGA, GLADYS MARGOT", "AZURÍN LOAYZA, ALFREDO",
                                      "CORDERO JON TAY, LUIS GUSTAVO", "CORDERO JON TAY, MARÍA DEL PILAR"],
                            "2026-12-18")
        names = {"BUSTAMANTE ERNESTO": "bustamante-donayre-carlos-ernesto",
                 "EUSTAMANTE ERNESTO": "bustamante-donayre-carlos-ernesto",
                 "JERÍORÉ": "jeri-ore-jose-enrique", "JERÍOAÉ": "jeri-ore-jose-enrique",
                 "ECHAN RAMOS YDA DE NUÑEZ": "echaiz-de-nunez-izaga-gladys-margot",
                 "sP AZURÍIN LOAYZA, ALFREDO": "azurin-loayza-alfredo",
                 "CORDERO JON TAY": None}            # two members: stays as printed
        for i, n in enumerate(names):
            k = "congreso/sicr-2026-02-17-10{0:02d}-p1".format(i)
            c.execute("INSERT INTO pe_divisions (division_key, chamber, date, counts_match) "
                      "VALUES (?, 'congreso', '2026-02-17', 1)", (k,))
            c.execute("INSERT INTO pe_votes (division_key, name_raw, position) VALUES (?,?,'SI')", (k, n))
        roster.relink(c, 2021)
        got = {n: m for n, m in c.execute("SELECT name_raw, member_key FROM pe_votes")}
        self.assertEqual(got, {n: m and "congreso/2021-2026/" + m for n, m in names.items()})


class SurnameTests(unittest.TestCase):
    """A misread name is one of the members its sheet has no row for (18 December 2026)."""

    MEMBERS = [("v", "VIEIRA PORTUGAL", "ROBERTO GAMANIEL"), ("g", "GILVONIO CONDEZO", "KATIA LUCIA"),
               ("n", "NEYRA OLAYCHEA", "ANGEL"), ("i", "IBERICO NUNEZ", "LUIS CARLOS"),
               ("c", "NUNEZ CAMPOS", "CARMEN ROSA"), ("ch", "BURGA CHUQUIPIONDO", "RICARDO MIGUEL"),
               ("m", "MULDER BEDOYA", "CLAUDE MAURICE")]

    def link(self, names, missing=None):
        return roster.by_surname(names, missing or {m[0] for m in self.MEMBERS}, self.MEMBERS)

    def test_a_letter_or_two_off(self):
        self.assertEqual(self.link(["VIEXRA, ROBERTO", "Má VWIETRA, ROBERTO"][:1]), {"VIEXRA, ROBERTO": "v"})
        self.assertEqual(self.link(["KULDER MEDOYA, MAURICIO"]), {"KULDER MEDOYA, MAURICIO": "m"})
        self.assertEqual(self.link(["AP yaaa E QUIPIONDO, RICARDO"]), {"AP yaaa E QUIPIONDO, RICARDO": "ch"})

    def test_the_given_name_settles_two_surnames(self):
        # NUNEZ fits two missing members; LUIS only one of them.
        self.assertEqual(self.link(["YIENICO NOÑEZ, LUIS"]), {"YIENICO NOÑEZ, LUIS": "i"})
        self.assertEqual(self.link(["NOÑEZ"]), {})

    def test_nothing_legible_or_contradictory_stays(self):
        self.assertEqual(self.link(["HUMBERTO", "30 DÍAS DE MULTA EN SUS HABERES", ","]), {})
        self.assertEqual(self.link(["NEYRA, KATIA"]), {})      # one's surname, another's name

    def test_only_members_missing_from_the_sheet(self):
        self.assertEqual(self.link(["VIEXRA, ROBERTO"], missing={"g", "n"}), {})

    def test_two_names_for_one_member_link_neither(self):
        self.assertEqual(self.link(["VIEXRA, ROBERTO", "VIEIRA PORTUGAL, ROBERTO"]), {})

class NearTests(unittest.TestCase):
    M = [("k/heidinger", "Heidinger Ballesteros", "Nelcy Lidia", None),
         ("k/alva", "Alva Rojas", "Carlos Enrique", None),
         ("k/cavero", "Cavero Alva", "Alejandro Enrique", None),
         ("k/echaiz", "Echaíz de Núñez Izaga", "Gladys Margot", None)]

    def test_a_misread_name_goes_to_the_one_member_it_can_be(self):
        near = lambda n: roster.resolve_near(self.M, n)  # noqa: E731
        self.assertEqual(near("HETIDINGER BALLESTEROS, MNELCY"), "k/heidinger")
        self.assertEqual(near("CAWVERO ALWA, ALEJANDRO ENRIQUE"), "k/cavero")
        self.assertIsNone(near("NADIE NINGUNO, PEDRO"))
        self.assertIsNone(near("ALVA, CARLOS"))             # too short to be sure
        self.assertIsNone(roster.resolve_near(self.M + [("k/b", "Cavero Alma", "Alejandro Enrique", None)],
                                              "CAWVERO ALWA, ALEJANDRO ENRIQUE"))   # two it could be

    def test_a_question_takes_its_askers_key(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        pe_store.ensure_schema(conn)
        conn.execute("INSERT INTO pe_members (member_key, chamber, name, period) VALUES "
                     "('k/luque', 'congreso', 'Luque Ibarra, Ruth', '2021-2026')")
        conn.execute("INSERT INTO pe_questions (question_key, chamber, askers, asker_keys) VALUES "
                     "('congreso/PI 1/2024', 'congreso', '[\"Luque Ibarra, Ruth\"]', '[null]'), "
                     "('congreso/PI 2/2024', 'congreso', '[\"Nadie, Nadie\"]', '[null]')")
        self.assertEqual(roster.relink_questions(conn), (1, {"Nadie, Nadie"}))
        self.assertEqual([tuple(r) for r in conn.execute("SELECT asker_keys FROM pe_questions ORDER BY 1")],
                         [('["k/luque"]',), ("[null]",)])

    def test_never_a_second_row_for_the_same_member(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        conn.execute("INSERT INTO pe_members (member_key, chamber, name, period) VALUES "
                     "('k/heidinger', 'congreso', 'Heidinger Ballesteros, Nelcy Lidia', '2021-2026')")
        conn.execute("INSERT INTO pe_divisions (division_key, chamber, date) VALUES ('congreso/1', "
                     "'congreso', '2023-10-19'), ('congreso/2', 'congreso', '2023-10-19')")
        for k, n, m in (("congreso/1", "HEIDINGER BALLESTEROS, NELCY LIDIA", "k/heidinger"),
                        ("congreso/1", "HETIDINGER BALLESTEROS, MNELCY", None),
                        ("congreso/2", "HETIDINGER BALLESTEROS, MNELCY", None)):
            conn.execute("INSERT INTO pe_votes (division_key, name_raw, member_key, position) "
                         "VALUES (?,?,?,'SI')", (k, n, m))
        self.assertEqual(roster.relink(conn, 2021), (1, {"HETIDINGER BALLESTEROS, MNELCY"}))
        self.assertEqual(conn.execute("SELECT division_key FROM pe_votes WHERE member_key IS NULL"
                                      ).fetchall(), [("congreso/1",)])


class LooseTests(unittest.TestCase):
    """Names only one member can have, as the records of 2010-21 were read (15 December 2026)."""
    M = [("congreso/2011-2016/omonte-durand-maria-del-carmen", "Omonte Durand", "María del Carmen", None),
         ("k/canseco", "DIEZ CANSECO CISNEROS", "JAVIER", None),
         ("k/huamani", "HUAMANÍ MACHACA", "NELLY", None), ("k/champi", "HUAMÁN CHAMPI", "JUAN DE DIOS", None),
         ("k/arapa", "ARAPA ROQUE", "JESÚS ORLANDO", None), ("k/larico", "LARICO ARIZA", "JOSÉ LUIS", None),
         ("k/gavidia", "BENAVIDES GAVIDIA", "WALTER", None), ("k/belmont", "Belmont Cassinelli", "Ricardo", None),
         ("k/r1", "RAMOS ROQUE", "ROSA MARÍA", None), ("k/r2", "ROJAS ROQUE", "ROSA MARÍA", None)]

    def loose(self, name):
        return roster.resolve_loose(roster.printings(self.M, 2011), name)

    def test_what_can_only_be_one_member(self):
        for name, key in (("DIEZ CANSECO CISNEROS. JAVIER", "k/canseco"),        # a full stop for the comma
                          ("AP=FA DIEZ CANSECO CISNEROS. JAVIER", "k/canseco"),  # the group read into it
                          ("HUAMAN MACHACA", "k/huamani"),                       # surnames alone, a letter off
                          ("HUAMÁN CHAMP", "k/champi"),
                          ("ROQUE, JESÚS ORLANDO", "k/arapa"),                   # the front lost
                          ("LAR IDES GAVIDIA, WALTER", "k/gavidia"),             # or spoilt
                          ("Belmont Cassine11i, Ricardo", "k/belmont"),          # digits for letters
                          ("OMONTE DURANO DE DYER, MARÍA", self.M[0][0])):       # PRINTED, misread
            self.assertEqual(self.loose(name), key, name)

    def test_what_could_be_two_or_none(self):
        for name in ("ROQUE, ROSA MARÍA", "GAVIDIA", "HUMBERTO", "JOSÉ LUIS", "30 DÍAS DE MULTA EN SUS HABERES",
                     "NADIE NINGUNO, PEDRO", "", "SS"):
            self.assertIsNone(self.loose(name), name)

    def test_the_2006_register_cut_by_hand(self):
        page = '<select name="word3"><option>Mulder Bedoya Claude Maurice\n<option>Nadie Visto Juan\n</select>'
        conn = db.init_db(db.connect(":memory:"))
        pe_store.ensure_schema(conn)

        class Client:
            def get_bytes(self, *a, **k):
                return page.encode("latin-1")
        roster.pull_register(conn, Client(), 2006, "2026-12-15", log=lambda *a: None)
        self.assertEqual([r[0] for r in conn.execute("SELECT member_key FROM pe_members")],
                         ["congreso/2006-2011/mulder-bedoya-claude-maurice"])



class BillAuthorsTests(unittest.TestCase):
    """The 2006-2021 registers' bill pages: proponent and authors (18 December 2026)."""

    def page(self, period):
        with open(os.path.join(ROOT, "tests", "fixtures", "pe", "register_{0}_bill_page.html".format(period)),
                  "rb") as handle:
            return roster._decode(handle.read())

    def test_each_register_page_gives_number_proponent_and_authors(self):
        num, prop, names = roster.doc_bill(self.page(2016))
        self.assertEqual((num, prop, len(names)), ("00006/2016-CR", "Congreso", 10))
        self.assertEqual(names[0], "Salgado Rubianes, Luz Filomena")
        num, prop, names = roster.doc_bill(self.page(2011))
        self.assertEqual((num, prop), ("00006/2011-CR", "Congreso"))
        self.assertEqual(names[:2], ["Lescano Ancieta, Yonhy", "Merino De Lama, Manuel"])
        self.assertNotIn("Julca Jara, Dalmacio Modesto", names)       # an adherent, not an author
        num, prop, names = roster.doc_bill(self.page(2006))
        self.assertEqual((num, prop, len(names)), ("00006/2006-CR", "Congreso", 6))

    def test_pull_reads_our_ground_first_links_authors_and_resumes(self):
        conn = db.init_db(db.connect(":memory:"))
        pe_store.ensure_schema(conn)
        label = roster.PERIODS[2011][0]
        conn.execute("INSERT INTO pe_members (member_key, chamber, name, period) VALUES "
                     "('congreso/2011-2016/lescano', 'congreso', 'LESCANO ANCIETA, YONHY', ?)", (label,))
        for num, areas in ((5, "[]"), (6, '["life"]')):
            conn.execute("INSERT INTO pe_bills (bill_key, period, chamber, number, title, presented, areas, authors) "
                         "VALUES (?, 2011, 'congreso', ?, 'T', '2011-08-03', ?, '[]')",
                         ("{0:05d}/2011-2016".format(num), num, areas))
        view = ('<a href="/Sicr/x/5?OpenDocument">00005</a></td><td><font>x</font></td><td><font>08/03/2011</font>'
                '<a href="/Sicr/x/6?OpenDocument">00006</a></td><td><font>x</font></td><td><font>08/03/2011</font>')
        doc = self.page(2011)
        asked = []

        class Client:
            def get_bytes(self, url, *a, **k):
                asked.append(url)
                return (view if "OpenView" in url else doc).encode("utf-8")
        orig = roster.rc.on_our_ground
        roster.rc.on_our_ground = lambda areas: bool(areas)
        try:
            read, linked, gaps, finished = roster.pull_bill_authors(conn, Client(), 2011, "2026-12-18",
                                                                    budget_s=None, log=lambda *a: None)
            self.assertEqual((read, linked, gaps, finished), (2, 2, 0, True))
            self.assertTrue(asked[1].endswith("/6?OpenDocument"))        # on our ground first
            authors = json.loads(conn.execute("SELECT authors FROM pe_bills WHERE number=6").fetchone()[0])
            self.assertEqual(authors[0], "LESCANO ANCIETA, YONHY")          # the member's own name
            self.assertEqual(authors[1], "Merino De Lama, Manuel")          # no member: as printed
            self.assertEqual(conn.execute("SELECT proponent FROM pe_bills WHERE number=6").fetchone()[0], "Congreso")
            asked.clear()
            self.assertEqual(roster.pull_bill_authors(conn, Client(), 2011, "2026-12-18", log=lambda *a: None),
                             (0, 0, 0, True))
            self.assertEqual(asked, [])                                     # nothing left: nothing asked
        finally:
            roster.rc.on_our_ground = orig

class Register2016Tests(unittest.TestCase):
    """2016-2021: two Congresses, from the 2016-2021 bill register (10 December 2026)."""

    FORM = ('<select name="word3"><option>&lt; Seleccione Autores &gt;\n<option>ACUÑA PERALTA  HUMBERTO\n'
            '<option>SILVA SANTISTEBAN MANRIQUE  ROCÍO YOLANDA ANGÉLICA\n</select>')
    DOC = ('<b><font>Proponente:</font></b></td><td><font size="2" face="Arial">Congreso</font></td></tr>'
           '<tr><td colspan="2"><b><font>Grupo Parlamentario: </font></b><font>Frente Amplio por Justicia, '
           'Vida y Libertad</font><br>\n<p><font>Glave Remy  Marisa,Dammert Ego Aguirre  Manuel Enrique '
           'Ernesto</font><font> </font><br>\n</td></tr>')
    VIEW = ('<tr valign="top"><td align="center"><font><a href="/Sicr/x/1?OpenDocument">00051</a></font></td>'
            '<td align="center"><font size="2" face="Verdana">03/29/2017</font></td><td align="center">'
            '<font size="2" face="Verdana">08/16/2016</font></td></tr>')

    def test_register_names_split_at_the_two_spaces(self):
        self.assertEqual(roster.register_name("Dammert Ego Aguirre  Manuel Enrique Ernesto"),
                         "Dammert Ego Aguirre, Manuel Enrique Ernesto")
        self.assertIsNone(roster.register_name("Congreso"))
        self.assertEqual(list(roster.form_authors(self.FORM)),
                         ["ACUÑA PERALTA, HUMBERTO", "SILVA SANTISTEBAN MANRIQUE, ROCÍO YOLANDA ANGÉLICA"])
        self.assertEqual(roster.doc_authors(self.DOC),
                         ("Congreso", ["Glave Remy, Marisa", "Dammert Ego Aguirre, Manuel Enrique Ernesto"]))
        self.assertEqual(roster.view_rows(self.VIEW), [("/Sicr/x/1?OpenDocument", "00051", "2016-08-16")])

    def test_a_vote_links_to_the_congress_sitting_that_day(self):
        import pe_sicr_votes as sv
        conn = db.init_db(db.connect(":memory:"))
        pe_store.ensure_schema(conn)
        roster.store_roster(conn, 2016, {"Glave Remy, Marisa": 1}, "2026-12-10")
        roster.store_roster(conn, 2020, {"ACUÑA PERALTA, HUMBERTO": 1}, "2026-12-10")
        members = sv.member_index(conn, 2016)
        self.assertEqual(roster.resolve(members("2017-05-04"), "GLAVE REMY, MARISA"),
                         "congreso/2016-2019/glave-remy-marisa")
        self.assertIsNone(roster.resolve(members("2017-05-04"), "ACUÑA PERALTA, HUMBERTO"))
        self.assertEqual(roster.resolve(members("2020-06-01"), "ACUÑA PERALTA, HUMBERTO"),
                         "congreso/2020-2021/acuna-peralta-humberto")
        self.assertEqual(members("2019-12-01"), [])     # the interregnum: no Congress sat

    def test_2006_names_are_cut_where_the_votes_print_the_comma(self):
        page = ('<select name="word3"><option>&lt; Seleccione Autores &gt;\n<option>Abugattás Majluf Daniel '
                'Fernando\n<option>Bruce Montes de Oca Carlos Ricardo\n<option>Nadie Visto Juan\n</select>')
        self.assertEqual(roster.form_authors(page), {})
        names = roster.form_unsplit(page)
        self.assertEqual(len(names), 3)
        got, left = roster.split_by_votes(names, ["Abugattás Majluf, Daniel Fernando",
                                                  "Bruce Montes de Oca, Carlos Ricardo"])
        self.assertEqual(list(got), ["Abugattás Majluf, Daniel Fernando", "Bruce Montes de Oca, Carlos Ricardo"])
        self.assertEqual(left, ["Nadie Visto Juan"])
        # two records that cut it differently: not split
        got, left = roster.split_by_votes(["Díaz Dios Juan"], ["Díaz, Dios", "Díaz Dios, Juan"])
        self.assertEqual((got, left), ({}, ["Díaz Dios Juan"]))


class MissingFromTheSheetTests(unittest.TestCase):
    """A badly misread name against the members missing from its own sheet."""
    MEMBERS = [("m/ascona", "ASCONA CALDERON", "WALTER YONNI", None), ("m/ayquipa", "AYQUIPA TORRES", "JULIA BENIGNA", None),
               ("m/cordero-l", "CORDERO JON TAY", "LUIS GUSTAVO", None), ("m/cordero-m", "CORDERO JON TAY", "MARIA", None)]

    def told(self, names, free):
        return roster.who_is_missing(names, set(free), self.MEMBERS)

    def test_only_the_missing_can_be_meant(self):
        bad = "fono ASCONACEN DERÓN, WALTER YONNI"
        self.assertEqual(self.told([bad], ["m/ascona", "m/ayquipa"]), {bad: "m/ascona"})
        self.assertEqual(self.told([bad], ["m/ayquipa"]), {})          # already on the sheet
        self.assertEqual(self.told(["WALTER"], ["m/ascona"]), {})      # too little left of it
        self.assertEqual(self.told([bad, "ASCONAGALDERÓN, WALTER YONN"], ["m/ascona"]), {})     # two would be one member

    def test_two_of_a_surname_are_told_apart_by_the_sheet_or_not_at_all(self):
        self.assertEqual(self.told(["CORDERO JON TAY"], ["m/cordero-l", "m/cordero-m"]), {})
        self.assertEqual(self.told(["COAGERO JON TAY"], ["m/cordero-m", "m/ayquipa"]), {"COAGERO JON TAY": "m/cordero-m"})

    def test_a_sheet_with_one_gap_left(self):
        bad = "A ashes, JULIA BENIGNA"
        told = lambda names, missing: roster.whoever_is_left(names, set(missing), self.MEMBERS)
        self.assertEqual(told([bad], ["m/ayquipa"]), {bad: "m/ayquipa"})
        self.assertEqual(told([bad], ["m/ayquipa", "m/ascona"]), {})        # two gaps, one name
        self.assertEqual(told([bad], ["m/ascona"]), {})                     # it is nearer to someone on the sheet
        self.assertEqual(told(["zzzz qqqqq kkkkkk"], ["m/ascona"]), {})     # it says nothing

    def test_two_given_names_only_one_member_has(self):
        told = lambda names, missing: roster.by_given_names(names, set(missing), self.MEMBERS)
        self.assertEqual(told(["pS%eo SNE. WALTER YONNI SI"], ["m/ascona"]), {"pS%eo SNE. WALTER YONNI SI": "m/ascona"})
        self.assertEqual(told(["x, WALTER YONNI"], ["m/ayquipa"]), {})      # already on the sheet
        self.assertEqual(told(["x, MARIA"], ["m/cordero-m"]), {})           # one given name is not enough

    def test_one_absent_member_who_fits_is_linked_flagged_and_undone(self):
        conn = db.init_db(db.connect(":memory:"))
        pe_store.ensure_schema(conn)
        per = roster.PERIODS[2021]
        for key, sur, given, _ in self.MEMBERS:
            conn.execute("INSERT INTO pe_members (member_key, chamber, name, period) VALUES (?,'congreso',?,?)",
                         (key, sur + ", " + given, per[0]))
        printed = {"m/ascona": "ASCONA CALDERON, WALTER YONNI", "m/ayquipa": "AYQUIPA TORRES, JULIA BENIGNA",
                   "m/cordero-l": "CORDERO JON TAY, LUIS GUSTAVO", "m/cordero-m": "CORDERO JON TAY, MARIA"}
        for n in (1, 2, 3, 4):
            conn.execute("INSERT INTO pe_divisions (division_key, chamber, date, counts_match) VALUES (?,'congreso',?,1)",
                         ("v{0}".format(n), per[1]))
            for mkey, name in printed.items():
                gone = {3: ("m/ascona",), 4: ("m/cordero-l", "m/ayquipa")}.get(n, ())
                if mkey not in gone:
                    conn.execute("INSERT INTO pe_votes (division_key, name_raw, member_key, position) "
                                 "VALUES (?,?,?,'SI')", ("v{0}".format(n), name, mkey))
        conn.execute("INSERT INTO pe_votes (division_key, name_raw, position) VALUES ('v3','y. PM WALTER','SI')")
        conn.execute("INSERT INTO pe_votes (division_key, name_raw, position) VALUES ('v4','CORDERO JON TAY','SI')")
        conn.execute("INSERT INTO pe_votes (division_key, name_raw, position) VALUES ('v4','$','SI')")
        self.assertEqual(roster.link_one_absent(conn, 2021, today="2026-12-18"), 1)
        self.assertEqual(conn.execute("SELECT member_key FROM pe_votes WHERE name_raw='y. PM WALTER'").fetchone()[0],
                         "m/ascona")
        self.assertIsNone(conn.execute("SELECT member_key FROM pe_votes WHERE name_raw='CORDERO JON TAY'").fetchone()[0])
        self.assertEqual([r[0] for r in conn.execute("SELECT rule FROM pe_votes_inferred_links")], ["one-absent"])
        self.assertEqual(roster.undo_one_absent(conn), 1)
        self.assertIsNone(conn.execute("SELECT member_key FROM pe_votes WHERE name_raw='y. PM WALTER'").fetchone()[0])

    def test_relink_by_sheet(self):
        conn = db.init_db(db.connect(":memory:"))
        pe_store.ensure_schema(conn)
        per = roster.PERIODS[2021]
        for key, sur, given, _ in self.MEMBERS[:2]:
            conn.execute("INSERT INTO pe_members (member_key, chamber, name, period) VALUES (?,'congreso',?,?)",
                         (key, sur + ", " + given, per[0]))
        for n in (1, 2, 3):
            conn.execute("INSERT INTO pe_divisions (division_key, chamber, date, counts_match) VALUES (?,'congreso',?,1)",
                         ("v{0}".format(n), per[1]))
            conn.execute("INSERT INTO pe_votes (division_key, name_raw, member_key, position) VALUES (?,?,?,'SI')",
                         ("v{0}".format(n), "ASCONACEN DERÓN, WALTER YONNI", None if n == 3 else "m/ascona"))
        self.assertEqual(roster.relink_by_sheet(conn, 2021), 1)
        self.assertEqual(conn.execute("SELECT member_key FROM pe_votes WHERE division_key='v3'").fetchone()[0], "m/ascona")


if __name__ == "__main__":
    unittest.main()
