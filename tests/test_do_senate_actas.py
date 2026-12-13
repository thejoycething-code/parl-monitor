"""Dominican Senate votes worked out from the plenary actas
(src/do_senate_actas.py, tools/do_senate_actas.py; 19 November 2026).
Fixtures: five actas from memoriahistorica.senadord.gob.do, pdftotext
-layout text (tests/fixtures/do/senate/, fetched on the Mini by the probe in
docs/do-senate-probe-2026-11-19.md). No network."""
import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, do_store  # noqa: E402
from src import do_senate_actas as sa  # noqa: E402
from tools import do_senate_actas as tool  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "do", "senate")


def acta(stem):
    with open(os.path.join(FIX, stem + ".txt"), encoding="utf-8") as fh:
        return sa.parse(fh.read())


class ParseTest(unittest.TestCase):
    def test_roll_calls_match_their_printed_counts(self):
        for stem in ("2025-07-10-0059", "2025-07-21-0063", "2025-07-22-0064",
                     "2026-07-22-0126", "2026-07-22-0127"):
            a = acta(stem)
            self.assertTrue(sa.complete(a), stem)
        a = acta("2025-07-22-0064")
        self.assertEqual((a["acta"], a["date"]), ("0064", "2025-07-22"))
        self.assertEqual((len(a["opening"]), len(a["late"]), len(a["final"])), (23, 3, 26))
        self.assertIn("Santiago José Zorrilla", a["late"])      # 'Senador ' prefix and time dropped
        self.assertIn("Ricardo De Los Santos Polanco", a["opening"])   # ': presidente' dropped

    def test_page_footer_mid_list_is_skipped(self):
        a = acta("2025-07-21-0063")     # the opening list runs over a page break
        self.assertEqual(len(a["opening"]), 24)
        self.assertIn("Alexis Victoria Yeb", a["opening"])

    def test_vote_boxes(self):
        votes = {v["n"]: v for v in acta("2026-07-22-0127")["votes"]}
        v = votes["002"]
        self.assertEqual((v["iniciativa"], v["yes"], v["present"]), ("01717-2026", 25, 28))
        self.assertTrue(v["result"].startswith("Aprobada en segunda discusión"))
        v = {x["n"]: x for x in acta("2025-07-10-0059")["votes"]}["003"]
        self.assertEqual((v["iniciativa"], v["yes"], v["present"]), ("00437-2025", 23, 23))

    def test_spelling_variants_share_a_key(self):
        self.assertEqual(sa.member_key("Secundino Velásquez Pimentel"), sa.member_key("Secundino Velázquez Pimentel"))
        self.assertEqual(sa.member_key("Johnson Encarnación Díaz"), sa.member_key("Jonhson Encarnación Díaz"))


INCOMPLETE = os.path.join(FIX, "incomplete")


def acta_uuid(prefix):
    name = next(f for f in os.listdir(INCOMPLETE) if f.startswith(prefix))
    with open(os.path.join(INCOMPLETE, name), encoding="utf-8") as fh:
        return sa.parse(fh.read())


class ClerkSlipTest(unittest.TestCase):
    """Parser 2 (25 November 2026): the actas the first run could not trust."""

    def test_wrong_printed_count_is_absorbed_by_the_32_seats(self):
        a = acta_uuid("030285ee")            # 0229, 23 Jul 2024: '(21)' over 20 names
        self.assertEqual((a["opening_count"], len(a["opening"])), (21, 20))
        self.assertTrue(sa.complete(a))
        a = acta_uuid("22585c29")            # 0160, 15 Mar 2023: '(00)' over 11 late arrivals
        self.assertEqual((a["late_count"], len(a["late"])), (0, 11))
        self.assertTrue(sa.complete(a))

    def test_senator_missing_from_every_list_stays_incomplete(self):
        a = acta_uuid("0350e126")
        drop = a["late"][0]
        b = dict(a, late=a["late"][1:], final=[n for n in a["final"] if n != drop],
                 final_absent=[n for n in a["final_absent"] if n != drop],
                 opening_absent=[n for n in a["opening_absent"] if n != drop])
        self.assertTrue(sa.complete(a))
        self.assertFalse(sa.complete(b))

    def test_no_final_roll_is_never_complete(self):
        self.assertFalse(sa.complete(acta_uuid("30bef304")))   # 0127 of 16 Aug 2022: the Bufete election

    def test_2022_vote_boxes(self):
        a = acta_uuid("41138e5b")            # 0104, 24 Mar 2022: 'Votación 001.' and '... está adjunta'
        self.assertEqual(len(a["votes"]), 14)
        self.assertEqual(a["votes"][0]["result"], "Aprobadas")
        self.assertEqual(a["parser"], sa.PARSER_VERSION)


