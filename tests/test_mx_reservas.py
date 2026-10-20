"""Mexico's reservas from the Gaceta Parlamentaria's Proyecto de Acta
(tools/mx_reservas.py, 20 October 2026). Fixture: the Gaceta issue of 25 June
2025 as the Wayback Machine holds it (the Chamber's hosts do not answer UK
addresses), which narrates the sitting of 24 June 2025: the Guardia
Nacional law, 45 reservas, votes 349-132 and 351-124. No network."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, mx_store  # noqa: E402
from src.http import FetchError  # noqa: E402
import mx_reservas as mr  # noqa: E402

PAGE = open(os.path.join(ROOT, "tests", "fixtures", "mx_reservas", "gaceta-20250625.html"),
            encoding="utf-8", errors="replace").read()


class ParseTests(unittest.TestCase):
    def test_acta(self):
        blocks = mr.parse_acta(PAGE)
        b = [x for x in blocks if any((v["favor"], v["contra"]) == (351, 124) for v in x["votes"])][0]
        self.assertEqual(len(b["reservas"]), 45)
        fates = [r["fate"] for r in b["reservas"]]
        self.assertEqual((fates.count("desechada"), fates.count("retirada"), fates.count("aceptada")),
                         (30, 12, 3))

    def test_url(self):
        self.assertEqual(mr.day_url("2025-06-25"),
                         "https://gaceta.diputados.gob.mx/Gaceta/66/2025/jun/20250625.html")


class Client:
    def __init__(self):
        self.asked = []

    def get_text(self, url, feed, slug, **kw):
        self.asked.append(url)
        if url.endswith("20250625.html"):
            return PAGE
        raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")


class RunTests(unittest.TestCase):
    def test_run_ties_the_reservas_to_the_vote(self):
        conn = db.init_db(db.connect(":memory:"))
        mx_store.ensure_schema(conn)
        ins = ("INSERT INTO mx_divisions (division_key, chamber, legislature, votaciont, date, title, favor, "
               "contra) VALUES (?,?,?,?,?,?,?,?)")
        conn.execute(ins, ("dip-66-118", "diputados", 66, 118, "2025-06-24", "LEY DE LA GUARDIA NACIONAL (EN LO "
                           "GENERAL Y EN LO PARTICULAR LOS ARTÍCULOS NO RESERVADOS)", 349, 132))
        conn.execute(ins, ("dip-66-119", "diputados", 66, 119, "2025-06-24", "LEY DE LA GUARDIA NACIONAL (EN LO "
                           "PARTICULAR LOS ARTÍCULOS RESERVADOS, EN TÉRMINOS DEL DICTAMEN)", 351, 124))
        conn.commit()
        self.assertEqual([c["division_key"] for c in mr.candidates(conn)], ["dip-66-119"])
        read, stored, gaps = mr.run(conn, Client(), "2026-10-20", None, log=lambda *a: None)
        self.assertEqual((read, stored, gaps), (1, 45, 0))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM mx_reservas WHERE division_key='dip-66-119'")
                         .fetchone()[0], 45)
        self.assertEqual(mr.candidates(conn), [])       # read once

    def test_a_tally_that_matches_nothing_is_a_gap(self):
        conn = db.init_db(db.connect(":memory:"))
        mx_store.ensure_schema(conn)
        conn.execute("INSERT INTO mx_divisions (division_key, chamber, legislature, votaciont, date, title, favor, "
                     "contra) VALUES ('dip-66-9', 'diputados', 66, 9, '2025-06-24', 'X (EN LO PARTICULAR LOS "
                     "ARTÍCULOS RESERVADOS)', 300, 100)")
        conn.commit()
        read, stored, gaps = mr.run(conn, Client(), "2026-10-20", None, log=lambda *a: None)
        self.assertEqual((read, stored, gaps), (1, 0, 1))


if __name__ == "__main__":
    unittest.main()
