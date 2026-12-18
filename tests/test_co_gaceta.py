"""Colombia's Senate roll calls from the Gaceta del Congreso (tools/co_gaceta.py).

No network. The fixtures under tests/fixtures/co/gaceta are REAL: pypdf's
plain extract_text() of issues downloaded from redjurista.com on 13 November
2026, one '=== page N ===' line before each page, nothing edited.

  gc_0769_2026.txt  Senate plenary Acta 74, sitting of 3 June 2025 (all 96 pages)
  gc_0815_2026.txt  Senate plenary Acta 48, 7 April 2026 (pages 1 and 44-47)
  gc_0366_2026.txt  Cámara plenary Acta 297, 16 December 2025 (pages 1, 36-40)
  gc_0309_2026.txt  Cámara plenary Acta 292 (page 1)
  gc_0337_2026.txt  joint Comisiones Segundas (page 1)
  gc_0307 / 0334 / 0316  a ponencia, a committee text, a Comisión Quinta acta (page 1)
  gc_0776 / 0778 / 0782  Senate Actas 46 (24 March 2026), 75 (4 June 2025), 55 (18 March
                         2025): page 1 and the pages around each "Votación nominal"
"""

import importlib.util
import json
import os
import re
import tempfile
import gzip
import sys
import unittest
from types import SimpleNamespace
import urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, drain  # noqa: E402
from src.http import FetchError  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "co", "gaceta")


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


g = _load("co_gaceta")
TODAY = "2026-11-13"


def fixture(number):
    with open(os.path.join(FIX, "gc_{0:04d}_2026.txt".format(number)), encoding="utf-8") as fh:
        return fh.read()


def page1(number):
    return re.split(r"=== page \d+ ===", fixture(number))[1]


def store():
    return db.init_db(db.connect(":memory:"))


class ClassifyTests(unittest.TestCase):
    def test_every_fixture(self):
        want = {769: "senado_acta", 815: "senado_acta", 366: "camara_acta", 309: "camara_acta",
                337: "other", 307: "other", 334: "other",
                316: "comision_acta"}             # Comisión Quinta, acta 23 of 2026 (18 December 2026)
        for number, kind in want.items():
            self.assertEqual(g.classify(page1(number)), kind, number)

    def test_sitting_dates(self):
        self.assertIn((74, "2025-06-03"), [(a, d) for _, a, d in g.actas_in(fixture(769))])
        self.assertIn((48, "2026-04-07"), [(a, d) for _, a, d in g.actas_in(fixture(815))])