class VoteHeadingTest(unittest.TestCase):
    """The ways the actas print a vote box (11 December 2026): each of these
    was missed, or was given the counts of the vote after it."""

    def votes(self, text):
        return [(v["n"], v["yes"], v["present"]) for v in sa.parse(text)["votes"]]

    def box(self, head, counts="22 votos a favor, 23 senadores presentes para esta votación."):
        return "%s la Iniciativa núm. 00001-2023, Ley tal. %s Aprobada. Votación adjunta al acta.\n" % (head, counts)

    def test_headings(self):
        for head in ("Votación electrónica 004. Sometida a votación", "Votación electrónica.004 Sometida a votación",
                     "Votación electrónica .004 Sometida a votación", "Votación electrónica 004 Sometida a votación",
                     "Votación electrónica 004.Sometida a votación", "Votación electrónica 004. sometida a votación",
                     "Votación electrónica 004 Votación 004. Sometida a votación electrónica"):
            self.assertEqual(self.votes(self.box(head)), [("004", 22, 23)], head)
        self.assertEqual(self.votes(self.box("Votación electrónica 24. Sometida a votación")), [("024", 22, 23)])

    def test_counts(self):
        head = "Votación electrónica 004. Sometida a votación"
        for counts in ("”.22 votos a favor, 23 senadores presentes para esta votación.",
                       "22 votos a favor 23 senadores presentes para esta votación.",
                       "22 votos a favor y 23 senadores presentes para esta votación.",
                       "22 votos a favor, 23. Senadores presentes para esta votación.",
                       "22 votos 23 a favor, senadores presentes para esta votación.",
                       "22 votos a favor, 23 senadores presentes para SENADO REPÚBLICA DOMINICANA Acta núm. 0109, del "
                       "miércoles 29 de abril de 2026, pág. núm. 86 de 135 esta votación."):
            self.assertEqual(self.votes(self.box(head, counts)), [("004", 22, 23)], counts)

    def test_a_vote_never_takes_the_next_one_s_counts(self):
        text = self.box("Votación electrónica 019. Sometida a votación", "Votación anulada.") + \
            self.box("Votación electrónica 020. Sometida a votación", "16 votos a favor, 21 senadores presentes "
                     "para esta votación.")
        self.assertEqual(self.votes(text), [("020", 16, 21)])

    def test_a_vote_that_follows_at_once_is_found(self):
        text = "Votación electrónica 001. Sometida a votación el acta. 9 votos a favor, 9 senadores presentes para " \
            "esta votación. Votación electrónica 002. Sometida a votación el orden. 8 votos a favor, 9 senadores " \
            "presentes para esta votación. Aprobado."
        self.assertEqual(self.votes(text), [("001", 9, 9), ("002", 8, 9)])

    def test_annulled_votes_are_left_out(self):
        for head, counts in (
                ("Votación electrónica anulada 003. Sometida a votación",
                 "00 votos a favor, 00 senadores presentes para esta votación. Anulada."),
                ("Votación electrónica 003. Sometida a votación",
                 "00 votos a favor, 00 senadores presentes para esta votación. Votación anulada."),
                ("Votación electrónica 014. Anulada. Sometida a votación",
                 "18 votos a favor, 18 senadores presentes para esta votación.")):
            self.assertEqual(self.votes(self.box(head, counts)), [], head)


