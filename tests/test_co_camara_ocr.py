"""The Cámara's vote registers read by OCR (tools/co_camara_ocr.py).

No network, no Tesseract. The fixtures under tests/fixtures/co/gaceta/ocr
are REAL Tesseract 5.5.4 (spa, psm 6) readings of the register pictures in
Gacetas 366, 464 and 738 of 2026, made on the Mac Mini on 13 November 2026,
one file per picture (gc_<issue>_2026_p<page>_<n>.txt), nothing edited.
camara_roster_2026.txt is the store's Cámara roster on that day (the 181
representatives of the 2026 attendance file).
"""

import glob
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db  # noqa: E402
from tools import co_camara_ocr as cam  # noqa: E402
from tools.co_rollcalls import name_key  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "co", "gaceta")
TODAY = "2026-11-13"


def ocr_texts(issue):
    out = []
    for path in sorted(glob.glob(os.path.join(FIX, "ocr", "gc_{0}_2026_p*.txt".format(issue)))):
        page = int(os.path.basename(path).split("_p")[1].split("_")[0])
        with open(path, encoding="utf-8") as fh:
            out.append((page, fh.read()))
    return out


def roster_members():
    with open(os.path.join(FIX, "camara_roster_2026.txt"), encoding="utf-8") as fh:
        return [(name_key("camara", n.strip()), n.strip()) for n in fh if n.strip()]


def every_register():
    regs = []
    for issue in ("0366", "0464", "0738"):
        regs.extend(cam.parse_registers(ocr_texts(issue)))
    return regs


def store():
    conn = db.init_db(db.connect(":memory:"))
    conn.executemany("INSERT INTO co_members (member_key, chamber, name, source) VALUES (?,?,?,?)",
                     [(k, "camara", n, "datos.gov.co/48i3-vuny") for k, n in roster_members()])
    return conn


def clean_register(rows, yes, no, date="16/12/2025", pct=None):
    """A register as a clean OCR would read it."""
    total = yes + no
    lines = ["Nombre de la votación: PL.100/25 PRUEBA - ARTICULADO",
             "Inicio de la votación: {0} 10:00:00".format(date),
             "Resultados de la Votación:"]
    if yes:
        lines.append("Si {0} {1}%".format(yes, pct[0] if pct else "{0:.2f}".format(100.0 * yes / total).replace(".", ",")))
    if no:
        lines.append("No {0} {1}%".format(no, pct[1] if pct else "{0:.2f}".format(100.0 * no / total).replace(".", ",")))
    for i, (name, vote) in enumerate(rows, 1):
        lines.append("{0}. {1} {2}".format(i, name, vote))
    return "\n".join(lines)


NAMES = ["ARAY FRANCO JULIANA", "BARGUIL CUBILLOS NICOLAS ANTONIO", "CUELLO BAUTE ALFREDO APE",
         "GONZALEZ HERNANDO", "JARAVA DIAZ MILENE", "PERDOMO ANDRADE FLORA"]


class CellTests(unittest.TestCase):
    def test_votes_the_ocr_gives(self):
        for cell in ("Si", "si", "Sí", "SÍ", "S", "Ss", "Sii"):
            self.assertEqual(cam.vote_of(cell), "yes", cell)
        for cell in ("No", "Na", "Ho", "Ha", "Ro", "Po", "vo", "Nos", "NO"):
            self.assertEqual(cam.vote_of(cell), "no", cell)
        for cell in ("a", "ido", "e]", "ESE", "El", "St", "Mo", "MN", ""):
            self.assertIsNone(cam.vote_of(cell), cell)

    def test_rows(self):
        self.assertEqual(cam.parse_row("19, CASTILLO ADVINCULA ORLANDO Na"),
                         ("CASTILLO ADVINCULA ORLANDO", "Na"))
        self.assertEqual(cam.parse_row("ES. ROZO ANIS GERMAN ROGELIO Si"), ("ROZO ANIS GERMAN ROGELIO", "Si"))
        self.assertEqual(cam.parse_row("10, AVENDANO FINO.CRISTIAN DANILO No"),
                         ("AVENDANO FINO CRISTIAN DANILO", "No"))
        self.assertEqual(cam.parse_row("7. ARGOTE CALDERON ETNA TAMARA sí y"),
                         ("ARGOTE CALDERON ETNA TAMARA", "sí"))
        self.assertEqual(cam.parse_row("2 GONZALEZ HERNANDO a"), ("GONZALEZ HERNANDO", None))
        for junk in ("[734be843-bbad-4024-b79b-54595039fb88]", "Resultados de ta Votación:", "A O A",
                     "49. A ]", "[7 APELLIDOS Y NOMBRES sp [NO"):
            self.assertIsNone(cam.parse_row(junk), junk)


