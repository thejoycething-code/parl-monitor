"""Uruguay's speeches from the Diario de Sesiones (tools/uy_chamber.py, 13
December 2026). Fixtures: the opening of the debate on the euthanasia law,
Diario 4578 of 12 August 2025, in pypdf's plain and layout text; and lines of
the two-column Diario 4330. No network, no pypdf."""
import json
import os
import sys
import unittest
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import chamber_store as cs, db  # noqa: E402
import uy_chamber as uc  # noqa: E402

TWO_COLUMNS = """1.- Asistencias y ausencias
 (Se vota)
——Ochenta y siete por la afirmativa: AFIRMATIVA.
SEÑOR CAGGIANI (Daniel).-  Señor presidente: lo
que es tamos tratando es una iniciativa desti -
nada a un sector, y por lo tant o pedimos el des-
glose del artículo.
 (Murmullos)
——Decía que la Cámara tiene que votar:
1.- un artículo;
42 CÁMARA DE REPRESENTANTES Jueves 18 de marzo de 2021
2.- Asuntos entrados
 Léase el acta.
SEÑOR PRESIDENTE (Alfredo Fratti).-  Tiene la
palabra el señor diputado.
"""


def fix(name):
    with open(os.path.join(ROOT, "tests", "fixtures", "uy_chamber", name), encoding="utf-8") as fh:
        return fh.read()


class TextTests(unittest.TestCase):
    def test_split_words_are_mended_only_on_the_layouts_word(self):
        words = uc.vocabulary("estamos de acuerdo con la eutanasia del embrión; de más y demás a la Cámara")
        self.assertEqual(uc.mend("es tamos de acuerd o con la eut anasia de l embri ón", words),
                         "estamos de acuerdo con la eutanasia del embrión")
        self.assertEqual(uc.mend("de más a la Cámara", words), "de más a la Cámara")

    def test_the_debate_the_speaker_and_clean_words(self):
        said = uc.turns(uc.lines_of(fix("d4578-plain.txt"), fix("d4578-layout.txt")))
        self.assertEqual(len(said), 1)                  # the chair's opening has no label
        t = said[0]
        self.assertEqual(uc.speaker(t), "Luis Enrique Gallo")
        self.assertEqual(t["debate"], "")               # the cut starts at section 9, past the first four
        for whole in ("(Muerte", "médico", "ningún", "altísima sensibilidad", "del embrión hasta la muerte"):
            self.assertIn(whole, t["text"])
        self.assertTrue(t["text"].split("\n")[1].startswith("Créame, señor presidente"))

    def test_two_columns(self):
        said = uc.turns(uc.lines_of(TWO_COLUMNS, "estamos tratando por lo tanto"))
        self.assertEqual([t["label"] for t in said], ["CAGGIANI", "PRESIDENTE"])
        self.assertEqual(said[0]["text"],
                         "Señor presidente: lo que estamos tratando es una iniciativa destinada a un sector, y por lo "
                         "tanto pedimos el desglose del artículo.\nDecía que la Cámara tiene que votar: 1.- un artículo;")
        self.assertEqual(said[0]["debate"], "Asistencias y ausencias")
        self.assertEqual((said[1]["debate"], said[1]["role"]), ("Asuntos entrados", "chair"))

    def test_roles(self):
        self.assertEqual(uc.role_of("PRESIDENTA"), "chair")
        self.assertEqual(uc.role_of("SECRETARIO"), "chair")
        self.assertEqual(uc.role_of("MINISTRA DE SALUD PÚBLICA"), "minister")
        self.assertEqual(uc.role_of("SUBSECRETARIO DE SALUD PÚBLICA"), "minister")
        self.assertEqual(uc.role_of("PREVE COCCO"), "member")


