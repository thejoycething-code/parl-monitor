"""New Brunswick Hansard 2009-2016 from the Legislative Library's PDFs
(src/ingest/prov_nb_library.py, tools/nb_library_hansard.py).

The fixture is the Library's own file for 5 February 2014 (57-4, Daily
Sitting 26), as emailed on 16 November 2026."""

import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db  # noqa: E402
from src.ingest import prov_nb_library as lib  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "prov", "nb_library_2014-02-05c.pdf")


def raw():
    with open(FIX, "rb") as f:
        return f.read()


class NameAndCover(unittest.TestCase):
    def test_the_file_name_gives_sitting_date_and_edition(self):
        self.assertEqual(lib.parse_name("54 2013-06-18c.pdf"), (54, "2013-06-18", "c"))
        self.assertEqual(lib.parse_name("13 2009-12-08 c.pdf"), (13, "2009-12-08", "c"))
        self.assertEqual(lib.parse_name("07 2015-12-10 BL.pdf"), (7, "2015-12-10", "bl"))
        self.assertEqual(lib.parse_name("02 2013-11-06c .pdf"), (2, "2013-11-06", "c"))
        self.assertIsNone(lib.parse_name("notes.pdf"))

    def test_the_session_is_read_through_corels_spacing(self):
        self.assertEqual(lib.session_of("Third Sessio n 57th Assembly"), (57, 3))
        self.assertEqual(lib.session_of("FourthSession56thAssembly"), (56, 4))
        self.assertIsNone(lib.session_of("JOURNAL OF DEBATES"))
        self.assertEqual(lib.session_of(lib.cover(raw())), (57, 4))


class Labels(unittest.TestCase):
    def test_the_raised_letters_of_mme_are_put_back(self):
        self.assertEqual(lib.fix_label("L’hon. M  Dubé me"), "Hon. Ms. Dubé")
        self.assertEqual(lib.fix_label("Hon. M Landryme"), "Hon. Ms. Landry")
        self.assertEqual(lib.fix_label("Mrs. M Alpine-Stiles ac"), "Mrs. MacAlpine-Stiles")
        self.assertEqual(lib.fix_label("Mrs. M Alpine-Stiles"), "Mrs. MacAlpine-Stiles")

    def test_a_lost_title_is_dropped_never_guessed(self):
        self.assertEqual(lib.fix_label("L’hon. M  Dubé"), "Hon. Dubé")

    def test_french_titles_become_the_english_ones_the_resolver_reads(self):
        self.assertEqual(lib.fix_label("L'hon. M. Haché"), "Hon. Mr. Haché")
        self.assertEqual(lib.fix_label("M. Gallant"), "Mr. Gallant")
        self.assertEqual(lib.fix_label("Hon. M. Rousselle"), "Hon. Mr. Rousselle")   # not 'Mlle'
        self.assertEqual(lib.fix_label("Mr. B. LeBlanc"), "Mr. B. LeBlanc")

    def test_narration_after_the_name_is_cut(self):
        self.assertEqual(lib.fix_label("Mr. Northrup read the following"), "Mr. Northrup")
        self.assertEqual(lib.fix_label("M. Gallant donne les explications suivantes"), "Mr. Gallant")

    def test_the_chair_is_left_alone(self):
        for label in ("Le président", "La vice-présidente", "Des voix", "Mr. Vice-Chairman"):
            self.assertEqual(lib.fix_label(label), label)