class ParseTests(unittest.TestCase):
    def test_gaceta_464(self):
        regs = cam.parse_registers(ocr_texts("0464"))
        self.assertEqual([r.get("manual", False) for r in regs], [False, False, True, False])
        first = regs[0]
        self.assertEqual((first["date"], first["time"]), ("2026-03-18", "14:05:45"))
        self.assertTrue(first["question"].startswith("PL.510/25 SUBSIDIO DE VIVIENDA"))
        self.assertTrue(first["question"].endswith("ESCOBAR Y OTROS"))       # the name's second line
        self.assertEqual(first["totals"], {"no": [65, 74.31], "yes": [2, 25.29]})
        self.assertEqual(len(first["rows"]), 86)                             # 87 printed, one lost
        self.assertEqual(first["pages"], [31])
        self.assertEqual(regs[3]["totals"], {"yes": [79, 100.0]})
        self.assertEqual(regs[3]["date"], "2026-03-18")

    def test_rows_above_the_first_header_are_dropped(self):
        regs = cam.parse_registers([(1, "44. MOSQUERA TORRES JAMES HERMENEGILDO No\n")])
        self.assertEqual(regs, [])

    def test_totals(self):
        regs = cam.parse_registers(ocr_texts("0464"))
        # "Si 2 25,29%" beside "No 65 74,31%": the Sí count is restored from the No count
        # and both percentages (22 of 87 is 25.29%).
        self.assertEqual(cam.totals(regs[0]), (22, 65, True))
        # "No 70 81,10%" / "Si 16 13,60%": the counts are taken; the rows must agree with them.
        self.assertEqual(cam.totals(regs[1]), (16, 70, False))
        self.assertEqual(cam.totals(regs[3]), (79, 0, False))
        self.assertIsNone(cam.totals({"totals": {}}))
        self.assertIsNone(cam.totals({"totals": {"yes": [5, 80.0], "no": [9, 3.0]}}))

    def test_bill(self):
        for q, want in (("PL.510/25 SUBSIDIO", "camara/2025/510"), ("PAL.213/25 MESADA", "camara/2025/213"),
                        ("P1.540/25 SUBSIDIO", "camara/2025/540"), ("PL.:540/25.SUBSIDIO", "camara/2025/540"),
                        ("Proposiciones modificación orden del día", None)):
            self.assertEqual(cam.register_bill(q), want, q)


class RosterTests(unittest.TestCase):
    def test_learned_from_repeats_only(self):
        counts = {"perez lopez ana": (3, "PEREZ LOPEZ ANA"), "perex lopez ana": (1, "PEREX LOPEZ ANA"),
                  "solo una vez": (2, "SOLO UNA VEZ")}
        ros = cam.Roster([], counts)
        self.assertEqual(ros.learned, {"camara/perez lopez ana"})
        self.assertEqual(ros.resolve("PEREX LOPEZ ANA"), "camara/perez lopez ana")

    def test_a_stored_member_spelled_another_way_is_not_learned(self):
        counts = {"berrio lopez john jairo": (9, "Berrio Lopez John Jairo")}
        ros = cam.Roster(roster_members(), counts)
        self.assertEqual(ros.learned, set())
        self.assertEqual(ros.resolve("Berrio Lopez John Jairo"), "camara/berrio lopez jhon jairo")

    def test_two_real_near_names_are_both_kept_and_an_ambiguous_row_is_unread(self):
        counts = {"gomez lopez ana maria": (8, "GOMEZ LOPEZ ANA MARIA"),
                  "gomez lopez ana marta": (7, "GOMEZ LOPEZ ANA MARTA")}
        ros = cam.Roster([], counts)
        self.assertEqual(len(ros.learned), 2)
        self.assertIsNone(ros.resolve("GOMEZ LOPEZ ANA MAR"))