class RunTests(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(db.connect(":memory:"))
        for name, party in (("PREVE COCCO, FEDERICO", "Frente Amplio"), ("RODRÍGUEZ, ANA", "Nacional"),
                            ("RODRÍGUEZ PAZ, ANA MARÍA", "Colorado")):
            self.conn.execute("INSERT INTO uy_members (chamber, name, party) VALUES ('representantes',?,?)",
                              (name, party))
        for diario, leg, date in ((4578, "L", "2025-08-12"), (4330, "XLIX", "2021-03-18")):
            self.conn.execute("INSERT INTO uy_sittings (chamber, diario, legislature, date, url) VALUES "
                              "('representantes',?,?,?,?)", (diario, leg, date, "http://x/d%d.pdf" % diario))

    def test_who_spoke_is_never_guessed(self):
        roll = uc.roll(self.conn)
        self.assertEqual(uc.resolve("PREVE COCCO", "Federico", "2025-08-12", roll)[3], "Frente Amplio")
        self.assertEqual(uc.resolve("PREVE", "Federico", "2025-08-12", roll)[3], "Frente Amplio")
        self.assertIsNone(uc.resolve("RODRÍGUEZ", "Ana", "2025-08-12", roll))          # two fit
        self.assertIsNone(uc.resolve("PREVE COCCO", "Federico", "2021-03-18", roll))   # no roll for that term

    def run_window(self, since, until=None):
        asked = []

        class Client:
            def get_bytes(self, url, *a, **k):
                asked.append(url)
                return b"%PDF" if "/cdx/" not in url else b""
        run = cs.Run("uy", self.conn, Client(), "2026-12-13", since,
                     SimpleNamespace(exhausted=lambda: False), cs.load_taxonomies("uy"), log=lambda *_: None)
        run.until = until
        uc.speeches(run)
        return asked, run

    def test_a_deleted_file_is_read_from_the_archive(self):
        listing = ("20250808211702 http://www.diputados.gub.uy/wp-content/uploads/2019/05/d4220-1.pdf\n"
                   "20250712010524 http://www.diputados.gub.uy/wp-content/uploads/2019/05/d4220.pdf\n"
                   "20250712010524 http://www.diputados.gub.uy/wp-content/uploads/2019/05/otro.pdf\n")
        asked = []

        class Client:
            def get_bytes(self, url, *a, **k):
                asked.append(url)
                if url.startswith("http://x/"):
                    raise uc.FetchError(url, "uy-chamber", "d", 1, answer)
                return listing.encode() if "/cdx/" in url else b"%PDF"
        answer = "HTTP Error 404: Not Found"
        run = SimpleNamespace(client=Client(), copies=None)
        copy = uc.COPY.format("20250712010524", "http://www.diputados.gub.uy/wp-content/uploads/2019/05/d4220.pdf")
        self.assertEqual(uc.fetch(run, 4220, "http://x/d4220.pdf"), (b"%PDF", copy))
        with self.assertRaises(uc.FetchError):
            uc.fetch(run, 4221, "http://x/d4221.pdf")                    # the archive has none
        answer = "HTTP Error 502: Bad Gateway"                           # the site is down: the copy again
        self.assertEqual(uc.fetch(run, 4220, "http://x/d4220.pdf"), (b"%PDF", copy))
        self.assertEqual(sum("/cdx/" in u for u in asked), 1)            # its list is asked for once

    def test_a_removed_diario_with_no_copy_is_gone_for_good(self):
        run = SimpleNamespace(copies={4220: "copy"})
        self.assertTrue(uc.removed(run, 4221, "2018-05-02"))             # before Feb 2020, never copied
        self.assertFalse(uc.removed(run, 4220, "2018-05-02"))            # the archive has it
        self.assertFalse(uc.removed(run, 4421, "2021-05-02"))            # newer files are still owed
        self.assertFalse(uc.removed(SimpleNamespace(copies={}), 4221, "2018-05-02"))   # list unread

    def test_the_archive_holds_some_diarios_under_another_name(self):
        base = "http://www.diputados.gub.uy/wp-content/uploads/"
        copies = uc.archived("20250910204231 {0}2018/10/Diario-4180_S034DEFINITIVO.pdf\n"
                             "20250910202432 {0}2019/01/Diario4198_SO52DEFINITIVO-DIGITAL.pdf\n"
                             "20250910204302 {0}2018/10/Diario-4184_SE38DEFINITIVO.pdf\n"
                             "20220805153246 {0}2018/11/d4184-1.pdf\n"
                             "20220805153246 {0}2016/04/ResPdcia4185.pdf\n".format(base))
        self.assertEqual(sorted(copies), [4180, 4184, 4198])
        self.assertIn("d4184-1.pdf", copies[4184])                       # the plain name comes first

    def test_the_diarios_of_2008_have_no_index(self):
        old = uc.pdf_texts
        uc.pdf_texts = lambda raw: ("", "")
        uc.archived, kept = (lambda listing: {3546: "https://web.archive.org/3546", 3547: "https://web.archive.org/3547"}), \
            uc.archived
        try:
            asked, _run = self.run_window("2008-11-01", "2008-11-05")
            # the site took them down: the archive's list, then its copies, all over https
            self.assertEqual(asked, [uc.CDX, "https://web.archive.org/3547", "https://web.archive.org/3546"])
        finally:
            uc.pdf_texts, uc.archived = old, kept

    def test_a_run(self):
        old = uc.pdf_texts
        uc.pdf_texts = lambda raw: ("1.- Muerte digna. (Regulación)\nSEÑOR PREVE COCCO (Federico).- La eutanasia es un "
                                    "derecho.\nSEÑOR PRESIDENTE (X).- La eutanasia.\n", "")
        try:
            asked, _run = self.run_window("2020-02-15", "2025-02-14")
            self.assertEqual(asked, ["http://x/d4330.pdf"])
            asked, _run = self.run_window("2025-02-15", "2026-12-12")
            self.assertEqual(asked, ["http://x/d4578.pdf"])
            self.assertEqual(self.run_window("2020-02-15", "2026-12-12")[0], [])       # each is read once
        finally:
            uc.pdf_texts = old
        rows = self.conn.execute("SELECT speaker, party, debate, areas FROM uy_speeches ORDER BY date").fetchall()
        self.assertEqual(rows[0][:3], ("Federico Preve Cocco", None, "Muerte digna. (Regulación)"))
        self.assertEqual(rows[1][1], "Frente Amplio")
        self.assertIn(2, json.loads(rows[1][3]))
        self.assertEqual(len(rows), 2)


if __name__ == "__main__":
    unittest.main()
