"""Honduras's voting board of 2012 and 2013 (tools/hn_votes.py). No network."""

import gzip
import os
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import hn_votes as hv  # noqa: E402
from src import chamber_store as cs, db  # noqa: E402

with gzip.open(os.path.join(ROOT, "tests", "fixtures", "hn", "board-2013-01-18-tasa.xml.gz"), "rt", encoding="utf-8") as fh:
    BOXES = fh.read()


class ReportTests(unittest.TestCase):
    def test_a_report(self):
        vote = hv.report(BOXES)
        self.assertEqual((vote["date"], vote["time"], vote["title"], vote["result"]),
                         ("2013-01-18", "13:37", "Reconsideración al Acta N.48 ART.2 TASA DE SEGURIDAD", "ARTICULO APROBADO"))
        self.assertIsNone(hv.lacks(vote))
        self.assertEqual(len(vote["votes"]), 75)
        self.assertIn(("Jorge Alberto Elvir Cruz", "Democracia Cristiana DC", "Sí"), vote["votes"])
        self.assertIn(("Yury Cristhian Sabas Gutiérrez", "Partido Liberal", "Abstención"), vote["votes"])
        self.assertIn(("Juan Fernando Lobo Pineda", "Partido Nacional", "No"), vote["votes"])

    def test_names_that_do_not_make_the_total_are_refused(self):
        vote = hv.report(BOXES)
        vote["votes"].pop()
        self.assertIn("the board gives [69, 3, 3]", hv.lacks(vote))
        vote["votes"].append(vote["votes"][0])
        self.assertIsNotNone(hv.lacks(vote))
        self.assertIsNone(hv.report("<page ></page>"))

    def picture(self, *positions):
        """A drawn page: one row a deputy, the cell of their vote coloured."""
        white, colours = b"\xff\xff\xff", {"Sí": b"\x00\xff\x40", "Abstención": b"\xff\xff\x00", "No": b"\xff\x00\x00", None: b"\x80\x80\x80"}
        at, rows = dict(hv.CELLS), [white * 2000] * 100
        for position in positions:
            row = bytearray(white * 2000)
            row[(at[position] - 40) * 3:(at[position] + 40) * 3] = colours[position] * 80
            rows += [bytes(row)] * 60 + [b"\x00" * 6000] * 2
        return 2000, b"".join(rows)

    def test_a_drawn_report(self):
        page = self.picture("Sí", None, "Abstención", "Sí", "No")
        self.assertEqual([c[2] for c in hv.cells(*page)], ["Sí", None, "Abstención", "Sí", "No"])
        head = "Customer field 1|SESION ORDINARIA DIA MIERCOLES 25 DE|25/04/2012 07:16:17 p.m."
        first = [(100, 320, head.split("|")[0]), (1100, 320, head.split("|")[1]), (1900, 320, head.split("|")[2]), (1100, 360, "ABRIL 2012"),
                 (200, 700, "Art.54 Dict.LEY CONTRA LA TRATA DE PERSONAS"), (200, 1400, "Moción aprobada"),
                 (200, 1450, "2 votaron por la moción (PN, PL)"), (200, 1500, "1 votaron absteniéndose (X (PL))"),
                 (200, 1550, "O votaron contra la moción")]
        names = [(0, 70, "Jorge Alberto Elvlr Cruz (DC)"), (0, 160, "María Luz"), (0, 190, "Paz Gil (PL)"), (0, 270, "Juan Ríos (PN)"),
                 (0, 370, "Ana Sol (UD)")]
        known = {hv.fold("Jorge Alberto Elvir Cruz"): "Jorge Alberto Elvir Cruz"}
        with mock.patch.object(hv, "ocr", side_effect=[first, names]):
            vote = hv.drawn([page, page], known)
        self.assertEqual((vote["date"], vote["time"], vote["title"], vote["sitting"], vote["result"]),
                         ("2012-04-25", "19:16", "Art.54 Dict.LEY CONTRA LA TRATA DE PERSONAS",
                          "SESION ORDINARIA DIA MIERCOLES 25 DE ABRIL 2012", "Moción aprobada"))
        self.assertEqual(vote["votes"], [("Jorge Alberto Elvir Cruz", "Democracia Cristiana DC", "Sí"),
                                         ("María Luz Paz Gil", "Partido Liberal", "Abstención"), ("Juan Ríos", "Partido Nacional", "Sí"),
                                         ("Ana Sol", "Partido Unificación Democrática UD", "No")])
        self.assertIn("the board gives [2, 1, 0], the names [2, 1, 1]", hv.lacks(vote))      # the sentences say no one was against
        self.assertIsNone(hv.drawn([]))

    def test_the_list_of_files(self):
        listed = hv.files()
        self.assertEqual(len(listed), 1221)
        self.assertTrue(all(c.isdigit() and len(c) == 14 and p.startswith("2018/1") for c, p in listed))

    def test_a_run(self):
        conn = db.init_db(db.connect(":memory:"))
        asked = []

        def run_once():
            run = cs.Run("hn", conn, SimpleNamespace(get_bytes=lambda url, *a, **k: asked.append(url) or b"x"), "2026-12-15",
                         "2012-01-01", SimpleNamespace(exhausted=lambda: False), cs.load_taxonomies("hn"), log=lambda *_: None)
            run.until = "2013-12-31"
            with mock.patch.object(hv, "files", return_value=[("20180101000000", "2018/11/A.pdf"), ("20180101000000", "2018/11/A-1.pdf"),
                                                              ("20180101000000", "2018/11/Drawn.pdf")]), \
                    mock.patch.object(hv, "pdf_boxes", side_effect=[BOXES, BOXES, "<page ></page>"]), \
                    mock.patch.object(hv, "pages", return_value=[]):
                hv.votes(run)
        run_once()
        run_once()
        self.assertEqual(len(asked), 3)                                   # each file once
        self.assertEqual([tuple(r) for r in conn.execute("SELECT date, yes, no, abstain, not_voting FROM hn_divisions")],
                         [("2013-01-18", 69, 3, 3, 53)])                  # put up twice, one vote
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM hn_votes").fetchone()[0], 75)
        self.assertEqual(cs.read_state(conn, "hn", "board/2018/11/Drawn.pdf"), (hv.READER, "partial"))


if __name__ == "__main__":
    unittest.main()
