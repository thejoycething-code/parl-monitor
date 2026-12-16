"""New Brunswick Hansard 2009-2016 from the Legislative Library's PDFs
(src/ingest/prov_nb_library.py, tools/nb_library_hansard.py).

The fixture is the Library's own file for 5 February 2014 (57-4, Daily
Sitting 26), as emailed on 16 November 2026."""

import os
import shutil
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, prov_store as ps  # noqa: E402
from src.ingest import prov_nb_library as lib  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "prov", "nb_library_2014-02-05c.pdf")


def _tool():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "nb_library_hansard", os.path.join(ROOT, "tools", "nb_library_hansard.py"))
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    return tool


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


def _rows(page, n, draw):
    return [f for i in range(n) for f in draw(page, 680.0 - 14 * i)]


class Columns(unittest.TestCase):
    """24 March, 1 and 17 November 2017: one column, which Word draws in
    pieces that start past the middle of the page."""

    @staticmethod
    def pieces(page, y):
        return [(page, 72.0, y, "When I was Minister, I sat in the front of the", 303.9),
                (page, 306.9, y, "room.", 331.0), (page, 334.0, y, "Now, I sit", 400.0),
                (page, 403.0, y, "at the back", 470.0)]

    @staticmethod
    def pair(page, y):
        return [(page, 72.0, y, "The House met at one", 290.0), (page, 324.0, y, "La séance est ouverte", 540.0)]

    def test_one_column_drawn_in_pieces_is_not_cut_in_half(self):
        frags = _rows(0, 20, self.pieces)
        self.assertFalse(lib.two_column(frags))
        self.assertEqual(lib.two_column_pages(frags), set())
        self.assertTrue(lib.paragraphs(frags)[0].startswith(
            "When I was Minister, I sat in the front of the room. Now, I sit at the back When I was"))

    def test_two_columns_are_still_told_apart(self):
        frags = _rows(0, 20, self.pair) + _rows(1, 20, self.pieces)
        self.assertEqual(lib.two_column_pages(frags), {0})
        self.assertTrue(lib.two_column(_rows(0, 20, self.pair)))


class MaryWilson(unittest.TestCase):
    class Roster:
        def __init__(self, known):
            self.known = known

        def resolve(self, raw, date, legislature=None, document=None):
            return (self.known.get(raw), "initial" if raw in self.known else "unknown on " + date)

    def test_an_english_m_is_an_initial_before_it_is_monsieur(self):
        turns = lib.parse_paragraphs(["(The House met at 1 p.m.)", "Hon. M. Wilson: Thank you, Mr. Speaker.",
                                      "L’hon. M. Higgs : Merci, monsieur le président."])
        self.assertEqual([t["label"] for t in turns], ["Hon. M. Wilson", "Hon. Mr. Higgs"])
        r = lib.InitialM(self.Roster({"Hon. M. Wilson": "mary-wilson"}))
        self.assertEqual(r.resolve("Hon. M. Wilson", "2019-03-26")[0], "mary-wilson")

    def test_nobody_with_that_initial_means_monsieur(self):
        r = lib.InitialM(self.Roster({"Hon. Mr. Williams": "a-williams"}))
        self.assertEqual(r.resolve("Hon. M. Williams", "2011-05-10")[0], "a-williams")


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
        tool = _tool()
        shutil.copy(FIX, os.path.join(self.dir, "26 2014-02-05c.pdf"))
        conn = db.init_db(db.connect(":memory:"))
        lines = []
        _stats, gaps = tool.run(conn, self.dir, dry_run=True, log=lines.append)
        self.assertEqual(gaps, [])
        self.assertIn("sessions 57-4", lines[0])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM prov_speeches").fetchone()[0], 0)


class Parties(unittest.TestCase):
    """8 and 9 February 2018: votes stored with no party, for want of a
    Hansard online; the Library's copy prints the list of members."""

    LIST = ("LIST OF MEMBERS BY CONSTITUENCY\nFourth Session of the 5{0}th Legislative Assembly, 2017-2018\n"
            "Albert (PC) Brian Keirstead\n(PC) Progressive Conservative Party of New Brunswick\n")

    def votes(self, legislature):
        tool = _tool()
        conn = db.init_db(db.connect(":memory:"))
        from src import prov_store as ps
        ps.ensure_schema(conn)
        day = "2018-02-08"
        conn.execute("INSERT INTO prov_members (prov, member_key, name, surname) VALUES ('nb','brian-keirstead',"
                     "'Brian Keirstead','Keirstead')")
        ps.extend_term(conn, "nb", "brian-keirstead", legislature, None, "Albert", day, "journal", party_dated=False)
        conn.execute("INSERT INTO prov_divisions (division_key, prov, legislature, session, date, kind) "
                     "VALUES ('d1','nb',?,4,?,'recorded')", (legislature, day))
        conn.execute("INSERT INTO prov_votes (division_key, position, ordinal, raw_label, member_key) "
                     "VALUES ('d1','Yea',1,'Mr. Keirstead','brian-keirstead')")
        path = os.path.join(tempfile.mkdtemp(), "x.pdf")
        self.addCleanup(shutil.rmtree, os.path.dirname(path))
        open(path, "wb").close()

        class Ctx:
            gaps = []

            def gap(self, text):
                self.gaps.append(text)
        ctx = Ctx()
        ctx.conn = conn
        from unittest import mock
        with mock.patch.object(tool, "pdf_text", lambda raw, pages=None: self.LIST.format(legislature - 50)):
            read = tool.read_parties(ctx, [{"date": day, "legislature": legislature, "session": 4, "path": path}],
                                     log=lambda *_: None)
        self.assertEqual(ctx.gaps, [])
        return read, conn.execute("SELECT party_at_vote FROM prov_votes").fetchone()[0]

    def test_the_list_gives_the_votes_their_party(self):
        read, party = self.votes(58)
        self.assertEqual((read, party), (1, "Progressive Conservative Party of New Brunswick"))