class ResolveTest(unittest.TestCase):
    def test_proven_when_present_is_everyone_in_the_chamber(self):
        r = {v["n"]: v for v in sa.resolve(acta("2026-07-22-0127"))}
        v = r["002"]
        self.assertEqual(v["tier"], "proven")
        self.assertEqual((len(v["voters"]), v["not_yes"]), (28, 3))
        self.assertEqual(v["positions"], {})       # 3 not-yes, unnamed by the acta

    def test_unanimous_proven_vote_names_everyone_yes(self):
        r = [v for v in sa.resolve(acta("2025-07-22-0064")) if v["tier"] == "proven" and v["positions"]]
        self.assertTrue(r)
        self.assertEqual(len(r[0]["positions"]), 26)
        self.assertEqual(set(r[0]["positions"].values()), {"SI"})

    def test_someone_left_is_not_proven(self):
        # 2025 Código Penal first discussion: 23 of 23, but 29 senators were in
        # the chamber at some point; 23 is the final roll: probable only.
        v = {x["n"]: x for x in sa.resolve(acta("2025-07-10-0059"))}["003"]
        self.assertEqual(v["tier"], "probable")
        # second discussion: 28 of 28 of 29: one unknown absentee, nothing named
        v = {x["n"]: x for x in sa.resolve(acta("2025-07-21-0063"))}["117"]
        self.assertIsNone(v["tier"])
        self.assertEqual(v["voters"], [])

    def test_named_dissent_fills_a_proven_vote(self):
        v = {x["n"]: x for x in sa.resolve(acta("2026-07-22-0127"))}["002"]
        fp = ["Omar Leonel Fernández Domínguez", "Félix Ramón Bautista Rosario", "Eduard Alexis Espiritusanto Castillo"]
        pos = sa.apply_named_dissent(v, fp)
        self.assertEqual(len(pos), 28)
        self.assertEqual(sum(p == "SI" for p in pos.values()), 25)
        self.assertEqual(sa.apply_named_dissent(v, fp[:2]), {})                     # count does not fit
        self.assertEqual(sa.apply_named_dissent(v, fp[:2] + ["Nadie Presente"]), {})  # not present


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(db.connect(":memory:"))
        do_store.ensure_schema(self.conn)
        self.today = "2026-11-19"
        # the press and deduction rules on their own: the 22 July vote board
        # (data/do/senate-boards) would outrank them (tests/test_do_senate_boards.py)
        self._boards, tool.BOARDS = tool.BOARDS, os.path.join(ROOT, "tests", "no-such-dir")

    def tearDown(self):
        tool.BOARDS = self._boards

    def store(self, stem, dissent=None):
        return tool.store_acta(self.conn, acta(stem), {"uuid": stem, "name": stem}, self.today,
                               dissent if dissent is not None else {})

    def test_headers_for_every_vote_rows_only_for_proven_known(self):
        votes, proven, rows = self.store("2025-07-22-0064")
        self.assertEqual((votes, proven), (13, 11))
        n = self.conn.execute("SELECT COUNT(*) FROM do_divisions WHERE division_key LIKE 'sen/2025-07-22/64/%'").fetchone()[0]
        self.assertEqual(n, 13)
        labels = {r[0] for r in self.conn.execute("SELECT label FROM do_votes")}
        self.assertEqual(labels, {tool.LABEL_YES})
        self.assertEqual(rows, 26 * 4)          # four unanimous proven votes of 26
        role = self.conn.execute("SELECT DISTINCT role FROM do_members").fetchall()
        self.assertEqual([r[0] for r in role], ["Senador"])

    def test_probable_votes_get_no_positions(self):
        self.store("2025-07-10-0059")
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM do_votes").fetchone()[0], 0)

    def test_named_dissent_from_config(self):
        dissent = tool.load_dissent()
        self.assertIn(("127", "002"), dissent)
        self.store("2026-07-22-0127", dissent)
        rows = self.conn.execute("SELECT position, COUNT(*) FROM do_votes WHERE division_key='sen/2026-07-22/127/002' "
                                 "GROUP BY 1 ORDER BY 1").fetchall()
        self.assertEqual([tuple(r) for r in rows], [("NO", 3), ("SI", 25)])
        no = {r[0] for r in self.conn.execute(
            "SELECT member_key FROM do_votes WHERE division_key='sen/2026-07-22/127/002' AND position='NO'")}
        self.assertIn("sen/omar-leonel-fernandes-domingues", no)

    def test_named_only_stores_just_the_named_on_an_unproven_vote(self):
        a = acta("2026-07-22-0127")
        for v in a["votes"]:
            if v["n"] == "002":
                v["present"], v["yes"] = 27, 25        # no longer equals any roll: not proven
        v = {x["n"]: x for x in sa.resolve(a)}["002"]
        self.assertIsNone(v["tier"])
        row = {"names": ["Omar Leonel Fernández Domínguez", "Félix Ramón Bautista Rosario"],
               "position": "NO", "named_only": True, "date": "2026-07-22"}
        tool.store_acta(self.conn, a, {"uuid": "x", "name": "x"}, self.today, {("127", "002"): row})
        rows = self.conn.execute("SELECT position, label FROM do_votes WHERE division_key='sen/2026-07-22/127/002'").fetchall()
        self.assertEqual([tuple(r) for r in rows], [("NO", tool.LABEL_PRESS_NO)] * 2)
        read, n = self.conn.execute("SELECT positions_read, positions FROM do_divisions "
                                    "WHERE division_key='sen/2026-07-22/127/002'").fetchone()
        self.assertEqual((read, n), (0, 2))

    def test_named_only_that_does_not_fit_is_a_gap(self):
        a = acta("2026-07-22-0127")
        three = ["Omar Leonel Fernández Domínguez", "Félix Ramón Bautista Rosario", "Eduard Alexis Espiritusanto Castillo"]
        for names in (three + ["Ricardo De Los Santos Polanco"], ["Nadie Presente"]):   # too many; not on the roll
            self.conn.execute("DELETE FROM do_votes")
            row = {"names": names, "position": "NO", "named_only": True, "date": "2026-07-22"}
            tool.store_acta(self.conn, a, {"uuid": "x", "name": "x"}, self.today, {("127", "002"): row})
            self.assertEqual(self.conn.execute(
                "SELECT COUNT(*) FROM do_votes WHERE division_key='sen/2026-07-22/127/002'").fetchone()[0], 0)

    def test_named_only_yes_on_a_minority_motion(self):
        a = acta("2026-07-22-0127")
        for v in a["votes"]:
            if v["n"] == "002":
                v["present"], v["yes"] = 27, 2         # a minority motion: 2 of 27
        two = ["Omar Leonel Fernández Domínguez", "Félix Ramón Bautista Rosario"]
        row = {"names": two, "position": "SI", "named_only": True, "date": "2026-07-22"}
        tool.store_acta(self.conn, a, {"uuid": "x", "name": "x"}, self.today, {("127", "002"): row})
        rows = self.conn.execute("SELECT position, label FROM do_votes WHERE division_key='sen/2026-07-22/127/002'").fetchall()
        self.assertEqual([tuple(r) for r in rows], [("SI", tool.LABEL_PRESS_YES)] * 2)
        self.conn.execute("DELETE FROM do_votes")
        row = dict(row, names=two + ["Eduard Alexis Espiritusanto Castillo"])    # more names than yes votes
        tool.store_acta(self.conn, a, {"uuid": "x", "name": "x"}, self.today, {("127", "002"): row})
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM do_votes").fetchone()[0], 0)

    def test_config_row_added_after_the_acta_was_read_is_applied(self):
        self.store("2026-07-22-0127")             # read with no named dissent
        key = "sen/2026-07-22/127/002"
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM do_votes WHERE division_key=?", (key,)).fetchone()[0], 0)
        n = tool.apply_config_rows(self.conn, self.today, tool.load_dissent(), log=lambda *_: None)
        self.assertEqual(n, 1)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM do_votes WHERE division_key=?", (key,)).fetchone()[0], 28)

    def test_config_press_rows_are_named_only(self):
        dissent = tool.load_dissent()
        for key in (("222", "016"), ("68", "013"), ("156", "012"), ("156", "009")):
            self.assertTrue(dissent[key]["named_only"])
            self.assertIn(dissent[key]["position"], ("NO", "SI"))

    def test_same_acta_number_in_two_periods_keeps_both(self):
        a = acta("2026-07-22-0127")
        old = dict(a, date="2022-08-16")         # acta 0127 of the 2020-24 period
        tool.store_acta(self.conn, old, {"uuid": "old", "name": "old"}, self.today, {})
        tool.store_acta(self.conn, a, {"uuid": "new", "name": "new"}, self.today, tool.load_dissent())
        keys = {r[0] for r in self.conn.execute("SELECT division_key FROM do_divisions")}
        self.assertIn("sen/2022-08-16/127/002", keys)
        self.assertIn("sen/2026-07-22/127/002", keys)
        # the named dissent is dated: it applies to the 2026 sitting only
        n = self.conn.execute("SELECT COUNT(*) FROM do_votes WHERE division_key='sen/2022-08-16/127/002'").fetchone()[0]
        self.assertEqual(n, 0)

    def test_old_keys_are_renamed_not_deleted(self):
        self.store("2025-07-22-0064")
        self.conn.execute("UPDATE do_divisions SET division_key='sen/64/001' WHERE division_key='sen/2025-07-22/64/001'")
        self.conn.execute("UPDATE do_votes SET division_key='sen/64/001' WHERE division_key='sen/2025-07-22/64/001'")
        before = self.conn.execute("SELECT COUNT(*) FROM do_votes").fetchone()[0]
        self.assertEqual(tool.migrate_keys(self.conn, log=lambda *_: None), 1)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM do_votes").fetchone()[0], before)
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(*) FROM do_divisions WHERE division_key LIKE 'sen/64/%'").fetchone()[0], 0)

    def test_reresolve_from_stored_parse_keeps_rows(self):
        self.store("2025-07-22-0064")
        before = self.conn.execute("SELECT COUNT(*) FROM do_votes").fetchone()[0]
        tool.reresolve(self.conn, self.today, log=lambda *_: None)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM do_votes").fetchone()[0], before)