class VoteTests(unittest.TestCase):
    def test_acta_74_every_vote(self):
        divisions, notes = g.divisions_of(fixture(769), 2026, 769)
        self.assertEqual(notes, [])
        counts = [(sum(p == "yes" for p in d["votes"].values()),
                   sum(p == "no" for p in d["votes"].values())) for d in divisions]
        self.assertEqual(counts, [(70, 0), (74, 0), (3, 63), (4, 65), (2, 64), (2, 64),
                                  (84, 0), (82, 0), (67, 0), (65, 0)])
        self.assertTrue(all(d["date"] == "2025-06-03" for d in divisions))
        self.assertEqual(divisions[0]["bill_key"], "senado/2023/128")
        self.assertEqual(divisions[0]["other_key"], "camara/2024/217")
        self.assertEqual(divisions[2]["bill_key"], "senado/2025/AL27")
        self.assertEqual(divisions[0]["source"], "gaceta/2026/0769")
        self.assertEqual(len({d["division_key"] for d in divisions}), 10)

    def test_both_sides_printed_as_two_blocks_are_one_vote(self):
        divisions, _ = g.divisions_of(fixture(769), 2026, 769)
        imp = divisions[2]
        self.assertEqual(imp["votes"]["senado/avella esquivel aida yolanda"], "yes")
        self.assertEqual(imp["votes"]["senado/agudelo garcia ana paola"], "no")

    def test_one_name_short_is_trusted_with_an_asterisk(self):
        """The omission vote on Acto Legislativo 27: total 83, 82 names."""
        divisions, _ = g.divisions_of(fixture(769), 2026, 769)
        partial = [d for d in divisions if d["tally_note"]]
        self.assertEqual(len(partial), 1)
        self.assertTrue(partial[0]["tally_note"].startswith("*"))
        self.assertEqual(len(partial[0]["votes"]), 82)

    def test_names_are_repaired_and_furniture_dropped(self):
        divisions, _ = g.divisions_of(fixture(769), 2026, 769)
        members = set().union(*(d["votes"] for d in divisions))
        self.assertIn("senado/peralta epieyu martha isabel", members)
        self.assertFalse(any(re.search(r"\d|gaceta|pagina", m) for m in members))

    def test_acta_48(self):
        divisions, notes = g.divisions_of(fixture(815), 2026, 815)
        self.assertEqual((len(divisions), notes), (1, []))
        self.assertEqual(len(divisions[0]["votes"]), 57)
        self.assertEqual(divisions[0]["bill_key"], "senado/2024/367")
        self.assertEqual(divisions[0]["other_key"], "camara/2024/92")

    def test_actas_46_75_55(self):
        """Totals without a colon (Acta 55), 'Honorables Senadores' again
        before the No list, a page break inside the repeated heading, one
        senator printed twice on a side (Acta 75), one on both sides (Acta 55:
        28 and 40 read out, stored without that senator)."""
        want = {776: [(6, 58, True), (5, 62, False), (63, 0, False), (55, 0, False)],
                778: [(1, 56, False), (1, 54, True)],
                782: [(27, 39, True), (3, 73, False), (4, 64, False), (27, 31, False), (48, 6, False)]}
        for number, rows in want.items():
            divisions, notes = g.divisions_of(fixture(number), 2026, number)
            got = [(sum(p == "yes" for p in d["votes"].values()),
                    sum(p == "no" for p in d["votes"].values()), bool(d["tally_note"]))
                   for d in divisions]
            self.assertEqual(got, rows, number)
            self.assertEqual(notes, [], number)

    def test_names_against_totals(self):
        v = {"yes": ["A B", "C D"], "no": [], "said_yes": 2, "said_no": None}
        self.assertEqual(g.tally(v), "ok")
        self.assertEqual(g.tally(dict(v, said_yes=3)), "partial")
        self.assertIsNone(g.tally(dict(v, said_yes=4)))                  # two short
        self.assertIsNone(g.tally(dict(v, said_yes=1)))                  # one too many
        self.assertIsNone(g.tally(dict(v, said_no=1, said_yes=3)))       # one short on each side
        self.assertIsNone(g.tally(dict(v, no=["A B"], said_no=1)))       # on both sides
        self.assertEqual(g.tally(dict(v, yes=["A B", "C D", "C D"], said_yes=3)), "partial")  # printed twice
        self.assertIsNone(g.tally(dict(v, said_yes=None)))               # names, no total

    def test_disagreement_is_a_note_and_not_stored(self):
        text = fixture(815).replace("Por el Sí: 57", "Por el Sí: 60")
        divisions, notes = g.divisions_of(text, 2026, 815)
        self.assertEqual(divisions, [])
        self.assertEqual(len(notes), 1)
        self.assertIn("57/0 against totals 60/None", notes[0])

    def test_a_senator_on_both_sides_is_unknown_and_named(self):
        both = next(d for d in g.divisions_of(fixture(782), 2026, 782)[0] if "both" in (d["tally_note"] or ""))
        self.assertNotIn("senado/moreno hurtado gustavo adolfo", both["votes"])
        self.assertIn("Moreno Hurtado Gustavo Adolfo under both", both["tally_note"])
        self.assertIn("28 Sí, 40 No", both["tally_note"])

    def test_a_question_put_twice_is_two_votes(self):
        once = g.divisions_of(fixture(782), 2026, 782)[0]
        twice = g.divisions_of(fixture(782) + "\n" + fixture(782), 2026, 782)[0]
        self.assertEqual(len({d["division_key"] for d in twice}), 2 * len(once))
        self.assertEqual([d["division_key"] for d in twice[len(once):]], [d["division_key"] for d in once])
        self.assertTrue(all(d["question"].endswith("(votación repetida después)") for d in twice[:len(once)]))

    def test_both_sides_only_when_it_is_the_only_fault(self):
        yes = ["S{0} T A".format(i) for i in range(20)]
        v = {"yes": yes, "no": [yes[0], "X Y Z"], "said_yes": 20, "said_no": 2}
        self.assertEqual(g.on_both_sides(v), [yes[0]])
        self.assertEqual(g.on_both_sides(dict(v, said_no=3)), [])             # and a name short
        self.assertEqual(g.on_both_sides(dict(v, no=yes[:9], said_no=9)), [])   # two lists run together
        accents = dict(v, yes=yes[1:] + ["Gómez Amín Mauricio"], no=["X Y Z", "Gomez Amín Mauricio"])
        self.assertIsNone(g.tally(accents))
        self.assertEqual(g.on_both_sides(accents), ["Gómez Amín Mauricio"])


