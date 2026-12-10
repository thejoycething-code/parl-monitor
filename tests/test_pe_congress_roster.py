"""The 2021-2026 Congress's roster from SPLey's authors, and the linking of
printed SICR vote names to it (tools/pe_congress_roster.py)."""
import os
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


if __name__ == "__main__":
    unittest.main()
