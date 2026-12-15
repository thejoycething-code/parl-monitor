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
                    mock.patch.object(hv, "pdf_boxes", side_effect=[BOXES, BOXES, "<page ></page>"]):
                hv.votes(run)
        run_once()
        run_once()
        self.assertEqual(len(asked), 3)                                   # each file once
        self.assertEqual([tuple(r) for r in conn.execute("SELECT date, yes, no, abstain, not_voting FROM hn_divisions")],
                         [("2013-01-18", 69, 3, 3, 53)])                  # put up twice, one vote
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM hn_votes").fetchone()[0], 75)
        self.assertEqual(cs.read_state(conn, "hn", "board/2018/11/Drawn.pdf"), ("hnv-1", "partial"))


if __name__ == "__main__":
    unittest.main()