class StoreTests(unittest.TestCase):
    def _september_2024(self, conn):
        text = fixture(815).replace("de abril de 2026", "de septiembre de 2024").replace("martes 7", "martes 24")
        g.store_text(conn, text, 2026, 815, TODAY, log=lambda *_: None)
        return conn.execute("SELECT COUNT(*) FROM co_divisions WHERE source LIKE 'gaceta/%'").fetchone()[0]

    def test_a_vote_the_open_data_holds_is_not_stored_twice(self):
        for bill, yes, no, stored in (("senado/2024/367", 58, 0, 0),    # the same vote, one more counted
                                      ("senado/2024/367", 8, 49, 1),    # another vote on the bill
                                      ("senado/2023/1", 57, 0, 1)):     # another bill that day
            conn = store()
            conn.execute("INSERT INTO co_divisions (division_key, chamber, date, question, bill_key, yes, no, "
                         "source, first_seen, last_seen) VALUES ('d', 'senado', '2024-09-24', 'q', ?, ?, ?, "
                         "'datos.gov.co/ucmr-52df', ?, ?)", (bill, yes, no, TODAY, TODAY))
            self.assertEqual(self._september_2024(conn), stored, (bill, yes, no))
            note = conn.execute("SELECT note FROM co_gacetas").fetchone()[0]
            self.assertTrue(note.startswith(g.NOTE_MARK))         # not re-read for ever
            self.assertEqual("holds already" in note, not stored)

    def test_a_day_the_open_data_lacks_is_stored(self):
        self.assertEqual(self._september_2024(store()), 1)

    def test_read_again_a_senator_keeps_the_key_of_the_first_reading(self):
        conn = store()
        key, date = "senado-2026-04-07-x", "2026-04-07"
        def put(name):
            mk = "senado/" + name
            g.store_divisions(conn, [{"division_key": key, "date": date, "question": "q", "bill_key": None,
                                      "other_key": None, "votes": {mk: "yes"}, "names": {mk: name},
                                      "source": "gaceta/2026/0001", "tally_note": None}], TODAY)
        put("quiroga carrillo jahel")
        for other in ("senado/quiroga carrillo jael",):      # a later sitting brought the other spelling
            conn.execute("INSERT INTO co_members (member_key, chamber, name, first_seen, last_seen) "
                         "VALUES (?, 'senado', 'x', ?, ?)", (other, TODAY, TODAY))
        put("quiroga carrillo jael")
        self.assertEqual([r[0] for r in conn.execute("SELECT member_key FROM co_votes")],
                         ["senado/quiroga carrillo jahel"])

    def test_store_and_read_again(self):
        conn = store()
        g.store_text(conn, fixture(769), 2026, 769, TODAY, log=lambda *_: None)
        g.store_text(conn, fixture(769), 2026, 769, TODAY, log=lambda *_: None)   # idempotent
        n = conn.execute("SELECT COUNT(*), SUM(yes), SUM(no) FROM co_divisions "
                         "WHERE source='gaceta/2026/0769'").fetchone()
        self.assertEqual(tuple(n), (10, 70 + 74 + 3 + 4 + 2 + 2 + 84 + 82 + 67 + 65, 63 + 65 + 64 + 64))
        votes = conn.execute("SELECT COUNT(*) FROM co_votes").fetchone()[0]
        self.assertEqual(votes, 70 + 74 + 66 + 69 + 66 + 66 + 84 + 82 + 67 + 65)
        row = conn.execute("SELECT kind, divisions, stored, read_at FROM co_gacetas").fetchone()
        self.assertEqual(tuple(row), ("senado_acta", 10, 10, TODAY))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM co_divisions WHERE tally_note LIKE '*%'")
                         .fetchone()[0], 1)
        # 97 spellings, 92 senators: 'Nestrada Cordero' is 'Estrada Cordero', and so on
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM co_members WHERE source='gaceta/2026/0769'")
                         .fetchone()[0], 92)