class RecordedVotes(unittest.TestCase):
    TEXT = """(Mr. Speaker, having called for the ringing of the division bells, put the question on Motion 26,
and the motion was carried on a vote of 3 Yeas and 2 Nays, recorded as follows:

Yeas—Hon. Mr. Boudreau, Hon. Ms.
Rogers, Mr. LePage.

=====PAGE 50=====
50 2015 March 26 mars

Nays—Mr. Jody Carr, Mrs. Dubé.)

Recorded Vote—Motion for Third Reading of Bill 9 Carried

(Mr. Speaker put the question on the motion for third reading of Bill 9, An Act to Amend the Oil
and Natural Gas Act, and the motion was carried on a vote of 3 Yeas to 1 Nays, recorded as
follows:

Yeas—Hon. Mr. Boudreau, Mr. LePage Mr. Coon.

Nays—Mr. Holder.)
"""

    def test_votes_names_bill_and_stage(self):
        a, b = lib.parse_votes(self.TEXT)
        self.assertEqual((a["motion"], a["stage"], a["bill_number"], a["result"]), ("26", "Motion", None, "carried"))
        self.assertEqual(a["yea_labels"], ["Hon. Mr. Boudreau", "Hon. Ms. Rogers", "Mr. LePage"])
        self.assertEqual(a["nay_labels"], ["Mr. Jody Carr", "Mrs. Dubé"])
        self.assertEqual((b["bill_number"], b["stage"], b["vote_on"], b["seq"]), ("9", "Third Reading", "motion", 2))
        self.assertEqual(b["yea_labels"], ["Hon. Mr. Boudreau", "Mr. LePage", "Mr. Coon"])   # a comma the page lost
        self.assertEqual((b["yeas"], b["nays"]), (3, 1))

    def test_a_day_with_a_journal_is_left_alone(self):
        from tools import nb_library_hansard as tool
        conn = sqlite3.connect(":memory:")
        ps.ensure_schema(conn)
        ps.store_sitting(conn, "nb", "nb-58-1-2015-03-24", "2015-03-24", "https://x/j.pdf")
        ctx = type("Ctx", (), {"conn": conn, "gap": lambda self, t: self.fail(t)})()
        day = {"date": "2015-03-24", "legislature": 58, "session": 1, "path": "/nowhere.pdf"}
        self.assertEqual(tool.read_votes(ctx, [day]), (0, 0))


class OldMemberList(unittest.TestCase):
    """2009 to 2014: the list is drawn a column at a time, in Corel's spaced
    type, so only the place on the page pairs a name with its party."""

    @staticmethod
    def page():
        row = lambda y, riding, code, name: [(6, 108.0, y, riding, 200.0), (6, 302.0, y, code, 320.0),  # noqa: E731
                                             (6, 410.0, y, name, 500.0)]
        rows = [row(624.0, "Dalhousi e-Rest igouche E ast", "(L)", "Hon. D onald A rseneault"),
                row(615.0, "M onct on W est", "(L)", "L. Joan M Alpine- Stiles"),
                row(606.0, "Fun dy-River  V alley", "(IND)", "Dr. Jim  P arrott"),
                row(597.0, "M onct on N orth", "(PC )", "Ho n. M arie-Claude Bl ais, Q. C.")]
        head = [(6, 210.0, 711.0, "LIST OF M EMBE RS  BY CONS TITUE NCY", 400.0),
                (6, 206.0, 690.0, "Third S ession of t he 57t h L egi slative A ssem bly, 2012- 2013", 400.0)]
        vacant = [(6, 108.0, 588.0, "Kent", 130.0)]
        # column by column, as drawn
        return head + [r[i] for i in range(3) for r in rows] + vacant

    MEMBERS = {"donald-arseneault": ("Donald", "Arseneault"), "joan": ("Joan", "MacAlpine-Stiles"),
               "jim-parrott": ("Jim", "Parrott"), "marie-claude-blais": ("Marie-Claude", "Blais"),
               "claude-landry": ("Claude", "Landry"), "denis-landry": ("Denis", "Landry")}

    def test_names_and_parties_are_paired_by_their_line(self):
        session, rows = lib.member_list(self.page())
        self.assertEqual(session, (57, 3))
        self.assertEqual([c for c, _n in rows], ["L", "L", "IND", "PC"])
        found, problems = lib.match_members(rows, self.MEMBERS)
        self.assertEqual(problems, [])
        self.assertEqual({k: p.split()[0] for k, p in found.items()},
                         {"donald-arseneault": "Liberal", "joan": "Liberal", "jim-parrott": "Independent",
                          "marie-claude-blais": "Progressive"})

    def test_two_of_a_surname_are_told_apart_or_left(self):
        found, _ = lib.match_members([("PC", "Dr. C laude Lan dry"), ("L", "Denis Lan dry")], self.MEMBERS)
        self.assertEqual({k: p.split()[0] for k, p in found.items()},
                         {"claude-landry": "Progressive", "denis-landry": "Liberal"})
        found, problems = lib.match_members([("L", "Lan dry")], self.MEMBERS)
        self.assertEqual((found, len(problems)), ({}, 1))


if __name__ == "__main__":
    unittest.main()
