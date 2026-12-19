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
        self.assertNotIn(("2018-07-04", 1), got)                      # same sitting as diario_..10
        self.assertEqual(len(got[("2018-07-04", 10)]), 2)              # its copy joins the captures
        self.assertIn(("2019-02-20", 1), got)                         # Jan/Feb: next year
        self.assertFalse(any(k[0].startswith("2005") for k in got))   # period 123: before 2010
        self.assertEqual(len(got), 3)                                 # '139-1.pdf' names no date

    def test_period_year(self):
        self.assertEqual(wd.period_year(128, 5), 2010)
        self.assertEqual(wd.period_year(144, 12), 2026)
        self.assertEqual(wd.period_year(136, 2), 2019)


TEXT_2014 = """SUM ARIO
1. Izamiento de la bandera nacional. (Pág. 4.)
2. Consideración de los dictámenes. (Pág. 5.)
13. Apéndice
–En la Ciudad Autónoma de Buenos
Aires, al primer día del mes de octubre de
2014, a la hora 12 y 12:
1
IZAMIENTO DE LA BANDERA NACIONAL
Sr. Presidente (Domínguez). – Con la pre-
sencia de 131 señores diputados, queda abierta
la sesión.
2
MODIFICACIONES AL CÓDIGO CIVIL
ANTECEDENTES
1
PROYECTO DE LEY
El Senado y Cámara de Diputados,...
Sr. Negri. – Señor presidente: quisiera saber
qué se vota.
Sr. Rossi (A. L.). – Señor presidente: ha-
bilitar el matrimonio.
13
APÉNDICE
Sr. Nadie. – no se lee.
"""


class TurnsTests(unittest.TestCase):
    def test_body_headings_and_labels(self):
        turns = wd.dd_turns(TEXT_2014)
        self.assertEqual([t["label"] for t in turns], ["Sr. Presidente (Domínguez)", "Sr. Negri", "Sr. Rossi (A. L.)"])
        self.assertEqual(turns[1]["debate"], "MODIFICACIONES AL CÓDIGO CIVIL")
        self.assertEqual(turns[2]["text"], "Señor presidente: habilitar el matrimonio.")
        self.assertIn("presencia", turns[0]["text"])

    def test_initials(self):
        roster = [("d1", "ROSSI, AGUSTIN OSCAR", "X"), ("d2", "ROSSI, ALEJANDRO LUIS", "Y")]
        self.assertEqual(wd.resolve("Sr. Rossi (A. L.)", roster)[0], "d2")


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
                                    turns, ([], []), "2026-12-16")
        self.assertEqual(members, 1)
        self.assertEqual(wd.done(conn), {"diputados/2018-06-13/1"})
        rows = conn.execute("SELECT chamber, speaker FROM ar_speeches").fetchall()
        self.assertEqual(rows, [("Diputados", "Pérez")] if matched else [])


if __name__ == "__main__":
    unittest.main()


