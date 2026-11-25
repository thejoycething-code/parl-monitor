"""Guatemala's plenary speeches from the Diario de Sesiones (tools/gt_chamber.py).
No network: tests/fixtures/gt/diario/ holds three whole Diarios as pypdf read
them on the Mac Mini on 19 November 2026 (README.txt there)."""

import importlib.util
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs, db, drain  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "gt", "diario")


def _load():
    spec = importlib.util.spec_from_file_location("gt_chamber", os.path.join(ROOT, "tools", "gt_chamber.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gc = _load()


def text(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as handle:
        return handle.read()


SO27 = "so_27_2026-04-28.txt"
SO44 = "so_44_2025-11-11_d12-2025.txt"
SO12 = "so_12_2024-02-27_d4-2024.txt"

SNIPPET = """- 6 -
DIARIO DE SESIONES
Guatemala, 28 de abril de 2026
 PUNTO SEXTO:  Discusión en primer debate de los dictámenes y proyectos de decreto siguientes:
a) Dictamen y proyecto de decreto que dispone aprobar Ley de protección de la vida.  (6 502)
 EL R. PRESIDENTE CONTRERAS COLÍNDRES:  A discusión.  Tiene la palabra la diputada Ana Marroquín.
 LA R. MARROQUÍN GODOY DE PALOMO:  Gracias presidente.  Defendemos la vida desde la concepción
- 7 -
DIARIO DE SESIONES
Guatemala, 28 de abril de 2026
y rechazamos el aborto en todas sus formas.
(APLAUSOS)
 Muchas gracias.
 EL R. TERCER VICEPRESIDENTE ESCOBAR CASTILLO, EN FUNCIONES DE
PRESIDENTE:  Tiene la palabra el diputado Palencia.
 EL R. PALENCIA REYES:  Gracias.
 PUNTO SÉPTIMO: …
 LA R. CIFUENTES BARRAGÁN, GLADIS CAROLINA:  Una palabra.
 LA R. SECRETARIA PAZ ROSALES:  Se abre a votación.
"""


class NameTests(unittest.TestCase):
    def test_file_name_names_the_session(self):
        self.assertEqual(gc.parse_name("Diario Final so_44_11-11-2025 Decreto 12-2025.pdf"),
                         ("so", 44, "2025-11-11"))
        self.assertEqual(gc.parse_name("Diario final se_04_11-07-2024.pdf"), ("se", 4, "2024-07-11"))
        self.assertEqual(gc.parse_name("Diario Final ss_04_02-06-2026.pdf"), ("ss", 4, "2026-06-02"))
        self.assertIsNone(gc.parse_name("Solicitud 756-2026.pdf"))

    def test_a_session_sent_once_per_decree_is_one_document(self):
        tmp = tempfile.mkdtemp()
        try:
            for name in ("Diario Final so_44_11-11-2025 Decreto 12-2025.txt",
                         "Diario Final so_44_11-11-2025 Decreto 13-2025.txt",
                         "Diario Final so_27_28-04-2026.txt", "Solicitud 756-2026.txt"):
                with open(os.path.join(tmp, name), "w", encoding="utf-8") as fh:
                    fh.write("x")
            files = gc.list_files(tmp)
            docs = [f["doc_id"] for f in files if f.get("doc_id")]
            self.assertEqual(sorted(docs), ["gt/diario/so-27-2026-04-28", "gt/diario/so-44-2025-11-11"])
            self.assertEqual(sum(1 for f in files if f.get("problem")), 1)
            so44 = next(f for f in files if f.get("doc_id") == "gt/diario/so-44-2025-11-11")
            self.assertEqual(len(so44["copies"]), 1)
        finally:
            shutil.rmtree(tmp)


class LabelTests(unittest.TestCase):
    def test_offices(self):
        self.assertEqual(gc.split_label("PRESIDENTE RAMOS Y RAMOS"), ("presidente", "RAMOS Y RAMOS"))
        self.assertEqual(gc.split_label("SECRETARIA PAZ ROSALES"), ("secretaria", "PAZ ROSALES"))
        self.assertEqual(gc.split_label("TERCER VICEPRESIDENTE ESCOBAR CASTILLO, EN FUNCIONES DE PRESIDENTE"),
                         ("tercer vicepresidente en funciones de presidente", "ESCOBAR CASTILLO"))
        self.assertEqual(gc.split_label("CHIC CARDONA"), ("", "CHIC CARDONA"))
        self.assertTrue(gc.is_chair("presidente"))
        self.assertTrue(gc.is_chair("tercer vicepresidente en funciones de presidente"))
        self.assertTrue(gc.is_chair("secretario"))
        self.assertFalse(gc.is_chair("primer vicepresidente"))
        self.assertFalse(gc.is_chair(""))


class TurnTests(unittest.TestCase):
    def test_snippet(self):
        t = gc.turns(SNIPPET)
        names = [(x["office"], x["name"]) for x in t]
        self.assertEqual(names, [
            ("presidente", "CONTRERAS COLÍNDRES"), ("", "MARROQUÍN GODOY DE PALOMO"),
            ("tercer vicepresidente en funciones de presidente", "ESCOBAR CASTILLO"),
            ("", "PALENCIA REYES"), ("", "CIFUENTES BARRAGÁN, GLADIS CAROLINA"),
            ("secretaria", "PAZ ROSALES")])
        speech = t[1]
        # The page break, its running heads and the stage direction are gone.
        self.assertEqual(speech["text"], "Gracias presidente. Defendemos la vida desde la concepción "
                                         "y rechazamos el aborto en todas sus formas. Muchas gracias.")
        self.assertIn("Ley de protección de la vida", speech["debate"])
        self.assertIn("PUNTO", SNIPPET)
        self.assertEqual(speech["iniciativas"], ["6502"])
        # "PUNTO SÉPTIMO: …" names no item: the open one stands.
        self.assertEqual(t[4]["debate"], speech["debate"])

    def test_whole_diarios(self):
        for name, at_least in ((SO27, 30), (SO44, 30), (SO12, 50)):
            t = gc.turns(text(name))
            members = [x for x in t if not gc.is_chair(x["office"])]
            self.assertGreaterEqual(len(members), at_least, name)
            # A turn spoken in a Mayan language is printed "(HABLA EN IDIOMA
            # MAYA)" with no words (so_44, Echeverría Casado): empty, never stored.
            self.assertLessEqual(sum(1 for x in members if not x["text"]), 2, name)
            for x in members:
                self.assertFalse(any(c.islower() for c in x["name"]), (name, x["name"]))
                self.assertNotIn("DIARIO DE SESIONES", x["text"])
        so27 = [x for x in gc.turns(text(SO27)) if x["name"] == "CHIC CARDONA"]
        self.assertTrue(so27[0]["text"].startswith("Gracias presidente.  Mi voto".replace("  ", " ")))
        self.assertIn("Carlos Humberto Cal Ical", so27[0]["text"])
        estrada = next(x for x in gc.turns(text(SO27)) if x["name"] == "ESTRADA DOMÍNGUEZ")
        self.assertEqual(estrada["iniciativas"], ["6616"])


class DebateTests(unittest.TestCase):
    """The debate a speech is filed under, on the two Diarios whose headings the
    trial run on the Mini got wrong (19 November 2026)."""

    def by_name(self, fixture):
        return [x for x in gc.turns(text(fixture)) if not gc.is_chair(x["office"])]

    def test_motions_alter_the_agenda_without_a_punto(self):
        turns = self.by_name("so_23_2025-08-12_d5-2025.txt")
        debates = {x["debate"] for x in turns}
        # "PUNTO PRIMERO:  Aprobación del acta de la…", read and cut off, is no debate.
        self.assertFalse(any(d and d.startswith("Aprobación del acta") for d in debates), debates)
        biblia = [x for x in turns if x["iniciativas"] == ["6607"]]
        self.assertGreaterEqual(len(biblia), 15)
        self.assertIn("día de la Biblia", biblia[0]["debate"])
        self.assertTrue(any(x["iniciativas"] == ["6511"] and "Bomberos" in x["debate"] for x in turns))

    def test_an_interrupted_item_is_not_the_debate(self):
        turns = self.by_name("se_02_2024-06-20.txt")
        self.assertFalse(any("dragados" in (x["debate"] or "") for x in turns))
        aldana = next(x for x in turns if x["name"] == "ALDANA REYES")
        self.assertEqual(aldana["debate"], "Moción privilegiada de Lucrecia Marroquín: alterar el orden del día")
        vehiculos = [x for x in turns if "circulación de vehículos" in (x["debate"] or "")]
        self.assertGreaterEqual(len(vehiculos), 5)


class ResolveTests(unittest.TestCase):
    MEMBERS = [("101", "José Alberto Chic Cardona", None), ("102", "Gladis Carolina Cifuentes Barragán", None),
               ("103", "Guillermo Alberto Cifuentes Barragán", None),
               ("104", "Ana Lucrecia Marroquín Godoy de Palomo", None),
               (None, "Palencia Reyes Elmer Josué", None),
               ("105", "Karla Betzaida Cardona Arreaga", None)]

    def members(self):
        return [(m[0], m[1], gc.words(m[1])) for m in self.MEMBERS]

    def test_resolve(self):
        mem = self.members()
        self.assertEqual(gc.resolve("CHIC CARDONA", mem), ("101", "José Alberto Chic Cardona"))
        self.assertEqual(gc.resolve("MARROQUÍN GODOY DE PALOMO", mem)[0], "104")
        self.assertEqual(gc.resolve("PALENCIA REYES", mem), (None, "Palencia Reyes Elmer Josué"))
        # Two deputies share the surnames: none is guessed, unless the
        # Diario adds the forenames.
        self.assertIsNone(gc.resolve("CIFUENTES BARRAGÁN", mem))
        self.assertEqual(gc.resolve("CIFUENTES BARRAGÁN, GLADIS CAROLINA", mem)[0], "102")
        self.assertIsNone(gc.resolve("CARDONA", mem))

    def test_spelling_variants_and_forenames(self):
        mem = [(m[0], m[1], gc.words(m[1])) for m in (
            ("1", "Elena Sofia Motta Kolleff"), ("2", "Allan Estuardo Rodríguez Reyes"),
            ("3", "Luis Alberto Rodríguez Reyes"), ("4", "José Carlos Sanabria Arias"),
            ("5", "Edgar Raúl Reyes Lee"), ("6", "Fidel Reyes Lee"),
            ("8", "Erick Geovany Martínez Hernández"), (None, "Martinez Hernandez Erick Geovanny"),
            (None, "Martínez Hernández Karla Andrea"), ("9", "José Carlo Solano"))]
        # One letter off, only when nobody matches exactly (measured on the Mini, 19 November 2026).
        self.assertEqual(gc.resolve("MOTTA KOLEFF", mem)[0], "1")
        self.assertEqual(gc.resolve("SANABRA ARIAS", mem)[0], "4")
        # Forenames after a comma or a full stop, even a partial one.
        self.assertEqual(gc.resolve("RODÍGUEZ REYES, ALLAN ESTUARDO", mem)[0], "2")
        self.assertEqual(gc.resolve("RODRÍGUEZ REYES. ALLAN ESTUARDO", mem)[0], "2")
        self.assertEqual(gc.resolve("REYES LEE, EDGAR", mem)[0], "5")
        self.assertIsNone(gc.resolve("RODRÍGUEZ REYES", mem))
        self.assertIsNone(gc.resolve("REYES LEE", mem))
        # The sitting member wins over the votes' spelling of the same deputy.
        # Karla Andrea Martínez Hernández sat before: the votes print her too.
        self.assertEqual(gc.resolve("MARTÍNEZ HERNÁNDEZ", mem)[0], "8")
        # One surname, one sitting member.
        self.assertEqual(gc.resolve("SOLANO", mem)[0], "9")
        self.assertIsNone(gc.resolve("REYES", mem))


def read_fixture(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as fh:
        return fh.read()


class ListedLawTests(unittest.TestCase):
    def test_a_law_named_in_a_list_is_masked(self):
        text = ("Este año se han aprobado importantes decretos en materia de salud, como la Ley "
                "de atención integral del cáncer y la Ley de trasplante de órganos.")
        self.assertNotIn("trasplante", gc.mask_listed_laws(text))
        self.assertEqual(len(gc.mask_listed_laws(text)), len(text))

    def test_a_law_named_on_its_own_counts(self):
        text = "Apoyo la Ley de trasplante de órganos, porque salva vidas."
        self.assertEqual(gc.mask_listed_laws(text), text)

    def test_the_passing_mention_is_not_on_our_ground(self):
        taxes = cs.load_taxonomies("gt")
        text = ("Quiero presentar una propuesta de planilla para la Junta Directiva. Este año se han "
                "aprobado importantes decretos en materia de salud, como la Ley de atención integral "
                "del cáncer y la Ley de trasplante de órganos. Muchas gracias.")
        title = cs.classify_title(taxes, "Elección de la Junta Directiva del Congreso de la República")
        self.assertTrue(cs.classify_speech(taxes, text, title))
        self.assertFalse(cs.classify_speech(taxes, gc.mask_listed_laws(text), title))


class VoteTests(unittest.TestCase):
    def test_every_tally_is_read_with_its_outcome(self):
        v = gc.votes(gc.turns(read_fixture("so_44_2025-11-11_d12-2025.txt")))
        self.assertEqual(len(v), 59)
        self.assertEqual([x["seq"] for x in v], list(range(1, 60)))
        first = v[0]
        self.assertEqual((first["yes"], first["no"], first["absent"]), (53, 21, 86))
        self.assertEqual(first["outcome"], "queda aprobado el orden del día")
        # A tally split by a page break is still read.
        self.assertEqual((v[1]["yes"], v[1]["no"], v[1]["absent"]), (50, 28, 82))

    def test_the_text_voted_on_is_kept(self):
        v = gc.votes(gc.turns(read_fixture("so_44_2025-11-11_d12-2025.txt")))
        veto = v[3]
        self.assertEqual((veto["yes"], veto["no"]), (94, 32))
        self.assertIn("aceptación de dicho veto", veto["text"])
        self.assertIn("Godoy Palala:", veto["text"])
        self.assertNotIn("Se abre a votación", veto["text"])
        art2 = next(x for x in v if x["outcome"] == "queda aprobado el artículo 2")
        self.assertIn("Utilidad y necesidad pública", art2["text"])

    def test_an_election_keeps_whom_it_elects(self):
        v = gc.votes(gc.turns(read_fixture("so_23_2025-08-12_d5-2025.txt")))
        self.assertEqual(len(v), 55)
        self.assertTrue(any("elección de Juan Carlos Rodil Quintana" in x["text"] for x in v))

    def test_alignment_by_order_and_tallies(self):
        dv = [{"seq": 1, "yes": 53, "no": 21}, {"seq": 2, "yes": 50, "no": 28},
              {"seq": 3, "yes": 99, "no": 33}, {"seq": 4, "yes": 99, "no": 33}]
        # The vote pages miss the second vote and hold one the Diario lacks.
        div = [("gt-1", 53, 21), ("gt-9", 7, 7), ("gt-3", 99, 33), ("gt-4", 99, 33)]
        self.assertEqual(gc.align(dv, div), {1: "gt-1", 3: "gt-3", 4: "gt-4"})
        self.assertEqual(gc.align(dv, []), {})


class RunTests(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(sqlite3.connect(":memory:"))
        self.conn.execute("INSERT INTO gt_members (member_id, name, name_key) VALUES (?,?,?)",
                          ("4242", "Ana Lucrecia Marroquín Godoy de Palomo", "x"))
        self.tmp = tempfile.mkdtemp()
        with open(os.path.join(self.tmp, "Diario Final so_27_28-04-2026.txt"), "w", encoding="utf-8") as fh:
            fh.write(SNIPPET)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_once(self):
        run = cs.Run("gt", self.conn, None, "2026-11-19", "2000-01-01", drain.Budget(600),
                     cs.load_taxonomies("gt"), log=lambda *a: None)
        run.folder = self.tmp
        gc.speeches(run)
        self.conn.commit()
        return run

    def test_stores_the_member_on_our_ground_and_not_the_chair(self):
        run = self.run_once()
        self.assertEqual(run.gaps, 0)
        rows = self.conn.execute("SELECT speech_id, speaker, person_id, role, date, debate, areas "
                                 "FROM gt_speeches").fetchall()
        self.assertEqual(len(rows), 1, rows)
        sid, speaker, pid, role, date, debate, areas = rows[0]
        self.assertTrue(sid.startswith("gt/diario/so-27-2026-04-28#"))
        self.assertEqual((speaker, pid, role, date), ("Ana Lucrecia Marroquín Godoy de Palomo", "4242",
                                                      "member", "2026-04-28"))
        self.assertNotEqual(areas, "[]")
        read = self.conn.execute("SELECT doc_id, status, version, segments FROM gt_record_reads").fetchall()
        self.assertEqual(read, [("gt/diario/so-27-2026-04-28", "read", "diario-gt-3", 3)])
        # A session read by this reader is not read again.
        again = self.run_once()
        self.assertEqual(again.docs, 0)

    def test_votes_are_stored_and_linked(self):
        self.conn.execute("INSERT INTO gt_divisions (division_key, session_id, question_id, number, "
                          "date, yes, no) VALUES ('gt-1', '900', '1', 1, '2026-04-28', 104, 0)")
        with open(os.path.join(self.tmp, "Diario Final so_27_28-04-2026.txt"), "a",
                  encoding="utf-8") as fh:
            fh.write("\n EL R. SECRETARIO GÁLVEZ MUÑÓZ:  El resultado de la votación es el "
                     "siguiente:\n VOTOS\n- A favor: 104\n- En contra: 0\n- Diputados ausentes: 56\n"
                     " Por lo tanto, habiendo mayoría queda aprobado el artículo 1.\n")
        self.run_once()
        rows = self.conn.execute("SELECT seq, yes, no, absent, outcome, division_key, linked_by "
                                 "FROM gt_diario_votes").fetchall()
        self.assertEqual(rows, [(1, 104, 0, 56, "queda aprobado el artículo 1", "gt-1",
                                 "order+tallies")])

    def test_a_sitting_past_midnight_links_its_last_votes_and_old_rows_relink(self):
        # Session 41245 of 26 November 2024 voted until 05:41 on the 27th; the
        # vote pages date those votes the 27th (24 November 2026: 41 of 44
        # unlinked Diario votes). A sitting of the 27th keeps only its own.
        self.conn.executemany(
            "INSERT INTO gt_divisions (division_key, session_id, question_id, number, date, yes, no) "
            "VALUES (?,?,?,?,?,?,?)",
            [("gt-1", "900", "1", 1, "2024-11-26", 50, 1), ("gt-2", "900", "2", 2, "2024-11-27", 104, 0),
             ("gt-3", "901", "1", 1, "2024-11-27", 104, 0)])
        self.assertEqual([d[0] for d in gc.divisions_on(self.conn, "2024-11-26")], ["gt-1", "gt-2"])
        self.assertEqual([d[0] for d in gc.divisions_on(self.conn, "2024-11-27")], ["gt-3"])
        self.conn.execute(gc.VOTE_SCHEMA)
        self.conn.executemany(
            "INSERT INTO gt_diario_votes (doc_id, seq, date, yes, no, division_key) VALUES (?,?,?,?,?,?)",
            [("d", 1, "2024-11-26", 50, 1, "gt-1"), ("d", 2, "2024-11-26", 104, 0, None)])
        self.assertEqual(gc.relink(self.conn), 1)
        self.assertEqual(self.conn.execute("SELECT seq, division_key FROM gt_diario_votes "
                                           "ORDER BY seq").fetchall(), [(1, "gt-1"), (2, "gt-2")])
        self.assertEqual(gc.relink(self.conn), 0)

    def test_a_speech_off_our_ground_is_kept_not_deleted(self):
        self.run_once()
        self.conn.execute("UPDATE gt_record_reads SET version='diario-gt-0'")
        sid = self.conn.execute("SELECT speech_id FROM gt_speeches").fetchone()[0]
        self.conn.execute("UPDATE gt_speeches SET speech_id='gt/diario/so-27-2026-04-28#999'")
        self.run_once()
        rows = dict(self.conn.execute("SELECT speech_id, areas FROM gt_speeches").fetchall())
        self.assertEqual(rows["gt/diario/so-27-2026-04-28#999"], "[]")
        self.assertNotEqual(rows[sid], "[]")

    def test_a_missing_folder_is_a_gap(self):
        shutil.rmtree(self.tmp)
        os.makedirs(self.tmp)
        run = cs.Run("gt", self.conn, None, "2026-11-19", "2000-01-01", drain.Budget(600),
                     cs.load_taxonomies("gt"), log=lambda *a: None)
        run.folder = os.path.join(self.tmp, "nowhere")
        gc.speeches(run)
        self.assertEqual(run.gaps, 1)


if __name__ == "__main__":
    unittest.main()
