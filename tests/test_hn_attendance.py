"""Honduras attendance, 2012 to 2018, from the conference reports (tools/hn_attendance.py)."""

import gzip
import os
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs, db  # noqa: E402
from tools import hn_attendance as ha  # noqa: E402


def boxes(name):
    with gzip.open(os.path.join(ROOT, "tests", "fixtures", "hn", name), "rt", encoding="utf-8") as fh:
        return fh.read()


CLOSED = boxes("asistencia-2015-02-18.xml.gz")       # printed after the close, with its count
OPEN = boxes("asistencia-2018-03-21.xml.gz")         # printed during the sitting
VOTES = boxes("asistencia-2015-10-01.xml.gz")        # votes' titles wrap between the log-ins
GUESTS = boxes("asistencia-2013-08-21.xml.gz")       # two guests' seats among the delegates


class Report(unittest.TestCase):
    def test_a_closed_sitting(self):
        rep = ha.report(CLOSED)
        self.assertEqual((rep["sitting"], rep["date"], rep["started"], rep["ended"], rep["delegates"]),
                         ("SESION ORDINARIA MIERCOLES 18 DE FEBRERO 2015", "2015-02-18", "15:53:48", "19:04:16", 143))
        present = ha.deputies(rep)
        self.assertEqual(len(present), 143)
        self.assertIsNone(ha.lacks(rep, present))
        first = present["name/rafael-tadeo-nodarse-banegas"]                  # the surname wraps under the names
        self.assertEqual((first["name"], first["role"], first["first_in"], first["last_out"], first["seconds"]),
                         ("RAFAEL TADEO NODARSE BANEGAS", "Diputado", "16:32:52", "18:57:57", 8705))
        self.assertIn("name/jose-eduardo-de-jesus-gauggel-medina", present)   # wrapped over three lines
        self.assertEqual(sum(d["spoke"] for d in present.values()), 79)
        self.assertTrue(any(d["logins"] > 1 for d in present.values()))

    def test_a_report_printed_before_the_close(self):
        rep = ha.report(OPEN)
        present = ha.deputies(rep)
        self.assertEqual((rep["date"], rep["ended"], rep["delegates"], len(present)), ("2018-03-21", None, None, 150))
        self.assertIsNone(ha.lacks(rep, present))

    def test_a_vote_title_is_not_a_name(self):
        rep = ha.report(VOTES)
        present = ha.deputies(rep)
        self.assertEqual((rep["date"], rep["delegates"], len(present)), ("2015-10-01", 110, 110))
        self.assertIsNone(ha.lacks(rep, present))
        self.assertTrue(all("votacion" not in k for k in present))
        self.assertIn("name/mauricio-montoya-contreras", present)

    def test_guests_count_but_are_not_deputies(self):
        rep = ha.report(GUESTS)
        present = ha.deputies(rep)
        self.assertEqual((rep["date"], rep["delegates"], len(present), sorted(ha.guests(rep))),
                         ("2013-08-21", 130, 128, ["Invitado1", "Invitado2"]))
        self.assertIsNone(ha.lacks(rep, present))
        self.assertNotIn("name/invitado", present)

    def test_a_count_that_does_not_match_is_refused(self):
        rep = ha.report(CLOSED)
        rep["delegates"] = 144
        self.assertEqual(ha.lacks(rep, ha.deputies(rep)), "the report counts 144 delegates, the names 143")

    def test_not_a_report(self):
        self.assertIsNone(ha.report('<page ><word xMin="1" yMin="1" xMax="2" yMax="2">Votaciones</word></page>'))

    def test_dates_and_clocks(self):
        self.assertEqual(ha.date_of("SESION ORDINARIA DIA VIERNES 10 DE ENERO 2014"), "2014-01-10")
        self.assertEqual(ha.date_of("SESION 5 DE ABRIL DEL 2018"), "2018-04-05")
        self.assertEqual(ha.date_of("SESION ORDINARIA MIERCOLES 3 DE SEPTIEMBRRE 2014"), "2014-09-03")   # as printed
        self.assertEqual(ha.date_of("SESION ORDINARIA DIA JUEVES 27 NOVIEMBRE 2014"), "2014-11-27")
        self.assertEqual(ha.date_of("SESION ORDINARIA DIA MARTES 18 DE FEBRERO2014"), "2014-02-18")
        self.assertEqual(ha.times(["4:31:43", "PM", "Aprobada"]), ("16:31:43", None, None))
        self.assertEqual((ha.clock("12:01:32", "PM"), ha.clock("12:10:00", "AM"), ha.clock("8:50:10", "AM")),
                         ("12:01:32", "00:10:00", "08:50:10"))

    def test_the_list_of_files(self):
        listed = ha.files()
        self.assertEqual(len(listed), 425)
        self.assertTrue(all(c.isdigit() and len(c) == 14 and p.startswith("2018/11/") for c, p in listed))


class Run(unittest.TestCase):
    def test_a_run(self):
        conn = db.init_db(db.connect(":memory:"))
        asked = []

        def run_once(side):
            run = cs.Run("hn", conn, SimpleNamespace(get_bytes=lambda url, *a, **k: asked.append(url) or b"x"), "2026-12-23",
                         "2012-01-01", SimpleNamespace(exhausted=lambda: False), cs.load_taxonomies("hn"), log=lambda *_: None)
            run.until = "2018-12-31"
            with mock.patch.object(ha, "files", return_value=[("20191112000000", "2018/11/A.pdf"),
                                                              ("20191112000000", "2018/11/B.pdf"),
                                                              ("20191112000000", "2018/11/C.pdf")]), \
                    mock.patch.object(ha.hv, "pdf_boxes", side_effect=side):
                ha.attendance(run)
            return run

        run = run_once([CLOSED, OPEN, "<page ></page>"])
        self.assertEqual(run.gaps, 1)                                   # C has no text: the archive's error page
        run_once(["<page ></page>"])                                         # only C is asked again
        self.assertEqual(len(asked), 4)
        self.assertEqual([tuple(r) for r in conn.execute("SELECT date, delegates, complete FROM hn_att_sittings ORDER BY date")],
                         [("2015-02-18", 143, 1), ("2018-03-21", None, 0)])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM hn_attendance").fetchone()[0], 293)
        self.assertEqual(conn.execute("SELECT spoke FROM hn_attendance WHERE member_key=?",
                                      ("name/rafael-tadeo-nodarse-banegas",)).fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
