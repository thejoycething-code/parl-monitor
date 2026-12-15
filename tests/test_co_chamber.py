"""Colombia's speeches from the Gaceta del Congreso (tools/co_chamber.py, 13
December 2026). Fixtures: the front page and two speeches of the Cámara's acta
299 (Gaceta 464 of 2026), and one senator's statement in the Senate's acta 26
(Gaceta 1959 of 2026), as pypdf reads them. No network, no pypdf."""
import gzip
import json
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import chamber_store as cs, co_store, db  # noqa: E402
import co_chamber as cc  # noqa: E402


def fix(name):
    with open(os.path.join(ROOT, "tests", "fixtures", "co_chamber", name), encoding="utf-8") as fh:
        return fh.read()


class ActaTests(unittest.TestCase):
    def test_camara(self):
        text = cc.tidy(fix("camara-464.txt"))
        said = cc.contributions(text, "camara_acta")       # the contents list opens nothing
        self.assertEqual([t["name"] for t in said], ["Santiago Osorio Marín", "Hugo Danilo Lozano Pimiento"])
        self.assertTrue(said[0]["text"].startswith("Presidente muchas gracias. Un saludo especial a toda"))
        self.assertTrue(said[0]["text"].endswith("proyecto de unidad y de cambio. Muchas gracias."))
        self.assertNotIn("Gaceta del", said[0]["text"])
        self.assertEqual(cc.sitting_of(said[0]["offset"], cc.actas_in(text)), (299, "2026-03-18"))

    def test_senado(self):
        text = cc.tidy(fix("senado-1959.txt"))
        said = cc.contributions(text, "senado_acta")
        self.assertEqual([t["name"] for t in said], ["María Angélica Guerra López"])
        self.assertTrue(said[0]["text"].startswith("Muchas gracias, Presidente. El Gobierno le dio la espalda"))
        self.assertNotIn("La Presidencia concede", said[0]["text"])

    def test_headings(self):
        text = cc.tidy("Intervención del Representante a la Cámara\nJorge Ocampo Giraldo.\nVota sí al aborto.\n"
                       "Dirección de Presidencia, Julián David\nLópez Tenorio:\nGracias.\n"
                       "Intervención del Ministro de Salud y Protección Social, Guillermo Alfonso\nJaramillo "
                       "Martínez:\nGracias, T iene razón.\nSubsecretario General, Raúl Enrique Ávila\nHernández:\nLeído.")
        self.assertEqual([(t["name"], t["role"], t["office"], t["text"]) for t in cc.contributions(text, "camara_acta")],
                         [("Jorge Ocampo Giraldo", "member", "", "Vota sí al aborto."),
                          ("Guillermo Alfonso Jaramillo Martínez", "minister",
                           "Ministro de Salud y Protección Social", "Gracias, Tiene razón.")])


    def test_older_headings_broken_words_and_interpellations(self):
        text = cc.tidy("Con la venia de la Presidencia hace uso de la pa-\nlabra la honorable Senadora Maritza Martínez "
                       "Aristi-\nzábal, quien da lectura a la siguiente constancia:\nGracias.\n"
                       "Con la venia de la Presidencia y del orador, in-\nterpela la honorable Senadora María del Rosario\n"
                       "Guerra de la Espriella:\nLe quiero pedir.\nRecobra el uso de la palabra el honorable Se-\nnador "
                       "Juan Carlos Restrepo Escobar:\nDe la o¿cina.")
        self.assertEqual([(t["name"], t["text"]) for t in cc.contributions(text, "senado_acta")],
                         [("Maritza Martínez Aristizábal", "Gracias."),
                          ("María del Rosario Guerra de la Espriella", "Le quiero pedir."),
                          ("Juan Carlos Restrepo Escobar", "De la oficina.")])

    def test_the_camara_heading_of_2020_and_2021(self):
        text = cc.tidy("Intervención Representante Fabio Fernando\nArroyave Rivas:\nEl aborto no.\n"
                       "Dirección de Presidencia Jennifer Kristin Arias\nFalla:\nGracias.\n"
                       "Intervención del Representante Juan Carlos Lozada Vargas:\nSeñora Presidenta.\n"
                       "Intervención Representante Inti Raúl Asprilla Reyes:\nGracias.\n"
                       "Intervención Representante César Augusto Lorduy Maldonado .......... 29\n")
        said = cc.contributions(text, "camara_acta")
        self.assertEqual([(i, t["name"], t["text"]) for i, t in cc.numbered("d", said)],
                         [("d#0.1", "Fabio Fernando Arroyave Rivas", "El aborto no."),
                          ("d#1", "Juan Carlos Lozada Vargas", "Señora Presidenta."),
                          ("d#1.1", "Inti Raúl Asprilla Reyes", "Gracias.")])

    def test_the_party_of_a_member_of_2010_to_2022(self):
        former = cc.former_members()
        party = lambda name, date, ch="camara": cc.former_party(name, ch, date, former)
        self.assertEqual(party("Wilson Neber Arias Castillo", "2025-11-12", "senado"), "Pacto Histórico")
        self.assertEqual(party("Alejandra Gabriela Abasolo Gómez", "2026-09-01"), "Alianza Verde")
        self.assertIsNone(party("Alejandra Gabriela Abasolo Gómez", "2025-09-01"))       # not yet a member
        self.assertEqual(party("Inti Raúl Asprilla Reyes", "2021-11-10"), "Alianza Verde")        # 'Inti Asprilla'
        self.assertEqual(party("Juan Carlos Lozada Vargas", "2021-11-10"), "Partido Liberal Colombiano")   # 'Losada'
        self.assertIsNone(party("Inti Raúl Asprilla Reyes", "2023-11-10"))
        self.assertIsNone(party("Inti Raúl Asprilla Reyes", "2021-11-10", "senado"))
        self.assertIsNone(party("Juan Carlos", "2021-11-10"))                                     # several fit

    def test_dates(self):
        for text, want in (
                ("Acta número 70 de la sesión plenaria presencial del miércoles 14\nde mayo de 2025", (0, 70, "2025-05-14")),
                ("Acta número 04 de la sesión plenaria presencial, martes 30 de julio de\nLa Presidencia. En Bogotá, "
                 "a los treinta (30) días del mes de julio de dos mil\nveinticuatro (2024)", (None, None, "2024-07-30"))):
            got = cc.actas_in(text)[0]
            self.assertEqual(got[1:], want[1:])

    def test_the_first_of_a_month_and_a_heading_with_no_year(self):
        first = "Acta de Plenaria número 276 de la sesión ordinaria del día miércoles\n1° de octubre de 2025\n"
        self.assertEqual([a[1:] for a in cc.actas_in(first)], [(276, "2025-10-01")])
        bare = "Acta de Plenaria número 307 de la sesión\nplenaria ordinaria del día martes 21 de abril.\n"
        self.assertEqual([a[1:] for a in cc.actas_in(bare, "2026")], [(307, "2026-04-21")])
        self.assertEqual([a[1:] for a in cc.actas_in(bare.replace("martes", "lunes"), "2026")], [(307, "2025-04-21")])
        self.assertEqual(cc.actas_in(bare.replace("martes", "jueves"), "2026"), [])      # never guessed
        self.assertEqual(cc.actas_in(bare), [])

    def test_an_undated_issue_is_read_again_once(self):
        conn = db.init_db(db.connect(":memory:"))
        day = "2026-04-21"
        for doc, date, version, n in (("a", None, "co-1", 9), ("b", None, "co-1" + cc.UNDATED, 9), ("c", day, "co-1", 9),
                                      ("d", day, "co-1", 0), ("e", day, "co-3", 0), ("f", None, "co-3", 9)):
            conn.execute("INSERT INTO co_record_reads (doc_id, feed, date, version, segments, status) "
                         "VALUES (?,'speeches',?,?,?,'read')", (doc, date, version, n))
        self.assertEqual([cc.due(conn, d, "camara_acta") for d in "abcdef"], [True, False, False, True, False, True])