class NameTests(unittest.TestCase):
    STORED = ["senado/2do vicepresidente barrera rodriguez josue alirio",
              "senado/fortich sanchez laura ester", "senado/blel scaf nadya georgette",
              "senado/perez giraldo claudia maria", "senado/diaz plata edwing fabian",
              "senado/vega perez alejandro alberto",
              "senado/gomez lopez ana maria", "senado/gomez lopez andrea"]

    def senators(self):
        conn = store()
        conn.executemany("INSERT INTO co_members (member_key, chamber, name) VALUES (?, 'senado', '')",
                         [(k,) for k in self.STORED])
        return g.Senators(conn)

    def test_the_spellings_measured_on_the_mini(self):
        s = self.senators()
        for printed, stored in (
                ("barrera rodriguez josue alirio", "2do vicepresidente barrera rodriguez josue alirio"),
                ("fortich sanchez laura esther", "fortich sanchez laura ester"),
                ("blel scaff nadia georgette", "blel scaf nadya georgette"),
                ("perez giraldo claudia", "perez giraldo claudia maria"),
                ("diaz plata edwin fabian", "diaz plata edwing fabian"),
                ("vaga perez alejandro alberto", "vega perez alejandro alberto")):
            self.assertEqual(s.resolve("senado/" + printed), "senado/" + stored, printed)

    def test_no_guessing(self):
        s = self.senators()
        # two stored senators fit 'Gómez López A...': a key of its own
        self.assertEqual(s.resolve("senado/gomez lopez a"), "senado/gomez lopez a")
        self.assertEqual(s.resolve("senado/bitar castilla liliana esther"),
                         "senado/bitar castilla liliana esther")
        self.assertEqual(s.resolve("senado/perez giraldo carlos"), "senado/perez giraldo carlos")