class NameVariantTest(unittest.TestCase):
    """13 December 2026: one senator, two spellings in one acta (0046 of 2025,
    0097 and 0109 of 2026) made more than 32 names, so nothing was proven."""

    def test_every_alias_lands_on_a_key_of_its_own(self):
        for old, new in sa.ALIASES.items():
            self.assertEqual(sa.member_key(old), new)
            self.assertNotIn(new, sa.ALIASES)
        self.assertEqual(sa.member_key("Milciades AneudyOrtiz Sajiun"), sa.member_key("Milcíades Aneudi Ortíz Sajiun"))
        self.assertEqual(sa.member_key("Moisés Ayala P érez"), sa.member_key("Moisés Ayala Pérez"))

    def test_a_page_heading_is_no_senator(self):
        self.assertEqual(sa._names("Antonio Manuel Taveras Guzmán\n   SENADO\n  REPÚBLICA DOMINICANA\nAlexis Victoria Yeb"),
                         ["Antonio Manuel Taveras Guzmán", "Alexis Victoria Yeb"])


class OldFormTest(unittest.TestCase):
    """The actas of August 2020 to early 2022, set in capitals (read since
    13 December 2026)."""

    @staticmethod
    def text(*path):
        with open(os.path.join(ROOT, "tests", "fixtures", "do", "senate", *path), encoding="utf-8") as fh:
            return fh.read()

    def test_a_whole_acta(self):
        a = sa.parse(self.text("old", "acta-0028-2021-01-19.txt"))
        self.assertEqual((a["acta"], a["date"], a["old_form"]), ("28", "2021-01-19", True))
        self.assertEqual((a["opening_count"], len(a["opening"]), a["final_count"], len(a["final"])), (29, 29, 29, 29))
        self.assertIn("Rafael Eduardo Estrella Virella", a["final"])
        self.assertTrue(sa.complete(a))
        self.assertEqual([v["n"] for v in a["votes"]], ["001", "002"])

    def test_acta_0026_rolls_late_arrivals_and_votes(self):
        a = sa.parse(self.text("sheets", "misfiled-0096-holds-2021-acta-026.txt"))
        self.assertEqual((a["acta"], a["date"]), ("26", "2021-01-07"))
        self.assertEqual((len(a["opening"]), len(a["late"]), len(a["final"])),
                         (a["opening_count"], a["late_count"] or 0, a["final_count"]))
        self.assertTrue(a["votes"])
        self.assertTrue(all(0 < v["yes"] <= v["present"] <= 32 for v in a["votes"]))

    HEAD = "ACTA {0} 057, DEL MARTES 06 DE JULIO DE 2021, PÁGINA NO. 2 DE 80\n"

    def form(self, body, head="NÚM."):
        return sa.parse(self.HEAD.format(head) + body)

    def test_both_headings_are_read(self):
        for head in ("NO.", "NÚM.", "NO"):
            self.assertEqual(self.form("", head)["date"], "2021-07-06")

    def test_one_vote_on_several_initiatives_is_one_vote(self):
        box = ("Votación 013 “Sometida a votación la iniciativa {0}, resolución. 22 VOTOS A FAVOR, 24 SENADORES "
               "PRESENTES PARA ESTA VOTACIÓN. APROBADO EN ÚNICA LECTURA.”\n")
        v = self.form(box.format("01408-2013") + box.format("01680-2013"))["votes"]
        self.assertEqual([(x["n"], x["yes"], x["present"]) for x in v], [("013", 22, 24)])
        self.assertIn("01680-2013", v[0]["motion"])

    def test_a_number_used_for_two_votes_keeps_both(self):
        a = self.form("Votación 024 “Sometida a votación la Iniciativa 00449-2020. 27 VOTOS A FAVOR, 30 SENADORES "
                      "PRESENTES PARA ESTA VOTACIÓN. APROBADO.”\nVotación 024 “Sometida a votación la Iniciativa "
                      "00703-2021. 28 VOTOS A FAVOR, 30 SENADORES PRESENTES PARA ESTA VOTACIÓN. APROBADO.”\n")
        self.assertEqual([(x["n"], x["yes"]) for x in sa.resolve(a)], [("024a", 27), ("024", 28)])
        # an acta stored before numbers were told apart gains the missing vote
        conn = db.init_db(db.connect(":memory:"))
        do_store.ensure_schema(conn)
        tool.store_acta(conn, a, {"uuid": "u", "name": "n", "date": "2021-07-06"}, "2026-12-13", {})
        conn.execute("DELETE FROM do_divisions WHERE division_key='sen/2021-07-06/57/024a'")
        self.assertEqual(tool.split_repeats(conn, "2026-12-13", {}, log=lambda *_: None), 1)
        self.assertEqual(tool.split_repeats(conn, "2026-12-13", {}, log=lambda *_: None), 0)
        self.assertEqual(conn.execute("SELECT yes FROM do_divisions WHERE number='024a'").fetchone()[0], 27)

    def test_absentees_listed_as_present_come_off_when_the_count_says_so(self):
        roll = ("\n 1.1) PRIMER PASE DE LISTA\n\nSENADORES PRESENTES: (02)\n\nALEXIS VICTORIA YEB : PRESIDENTE\n"
                "LENIN VALDEZ LÓPEZ\n\n 11. PASE DE LISTA FINAL\n\nSENADORES PRESENTES: ({0})\n\nALEXIS VICTORIA YEB\n"
                "LENIN VALDEZ LÓPEZ\nVIRGILIO CEDANO CEDANO\n\nSENADORES AUSENTES CON EXCUSA LEGÍTIMA: (01)\n\n"
                "VIRGILIO CEDANO CEDANO\n\n12. CIERRE DE LA SESIÓN\n")
        a = self.form(roll.format("02"))
        self.assertEqual(a["final"], ["Alexis Victoria Yeb", "Lenin Valdez López"])
        self.assertTrue(sa.complete(a))
        self.assertFalse(sa.complete(self.form(roll.format("03"))))      # the acta contradicts itself