class Paragraphs(unittest.TestCase):
    def test_a_raised_mme_rejoins_its_line(self):
        # 'M' at y 529, 'me' 5 pt above it (11 March 2015).
        frags = [(3, 90.0, 529.0, "L’hon. M. Doherty, M", 198.0), (3, 198.0, 534.0, "me", 206.0),
                 (3, 211.0, 529.0, "Harris", 241.0)]
        self.assertEqual(lib.paragraphs(frags), ["L’hon. M. Doherty, Mme Harris"])

    def test_a_paragraph_break_is_the_wider_gap(self):
        frags = [(3, 72.0, 600.0, "Mr. Speaker: Order.", 170.0),
                 (3, 72.0, 573.0, "Mr. Fraser: I rise", 160.0), (3, 72.0, 559.0, "today.", 100.0)]
        self.assertEqual(lib.paragraphs(frags), ["Mr. Speaker: Order.", "Mr. Fraser: I rise today."])

    def test_clock_lines_are_dropped(self):
        frags = [(3, 72.0, 600.0, "Mr. Fraser: I rise", 160.0), (3, 72.0, 586.0, "015 13:55", 120.0),
                 (3, 72.0, 572.0, "today.", 100.0)]
        self.assertNotIn("015 13:55", " ".join(lib.paragraphs(frags)))


class Day(unittest.TestCase):
    def test_each_turn_keeps_its_own_language(self):
        turns = lib.parse_pdf(raw())
        self.assertGreater(len(turns), 90)
        first = turns[0]
        self.assertEqual((first["label"], first["language"]), ("Hon. Mr. Alward", "en"))
        self.assertTrue(first["paras"][0].startswith("Mr. Speaker, I have three messages"))
        melanson = next(t for t in turns if t["label"] == "Mr. Melanson")
        self.assertEqual(melanson["language"], "fr")
        self.assertTrue(melanson["paras"][0].startswith("C’est avec beaucoup de tristesse"))
        self.assertGreater(sum(1 for t in turns if t["language"] == "fr"), 15)

    def test_a_minister_named_in_french_resolves_like_the_english(self):
        self.assertIn("Hon. Ms. Blais", {t["label"] for t in lib.parse_pdf(raw())})


class FrenchLedDay(unittest.TestCase):
    def test_a_day_that_opens_in_french_is_read(self):
        # 7 November 2013: the record opens "Jour de séance 03" and the reply
        # to the Throne Speech is narrated in French, with no comma.
        paras = ["Jour de séance 3 le jeudi 7 novembre 2013", "Débat sur le discours du trône M. Gallant. . . .",
                 "Jour de séance 03", "Chambre de l’Assemblée législative le jeudi 7 novembre 2013",
                 "(La séance est ouverte à 13 h 5 sous la présidence de l’hon. D. Graham.", "Prière.)",
                 "Débat sur le discours du trône",
                 "M. Gallant reprend le débat ajourné sur la motion d’adresse en réponse au discours du "
                 "trône, en ces termes : Avant de commencer, je veux remercier les gens de Kent.",
                 "We should always remember that we are here for the people."]
        turns = lib.parse_paragraphs(paras)
        self.assertEqual([t["label"] for t in turns], ["Mr. Gallant"])
        self.assertTrue(turns[0]["paras"][0].startswith("Avant de commencer"))


class Folder(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)

    def test_days_are_keyed_like_the_weekly_and_bad_files_reported(self):
        shutil.copy(FIX, os.path.join(self.dir, "26 2014-02-05c.pdf"))
        with open(os.path.join(self.dir, "27 2014-02-06c.pdf"), "wb") as f:
            f.write(b"not a pdf")
        days = lib.list_days(self.dir)
        good = [d for d in days if d.get("key")]
        bad = [d for d in days if not d.get("key")]
        self.assertEqual([d["key"] for d in good], ["nb-57-4-2014-02-05"])
        self.assertEqual(good[0]["url"], None)
        self.assertEqual(len(bad), 1)
        self.assertTrue(bad[0]["problem"])

    def test_the_tool_stores_nothing_on_a_dry_run(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "nb_library_hansard", os.path.join(ROOT, "tools", "nb_library_hansard.py"))
        tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tool)
        shutil.copy(FIX, os.path.join(self.dir, "26 2014-02-05c.pdf"))
        conn = db.init_db(db.connect(":memory:"))
        lines = []
        _stats, gaps = tool.run(conn, self.dir, dry_run=True, log=lines.append)
        self.assertEqual(gaps, [])
        self.assertIn("sessions 57-4", lines[0])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM prov_speeches").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