class RunTests(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(db.connect(":memory:"))
        co_store.ensure_schema(self.conn)
        for key, chamber, name, party in (
                ("senado/a", "senado", "Guerra López María Angélica", "Partido X"),
                ("senado/b", "senado", "Pérez Ana", "Y"), ("senado/c", "senado", "PÉREZ ANA", "Z"),
                ("camara/a", "camara", "PEREZ ANA", "W")):
            self.conn.execute("INSERT INTO co_members (member_key, chamber, name, party) VALUES (?,?,?,?)",
                              (key, chamber, name, party))
        self.conn.execute("INSERT INTO co_gacetas (gaceta_key, year, number, kind) VALUES "
                          "('2026/1959',2026,1959,'senado_acta'),('2026/1960',2026,1960,'other')")

    def test_who_spoke_is_never_guessed(self):
        rolls = cc.rosters(self.conn)
        self.assertEqual(cc.resolve("María Angélica Guerra López", "senado", rolls), ("senado/a", "Partido X"))
        self.assertIsNone(cc.resolve("Ana Pérez", "senado", rolls))           # two bear it
        self.assertEqual(cc.resolve("Ana Pérez", "camara", rolls)[1], "W")
        self.assertEqual(cc.resolve("María Guerra López", "senado", rolls)[0], "senado/a")   # only one bears all three
        self.assertIsNone(cc.resolve("Ana Pérez Ruiz", "camara", rolls))

    def test_a_run_reads_our_own_archive_once(self):
        with tempfile.TemporaryDirectory() as raw:
            os.makedirs(os.path.join(raw, "2026-12-08"))
            body = fix("senado-1959.txt").replace("El Gobierno le dio", "El aborto. El Gobierno le dio") + " " * 5000
            with open(os.path.join(raw, "2026-12-08", "co-gaceta_gc-2026-1959-text.json.gz"), "wb") as fh:
                fh.write(gzip.compress(body.encode("utf-8")))

            class Client:
                raw_dir = raw

                def get_bytes(self, *a, **k):
                    raise AssertionError("the network was asked")
            lines = []
            run = cs.Run("co", self.conn, Client(), "2026-12-13", "2026-01-01",
                         SimpleNamespace(exhausted=lambda: False), cs.load_taxonomies("co"), log=lines.append)
            cc.speeches(run)
            cc.speeches(run)
        rows = self.conn.execute("SELECT speaker, party, date, chamber, areas FROM co_speeches").fetchall()
        self.assertEqual([tuple(r[:4]) for r in rows], [("María Angélica Guerra López", "Partido X", "2025-10-29",
                                                         "Senado de la República")])
        self.assertIn(1, json.loads(rows[0][4]))
        self.assertEqual(len([l for l in lines if "contribution(s)" in l]), 1)

    def test_an_older_year_is_listed_first_and_its_votes_are_not_owed(self):
        real = cc.gaceta.peek
        self.addCleanup(setattr, cc.gaceta, "peek", real)
        cc.gaceta.peek = lambda client, year, number: (
            {3: "senado_acta", 4: "other"}.get(number), "") if year == 2019 else self.fail(year)
        read = []
        real_text = cc.issue_text
        self.addCleanup(setattr, cc, "issue_text", real_text)
        cc.issue_text = lambda run, year, number: read.append((year, number)) or fix("senado-1959.txt")
        run = cs.Run("co", self.conn, SimpleNamespace(), "2026-12-13", "2026-01-01",
                     SimpleNamespace(exhausted=lambda: False), cs.load_taxonomies("co"), log=lambda *_: None)
        run.term = "2019"
        cc.speeches(run)
        self.assertEqual(read, [(2019, 3)])
        self.assertNotIn(2019, [y for y, _n, _k in cc.gaceta.owed(self.conn, camara=True)])

    def test_the_first_part_of_2024(self):
        self.addCleanup(setattr, cc.gaceta, "peek", cc.gaceta.peek)
        self.addCleanup(setattr, cc, "issue_text", cc.issue_text)
        self.addCleanup(cc.gaceta.START.update, dict(cc.gaceta.START))
        cc.gaceta.START[2024] = 4
        asked = []
        cc.gaceta.peek = lambda client, year, number: asked.append(number) or (
            {2: "camara_acta", 3: "other"}.get(number), "")
        cc.issue_text = lambda run, year, number: fix("camara-464.txt")
        run = cs.Run("co", self.conn, SimpleNamespace(), "2026-12-13", "2026-01-01",
                     SimpleNamespace(exhausted=lambda: False), cs.load_taxonomies("co"), log=lambda *_: None)
        run.term = "2024"
        cc.speeches(run)
        cc.speeches(run)
        self.assertEqual(asked, [3, 2, 1])               # each number once
        self.assertEqual(self.conn.execute("SELECT segments FROM co_record_reads").fetchall()[0][0], 2)


if __name__ == "__main__":
    unittest.main()