class ResolveTests(unittest.TestCase):
    def test_voters_first_never_guess(self):
        voters = [("a1", "ALONSO, LAURA", "X"), ("a2", "ALONSO, MARIA", "Y")]
        everyone = voters + [("g", "ALONSO, GUMERSINDO FEDERICO", "Z"), ("c", "CARRIO, ELISA MARIA AVELINA", "C")]
        self.assertIsNone(wd.resolve("Sra. Alonso", voters, everyone))
        self.assertEqual(wd.resolve("Sra. Carrió", voters, everyone)[0], "c")     # no voter of that name
        self.assertEqual(wd.resolve("Sra. Alonso (M.)", voters, everyone)[0], "a2")

    def test_deputies_from_votes(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE ar_members (member_key, chamber, name, bloc)")
        conn.execute("CREATE TABLE ar_votes (division_key, member_key, position)")
        conn.execute("CREATE TABLE ar_divisions (division_key, chamber, date)")
        conn.executemany("INSERT INTO ar_members VALUES (?,?,?,?)",
                         [("m1", "diputados", "CARRIO, ELISA", "CC"), ("m2", "diputados", "MASSOT, NICOLAS", "PRO")])
        conn.execute("INSERT INTO ar_divisions VALUES ('d1', 'diputados', '2010-05-05')")
        conn.execute("INSERT INTO ar_votes VALUES ('d1', 'm1', 'AFIRMATIVO')")
        voters, everyone = wd.deputies(conn, "2010-05-04")
        self.assertEqual([v[0] for v in voters], ["m1"])
        self.assertEqual(len(everyone), 2)


class NameQuirksTests(unittest.TestCase):
    def test_lost_enye_and_loose_initials(self):
        roster = [("n", "DEL CAO, NICOLAS", "FIT"), ("g1", "MARTINEZ, GERMAN PEDRO", "UxP"),
                  ("g2", "MARTINEZ, GERARDO ALBERTO", "X")]
        self.assertEqual(wd.resolve("Sr. Del Caño", roster)[0], "n")
        self.assertEqual(wd.resolve("Sr. Martínez (G.P)", roster)[0], "g1")
        self.assertIsNone(wd.resolve("Sr. Martínez", roster))


class LiveFallbackTest(unittest.TestCase):
    """18 December 2026: a sitting whose archived copies are all cut short is
    asked of the Chamber's own server (the Mini only)."""

    def test_cut_short_archive_then_the_chambers_copy(self):
        import io as _io
        import pypdf
        w = pypdf.PdfWriter()
        w.add_blank_page(width=100, height=100)
        buf = _io.BytesIO()
        w.write(buf)
        whole = buf.getvalue()
        asked = []

        class Archive:
            def get_bytes(self, url, *a, **k):
                asked.append(url)
                return b"%PDF-1.4 cut"

        class Live:
            def get_bytes(self, url, *a, **k):
                asked.append(url)
                return whole

        caps = [(900, "20200101000000", "www4.hcdn.gob.ar/dependencias/dtaquigrafos/diarios/periodo-137/137-12-19.pdf")]
        with self.assertRaises(ValueError):
            wd.fetch(Archive(), ("2019-12-19", 12), caps)
        capture, data = wd.fetch_live(Live(), ("2019-12-19", 12), caps)
        self.assertEqual(capture, (None, "https://www4.hcdn.gob.ar/dependencias/dtaquigrafos/diarios/periodo-137/137-12-19.pdf"))
        self.assertEqual(data, whole)


class RecentTest(unittest.TestCase):
    """18 December 2026: sittings since 2024 from the Chamber's own servers."""

    def test_vote_page_names_the_sitting_then_its_diario(self):
        import io as _io
        import pypdf
        from src import ar_store, db
        conn = ar_store.ensure_schema(db.init_db(db.connect(":memory:")))
        cs.ensure_schema(conn, ["ar"])
        for key, date, acta in (("dip-acta-5852", "2026-02-19", 5852), ("dip-acta-5853", "2026-02-20", 5853)):
            conn.execute("INSERT INTO ar_divisions (division_key, chamber, date, acta_id, title) VALUES (?,?,?,?,?)",
                         (key, "diputados", date, acta, "x"))
        w = pypdf.PdfWriter()
        w.add_blank_page(width=100, height=100)
        buf = _io.BytesIO()
        w.write(buf)
        fx = os.path.join(ROOT, "tests", "fixtures", "ar_votaciones_live", "votacion-5854.html")
        page = open(fx, encoding="utf-8").read()
        asked = []

        class Client:
            def get_text(self, url, *a, **k):
                asked.append(url)
                return page                       # both days: Período 143 - Reunión 22

            def get_bytes(self, url, *a, **k):
                asked.append(url)
                return buf.getvalue()

        class Budget:
            def exhausted(self):
                return False
        orig = wd.ac.pdf_text
        wd.ac.pdf_text = lambda data: "–En la Ciudad de Buenos Aires, sin oradores."
        try:
            stats = wd.recent(conn, Client(), "2026-12-18", Budget(), log=lambda *_: None)
        finally:
            wd.ac.pdf_text = orig
        self.assertEqual(stats["sittings"], 1)
        self.assertEqual(stats["read"], 1)
        self.assertEqual(asked[-1], "https://www3.hcdn.gob.ar/dependencias/dtaquigrafos/diarios/periodo-143/"
                                    "diario_2026021922.pdf")


class RecentFallbackTest(unittest.TestCase):
    def test_day_before_and_www4(self):
        from src import ar_store, db
        from src.http import FetchError
        conn = ar_store.ensure_schema(db.init_db(db.connect(":memory:")))
        cs.ensure_schema(conn, ["ar"])
        conn.execute("INSERT INTO ar_divisions (division_key, chamber, date, acta_id, title) VALUES "
                     "('dip-acta-5153', 'diputados', '2024-04-30', 5153, 'x')")
        page = '<p class="barra-titulo">Período 142 - Reunión 3 - Acta 11</p>'
        asked = []

        class Client:
            def get_text(self, url, *a, **k):
                return page

            def get_bytes(self, url, *a, **k):
                asked.append(url)
                raise FetchError(url, "f", "s", 1, type("G", (), {"code": 404})())

        class Budget:
            def exhausted(self):
                return False
        stats = wd.recent(conn, Client(), "2026-12-19", Budget(), log=lambda *_: None)
        self.assertEqual(stats["missing"], 1)
        self.assertEqual([u.split("/")[2] + "/" + u.rsplit("/", 1)[1] for u in asked],
                         ["www3.hcdn.gob.ar/diario_202404303.pdf", "www4.hcdn.gob.ar/diario_202404303.pdf",
                          "www3.hcdn.gob.ar/diario_202404293.pdf", "www4.hcdn.gob.ar/diario_202404293.pdf"])
