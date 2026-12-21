"""Colombia's committee actas in the Gaceta del Congreso: the cases a reader must
meet (18 December 2026, sampled from 2024 and 2025 issues), and the reader
that meets them: tools/co_gaceta.classify ('comision_acta') and tools/co_chamber
--only committees.

WHAT WAS SEEN. Of 50 random 2024 and 2025 issues the ledger filed as 'other',
eleven were committee actas, under the section head 'ACTAS DE COMISIÓN' (both
chambers' standing committees and the legal ones); others name a committee on
page 1 but are reports on bills (ponencias), not minutes. Page 1 of an acta:
    'C Á M A R A D E R E P R E S E N T A N T E S ... ACTAS DE COMISIÓN
     COMISIÓN PRIMERA CONSTITUCIONAL PERMANENTE ACTA NÚMERO 44 DE 2025 (mayo 6)
     Legislatura 2024-2025'
Inside, a speaker's heading is a line of its own ending in a colon:
    'Representante Ana Paola García Soto:'  (a name may wrap: '... Montes de Oca:')
    'Presidente:' / 'Presidenta:'          the chair, never stored
    'Secretaria:'                           never stored
and lists such as 'Votaron los honorables Representantes:' are not headings.
Finding those filed before the check means page 1 of every 'other' issue again
(two Range requests each), a year at a time."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import co_chamber  # noqa: E402
import co_gaceta  # noqa: E402

PAGE1 = ("SENADO Y CÁMARA AÑO XXXIV - Nº 764 Bogotá, D. C., jueves, 22 de mayo de 2025 "
         "C Á M A R A D E R E P R E S E N T A N T E S G a c e t a d e l c o n G r e s o "
         "ACTAS DE COMISIÓN COMISIÓN PRIMERA CONSTITUCIONAL PERMANENTE ACTA NÚMERO 44 DE 2025 "
         "(mayo 6) Legislatura 2024-2025 En Bogotá, D. C., el martes, 6 de mayo de 2025")
PONENCIA = ("SENADO Y CÁMARA ... INFORME DE PONENCIA PARA PRIMER DEBATE ... Comisión Sexta "
            "Constitucional Permanente")
BODY = ("Presidenta:\nGracias. Tiene el uso de la palabra.\n"
        "Representante Ana Paola García Soto:\nGracias, Presidenta. El proyecto de ley...\n"
        "Votaron los honorables Representantes:\nAlbán, Cadavid\n"
        "Representante Astrid Sánchez\nMontes de Oca:\nUna constancia.\n"
        "Secretaria:\nSe registra.\n")

WRAPPED = ("La Presidencia concede el uso de la palabra al\n"
           "honorable Representante Jorge Eliécer Tamayo\n"
           "Marulanda:\nGracias, señora Presidenta.\n"
           "Presidente; honorable Representante José Octavio Cardona León:\nSeñor Secretario, verifique.\n"
           "La Presidencia concede el uso de la palabra a\nla doctora Luz Adriana Camargo Garzón, Fiscal\n"
           "General de la Nación:\nMuchas gracias.\n")


class ClassifyTests(unittest.TestCase):
    def test_page1_of_a_committee_acta(self):
        self.assertEqual(co_gaceta.classify(PAGE1), "comision_acta")
        self.assertEqual(co_gaceta.classify(PONENCIA), "other")

    def test_the_acta_heading(self):
        self.assertEqual(co_chamber.committee_actas(PAGE1),
                         [(PAGE1.index("PRIMERA") - len("COMISIÓN "), "PRIMERA CONSTITUCIONAL PERMANENTE",
                           44, "2025-05-06")])
        self.assertEqual(co_chamber.committee_actas("COMISIÓN SÉPTIMA CONSTITUCIONAL PERMANENTE DEL HONORABLE "
                                                    "SENADO DE LA REPÚBLICA ACTA NÚMERO 01 DE 2025 (julio 30)")[0][1:],
                         ("SÉPTIMA CONSTITUCIONAL PERMANENTE DEL HONORABLE SENADO DE LA REPÚBLICA", 1, "2025-07-30"))
        self.assertEqual(co_chamber.committee_actas("AUDIENCIA PÚBLICA NÚMERO 42 DE 2024 (mayo 9)")[0][1:],
                         (None, 42, "2024-05-09"))

    def test_a_notice_stands_for_the_heading(self):
        notice = ("ACTAS DE COMISIÓN PLATAFORMA YOUTUBE: Compartiremos transmisión en vivo de la sesión a través del "
                  "Canal de la Comisión Séptima del Senado mediante la plataforma de YouTube CUARTA SESIÓN ORDINARIA "
                  "PRESENCIAL FECHA: martes 9 de septiembre de 2025 HORA: diez de la mañana")
        self.assertEqual(co_chamber.committee_actas(notice), [(0, "SÉPTIMA DEL SENADO", None, "2025-09-09")])
        self.assertEqual(co_chamber.committee_actas(PAGE1 + " FECHA: martes 9 de septiembre de 2025")[0][2:], (44, "2025-05-06"))

    def test_the_opening_line_dates_the_sitting(self):
        text = ("ACTAS DE COMISIÓN N° R/S REPRESENTANTES/ SENADORES FILIACIÓN PRIMER LLAMADO\n"
                "En Bogotá, D. C., siendo las 11:12 de la mañana del día martes primero de septiembre de 2026, "
                "se reunieron las Comisiones Primeras Constitucionales Permanentes del Senado")
        self.assertEqual(co_chamber.committee_actas(text)[0][2:], (None, "2026-09-01"))
        self.assertEqual(co_chamber.committee_actas("del día jueves 3 de octubre de 2025 siendo las")[:1], [])

    def test_speaker_headings(self):
        self.assertEqual(co_chamber.committee_heads(BODY), [
            ("chair", None), ("member", "Ana Paola García Soto"),
            ("member", "Astrid Sánchez Montes de Oca"), ("secretary", None)])

    def test_the_presidency_gives_the_floor(self):
        said = co_chamber.committee_contributions(WRAPPED)
        self.assertEqual([(t["who"], t["name"], t["text"]) for t in said],
                         [("Representante", "Jorge Eliécer Tamayo Marulanda", "Gracias, señora Presidenta.")])
        # the chair's turn and the guest's are never stored, nor run into a member's
        self.assertEqual([r for r, _n in co_chamber.committee_heads(WRAPPED)], ["member", "chair"])


if __name__ == "__main__":
    unittest.main()


class StepTests(unittest.TestCase):
    def setUp(self):
        import sqlite3
        from unittest import mock
        from src import db, drain
        self.mock, self.drain = mock, drain
        self.conn = db.init_db(sqlite3.connect(":memory:"))
        co_chamber.cs.ensure_schema(self.conn, "co")
        for number, kind in ((764, "other"), (765, "other"), (766, "comision_acta")):
            self.conn.execute("INSERT INTO co_gacetas (gaceta_key, year, number, kind) VALUES (?,?,?,?)",
                              ("2025/{0:04d}".format(number), 2025, number, kind))
        self.client = mock.Mock()

    def run_step(self, term="2025"):
        run = co_chamber.cs.Run("co", self.conn, self.client, "2026-12-18", "2025-01-01",
                                self.drain.Budget(600), co_chamber.cs.load_taxonomies("co"), log=lambda *a: None)
        run.term = term
        text = PAGE1 + "\n" + ("Representante Ana Paola García Soto:\nEl aborto no es un derecho y la eutanasia "
                               "tampoco.\nPresidenta:\nGracias.\n")
        with self.mock.patch.object(co_chamber.gaceta, "peek",
                                    side_effect=lambda c, y, n: ("comision_acta" if n == 764 else "other", "")) as peek, \
                self.mock.patch.object(co_chamber, "issue_text", return_value=text) as whole:
            co_chamber.committees(run)
        return peek.call_count, whole.call_count

    def test_a_year_is_probed_then_its_committee_actas_read_once(self):
        self.assertEqual(self.run_step(), (2, 2))             # 764 and 765 asked; 764 and 766 read
        kinds = dict(self.conn.execute("SELECT number, kind FROM co_gacetas"))
        self.assertEqual(kinds, {764: "comision_acta", 765: "other", 766: "comision_acta"})
        rows = self.conn.execute("SELECT speech_id, date, chamber, debate, speaker, role FROM co_speeches "
                                 "ORDER BY speech_id").fetchall()
        self.assertEqual(rows[0], ("gaceta/2025/0764#k1", "2025-05-06", "Cámara de Representantes",
                                   "Comisión Primera Constitucional Permanente, acta 44",
                                   "Ana Paola García Soto", "member"))
        self.assertEqual(len(rows), 2)
        self.assertEqual(self.run_step(), (0, 0))             # nothing asked again
        self.assertEqual(self.run_step(term=None), (0, 0))    # the weekly reads only new committee actas

    def test_an_undated_acta_is_read_once_more(self):
        co_chamber.cs.mark_read(self.conn, "co", "gaceta/2025/0766", "committees", None, "k1", 16, 0, 900, "2026-12-19")
        self.assertTrue(co_chamber.committee_due(self.conn, "gaceta/2025/0766"))
        co_chamber.cs.mark_read(self.conn, "co", "gaceta/2025/0766", "committees", None, "k1/d2", 16, 0, 900, "2026-12-19")
        self.assertTrue(co_chamber.committee_due(self.conn, "gaceta/2025/0766"))
        co_chamber.cs.mark_read(self.conn, "co", "gaceta/2025/0766", "committees", None, "k1/d3", 16, 0, 900, "2026-12-20")
        self.assertTrue(co_chamber.committee_due(self.conn, "gaceta/2025/0766"))
        co_chamber.cs.mark_read(self.conn, "co", "gaceta/2025/0766", "committees", None, "k1/d4", 16, 0, 900, "2026-12-20")
        self.assertTrue(co_chamber.committee_due(self.conn, "gaceta/2025/0766"))
        co_chamber.cs.mark_read(self.conn, "co", "gaceta/2025/0766", "committees", None, "k1/d5", 16, 0, 900, "2026-12-20")
        self.assertTrue(co_chamber.committee_due(self.conn, "gaceta/2025/0766"))
        co_chamber.cs.mark_read(self.conn, "co", "gaceta/2025/0766", "committees", None, "k1/d6", 16, 0, 900, "2026-12-21")
        self.assertTrue(co_chamber.committee_due(self.conn, "gaceta/2025/0766"))
        co_chamber.cs.mark_read(self.conn, "co", "gaceta/2025/0766", "committees", None, "k1/d7", 16, 0, 900, "2026-12-21")
        self.assertFalse(co_chamber.committee_due(self.conn, "gaceta/2025/0766"))

    def test_virtual_hearings(self):
        a = co_chamber.committee_actas("COMISIÓN QUINTA CONSTITUCIONAL\nPERMANENTE\nCÁMARA DE REPRESENTANTES\n"
                                       "AUDIENCIA PÚBLICA VIRTUAL DE 2020\n(junio 5)\nPresidente")
        self.assertEqual([(n, d) for _o, _c, n, d in a], [(None, "2020-06-05")])
        a = co_chamber.committee_actas("AUDIENCIA PÚBLICA – VIRTUAL DE 2021\nSecretario; Jaír José Ebratt Díaz:\n"
                                       "Siendo las 8:16 de la mañana de hoy viernes 29\nde enero de 2021, entonces")
        self.assertEqual([d for _o, _c, _n, d in a], ["2021-01-29"])

    def test_the_date_before_the_hour(self):
        a = co_chamber.committee_actas("COMISIÓN PRIMERA CONSTITUCIONAL\nPERMANENTE\nACTA NÚMERO 42 DE 2023\n"
                                       "(miércoles 12 de abril)\nLegislatura 2022-2023\nEn Bogotá, D. C., el día "
                                       "miércoles 12 de abril de\n2023, siendo las 9:16 a. m., se reunieron")
        self.assertEqual([d for _o, _c, _n, d in a], ["2023-04-12"])

    def test_the_long_date_and_a_dotted_hour(self):
        a = co_chamber.committee_actas("COMISIÓN PRIMERA CONSTITUCIONAL\nPERMANENTE\nACTA NÚMERO 34 DE 2023\n"
                                       "(miércoles, 15 de abril de 2026)\nLegislatura 2025 - 2026")
        self.assertEqual([(n, d) for _o, _c, n, d in a], [(34, "2026-04-15")])
        a = co_chamber.committee_actas("(abril 15)\nACTA NÚMERO 049 DE 2026\nSesión Ordinaria\nEn la ciudad de "
                                       "Bogotá, D. C., siendo las 8:57\na. m., del día miércoles 15 de abril de 2026, en")
        self.assertEqual([d for _o, _c, _n, d in a], ["2026-04-15"])

    def test_headings_with_the_chamber_or_a_name_between(self):
        a = co_chamber.committee_actas("CÁMARA DE REPRESENTANTES\nACTA NÚMERO 04 DE 2025 CÁMARA\n(abril 1°)\nEn la ciudad")
        self.assertEqual([(n, d) for _o, _c, n, d in a], [(4, "2025-04-01")])
        a = co_chamber.committee_actas("COMISIÓN SÉPTIMA CONSTITUCIONAL\nPERMANENTE\nForero Molina Andrés Eduardo\n"
                                       "ACTA NÚMERO 12 DE 2025\nLondoño Barrera Juan Camilo\n(octubre 1°)\nLopera")
        self.assertEqual([(n, d) for _o, _c, n, d in a], [(12, "2025-10-01")])
        a = co_chamber.committee_actas("En la ciudad de Bogotá, D. C., Siendo las 11:00\nhoras del día martes primero (01) "
                                       "de abril de dos mil\nveinticinco (2025), se reunieron")
        self.assertEqual([d for _o, _c, _n, d in a], ["2025-04-01"])
