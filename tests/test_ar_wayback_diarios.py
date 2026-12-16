"""tools/ar_wayback_diarios.py: Wayback copies of the Diputados' Diario de Sesiones."""

import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import ar_wayback_diarios as wd  # noqa: E402
from src import chamber_store as cs  # noqa: E402

CDX = """20220801133737 https://www4.hcdn.gob.ar/dependencias/dtaquigrafos/diarios/per%C3%ADodo-139/139-1.pdf 325577
20210923155143 https://www4.hcdn.gob.ar/dependencias/dtaquigrafos/diarios/periodo-136/136-07-04.pdf 900000
20230928204053 https://www4.hcdn.gob.ar/dependencias/dtaquigrafos/diarios/periodo-136/diario_2018070410.pdf 990858
20210117000000 https://www4.hcdn.gob.ar/dependencias/dtaquigrafos/diarios/periodo-128/128-05-04.pdf 1048576
20220117000000 https://www4.hcdn.gob.ar/dependencias/dtaquigrafos/diarios/periodo-128/128-05-04.pdf 2400000
20210923155143 https://www4.hcdn.gob.ar/dependencias/dtaquigrafos/diarios/periodo-123/123-12-06.pdf 500520
20210923155143 https://www4.hcdn.gob.ar/dependencias/dtaquigrafos/diarios/periodo-136/136-02-20.pdf 500
"""


class ListingTests(unittest.TestCase):
    def test_sittings(self):
        got = wd.parse_cdx(CDX)
        self.assertIn(("2010-05-04", 1), got)
        self.assertEqual(got[("2010-05-04", 1)][0][0], 2400000)       # largest capture first
        self.assertIn(("2018-07-04", 10), got)
        self.assertIn(("2018-07-04", 1), got)
        self.assertIn(("2019-02-20", 1), got)                         # Jan/Feb: next year
        self.assertFalse(any(k[0].startswith("2005") for k in got))   # period 123: before 2010
        self.assertEqual(len(got), 4)                                 # '139-1.pdf' names no date

    def test_period_year(self):
        self.assertEqual(wd.period_year(128, 5), 2010)
        self.assertEqual(wd.period_year(144, 12), 2026)
        self.assertEqual(wd.period_year(136, 2), 2019)


class StoreTests(unittest.TestCase):
    def test_store_marks_read(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE gaps (edition TEXT, feed TEXT, detail TEXT)")
        cs.ensure_schema(conn, ["ar"])
        turns = [{"label": "Sr. Presidente (Menem)", "debate": "Aborto", "text": "Tiene la palabra."},
                 {"label": "Sra. Pérez", "debate": "Interrupción voluntaria del embarazo",
                  "text": "El aborto legal es una deuda de la democracia."}]
        taxes = cs.load_taxonomies("ar")
        members, matched = wd.store(conn, taxes, ("2018-06-13", 1), ("20200101000000", "https://x/y.pdf"),
                                    turns, [], "2026-12-16")
        self.assertEqual(members, 1)
        self.assertEqual(wd.done(conn), {"diputados/2018-06-13/1"})
        rows = conn.execute("SELECT chamber, speaker FROM ar_speeches").fetchall()
        self.assertEqual(rows, [("Diputados", "Pérez")] if matched else [])


if __name__ == "__main__":
    unittest.main()