class SettleTests(unittest.TestCase):
    def roster(self, regs=None):
        regs = regs if regs is not None else every_register()
        old = cam.LEARN_MIN
        cam.LEARN_MIN = 1          # three issues only: every printed name counts
        try:
            return cam.Roster(roster_members(), cam.printed_counts(r for r in regs if not r.get("manual")))
        finally:
            cam.LEARN_MIN = old

    def test_the_fixtures(self):
        regs = every_register()
        ros = self.roster(regs)
        verdicts = [cam.settle(r, ros) for r in regs]
        stored = [(r["date"], len(v)) for r, (v, _why) in zip(regs, verdicts) if v]
        # Only the unanimous title-and-question vote of 18 March 2026 (79 Sí) is whole.
        self.assertEqual(stored, [("2026-03-18", 79)])
        why = [w for v, w in verdicts if not v]
        self.assertTrue(any("hand-kept" in w for w in why))
        self.assertTrue(any(w.startswith("totals unreadable") for w in why))   # 0366: no totals read
        # 0738, the shaded sheet: 98 of 109 rows read, too many lost to store.
        self.assertTrue(any("totals 109+0" in w for w in why))

    def test_clean_split_vote(self):
        rows = [(n, "Si" if i % 2 else "No") for i, n in enumerate(NAMES)]
        reg = cam.parse_registers([(5, clean_register(rows, 3, 3))])[0]
        votes, note = cam.settle(reg, self.roster([]))
        self.assertIsNone(note)
        self.assertEqual(votes["camara/aray franco juliana"], "no")
        self.assertEqual(votes["camara/barguil cubillos nicolas antonio"], "yes")

    def test_one_short_is_stored_with_an_asterisk(self):
        rows = [(n, "Si") for n in NAMES[:5]] + [("QWXZ KLMNPRT", "Si")]
        reg = cam.parse_registers([(5, clean_register(rows, 6, 0))])[0]
        votes, note = cam.settle(reg, self.roster([]))
        self.assertEqual(len(votes), 5)
        self.assertTrue(note.startswith("* one member's vote unknown"))

    def test_two_short_is_not_stored(self):
        rows = [(n, "Si") for n in NAMES[:4]] + [("QWXZ KLMNPRT", "Si"), ("ZXQW TRPLKM", "No")]
        reg = cam.parse_registers([(5, clean_register(rows, 5, 1))])[0]
        votes, why = cam.settle(reg, self.roster([]))
        self.assertIsNone(votes)
        self.assertIn("unread 2", why)

    def test_an_unreadable_vote_on_a_split_is_not_guessed(self):
        rows = [(n, "Si") for n in NAMES[:4]] + [(NAMES[4], "a"), (NAMES[5], "ido")]
        reg = cam.parse_registers([(5, clean_register(rows, 5, 1))])[0]
        self.assertIsNone(cam.settle(reg, self.roster([]))[0])

    def test_the_same_member_twice_is_not_stored(self):
        rows = [(n, "Si") for n in NAMES[:5]] + [(NAMES[0], "Si")]
        reg = cam.parse_registers([(5, clean_register(rows, 6, 0))])[0]
        votes, why = cam.settle(reg, self.roster([]))
        self.assertIsNone(votes)
        self.assertIn("twice 1", why)

    def test_counts_that_disagree_are_not_stored(self):
        rows = [(n, "Si") for n in NAMES]
        reg = cam.parse_registers([(5, clean_register(rows, 4, 2))])[0]
        self.assertIsNone(cam.settle(reg, self.roster([]))[0])