class ListTests(unittest.TestCase):
    def test_what_a_page_puts_inside_a_list(self):
        text = ("Por el Sí:\n 6\nPor el No:\n 1\nT\nOTAL:\n 7 votos.\nV\notación nominal a la proposición eliminando\nel artículo 9º\n"
                "Honorables Senadores\nPor el Sí\nBarrera Rodr íguez Josué Alirio\n10.XII.2024\nFlórez Schneider Gloria Iné s\n"
                "Gൺർൾඍൺ ൽൾඅ 1125 Miércoles, 2 de julio de 2025 Página 43\nPeralta Epiey ú Martha Isabel\nANEXO No. 27\n"
                "Amín Saleme Fabio\nCastro José de la Espriella\nEstrada Cordero Julio C ésar\n"
                "Votación nominal a la proposición eliminando\nel artículo 9º\nHonorables Senadores\nPor el No\nBlel Scaff Nadia\n28.V .2025\n"
                "En consecuencia, ha sido aprobada.\n")
        votes = g.votes_in(text)
        self.assertEqual([(v["yes"], v["no"], v["said_yes"], v["said_no"]) for v in votes], [(
            ["Barrera Rodríguez Josué Alirio", "Flórez Schneider Gloria Inés", "Peralta Epieyú Martha Isabel",
             "Amín Saleme Fabio", "Castro José de la Espriella", "Estrada Cordero Julio César"], ["Blel Scaff Nadia"], 6, 1)])
        self.assertEqual(g._whole_name("Giraldo Hernández óscar Mauricio"), "Giraldo Hernández óscar Mauricio")


    def test_the_other_half_under_a_heading_worded_otherwise(self):
        def acta(second, no="Blel Scaff Nadia\nAmín Saleme Fabio"):
            return ("Por el Sí: 1\nPor el No: 2\nVotación nominal a los impedimentos presentados por los honorables Senadores "
                    "Carlos Farelo Daza y Beatriz Ríos Cuéllar al Proyecto de Ley número 141 de 2024 Senado\n"
                    "Honorables Senadores\nPor el Sí\nCepeda Castro Iván\n"
                    "Votación nominal " + second + "\nHonorables Senadores\nPor el No\n" + no + "\nEn consecuencia.\n")
        turned = ("al impedimento presentado por los honorables Senadores Beatriz Ríos Cuéllar, Carlos Farelo Daza "
                  "al Proyecto de Ley número 141 de 2024 Senado")
        self.assertEqual([(len(v["yes"]), len(v["no"]), g.tally(v)) for v in g.votes_in(acta(turned))], [(1, 2, "ok")])
        # one name fewer than the total read out: not shown to be the same vote
        self.assertEqual(len(g.votes_in(acta(turned, "Blel Scaff Nadia"))), 2)
        # another senator's own
        self.assertEqual(len(g.votes_in(acta("al impedimento presentado por Antonio Zabaraín Guevara"))), 2)


class HeadingTests(unittest.TestCase):
    def test_every_way_a_sitting_is_dated(self):
        for words, want in (
                ("del día miércoles 1° de octubre de 2025", "2025-10-01"),
                ("del día martes, 1° de octubre de 2024", "2024-10-01"),
                ("ordinaria del miércoles 30 de julio de 2025", "2025-07-30"),
                ("plenaria presencial del viernes, 20 de junio de 2025", "2025-06-20"),
                ("plenaria presencial, martes 30 de julio de 2024", "2024-07-30"),
                ("ordinaria del día 4 de junio de 2025", "2025-06-04")):
            self.assertEqual([a[1:] for a in g.actas_in("Acta número 19 de la sesión " + words + ".")], [(19, want)], words)
        self.assertEqual(g.actas_in("Acta número 19 de la sesión del pasado 4 de junio de 2025"), [])

    def test_issues_once_without_a_date_are_read_again_from_our_archive(self):
        conn, text, lines = store(), fixture(769), []
        undated = re.sub(r"(?i)(Acta\s+(?:de\s+Plenaria\s+)?n[uú]mero)", "Nota", text)
        g.store_text(conn, undated, 2026, 769, TODAY, log=lambda *_: None)
        conn.execute("UPDATE co_gacetas SET note=REPLACE(note, ?, '')", (g.NOTE_MARK,))      # as they were stored
        self.assertEqual(conn.execute("SELECT divisions, stored FROM co_gacetas").fetchone()[:], (10, 0))
        with tempfile.TemporaryDirectory() as raw:
            client = FakeClient({})
            client.raw_dir = raw
            self.assertEqual(g.reread_archived(conn, client, TODAY, drain.Budget(60), log=lines.append), 1)  # not here: said
            os.makedirs(os.path.join(raw, "2026-11-14"))
            path = os.path.join(raw, "2026-11-14", "co-gaceta_gc-2026-0769-text.json.gz")
            for body, stored in ((undated, 0), (text, 0)):                                  # still none: once only
                with open(path, "wb") as fh:
                    fh.write(gzip.compress(body.encode("utf-8")))
                g.reread_archived(conn, client, TODAY, drain.Budget(60), log=lines.append)
                self.assertEqual(conn.execute("SELECT stored FROM co_gacetas").fetchone()[0], stored)
            conn.execute("UPDATE co_gacetas SET note=REPLACE(note, ?, '')", (g.NOTE_MARK,))
            g.reread_archived(conn, client, TODAY, drain.Budget(60), log=lines.append)
        self.assertEqual(conn.execute("SELECT stored, note FROM co_gacetas").fetchone()[0], 10)
        self.assertEqual(client.sent, [])