class MisfiledTest(unittest.TestCase):
    """Archive item 0096 of 18 December 2025 holds acta 0026 of 7 January 2021."""

    def setUp(self):
        self.conn = db.init_db(db.connect(":memory:"))
        do_store.ensure_schema(self.conn)
        self.kept = tool.pdftotext, tool.pdf_info
        tool.pdftotext = lambda raw: OldFormTest.text("sheets", "misfiled-0096-holds-2021-acta-026.txt")
        tool.pdf_info = lambda client, uuid: ("https://x/" + uuid, "md5")

    def tearDown(self):
        tool.pdftotext, tool.pdf_info = self.kept

    def read(self, name, date):
        client = type("C", (), {"get_bytes": lambda *a, **k: b""})()
        return tool.read_item(self.conn, client, {"uuid": "u", "name": name, "date": date, "last_modified": "t"},
                              "2026-12-13", {}, lambda text: self.fail("no DM: " + text), log=lambda *_: None)

    def test_another_sittings_file_is_a_gap_and_stores_no_vote(self):
        self.assertEqual(self.read("Acta núm. 0096 de la sesión ordinaria", "2025-12-18"), (0, 0, 0))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM do_divisions").fetchone()[0], 0)
        gaps = [r[0] for r in self.conn.execute("SELECT detail FROM gaps")]
        self.assertEqual(len(gaps), 1)
        self.assertIn("the archive's file is acta 0026 del 2021-01-07", gaps[0])
        parsed = json.loads(self.conn.execute("SELECT parsed FROM do_senate_actas WHERE item_uuid='u'").fetchone()[0])
        self.assertEqual(parsed["parser"], sa.PARSER_VERSION)           # not downloaded again every week

    def test_its_own_item_is_stored(self):
        self.assertGreater(self.read("Acta núm. 0026 de la sesión ordinaria", "2021-01-07")[0], 0)
        n = self.conn.execute("SELECT COUNT(*) FROM do_divisions WHERE division_key LIKE 'sen/2021-01-07/26/%'")
        self.assertGreater(n.fetchone()[0], 0)

    def test_a_wrong_date_on_the_right_acta_is_only_a_label(self):
        a = {"acta": "42", "date": "2021-04-27"}
        self.assertIsNone(tool.misfiled({"name": "Acta núm. 0042 de la sesión", "date": "2021-03-27"}, a))

    def test_rows_under_another_spelling_move_to_the_one_key(self):
        old, new = next(iter(sa.ALIASES.items()))
        key = lambda k: "sen/" + k.replace(" ", "-")
        self.conn.execute("INSERT INTO do_votes (division_key, member_key, position) VALUES ('sen/2025-01-07/29/001', ?, 'SI')",
                          (key(old),))
        tool.migrate_keys(self.conn, log=lambda *_: None)
        self.assertEqual([r[0] for r in self.conn.execute("SELECT member_key FROM do_votes")], [key(new)])


if __name__ == "__main__":
    unittest.main()