class StoreTests(unittest.TestCase):
    def test_settle_all_stores_and_keeps(self):
        conn = store()
        rows = [(n, "Si" if i % 2 else "No") for i, n in enumerate(NAMES)]
        regs = cam.parse_registers([(5, clean_register(rows, 3, 3))])
        old = cam.parse_registers([(6, clean_register(rows, 3, 3, date="02/09/2024"))])
        cam.save_registers(conn, "2026/0100", regs + old, TODAY)
        self.assertEqual(cam.settle_all(conn, TODAY, log=lambda *_: None), (1, 0))
        div = conn.execute("SELECT division_key, chamber, date, bill_key, yes, no, source, tally_note "
                           "FROM co_divisions").fetchall()
        self.assertEqual(len(div), 1)
        dkey, chamber, date, bill, yes, no, source, note = div[0]
        self.assertEqual((chamber, date, bill, yes, no, source, note),
                         ("camara", "2025-12-16", "camara/2025/100", 3, 3, "gaceta/2026/0100", None))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM co_votes WHERE division_key=?", (dkey,)).fetchone()[0], 6)
        status = dict(conn.execute("SELECT register_key, status FROM co_registers").fetchall())
        self.assertEqual(status, {"2026/0100#1": "stored", "2026/0100#2": "covered"})
        # Again: nothing changes, and a re-read never unsets a stored register.
        cam.save_registers(conn, "2026/0100", regs + old, TODAY)
        self.assertEqual(cam.settle_all(conn, TODAY, log=lambda *_: None), (0, 0))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM co_votes").fetchone()[0], 6)

    def test_learned_members_are_added(self):
        conn = store()
        new = ["ZAPATA NUEVO PEDRO", "YEPES NUEVA ANA", "XIMENEZ OTRO LUIS"]
        regs = []
        for day in (1, 2, 3):
            text = clean_register([(n, "Si") for n in new], 3, 0, date="{0:02d}/03/2026".format(day))
            regs.extend(cam.parse_registers([(day, text)]))
        cam.save_registers(conn, "2026/0200", regs, TODAY)
        self.assertEqual(cam.settle_all(conn, TODAY, log=lambda *_: None), (3, 0))
        got = conn.execute("SELECT member_key, source FROM co_members WHERE source='gaceta-ocr' "
                           "ORDER BY member_key").fetchall()
        self.assertEqual([tuple(r) for r in got], [("camara/ximenez otro luis", "gaceta-ocr"),
                                                   ("camara/yepes nueva ana", "gaceta-ocr"),
                                                   ("camara/zapata nuevo pedro", "gaceta-ocr")])

    def test_a_gap_is_settled_later_when_the_roster_grows(self):
        conn = store()
        new = ["ZAPATA NUEVO PEDRO", "YEPES NUEVA ANA"]
        first = cam.parse_registers([(1, clean_register([(n, "No") for n in new], 0, 2))])
        cam.save_registers(conn, "2026/0300", first, TODAY)
        self.assertEqual(cam.settle_all(conn, TODAY, log=lambda *_: None), (0, 1))
        more = []
        for day in (2, 3):
            more.extend(cam.parse_registers([(day, clean_register(
                [(n, "No") for n in new], 0, 2, date="{0:02d}/03/2026".format(day)))]))
        cam.save_registers(conn, "2026/0301", more, TODAY)
        self.assertEqual(cam.settle_all(conn, TODAY, log=lambda *_: None), (3, 0))


class ReadingTests(unittest.TestCase):
    def test_best_of_three(self):
        texts = {6: "1. ARAY FRANCO JULIANA Si", 4: "1. ARAY FRANCO JULIANA Si\n2. JARAVA DIAZ MILENE No"}
        calls = []

        def run_ocr(data, name, psm):
            calls.append((data, psm))
            return texts[psm] if data == b"img" else "1. ARAY FRANCO JULIANA Si\n2. JARAVA DIAZ MILENE No\n3. PERDOMO ANDRADE FLORA Si"

        self.assertEqual(cam.best_reading(b"img", "x.tif", run_ocr=run_ocr, upscale=lambda d, n: None),
                         texts[4])
        best = cam.best_reading(b"img", "x.tif", run_ocr=run_ocr, upscale=lambda d, n: b"big")
        self.assertEqual(cam.row_score(best), 3)
        self.assertEqual(calls[-1], (b"big", 4))


if __name__ == "__main__":
    unittest.main()


class GacetaHookTests(unittest.TestCase):
    """tools/co_gaceta.py reads a Cámara acta through this module."""

    def test_read_camara(self):
        from tools import co_gaceta as g

        class Client:
            archived = []

            def get_bytes(self, url, feed, slug, **kw):
                return b"%PDF-camara"

            def archive(self, raw, feed, slug):
                self.archived.append(slug)

        real = cam.ocr_issue
        cam.ocr_issue = lambda raw, image_text=None, log=None: (ocr_texts("0464"), False)
        self.addCleanup(setattr, cam, "ocr_issue", real)
        conn = store()
        g.ledger(conn, 2026, 464, "camara_acta", TODAY)
        self.assertEqual(g.owed(conn), [])
        self.assertEqual(g.owed(conn, camara=True), [(2026, 464, "camara_acta")])
        client = Client()
        self.assertEqual(g.read_camara(conn, client, 2026, 464, TODAY, log=lambda *_: None), (0, 0))
        self.assertEqual(client.archived, ["gc-2026-0464-ocr"])
        row = conn.execute("SELECT kind, divisions, read_at FROM co_gacetas").fetchone()
        self.assertEqual(tuple(row), ("camara_acta", 4, TODAY))
        self.assertEqual(g.owed(conn, camara=True), [])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM co_registers").fetchone()[0], 4)
        cam.settle_all(conn, TODAY, log=lambda *_: None)
        g._ledger_camara(conn)
        # LEARN_MIN 3 and one issue: the 2022-2026 names are not yet learned, so nothing is stored.
        self.assertEqual(conn.execute("SELECT stored FROM co_gacetas").fetchone()[0], 0)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM co_registers WHERE status='gap'").fetchone()[0], 4)