class FakeClient:
    """redjurista as a dict: (year, number) -> bytes; anything else is a 404.
    Records each request as (number, 'head' | 'tail' | 'whole')."""

    def __init__(self, files):
        self.files = files
        self.sent = []
        self.archived = []

    def get_bytes(self, url, feed, slug, timeout=None, first_bytes=None, archive=True,
                  headers=None, last_bytes=None):
        hit = re.search(r"gc_(\d+)_(\d{4})\.pdf$", url)
        key = (int(hit.group(2)), int(hit.group(1)))
        part = "head" if first_bytes else "tail" if last_bytes else "whole"
        self.sent.append((key[1], part))
        if key not in self.files:
            raise FetchError(url, feed, slug, 1, urllib.error.HTTPError(url, 404, "Not Found", {}, None))
        raw = self.files[key]
        if not raw:
            raise FetchError(url, feed, slug, 1, urllib.error.HTTPError(url, 416, "Range Not Satisfiable", {}, None))
        return raw[:first_bytes] if first_bytes else raw[-last_bytes:] if last_bytes else raw

    def archive(self, raw, feed, slug):
        self.archived.append(slug)


class PageOneTests(unittest.TestCase):
    def test_glyph_numbers_are_put_back(self):
        for raw, want in (("6(1$'2'(/$5(3Ò%/,&$", "SENADODELAREPÚBLICA"),
                          ("6 ( 1 $ ' 2 ' ( / $ 5 ( 3 Ò % / , & $", "S E N A D O D E L A R E P Ú B L I C A"),
                          ("(Q %RJRWi ' & D ORV VHLV GtDV GHO PHV GH", "En Bogotá D C a los seis días del mes de"),
                          ("S~EOLFDORVPLHPEURVGHOPLVPR", "públicalosmiembrosdelmismo"),
                          ("UDEOH6HQDGRU:LOOLDP-LPP\\&KDPRUUR&UX]", "rable Senador William Jimmy Chamorro Cruz")):
            self.assertEqual(g.unshift(raw), want)
        for same in ("Acta número 59 de la Sesión", "Por el Sí: 70", "BLANCO SÍ 12:30", "www.camara.gov.co",
                     "I S S N  0 1 2 3  -  9 0 6 6", "1.234.567 - 8.900", "02/02/2024",
                     "2022-06-19", "29. X. 2025", "NÚMERO: RES ORD 001-2023"):
            self.assertEqual(g.unshift(same), same)

    def test_head_and_tail_that_overlap_are_one_file(self):
        seen = []
        real = g.pdf_pages
        self.addCleanup(setattr, g, "pdf_pages", real)
        g.pdf_pages = lambda raw: seen.append(raw) or SimpleNamespace(
            pages=[SimpleNamespace(extract_text=lambda: "x")])
        for size in (g.HEAD_BYTES + 9, g.TAIL_BYTES + 5000):
            whole = b"".join(b"%08d" % i for i in range(size // 8))
            g.page1_text(whole[:g.HEAD_BYTES], whole[-g.TAIL_BYTES:])
            self.assertEqual(seen[-1], whole)


class ScanTests(unittest.TestCase):
    def setUp(self):
        # Page 1 is read by pypdf; here the PDF's 'text' is the fixture itself.
        self.real = (g.page1_text, g.all_text)
        texts = {b"%PDF-acta": fixture(815), b"%PDF-camara": fixture(366),
                 b"%PDF-other": fixture(307)}
        g.page1_text = lambda head, tail: re.split(r"=== page \d+ ===", texts[head])[1]
        g.all_text = lambda raw: texts[raw]
        self.addCleanup(self.restore)

    def restore(self):
        g.page1_text, g.all_text = self.real

    def test_scan_classifies_reads_and_records(self):
        files = {(2026, 1): b"%PDF-other", (2026, 2): b"%PDF-acta", (2026, 4): b"%PDF-camara"}
        client = FakeClient(files)
        conn = store()
        g.START[2026] = 1
        self.addCleanup(g.START.pop, 2026)
        found, stored, gaps = g.scan_year(conn, client, 2026, TODAY, drain.Budget(60), False,
                                          log=lambda *_: None)
        self.assertEqual((found, stored, gaps), (3, 1, 0))
        kinds = dict(conn.execute("SELECT number, kind FROM co_gacetas").fetchall())
        # 3 is a hole below a number that exists; the 25 404s after 4 are not recorded
        self.assertEqual(kinds, {1: "other", 2: "senado_acta", 3: "missing", 4: "camara_acta"})
        self.assertEqual(client.sent.count((2, "whole")), 1)                 # only the Senate acta in full
        self.assertNotIn((4, "whole"), client.sent)
        self.assertEqual(client.archived, ["gc-2026-0002-text"])
        self.assertEqual(sum(1 for n, p in client.sent if p == "head" and n > 4),
                         g.MISS_RUN + len(g.LOOK_AHEAD))
        # the next run starts after the highest issue that exists
        self.assertEqual(g.next_number(conn, 2026), 5)

    def test_an_empty_file_is_a_hole_and_the_scan_goes_on(self):
        """Gaceta 84 of 2023 is 0 bytes: every issue after it was never listed."""
        conn = store()
        g.START[2026] = 1
        self.addCleanup(g.START.pop, 2026)
        g.scan_year(conn, FakeClient({(2026, 1): b"%PDF-other", (2026, 2): b"", (2026, 3): b"%PDF-camara"}),
                    2026, TODAY, drain.Budget(60), False, log=lambda *_: None)
        self.assertEqual(dict(conn.execute("SELECT number, kind FROM co_gacetas").fetchall()),
                         {1: "other", 2: "missing", 3: "camara_acta"})

    def test_the_weekly_classifies_only(self):
        client = FakeClient({(2026, 1): b"%PDF-acta"})
        conn = store()
        g.START[2026] = 1
        self.addCleanup(g.START.pop, 2026)
        g.run(conn, client, TODAY, drain.Budget(60), log=lambda *_: None, years=[2026], read=False)
        self.assertNotIn((1, "whole"), client.sent)
        self.assertEqual(g.owed(conn), [(2026, 1, "senado_acta")])
        g.run(conn, client, TODAY, drain.Budget(60), log=lambda *_: None, years=[2026])
        self.assertEqual(g.owed(conn), [])
        self.assertEqual(client.sent.count((1, "whole")), 1)

    def test_holes_are_asked_again_a_week_later(self):
        conn = store()
        g.START[2026] = 1
        self.addCleanup(g.START.pop, 2026)
        client = FakeClient({(2026, 1): b"%PDF-other", (2026, 3): b"%PDF-other"})
        g.scan_year(conn, client, 2026, "2026-11-01", drain.Budget(60), False, log=lambda *_: None)
        self.assertEqual(conn.execute("SELECT kind FROM co_gacetas WHERE number=2").fetchone()[0], "missing")
        client.files[(2026, 2)] = b"%PDF-acta"                           # uploaded late
        g.recheck_holes(conn, client, "2026-11-03", drain.Budget(60), log=lambda *_: None)
        self.assertEqual(client.sent.count((2, "head")), 1)              # too soon: not asked
        g.run(conn, client, "2026-11-08", drain.Budget(60), log=lambda *_: None, years=[2026])
        self.assertEqual(tuple(conn.execute("SELECT kind, read_at FROM co_gacetas WHERE number=2").fetchone()),
                         ("senado_acta", "2026-11-08"))

    def test_a_closed_year_records_its_trailing_misses(self):
        client = FakeClient({(2025, 1): b"%PDF-other"})
        conn = store()
        g.START[2025] = 1
        self.addCleanup(g.START.pop, 2025)
        g.scan_year(conn, client, 2025, TODAY, drain.Budget(60), True, log=lambda *_: None)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM co_gacetas WHERE kind='missing'")
                         .fetchone()[0], g.MISS_RUN)

    def test_a_long_hole_does_not_end_the_year(self):
        """The copy lacks 639 to 664 of 2022: a thousand issues after it were never listed."""
        last = 5 + g.MISS_RUN + 12
        client = FakeClient({(2025, 1): b"%PDF-other", (2025, last): b"%PDF-camara"})
        client.files.update({(2025, 2 + g.MISS_RUN + 25): b"%PDF-other"})       # what the look ahead finds
        conn = store()
        g.START[2025] = 1
        self.addCleanup(g.START.pop, 2025)
        self.assertEqual(g.scan_year(conn, client, 2025, TODAY, drain.Budget(60), True, log=lambda *_: None)[0], 3)
        self.assertEqual(conn.execute("SELECT kind FROM co_gacetas WHERE number=?", (last,)).fetchone()[0], "camara_acta")

    def test_older_camara_actas_are_owed_but_not_older_senate_ones(self):
        """15 December 2026: the speeches walk classified 2022-23 issues; the
        Cámara's votes are in no open data, the Senate's are (ucmr-52df)."""
        conn = store()
        for year, number, kind in ((2022, 5, "camara_acta"), (2022, 6, "senado_acta"),
                                   (2017, 1, "camara_acta"), (2026, 1, "senado_acta")):
            conn.execute("INSERT INTO co_gacetas (gaceta_key, year, number, kind) VALUES (?,?,?,?)",
                         (g.gaceta_key(year, number), year, number, kind))
        self.assertEqual(g.owed(conn, camara=True), [(2022, 5, "camara_acta"), (2026, 1, "senado_acta")])
        self.assertEqual(g.owed(conn), [(2026, 1, "senado_acta")])

    def test_a_failed_read_stays_owed(self):
        class Flaky(FakeClient):
            def get_bytes(self, url, feed, slug, **kw):
                if not (kw.get("first_bytes") or kw.get("last_bytes")):
                    raise FetchError(url, feed, slug, 4, "timed out")
                return super().get_bytes(url, feed, slug, **kw)
        conn = store()
        g.START[2026] = 1
        self.addCleanup(g.START.pop, 2026)
        g.scan_year(conn, Flaky({(2026, 1): b"%PDF-acta"}), 2026, TODAY, drain.Budget(60), False,
                    log=lambda *_: None)
        self.assertEqual(g.owed(conn), [(2026, 1, "senado_acta")])
        g.run(conn, FakeClient({(2026, 1): b"%PDF-acta"}), TODAY, drain.Budget(60), log=lambda *_: None)
        self.assertEqual(g.owed(conn), [])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM co_divisions").fetchone()[0], 1)

    def test_a_short_file_is_read_without_a_tail_request(self):
        client = FakeClient({(2026, 1): b"%PDF-other"})
        g.peek(client, 2026, 1)
        self.assertEqual(client.sent, [(1, "head")])


class RangeTests(unittest.TestCase):
    def test_last_bytes_asks_for_the_end(self):
        from src import http
        seen = []

        class Opener:
            def open(self, request, timeout=None):
                seen.append(request.get_header("Range"))

                class Body:
                    def read(self):
                        return b"tail"

                    def close(self):
                        pass
                return Body()
        client = http.HttpClient(raw_dir="/nonexistent", throttle=0.0, sleep=lambda s: None,
                                 clock=lambda: 0.0, rng=lambda: 0.0, opener=Opener())
        self.assertEqual(client.get_bytes("https://www.example.org/a.pdf", "f", "s",
                                          last_bytes=512), b"tail")
        client.get_bytes("https://www.example.org/a.pdf", "f", "s", first_bytes=256)
        self.assertEqual(seen, ["bytes=-512", "bytes=0-255"])


if __name__ == "__main__":
    unittest.main()
